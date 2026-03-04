from petri_kit.explicit import explicit_reach
from petri_kit.bdd import SymbolicReachability

def test_reachability_matches_bdd(tiny_deadlock_net):
    net = tiny_deadlock_net
    
    # 1. Run Explicit (comparison)
    explicit = explicit_reach(net)
    
    # 2. Run Symbolic (New code)
    solver = SymbolicReachability(net)
    solver.compute_reachable_set() # Self-calculation instead of build_from_markings

    # 3. Compare number of states
    assert len(explicit) == solver.count_states()

    # 4. Compare content of sets (bitset)
    assert explicit == solver.to_set_of_bits()