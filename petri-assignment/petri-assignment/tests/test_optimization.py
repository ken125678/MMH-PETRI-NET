from petri_kit.bdd import SymbolicReachability
from petri_kit.explicit import explicit_reach
from petri_kit.optimize import maximize_over_reach

def test_optimization_over_reach_deadlock_model(tiny_deadlock_net):
    net = tiny_deadlock_net
    
    # Setup BDD
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()

    # Goal: Optimizing token ở p1
    # tiny_deadlock markings: (p0,p1) -> {(1,0), (0,1), (0,0)}
    c = [0, 1]
    M, val = maximize_over_reach(net, solver, c)
    
    assert M is not None and val is not None
    assert val == 1
    assert M[net.places[1]] == 1

def test_optimization_nondead_model(tiny_nondead_net):
    net = tiny_nondead_net
    
    # Setup BDD
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()

    # Maximize sum of tokens
    c = [1, 1]
    M, val = maximize_over_reach(net, solver, c)
    assert M is not None and val is not None
    assert val == 2