import pytest
import time
from petri_kit.model import PetriNet
from petri_kit.bdd import SymbolicReachability
from petri_kit.explicit import explicit_reach
from petri_kit.ilp_bdd import find_reachable_deadlock

# =====================================================
# MODEL GENERATORS
# =====================================================

def generate_dining_philosophers(n: int):
    places = []
    for i in range(n):
        places.append(f"fork_{i}")
        places.append(f"eating_{i}") 

    place_map = {name: i for i, name in enumerate(places)}
    t_names = []
    
    num_places = 2 * n
    pre_cols = []
    post_cols = []

    for i in range(n):
        left = i
        right = (i + 1) % n
        p_fork_l = place_map[f"fork_{left}"]
        p_fork_r = place_map[f"fork_{right}"]
        p_eating = place_map[f"eating_{i}"]

        # T1: Start Eat
        t_names.append(f"start_{i}")
        col_pre = [0] * num_places; col_post = [0] * num_places
        col_pre[p_fork_l] = 1; col_pre[p_fork_r] = 1
        col_post[p_eating] = 1
        pre_cols.append(col_pre); post_cols.append(col_post)

        # T2: Stop Eat
        t_names.append(f"stop_{i}")
        col_pre = [0] * num_places; col_post = [0] * num_places
        col_pre[p_eating] = 1
        col_post[p_fork_l] = 1; col_post[p_fork_r] = 1
        pre_cols.append(col_pre); post_cols.append(col_post)

    num_trans = len(t_names)
    final_pre = [[pre_cols[t][p] for t in range(num_trans)] for p in range(num_places)]
    final_post = [[post_cols[t][p] for t in range(num_trans)] for p in range(num_places)]

    M0 = [0] * num_places
    for i in range(n):
        M0[place_map[f"fork_{i}"]] = 1
    
    return PetriNet(places, t_names, final_pre, final_post, M0)

def generate_pipeline(length: int):
    places = [f"p{i}" for i in range(length + 1)]
    transitions = [f"t{i}" for i in range(length)]
    P = len(places); T = len(transitions)
    pre = [[0]*T for _ in range(P)]; post = [[0]*T for _ in range(P)]
    for i in range(length):
        pre[i][i] = 1; post[i+1][i] = 1
    M0 = [0] * P; M0[0] = 1
    return PetriNet(places, transitions, pre, post, M0)

# =====================================================
# TEST CASES
# =====================================================

# TEST 1: CONSISTENCY CHECK (with small N)
@pytest.mark.parametrize("n_philosophers", [3, 4, 5])
def test_consistency_small_scale(n_philosophers):
    print(f"\n--- Consistency Check (Explicit vs Symbolic): N={n_philosophers} ---")
    net = generate_dining_philosophers(n_philosophers)
    
    # 1. Explicit (Task 2)
    start = time.time()
    exp_set = explicit_reach(net)
    ex_time = time.time() - start
    
    # 2. Symbolic (Task 3)
    start = time.time()
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    sym_time = time.time() - start
    
    count_sym = solver.count_states()
    
    print(f"Explicit: {len(exp_set)} states ({ex_time:.4f}s)")
    print(f"Symbolic: {count_sym} states ({sym_time:.4f}s)")
    
    assert len(exp_set) == count_sym

# TEST 2: STRESS TEST (with large N)
@pytest.mark.parametrize("n_philosophers", [10, 20, 30, 40])
def test_stress_large_scale(n_philosophers):
    print(f"\n--- STRESS TEST (Symbolic Only): N={n_philosophers} ---")
    net = generate_dining_philosophers(n_philosophers)
    
    start = time.time()
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    elapsed = time.time() - start
    
    count = solver.count_states()
    print(f">> [Symbolic BDD] Found {count} states in {elapsed:.4f} seconds.")
    
    assert count > 0
    assert elapsed < 10.0

# TEST 3: Pipeline Check
def test_deep_pipeline():
    length = 50
    print(f"\n--- Testing Deep Pipeline (Length={length}) ---")
    net = generate_pipeline(length)
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    assert solver.count_states() == length + 1
    print("-> PASS: Pipeline reached end state.")

# TEST 4: Deadlock Check
def test_large_deadlock_detection():
    print("\n--- Testing Large Concurrent Deadlock ---")
    places = []; transitions = []
    N = 10; M0 = []
    places = [f"p{i}" for i in range(N*2)]
    transitions = [f"t{i}" for i in range(N)]
    M0 = [0] * (N*2)
    pre = [[0]*N for _ in range(N*2)]
    post = [[0]*N for _ in range(N*2)]
    
    for i in range(N):
        pre[2*i][i] = 1; post[2*i+1][i] = 1
        M0[2*i] = 1
        
    net = PetriNet(places, transitions, pre, post, M0)
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    
    dl = find_reachable_deadlock(net, solver)
    assert dl is not None
    print(f"Found deadlock successfully in system with {N} parallel processes.")