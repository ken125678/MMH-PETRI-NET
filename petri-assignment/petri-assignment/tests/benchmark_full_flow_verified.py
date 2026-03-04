import time
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from petri_kit.pnml import load_pnml
from petri_kit.bdd import SymbolicReachability
from petri_kit.ilp_bdd import find_reachable_deadlock
from petri_kit.optimize import maximize_over_reach

# ==============================================================================
# 1. HELPER: CREATE TEMPLATE PNML FILES
# ==============================================================================
def create_pnml_content(places, transitions, arcs, initial_marking):
    xml = ['<pnml><net>']
    for p in places:
        tokens = initial_marking.get(p, 0)
        xml.append(f'<place id="{p}">')
        if tokens > 0:
            xml.append(f'<initialMarking><text>{tokens}</text></initialMarking>')
        xml.append('</place>')
    for t in transitions:
        xml.append(f'<transition id="{t}"/>')
    for idx, (src, tgt) in enumerate(arcs):
        xml.append(f'<arc id="a{idx}" source="{src}" target="{tgt}"/>')
    xml.append('</net></pnml>')
    return "".join(xml)

def generate_test_files():
    """Create 3 files PNML to test"""
    files = {}

    # --- 1. Philosophers (N=5) ---
    N = 5
    places, transitions, arcs, m0 = [], [], [], {}
    for i in range(N):
        fork_l, fork_r = f"fork_{i}", f"fork_{(i+1)%N}"
        idle, wait, eat = f"idle_{i}", f"wait_{i}", f"eat_{i}"
        places.extend([fork_l, idle, wait, eat])
        m0[fork_l] = 1; m0[idle] = 1
        t1, t2, t3 = f"take_L_{i}", f"take_R_{i}", f"put_{i}"
        transitions.extend([t1, t2, t3])
        arcs.extend([(idle, t1), (fork_l, t1), (t1, wait)])
        arcs.extend([(wait, t2), (fork_r, t2), (t2, eat)])
        arcs.extend([(eat, t3), (t3, idle), (t3, fork_l), (t3, fork_r)])
    
    with open("philo_5.pnml", "w") as f:
        f.write(create_pnml_content(list(set(places)), transitions, arcs, m0))
    
    files["philo_5.pnml"] = {
        "expect_states": 82,
        "expect_deadlock": True,
        "opt_objective": "maximize_eating", # Max number of philosophers
        "expect_opt_val": 2 # N=5 -> Max = 2
    }

    # --- 2. Mutex ---
    p_m = ["A_ready", "A_crit", "B_ready", "B_crit", "Res"]
    t_m = ["A_in", "A_out", "B_in", "B_out"]
    a_m = [("A_ready","A_in"), ("Res","A_in"), ("A_in","A_crit"), ("A_crit","A_out"), ("A_out","A_ready"), ("A_out","Res"),
           ("B_ready","B_in"), ("Res","B_in"), ("B_in","B_crit"), ("B_crit","B_out"), ("B_out","B_ready"), ("B_out","Res")]
    m0_m = {"A_ready": 1, "B_ready": 1, "Res": 1}
    
    with open("mutex.pnml", "w") as f:
        f.write(create_pnml_content(p_m, t_m, a_m, m0_m))
        
    files["mutex.pnml"] = {
        "expect_states": 3,
        "expect_deadlock": False,
        "opt_objective": "maximize_critical", # Max people in Critical
        "expect_opt_val": 1 # Only 1 can access
    }

    # --- 3. Pipeline ---
    L = 10
    p_p = [f"p{i}" for i in range(L+1)]
    t_p = [f"t{i}" for i in range(L)]
    a_p = []
    for i in range(L):
        a_p.append((f"p{i}", f"t{i}")); a_p.append((f"t{i}", f"p{i+1}"))
    m0_p = {"p0": 1}
    
    with open("pipeline.pnml", "w") as f:
        f.write(create_pnml_content(p_p, t_p, a_p, m0_p))
        
    files["pipeline.pnml"] = {
        "expect_states": 11,
        "expect_deadlock": True,
        "opt_objective": "maximize_distance", # The further the token goes, the more points it receives
        "expect_opt_val": 10 # Go to p10 is max (weight p_i = i)
    }

    return files

