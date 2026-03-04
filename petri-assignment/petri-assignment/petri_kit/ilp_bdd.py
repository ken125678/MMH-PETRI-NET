"""ILP + BDD based deadlock detection."""
from typing import Dict, Optional, Set
from .model import PetriNet
from .bdd import SymbolicReachability
from .explicit import explicit_reach, is_dead_marking

# Try PuLP; if not available, or solver fails, fall back to explicit search.
try:  # pragma: no cover
    import pulp
    from pulp import PulpSolverError
except Exception:  # pragma: no cover
    pulp = None  # type: ignore
    class PulpSolverError(Exception):
        pass

def _ilp_deadlock_bits(
    net: PetriNet,
    reachable_bits: Set[int],
    max_iters: int = 200,
) -> Optional[int]:
    """
    Search for a dead marking using ILP + no-good cuts.

    Returns:
        An int bitset encoding a reachable dead marking,
        or None if ILP is unavailable or no such marking exists.
    """
    if pulp is None:
        return None

    P = len(net.places)
    T = len(net.transitions)

    # If some transition has no input, it is always enabled -> no genuine deadlock.
    for t in range(T):
        if all(net.pre[p][t] == 0 for p in range(P)):
            return None

    # Build ILP model
    prob = pulp.LpProblem("deadlock_search", pulp.LpMinimize)

    # x_p ∈ {0,1} for each place p: 1 if it has a token, 0 if it does not.
    x = [
        pulp.LpVariable(f"x_{p}", lowBound=0, upBound=1, cat="Binary")
        for p in range(P)
    ]

    prob += 0   #objective == 0

   # Deadlock: every transition has at least one empty input place.
    for t in range(T):
        prob += ( pulp.lpSum(net.pre[p][t] * (1 - x[p]) for p in range(P)) >= 1 )

    iters = 0
    while iters < max_iters:
        iters += 1
        try:
            status = prob.solve(pulp.PULP_CBC_CMD(msg=False))   # Solve the ILP with the current set of cuts
        except PulpSolverError:
            return None
        except Exception:
            return None     #Solver error -> fallback

        status_name = pulp.LpStatus.get(prob.status, "")
        if status_name != "Optimal":
            return None

       # Read the solution x_p and encode it as the bitset M_bits
        M_bits = 0
        for p in range(P):
            val = pulp.value(x[p])
            if val is None:
                return None
            if val >= 0.5:
                M_bits |= (1 << p)

       # Check BDD reachability
        if M_bits in reachable_bits:
            return M_bits

       # If this marking is not reachable -> add a no-good cut that excludes exactly this marking
        cut_terms = []
        for p in range(P):
            bit = (M_bits >> p) & 1
            cut_terms.append(1 - x[p] if bit == 1 else x[p])

       # Any new solution must differ in at least one bit from M_bits
        prob += pulp.lpSum(cut_terms) >= 1

    return None

def find_reachable_deadlock(net: PetriNet, bdd: SymbolicReachability) -> Optional[Dict[str, int]]:
    """
    Find a reachable deadlock using ILP (with BDD filter), falling back to explicit search.

    Returns:
        A marking dict if a reachable deadlock exists, otherwise None.
    """
    # Get the reachable set in bitset form from the BDD
    reachable_bits = bdd.to_set_of_bits()

    # 1) ILP search using the above algorithm
    bits = _ilp_deadlock_bits(net, reachable_bits)
    if bits is not None:
        return net.bits_to_marking(bits)

    # 2)  Fallback: explicit reachability filtered by BDD.
    for bits in explicit_reach(net):
        if is_dead_marking(net, bits):
            m = net.bits_to_marking(bits)
            if bdd.contains(m):
                return m

    return None
