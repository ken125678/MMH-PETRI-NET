import pytest
from petri_kit.model import PetriNet
from petri_kit.bdd import SymbolicReachability
from petri_kit.ilp_bdd import find_reachable_deadlock
from petri_kit.optimize import maximize_over_reach
from petri_kit.explicit import explicit_reach

def create_simple_net():
    """
    Tạo một mạng Petri đơn giản: p0 -> t0 -> p1
    - Ban đầu: p0 có 1 token.
    - Sau khi t0 bắn: p0 mất token, p1 có token.
    - Tại p1: Không có transition nào ra -> DEADLOCK.
    """
    return PetriNet(
        places=["p0", "p1"],
        transitions=["t0"],
        pre=[[1], [0]],   # p0 là input của t0
        post=[[0], [1]],  # p1 là output của t0
        M0=[1, 0]         # Token ở p0
    )

def test_manual_integration():
    # 1. Setup Model
    net = create_simple_net()
    print("\n--- Testing Manual Model (p0 -> t0 -> p1) ---")

    # 2. Task 3: Symbolic Reachability
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    
    # Kỳ vọng: Có 2 trạng tháireachable: (1,0) và (0,1)
    assert solver.count_states() == 2
    print("[PASS] Reachability count correct.")

    # 3. Task 4: Deadlock Detection
    deadlock_m = find_reachable_deadlock(net, solver)
    
    # Kỳ vọng: Tìm thấy deadlock tại trạng thái (0,1) tức là p1=1, p0=0
    assert deadlock_m is not None
    assert deadlock_m['p1'] == 1
    assert deadlock_m['p0'] == 0
    print("[PASS] Deadlock found correctly:", deadlock_m)

    # 4. Task 5: Optimization
    # Tìm trạng thái nào có tổng số token lớn nhất (cả 2 đều là 1 nên max=1)
    c = [1, 1] # Trọng số cho p0 và p1
    opt_m, opt_val = maximize_over_reach(net, solver, c)
    
    assert opt_val == 1
    print(f"[PASS] Optimization result: {opt_val}")

    # 5. So sánh chéo với Explicit (Task 2)
    explicit_set = explicit_reach(net)
    assert len(explicit_set) == 2
    assert solver.to_set_of_bits() == explicit_set
    print("[PASS] Symbolic matches Explicit.")