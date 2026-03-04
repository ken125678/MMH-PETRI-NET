import pytest
from petri_kit.model import PetriNet
from petri_kit.bdd import SymbolicReachability
from petri_kit.explicit import explicit_reach
from petri_kit.ilp_bdd import find_reachable_deadlock

# --- Helper function để giảm lặp code ---
def verify_consistency(net, test_name):
    """
    Hàm này chạy cả Explicit và Symbolic để đảm bảo 2 thuật toán
    trả về cùng kết quả trên cùng 1 mạng.
    """
    print(f"\nTesting: {test_name}")
    
    # 1. Explicit (Chuẩn)
    expected_set = explicit_reach(net)
    
    # 2. Symbolic (Cần test)
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    
    # Verify count
    assert solver.count_states() == len(expected_set), \
        f"Mismatch count! Explicit={len(expected_set)}, Symbolic={solver.count_states()}"
    
    # Verify content
    assert solver.to_set_of_bits() == expected_set, \
        "Mismatch content! Sets are different."
        
    print(f"-> PASS: Found {len(expected_set)} states.")
    return solver

# ==========================================
# CASE 1: CONCURRENCY (Xử lý song song)
# ==========================================
def test_concurrency_fork_join():
    """
    Mô tả:
    p_start -> t0 (FORK) -> {p1, p2}
    - Nhánh 1: p1 -> t1 -> p3
    - Nhánh 2: p2 -> t2 -> p4
    - JOIN: {p3, p4} -> t3 -> p_end
    
    Test xem BDD có bắt được các trạng thái trung gian 
    khi p1 và p2 thay đổi độc lập không.
    """
    net = PetriNet(
        places=["p_start", "p1", "p2", "p3", "p4", "p_end"],
        transitions=["t0_fork", "t1", "t2", "t3_join"],
        pre=[
            [1, 0, 0, 0], # p_start vào t0
            [0, 1, 0, 0], # p1 vào t1
            [0, 0, 1, 0], # p2 vào t2
            [0, 0, 0, 0], # p3
            [0, 0, 0, 0], # p4
            [0, 0, 0, 1], # p_end (đây là output, pre=0 nhưng để cho đủ size) -- SAI! p_end ko vào t3.
                          # Chỉnh lại: p3, p4 vào t3
        ],
        post=[ # dummy placeholder, sửa lại logic ma trận bên dưới cho dễ nhìn
            [0,0,0,0], [0,0,0,0], [0,0,0,0], [0,0,0,0], [0,0,0,0], [0,0,0,0] 
        ],
        M0=[1, 0, 0, 0, 0, 0]
    )
    
    # Ghi đè lại ma trận cho chính xác (viết tay ma trận 6x4 hơi rối)
    # Cách viết nhanh:
    # t0: start -> p1, p2
    # t1: p1 -> p3
    # t2: p2 -> p4
    # t3: p3, p4 -> end
    
    P, T = 6, 4
    net.pre = [[0]*T for _ in range(P)]
    net.post = [[0]*T for _ in range(P)]
    
    # Map index: start=0, p1=1, p2=2, p3=3, p4=4, end=5
    # t0=0, t1=1, t2=2, t3=3
    
    # t0: start(0) -> p1(1), p2(2)
    net.pre[0][0] = 1
    net.post[1][0] = 1; net.post[2][0] = 1
    
    # t1: p1(1) -> p3(3)
    net.pre[1][1] = 1; net.post[3][1] = 1
    
    # t2: p2(2) -> p4(4)
    net.pre[2][2] = 1; net.post[4][2] = 1
    
    # t3: p3(3), p4(4) -> end(5)
    net.pre[3][3] = 1; net.pre[4][3] = 1
    net.post[5][3] = 1

    solver = verify_consistency(net, "Concurrency (Fork-Join)")
    
    # Kiểm tra trạng thái cuối cùng (0,0,0,0,0,1) có đến được không
    final_marking = {"p_start":0, "p1":0, "p2":0, "p3":0, "p4":0, "p_end":1}
    assert solver.contains(final_marking), "Failed to reach final join state"


