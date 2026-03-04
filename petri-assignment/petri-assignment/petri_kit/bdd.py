import time
import tracemalloc
from typing import Dict, List, Set
from dd.autoref import BDD
from .model import PetriNet
from .explicit import explicit_reach

class SymbolicReachability:
    def __init__(self, net: PetriNet):

        # Initiaize Symbolic Reachability 
        self.net = net
        self.bdd = BDD()
        self.reachable_node = None  # Store results after calculations
        
        # Mapping index for changing bit 
        self.place_to_index = {p: i for i, p in enumerate(net.places)}

        # Variable Interleaving
        self.curr_vars = []
        self.next_vars = []
        
        for p in net.places:
            curr_v = f"{p}"
            next_v = f"{p}_prime"
            self.bdd.declare(curr_v)
            self.bdd.declare(next_v)
            self.curr_vars.append(curr_v)
            self.next_vars.append(next_v)
            
        self.rename_map = {nv: cv for nv, cv in zip(self.next_vars, self.curr_vars)}

    def _encode_marking_list(self, m_vector: List[int]):
        expr = self.bdd.true
        for i, val in enumerate(m_vector):
            p_name = self.net.places[i]
            var = self.bdd.var(p_name)
            if val == 1:
                expr &= var
            else:
                expr &= ~var
        return expr

    def _build_transition_relation(self):
        full_TR = self.bdd.false
        num_places = len(self.net.places)
        num_trans = len(self.net.transitions)
        
        for t_idx in range(num_trans):
            guard = self.bdd.true
            involved_places = set()
            
            for p_idx in range(num_places):
                # Pre-condition
                if self.net.pre[p_idx][t_idx] == 1:
                    guard &= self.bdd.var(self.net.places[p_idx])
                    involved_places.add(p_idx)
                # Post-condition
                if self.net.post[p_idx][t_idx] == 1:
                    involved_places.add(p_idx)

            change = self.bdd.true
            for p_idx in range(num_places):
                p_next = self.bdd.var(self.next_vars[p_idx])
                if p_idx in involved_places:
                    if self.net.post[p_idx][t_idx] == 1:
                        change &= p_next
                    else:
                        change &= ~p_next
                else:
                    p_curr = self.bdd.var(self.net.places[p_idx])
                    change &= (p_curr & p_next) | (~p_curr & ~p_next)
            
            full_TR |= (guard & change)
        return full_TR

    def compute_reachable_set(self):
        """Tính toán tập Reachable và LƯU vào self.reachable_node"""
        reached = self._encode_marking_list(self.net.M0)
        TR = self._build_transition_relation()
        frontier = reached
        
        while True:
            # Image computation
            img_prime = self.bdd.exist(self.curr_vars, frontier & TR)
            if img_prime == self.bdd.false:
                break
            
            # Change variable name next -> curr
            img_curr = self.bdd.let(self.rename_map, img_prime)
            
            # Only take new states
            new_states = img_curr & ~reached
            if new_states == self.bdd.false:
                break
            
            reached |= new_states
            frontier = new_states
            
        self.reachable_node = reached
        return reached

# ---- Integration Helper Functions for ilp_bdd.py ----
    def contains(self, marking_dict: Dict[str, int]) -> bool:
        if self.reachable_node is None:
            return False
            
        cube = self.bdd.true
        for p, val in marking_dict.items():
            var = self.bdd.var(p)
            if val == 1:
                cube &= var
            else:
                cube &= ~var
        return (self.reachable_node & cube) != self.bdd.false

    def to_set_of_bits(self) -> Set[int]:
        # Change BDD to bitset
        if self.reachable_node is None:
            return set()

        result_bits = set()
        for assignment in self.bdd.pick_iter(self.reachable_node, care_vars=self.curr_vars):
            bits = 0
            for p_name, is_true in assignment.items():
                if is_true:
                    idx = self.place_to_index[p_name]
                    bits |= (1 << idx)
            result_bits.add(bits)
        return result_bits
    
    def count_states(self, node=None):
        if node is None: node = self.reachable_node
        return self.bdd.count(node, nvars=len(self.net.places))

# ---- Benchmark Function ----
def run_comparison(net: PetriNet):
    print(f"--- Benchmarking Model: {len(net.places)} places, {len(net.transitions)} transitions ---")
    tracemalloc.start()
    start_ex = time.time()
    explicit_states = explicit_reach(net)
    count_ex = len(explicit_states)
    end_ex = time.time()
    _, peak_ex = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"[Explicit] States: {count_ex} | Time: {end_ex - start_ex:.4f}s | Peak Mem: {peak_ex / 1024 / 1024:.2f} MB")

    tracemalloc.start()
    start_sym = time.time()
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    count_sym = solver.count_states()
    end_sym = time.time()
    _, peak_sym = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"[Symbolic] States: {count_sym} | Time: {end_sym - start_sym:.4f}s | Peak Mem: {peak_sym / 1024 / 1024:.2f} MB")
    
    if count_ex == count_sym:
        print(">> VERDICT: SUCCESS")
    else:
        print(f">> VERDICT: MISMATCH (Explicit={count_ex}, Symbolic={count_sym})")
    return solver