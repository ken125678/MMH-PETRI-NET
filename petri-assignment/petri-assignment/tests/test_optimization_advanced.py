import pytest
from typing import List
from petri_kit.model import PetriNet
from petri_kit.bdd import SymbolicReachability
from petri_kit.optimize import maximize_over_reach

# =====================================================
# MODEL GENERATORS (Advanced models)
# =====================================================

def generate_dining_philosophers(n: int) -> PetriNet:
    """
    Generate standard Dining Philosophers network.
    Optimization goal: Find the maximum number of philosophers eating simultaneously.
    """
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

def generate_shared_resource_system(n_users: int, k_resources: int) -> PetriNet:
    """
    Limited Resource System (Semaphore-like).
    - There are K resources (tokens in 'Resource' place).
    - There are N Users.
    - Each user needs 1 resource to enter the Critical Section (CS).

    Since this is a 1-safe Petri net, we cannot place K tokens in a single place.
    We model 'Resource' using K separate places: r_0, r_1 ... r_k-1.
    But to simplify for the 1-safe optimization problem:
    We use reverse modeling:
    - Each User has states: Idle -> Wait -> Critical.
    - Resources are not explicitly modeled, but constrained by logic (via structure).

    HOWEVER, to best test Optimization, we use the model:
    WEIGHTED CHOICE:
    - P_start has a token.
    - N transitions t_1...t_N.
    - Each transition t_i moves a token into p_score_i.
    - But these transitions are CONFLICTING or CONCURRENT.

    Here we tackle the problem: N parallel processes, but total resources are limited by structure.
    Model: N pairs (Idle_i, Active_i). Transition t_i switches Idle -> Active.
    But all t_i need to consume a token from a common "Mutex" place (If K=1).
    If K > 1 (in 1-safe context), we use K "Mutex_slots".
    """
    # Model: K resource slots, N users wanting to use them.
    # User i takes Slot j -> Active_i_j
    # Objective: Maximize total number of Active Users.
    # Expected Max = min(N, K).
    
    places = []
    # Places for Users (active or not)
    # Simplified: User i attempts to become active.
    # To be active, user i must consume 1 slot.
    
    # Places:
    # - slot_0 ... slot_{K-1} (Initially has token)
    # - user_0 ... user_{N-1} (Initially has token - ready)
    # - active_0 ... active_{N-1} (Result)
    
    for j in range(k_resources):
        places.append(f"slot_{j}")
    for i in range(n_users):
        places.append(f"user_{i}")
        places.append(f"active_{i}")
        
    t_names = []
    # Transitions: User i takes slot j
    # t_{i}_{j}: user_i + slot_j -> active_i
    # (For simplicity, we do not need return transitions, as we are looking for the maximal state)
    
    for i in range(n_users):
        for j in range(k_resources):
            t_names.append(f"get_{i}_{j}")
            
    P = len(places)
    T = len(t_names)
    place_map = {name: i for i, name in enumerate(places)}
    
    pre = [[0]*T for _ in range(P)]
    post = [[0]*T for _ in range(P)]
    
    t_idx = 0
    for i in range(n_users):
        for j in range(k_resources):
            # Pre: user_i, slot_j
            pre[place_map[f"user_{i}"]][t_idx] = 1
            pre[place_map[f"slot_{j}"]][t_idx] = 1
            # Post: active_i
            post[place_map[f"active_{i}"]][t_idx] = 1
            t_idx += 1
            
    M0 = [0] * P
    # Init slots
    for j in range(k_resources):
        M0[place_map[f"slot_{j}"]] = 1
    # Init users
    for i in range(n_users):
        M0[place_map[f"user_{i}"]] = 1
        
    return PetriNet(places, t_names, pre, post, M0)


# =====================================================
# ADVANCED TEST CASES
# =====================================================