# ==========================================
# CASE 2: CONFLICT & LOOP (Xung đột và Vòng lặp)
# ==========================================
def test_conflict_and_loop():
    """
    Mô tả:
    p0 -> t1 -> p1 (Deadlock)
    p0 -> t2 -> p2 -> t3 -> p0 (Loop)
    
    Tại p0, token có quyền chọn đi vào nhánh chết hoặc nhánh lặp.
    Hệ thống phải tìm ra Deadlock ở p1, nhưng không được kẹt vô hạn ở vòng lặp p2.
    """
    net = PetriNet(
        places=["p0", "p1", "p2"],
        transitions=["t1_die", "t2_loop_start", "t3_loop_back"],
        pre=[
            [1, 1, 0], # p0 vào t1 và t2 (Conflict)
            [0, 0, 0], # p1
            [0, 0, 1]  # p2 vào t3
        ],
        post=[
            [0, 0, 1], # t3 trả về p0
            [1, 0, 0], # t1 ra p1
            [0, 1, 0]  # t2 ra p2
        ],
        M0=[1, 0, 0]
    )
    
    solver = verify_consistency(net, "Conflict & Loop")
    
    # Phải tìm thấy Deadlock tại p1
    deadlock = find_reachable_deadlock(net, solver)
    assert deadlock is not None
    assert deadlock['p1'] == 1
    assert deadlock['p0'] == 0
    print("-> PASS: Detected deadlock inside a choice structure.")


# ==========================================
# CASE 3: MUTUAL EXCLUSION (Tài nguyên chung)
# ==========================================
def test_mutex_simple():
    """
    Mô tả: 2 Process (A và B) tranh nhau 1 Resource (R).
    - A_ready + R -> A_critical -> A_ready + R
    - B_ready + R -> B_critical -> B_ready + R
    
    Mục tiêu: Không bao giờ có chuyện A_critical và B_critical cùng = 1.
    (Safety property check bằng BDD)
    """
    # Places: [A_ready, A_crit, B_ready, B_crit, Resource]
    # Idx:    0        1       2        3       4
    places = ["Ar", "Ac", "Br", "Bc", "Res"]
    transitions = ["A_enter", "A_exit", "B_enter", "B_exit"]
    
    net = PetriNet(
        places=places,
        transitions=transitions,
        pre=[[0]*4 for _ in range(5)],
        post=[[0]*4 for _ in range(5)],
        M0=[1, 0, 1, 0, 1] # A_ready=1, B_ready=1, Res=1
    )
    
    # A enter: Ar + Res -> Ac
    net.pre[0][0]=1; net.pre[4][0]=1; net.post[1][0]=1
    # A exit: Ac -> Ar + Res
    net.pre[1][1]=1; net.post[0][1]=1; net.post[4][1]=1
    
    # B enter: Br + Res -> Bc
    net.pre[2][2]=1; net.pre[4][2]=1; net.post[3][2]=1
    # B exit: Bc -> Br + Res
    net.pre[3][3]=1; net.post[2][3]=1; net.post[4][3]=1
    
    solver = verify_consistency(net, "Mutual Exclusion")
    
    # Kiểm tra tính chất Safety: Không bao giờ Ac=1 VÀ Bc=1
    # BDD cực mạnh ở khoản kiểm tra này
    unsafe_state = {"Ac": 1, "Bc": 1}
    # (Các biến khác không quan tâm thì trong contains hàm của bạn đang check exact match)
    # Nên ta check thủ công bằng cách iterate qua tập reachable
    
    bits_set = solver.to_set_of_bits()
    # Mask để lấy bit của Ac(1) và Bc(3)
    # Ac là bit 1, Bc là bit 3 -> check mask (1<<1) | (1<<3)
    mask = (1<<1) | (1<<3)
    target = (1<<1) | (1<<3)
    
    violation = False
    for bits in bits_set:
        if (bits & mask) == target:
            violation = True
            break
            
    assert not violation, "Safety Violation! Found a state where both A and B are in Critical section."
    print("-> PASS: Mutual Exclusion holds (Safety property verified).")