# ==============================================================================
# 2. HELPER: PRINT RESULTS
# ==============================================================================
def print_pass(msg):
    print(f"   ✅ [PASS] {msg}")

def print_fail(msg, expected, actual):
    print(f"   ❌ [FAIL] {msg} (Exp: {expected}, Got: {actual})")

# ==============================================================================
# 3. MAIN BENCHMARK ENGINE
# ==============================================================================
def run_benchmark_verified(filename, config):
    print(f"\n{'='*70}")
    print(f"=== BENCHMARK: {filename} ===")
    print(f"{'='*70}")

    # 1. PARSING
    try:
        t0 = time.time()
        net = load_pnml(filename)
        dt = time.time() - t0
        print(f"1. Parsing          : {dt:.6f}s | Places: {len(net.places)}, Trans: {len(net.transitions)}")
    except Exception as e:
        print(f"   ❌ CRITICAL ERROR: Parser failed ({e})")
        return

    # 2. REACHABILITY
    solver = None
    try:
        t0 = time.time()
        solver = SymbolicReachability(net)
        solver.compute_reachable_set()
        count = solver.count_states()
        dt = time.time() - t0
        
        print(f"2. Reachability     : {dt:.6f}s | States Found: {count}")
        
        # Verify
        exp = config["expect_states"]
        if count == exp:
            print_pass(f"State count matches expectation ({exp}).")
        else:
            print_fail("State count mismatch", exp, count)
            
    except Exception as e:
        print(f"   ❌ CRITICAL ERROR: BDD failed ({e})")
        return

    # 3. DEADLOCK
    try:
        t0 = time.time()
        deadlock = find_reachable_deadlock(net, solver)
        dt = time.time() - t0
        
        res_str = "FOUND" if deadlock else "NONE"
        print(f"3. Deadlock Check   : {dt:.6f}s | Result: {res_str}")
        
        # Verify
        exp_dl = config["expect_deadlock"]
        has_dl = (deadlock is not None)
        
        if has_dl == exp_dl:
            print_pass(f"Deadlock detection correct (Expected: {exp_dl}).")
        else:
            print_fail("Deadlock mismatch", exp_dl, has_dl)
            
    except Exception as e:
        print(f"   ❌ ERROR: Deadlock check failed ({e})")

    # 4. OPTIMIZATION
    try:
        # Setup Objective function based on scenario
        c = [0] * len(net.places)
        mode = config["opt_objective"]
        
        if mode == "maximize_eating": # Philo: eating_i = 1
            for i, p in enumerate(net.places):
                if p.startswith("eat"): c[i] = 1
        
        elif mode == "maximize_critical": # Mutex: A_crit, B_crit = 1
            for i, p in enumerate(net.places):
                if "crit" in p: c[i] = 1
                
        elif mode == "maximize_distance": # Pipeline: p_i = i
            for i, p in enumerate(net.places):
                # p0->0, p1->1...
                try:
                    weight = int(p[1:])
                    c[i] = weight
                except: pass
        
        t0 = time.time()
        best_m, best_val = maximize_over_reach(net, solver, c)
        dt = time.time() - t0
        
        print(f"4. Optimization     : {dt:.6f}s | Max Value: {best_val}")
        print(f"   - Objective      : {mode}")
        
        # Verify
        exp_val = config["expect_opt_val"]
        if best_val == exp_val:
            print_pass(f"Optimization value correct ({exp_val}).")
        else:
            print_fail("Optimization value wrong", exp_val, best_val)

    except Exception as e:
        print(f"   ❌ ERROR: Optimization failed ({e})")

# ==============================================================================
# EXECUTION
# ==============================================================================
if __name__ == "__main__":
    files_config = generate_test_files()
    for fname, cfg in files_config.items():
        run_benchmark_verified(fname, cfg)