def test_max_eating_philosophers():
    """
    Problem: 5 Philosophers.
    Objective: Maximize the number of philosophers eating simultaneously.
    Theory: Two neighbors cannot eat at the same time.
    Max = floor(N / 2).
    For N=5 -> Max = 2.
    """
    N = 5
    print(f"\n--- Optimization: Dining Philosophers (N={N}) ---")
    net = generate_dining_philosophers(N)
    
    # 1. Calculate Reachable Set
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    
    # 2. Build weight vector c
    # c[i] = 1 if place is 'eating_X', conversely = 0
    c = [0] * len(net.places)
    for idx, name in enumerate(net.places):
        if name.startswith("eating_"):
            c[idx] = 1
            
    # 3. Optimization
    M_opt, val_opt = maximize_over_reach(net, solver, c)
    
    print(f"Max Eating Philosophers: {val_opt}")
    
    # Assert
    expected_max = N // 2
    assert val_opt == expected_max, f"Expected {expected_max}, got {val_opt}"
    
    # Check feasibility of founded Marking
    # Neither of eating_i nor eating_i+1 be 1
    for i in range(N):
        eat_curr = M_opt.get(f"eating_{i}", 0)
        eat_next = M_opt.get(f"eating_{(i+1)%N}", 0)
        assert not (eat_curr == 1 and eat_next == 1), f"Invalid state: Philosophers {i} and {(i+1)%N} eating together!"

def test_resource_allocation_bottleneck():
    """
    Problem: 10 Users competing for 3 Resources (Slots).
    Objective: Maximize the number of Active users.
    Theory: Although there are 10 users, there are only 3 slots available.
    Max Active = min(Users, Slots) = 3.
    This tests the ILP's capability to handle resource constraints.
    """
    N_USERS = 10
    K_RES = 3
    print(f"\n--- Optimization: Resource Allocation ({N_USERS} Users, {K_RES} Slots) ---")
    
    net = generate_shared_resource_system(N_USERS, K_RES)
    
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    
    # Weight: 1 point for each 'active_i'
    c = [0] * len(net.places)
    for idx, name in enumerate(net.places):
        if name.startswith("active_"):
            c[idx] = 1
            
    M_opt, val_opt = maximize_over_reach(net, solver, c)
    
    print(f"Max Active Users found: {val_opt}")
    
    expected = min(N_USERS, K_RES)
    assert val_opt == expected, f"Expected {expected}, got {val_opt}"

def test_weighted_objective():
    """
    Problem: Resource Allocation revisited (5 Users, 2 Slots).
    HOWEVER: Users have DIFFERENT importance levels (weights).
    User 0: 10 points
    User 1: 10 points
    Users 2, 3, 4: 1 point

    Objective: Maximize the total score.
    Theory: An intelligent system must select User 0 and User 1 to activate (Total = 20).
    If it selects greedily based on quantity (e.g., activating 3, 4), it is incorrect/suboptimal.
    """
    N_USERS = 5
    K_RES = 2
    print(f"\n--- Optimization: Weighted Objective ({N_USERS} Users, {K_RES} Slots) ---")
    
    net = generate_shared_resource_system(N_USERS, K_RES)
    solver = SymbolicReachability(net)
    solver.compute_reachable_set()
    
    # Special weight
    c = [0] * len(net.places)
    place_map = {p: i for i, p in enumerate(net.places)}
    
    # Assign weights
    c[place_map["active_0"]] = 10
    c[place_map["active_1"]] = 10
    c[place_map["active_2"]] = 1
    c[place_map["active_3"]] = 1
    c[place_map["active_4"]] = 1
    
    M_opt, val_opt = maximize_over_reach(net, solver, c)
    
    print(f"Max Weighted Score: {val_opt}")
    
    # Expectation: Active user 0 và 1 -> 20 points
    assert val_opt == 20
    assert M_opt["active_0"] == 1
    assert M_opt["active_1"] == 1
    assert M_opt["active_2"] == 0 # Users with fewer points give up their places