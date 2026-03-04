import pytest
from petri_kit.model import PetriNet
from petri_kit.explicit import explicit_reach

# Hàm helper để tạo Net nhanh gọn bằng code thay vì parse file
def make_net(places, transitions, flows, m0_dict):
    p_map = {p: i for i, p in enumerate(places)}
    t_map = {t: i for i, t in enumerate(transitions)}
    P, T = len(places), len(transitions)
    pre = [[0]*T for _ in range(P)]
    post = [[0]*T for _ in range(P)]
    
    for src, tgt in flows:
        if src in p_map and tgt in t_map:
            pre[p_map[src]][t_map[tgt]] = 1
        elif src in t_map and tgt in p_map:
            post[p_map[tgt]][t_map[src]] = 1
            
    M0 = [0]*P
    for p, val in m0_dict.items():
        M0[p_map[p]] = val
        
    return PetriNet(places, transitions, pre, post, M0)

def test_explicit_linear_chain():
    """
    Test 1: Chuỗi thẳng.
    p1 -> t1 -> p2 -> t2 -> p3
    Token đi từ p1 đến p3.
    Reachable: { (1,0,0), (0,1,0), (0,0,1) } -> 3 trạng thái
    """
    net = make_net(
        places=["p1", "p2", "p3"],
        transitions=["t1", "t2"],
        flows=[("p1", "t1"), ("t1", "p2"), ("p2", "t2"), ("t2", "p3")],
        m0_dict={"p1": 1}
    )
    reachable = explicit_reach(net)
    assert len(reachable) == 3

def test_explicit_cycle_loop():
    """
    Test 2: Vòng lặp.
    p1 -> t1 -> p2 -> t2 -> p1
    Token chạy vòng tròn.
    Reachable: { (1,0), (0,1) } -> 2 trạng thái.
    Quan trọng: Thuật toán không được lặp vô tận.
    """
    net = make_net(
        places=["p1", "p2"],
        transitions=["t1", "t2"],
        flows=[("p1", "t1"), ("t1", "p2"), ("p2", "t2"), ("t2", "p1")],
        m0_dict={"p1": 1}
    )
    reachable = explicit_reach(net)
    assert len(reachable) == 2

def test_explicit_concurrency_diamond():
    """
    Test 3: Song song (Diamond structure).
    p_start -> t_fork -> {p_left, p_right}
    {p_left} -> t_L -> {p_L_done}
    {p_right} -> t_R -> {p_R_done}
    
    Trạng thái ban đầu: (1, 0, 0, 0, 0)
    Sau t_fork: (0, 1, 1, 0, 0) -> Token ở cả Left và Right
    
    Từ đây có thể bắn t_L trước HOẶC t_R trước (Interleaving semantics).
    - Bắn t_L: (0, 0, 1, 1, 0)
    - Bắn t_R: (0, 1, 0, 0, 1)
    
    Cuối cùng (cả 2 đã bắn): (0, 0, 0, 1, 1)
    
    Tổng trạng thái: 1 (start) + 1 (forked) + 2 (intermediate) + 1 (final) = 5 states.
    """
    places = ["start", "left", "right", "L_done", "R_done"]
    transitions = ["fork", "tL", "tR"]
    flows = [
        ("start", "fork"), 
        ("fork", "left"), ("fork", "right"), # Fork ra 2 nhánh
        ("left", "tL"), ("tL", "L_done"),    # Nhánh L chạy
        ("right", "tR"), ("tR", "R_done")    # Nhánh R chạy
    ]
    
    net = make_net(places, transitions, flows, {"start": 1})
    reachable = explicit_reach(net)
    
    assert len(reachable) == 5

def test_explicit_dead_state():
    """
    Test 4: Kiểm tra trạng thái chết (không bắn được gì nữa).
    p1 -> t1 -> p2 (không có t nào nối ra từ p2)
    """
    net = make_net(
        places=["p1", "p2"],
        transitions=["t1"],
        flows=[("p1", "t1"), ("t1", "p2")],
        m0_dict={"p1": 1}
    )
    reachable = explicit_reach(net)
    # States: (1,0) và (0,1)
    assert len(reachable) == 2
    
    # Kiểm tra bitset. (1,0) là 1 (bit 0), (0,1) là 2 (bit 1)
    # Lưu ý: Hàm place_bits trả về index. p1=0, p2=1.
    # (1,0) -> 2^0 = 1
    # (0,1) -> 2^1 = 2
    assert 1 in reachable
    assert 2 in reachable