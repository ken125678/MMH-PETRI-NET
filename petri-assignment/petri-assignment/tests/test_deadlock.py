from petri_kit.bdd import SymbolicReachability
from petri_kit.explicit import explicit_reach, is_dead_marking
from petri_kit.ilp_bdd import find_reachable_deadlock

def test_deadlock_found(tiny_deadlock_net):
    net = tiny_deadlock_net
    exp = explicit_reach(net)
    
    # Use SymbolicReachability
    solver = SymbolicReachability(net)
    solver.compute_reachable_set() # Calculate reachable set

    # Call function to find deadlock 
    m = find_reachable_deadlock(net, solver)
    
    assert m is not None, "Expected a reachable deadlock"
    
    # Verify result
    bits = 0
    for i, p in enumerate(net.places):
        bits |= (1 << i) if m[p] else 0
    assert bits in exp
    assert is_dead_marking(net, bits)