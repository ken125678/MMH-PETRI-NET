import pytest
from petri_kit.model import PetriNet
from petri_kit.bdd import SymbolicReachability
from petri_kit.ilp_bdd import find_reachable_deadlock

def test_extra_deadlock_but_bdd_excludes():
    """
    Có reachable deadlock [0,0], nhưng BDD (giả lập) chỉ cho phép marking có ít nhất 1 token.
    Kỳ vọng: hàm trả None.
    """
    # 1. Setup Net: p1 -> t1 -> p2 -> t2 -> (rỗng)
    places = ["p1", "p2"]
    transitions = ["t1", "t2"]
    
    # Ma trận Pre/Post (Shape: |P| x |T|)
    # t1 lấy p1, t2 lấy p2
    pre = [
        [1, 0], # p1
        [0, 1]  # p2
    ]
    # t1 ra p2, t2 ra rỗng
    post = [
        [0, 0], # p1
        [1, 0]  # p2
    ]
    M0 = [1, 0] # p1=1
    
    net = PetriNet(places, transitions, pre, post, M0)
    
    # 2. Setup Solver & BDD Constraint
    solver = SymbolicReachability(net)
    
    # BDD Constraint: p1 OR p2 (Marking phải có ít nhất 1 token)
    # Vì deadlock thực sự là [0,0] -> không thỏa mãn BDD này
    var_p1 = solver.bdd.var("p1")
    var_p2 = solver.bdd.var("p2")
    
    # Gán trực tiếp vào reachable_node để giả lập kết quả reachability
    solver.reachable_node = var_p1 | var_p2 

    # 3. Test
    marking = find_reachable_deadlock(net, solver)
    assert marking is None

def test_extra_multiple_deadlocks_bdd_chooses_one():
    """
    Có 2 deadlock tiềm năng: [0,1,0] và [0,0,1].
    BDD chỉ cho phép deadlock với p2 = 1.
    Kỳ vọng: [0,1,0].
    """
    # Net: p1 -> t1 -> p2 (dead); p1 -> t2 -> p3 (dead)
    places = ["p1", "p2", "p3"]
    transitions = ["t1", "t2"]
    
    pre = [
        [1, 1], # p1 vào t1, t2
        [0, 0], # p2
        [0, 0]  # p3
    ]
    post = [
        [0, 0], # p1
        [1, 0], # p2 ra t1
        [0, 1]  # p3 ra t2
    ]
    M0 = [1, 0, 0]
    net = PetriNet(places, transitions, pre, post, M0)

    # Constraint: p2 = 1
    solver = SymbolicReachability(net)
    var_p2 = solver.bdd.var("p2")
    
    # Giả lập tập reachable chỉ chứa các trạng thái có p2=1
    # (Trong thực tế reachable sẽ chứa cả [1,0,0], [0,0,1] nhưng ở đây ta ép buộc filter)
    solver.reachable_node = var_p2
    
    marking = find_reachable_deadlock(net, solver)
    
    # Hàm phải trả về marking dictionary
    assert marking is not None
    assert marking['p1'] == 0
    assert marking['p2'] == 1
    assert marking['p3'] == 0

def test_extra_bdd_only_unreachable_marking():
    """
    BDD mô tả một marking không thể xảy ra (p1=1 & p2=1),
    Trong khi hệ thống thực tế chỉ có [1,0] hoặc [0,1].
    Kỳ vọng: None.
    """
    # Net: p1 -> t1 -> p2
    places = ["p1", "p2"]
    transitions = ["t1"]
    
    pre = [[1], [0]] # p1 vào t1
    post = [[0], [1]] # p2 ra từ t1
    M0 = [1, 0]
    net = PetriNet(places, transitions, pre, post, M0)

    # Constraint: p1=1 AND p2=1
    solver = SymbolicReachability(net)
    p1 = solver.bdd.var("p1")
    p2 = solver.bdd.var("p2")
    
    # Giả sử tập reachable bị tính sai hoặc ta muốn tìm deadlock trong vùng này
    solver.reachable_node = p1 & p2
    
    marking = find_reachable_deadlock(net, solver)
    
    # [1,1] kích hoạt t1 (pre={p1}), nên [1,1] không phải deadlock.
    # [0,1] là deadlock thực tế nhưng không nằm trong BDD (p1&p2).
    # -> Kết quả là None.
    assert marking is None

def test_extra_one_safe_constraint_blocks_transition():
    """
    Transition t1: p1 -> p1 + p2.
    Nếu marking là [1,1], transition t1 VẪN enabled về mặt logic Petri Net (đủ token input).
    Tuy nhiên, nếu ta coi [1,1] là trạng thái duy nhất trong BDD.
    """
    places = ["p1", "p2"]
    transitions = ["t1"]

    # t1: p1 -> p1 + p2 (Input p1, Output p1, p2)
    pre = [[1], [0]] 
    post = [[1], [1]] 
    M0 = [1, 0]
    
    net = PetriNet(places, transitions, pre, post, M0)

    # Constraint: p1=1 AND p2=1
    solver = SymbolicReachability(net)
    p1 = solver.bdd.var("p1")
    p2 = solver.bdd.var("p2")
    
    solver.reachable_node = p1 & p2
    
    marking = find_reachable_deadlock(net, solver)

    # Phân tích:
    # Tại marking [1,1]:
    # - Pre của t1 là {p1}. 
    # - p1 đang có token (1 >= 1).
    # -> t1 enabled.
    # -> [1,1] KHÔNG phải là deadlock.
    # -> Hàm trả về None.
    assert marking is None