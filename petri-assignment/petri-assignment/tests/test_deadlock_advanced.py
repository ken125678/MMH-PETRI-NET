import pytest
from petri_kit.model import PetriNet
from petri_kit.bdd import SymbolicReachability
from petri_kit.ilp_bdd import find_reachable_deadlock

def test_unreachable_deadlock_trap():
    places = ["p_run", "p_dead"]
    transitions = ["t_loop"]
    pre = [[1], [0]]; post = [[1], [0]]
    M0 = [1, 0]
    net = PetriNet(places, transitions, pre, post, M0)
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    dl = find_reachable_deadlock(net, solver)
    assert dl is None, "Found a deadlock but it should be unreachable!"
    print("\n[PASS] Unreachable Deadlock Trap.")

def test_branching_into_deadlock():
    places = ["p_start", "p_live", "p_trap"]
    transitions = ["t_live", "t_die", "t_back"]
    P, T = 3, 3
    pre = [[0]*T for _ in range(P)]; post = [[0]*T for _ in range(P)]
    p_map = {"p_start":0, "p_live":1, "p_trap":2}
    pre[0][0]=1; post[1][0]=1 # t_live
    pre[0][1]=1; post[2][1]=1 # t_die
    pre[1][2]=1; post[0][2]=1 # t_back
    M0 = [1, 0, 0]
    net = PetriNet(places, transitions, pre, post, M0)
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    dl = find_reachable_deadlock(net, solver)
    assert dl is not None
    assert dl["p_trap"] == 1
    print("\n[PASS] Branching Deadlock.")

# CASE 3: RESOURCE ALLOCATION DEADLOCK 
def test_resource_deadlock_AB():
    places = [
        "A_idle", "A_has_R1", "A_done",
        "B_idle", "B_has_R2", "B_done",
        "R1", "R2"
    ]
    transitions = [
        "A_get_R1", "A_get_R2", "A_release",
        "B_get_R2", "B_get_R1", "B_release"
    ]
    
    pm = {name: i for i, name in enumerate(places)}
    tm = {name: i for i, name in enumerate(transitions)}
    
    P, T = len(places), len(transitions)
    pre = [[0]*T for _ in range(P)]
    post = [[0]*T for _ in range(P)]
    
    # --- Process A ---
    # 1. A_get_R1: Idle + R1 -> Has_R1
    pre[pm["A_idle"]][tm["A_get_R1"]] = 1; pre[pm["R1"]][tm["A_get_R1"]] = 1
    post[pm["A_has_R1"]][tm["A_get_R1"]] = 1
    
    # 2. A_get_R2: Has_R1 + R2 -> Done
    pre[pm["A_has_R1"]][tm["A_get_R2"]] = 1; pre[pm["R2"]][tm["A_get_R2"]] = 1
    post[pm["A_done"]][tm["A_get_R2"]] = 1
    
    # 3. A_release: Done -> Idle + R1 + R2 
    pre[pm["A_done"]][tm["A_release"]] = 1
    post[pm["A_idle"]][tm["A_release"]] = 1
    post[pm["R1"]][tm["A_release"]] = 1
    post[pm["R2"]][tm["A_release"]] = 1
    
    # --- Process B ---
    # 1. B_get_R2: Idle + R2 -> Has_R2
    pre[pm["B_idle"]][tm["B_get_R2"]] = 1; pre[pm["R2"]][tm["B_get_R2"]] = 1
    post[pm["B_has_R2"]][tm["B_get_R2"]] = 1
    
    # 2. B_get_R1: Has_R2 + R1 -> Done
    pre[pm["B_has_R2"]][tm["B_get_R1"]] = 1; pre[pm["R1"]][tm["B_get_R1"]] = 1
    post[pm["B_done"]][tm["B_get_R1"]] = 1
    
    # 3. B_release: Done -> Idle + R1 + R2 
    pre[pm["B_done"]][tm["B_release"]] = 1
    post[pm["B_idle"]][tm["B_release"]] = 1
    post[pm["R1"]][tm["B_release"]] = 1
    post[pm["R2"]][tm["B_release"]] = 1
    
    # Init
    M0 = [0]*P
    M0[pm["A_idle"]] = 1; M0[pm["B_idle"]] = 1
    M0[pm["R1"]] = 1; M0[pm["R2"]] = 1
    
    net = PetriNet(places, transitions, pre, post, M0)
    
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    
    dl = find_reachable_deadlock(net, solver)
    
    assert dl is not None
    # Verify deadlock states
    assert dl["A_has_R1"] == 1
    assert dl["B_has_R2"] == 1
    assert dl["R1"] == 0
    assert dl["R2"] == 0
    print("\n[PASS] Resource Deadlock: Found classical resource contention deadlock.")