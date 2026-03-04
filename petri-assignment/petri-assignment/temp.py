from petri_kit.pnml import load_pnml
from petri_kit.explicit import explicit_reach
from petri_kit.bddreach import BDDSet
from petri_kit.ilp_bdd import find_reachable_deadlock
from petri_kit.optimize import maximize_over_reach

net = load_pnml("tests/models/tiny_deadlock.pnml")
R_exp = explicit_reach(net)
bdd = BDDSet(net)
bdd.build_from_markings(R_exp)

dead = find_reachable_deadlock(net, bdd)   # returns a marking dict or None
best_M, best_val = maximize_over_reach(net, bdd, c=[0,1])
