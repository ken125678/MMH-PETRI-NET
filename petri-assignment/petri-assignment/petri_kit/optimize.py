from typing import Dict, List, Optional, Tuple
from .model import PetriNet
from .bdd import SymbolicReachability
from .explicit import explicit_reach

try:
    import pulp
except Exception:  # pragma: no cover
    pulp = None  # type: ignore


def maximize_over_reach(net: PetriNet, bdd: SymbolicReachability, c: List[int]) -> Tuple[Optional[Dict[str,int]], Optional[int]]:
    """
    Maximize c^T M over the reachable set.
    Try ILP + BDD oracle; if not optimal or values are None, fallback to enumeration.
    """
    P = len(net.places)
    assert len(c) == P

    if pulp is not None:
        places = net.places
        prob = pulp.LpProblem("max_reach", pulp.LpMaximize)
        M = {p: pulp.LpVariable(f"M_{p}", lowBound=0, upBound=1, cat="Binary") for p in places}
        prob += pulp.lpSum([c[i] * M[places[i]] for i in range(P)])

        tried = 0
        while tried < 64:
            tried += 1
            try:
                status_code = prob.solve(pulp.PULP_CBC_CMD(msg=False))
                status_str = pulp.LpStatus.get(prob.status, "Unknown")
                if status_str != "Optimal":
                    break
                vals = {p: pulp.value(M[p]) for p in places}
                if any(v is None for v in vals.values()):
                    # Solver did not assign values; bail out to fallback
                    break
                cand = {p: int(vals[p] + 0.5) for p in places}
                if bdd.contains(cand):
                    val = sum(c[i] * cand[places[i]] for i in range(P))
                    return cand, int(val)
                # no-good cut
                prob += (
                    pulp.lpSum([M[p] for p, v in cand.items() if v == 1]) +
                    pulp.lpSum([(1 - M[p]) for p, v in cand.items() if v == 0])
                ) <= P - 1
            except Exception:
                break  # any ILP issue → fallback

    # Fallback: explicit enumeration over reachable set
    best_bits = None
    best_val = None
    for bits in explicit_reach(net):
        val = 0
        for i in range(P):
            if (bits >> i) & 1:
                val += c[i]
        if best_val is None or val > best_val:
            best_val = val
            best_bits = bits

    if best_bits is None:
        return None, None
    return net.bits_to_marking(best_bits), int(best_val)
