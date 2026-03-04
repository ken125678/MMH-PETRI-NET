import sys
import os
import time

# --- Setup path for Python to find petri_kit ---
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from petri_kit.pnml import load_pnml
    from petri_kit.bdd import SymbolicReachability
    from petri_kit.ilp_bdd import find_reachable_deadlock
    from petri_kit.optimize import maximize_over_reach
except ImportError as e:
    print("Not found module 'petri_kit'")
    print("Please ensure that file main.py stay in the same level with the folder 'petri_kit'.")
    print(f"Detailed problems: {e}")
    sys.exit(1)

def main():
    print("\n" + "="*50)
    print("   PETRI NET ANALYZER - FULL FLOW TOOL")
    print("="*50)

    # Input file
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
    else:
        filepath = input(">> Input file PNML (for example: philo.pnml or test/philo_5.pnml): ").strip()
        filepath = filepath.replace('"', '').replace("'", "")

    # Check file
    if not os.path.exists(filepath):
        print(f"\n❌ Error: Cannot find file at '{filepath}'")
        return

    print(f"\n Analyzing file: {os.path.basename(filepath)}...")
    
    # ---------------------------------------------------------
    # TASK 1: PARSING
    # ---------------------------------------------------------
    try:
        t0 = time.time()
        net = load_pnml(filepath)
        dt = time.time() - t0
        print(f"\n [Task 1] Parsing Success ({dt:.4f}s)")
        print(f"   - Places: {len(net.places)}")
        print(f"   - Transitions: {len(net.transitions)}")
    except Exception as e:
        print(f"❌ [Task 1] Cannot read file PNML: {e}")
        return

    # ---------------------------------------------------------
    # TASK 3: REACHABILITY (BDD)
    # ---------------------------------------------------------
    solver = None
    try:
        t0 = time.time()
        print("\n [Task 3] Calculating states space (BDD)...")
        solver = SymbolicReachability(net)
        solver.compute_reachable_set()
        count = solver.count_states()
        dt = time.time() - t0
        print(f" [Task 3] Complete ({dt:.4f}s)")
        print(f"   - Total states: {count}")
    except Exception as e:
        print(f"❌ [Task 3] Cannot calculate BDD: {e}")
        return

    # ---------------------------------------------------------
    # TASK 4: DEADLOCK DETECTION
    # ---------------------------------------------------------
    try:
        t0 = time.time()
        print("\n [Task 4] Finding Deadlock (ILP + BDD)...")
        deadlock = find_reachable_deadlock(net, solver)
        dt = time.time() - t0
        
        if deadlock:
            # Lọc chỉ hiện place có token = 1 cho gọn
            compact_dl = {p: v for p, v in deadlock.items() if v == 1}
            print(f" [Task 4] FOUND DEADLOCK! ({dt:.4f}s)")
            print(f"   - Marking: {compact_dl}")
        else:
            print(f" [Task 4] Safe system (No Deadlock) ({dt:.4f}s)")
    except Exception as e:
        print(f"❌ [Task 4] Cannot find Deadlock: {e}")

    # ---------------------------------------------------------
    # TASK 5: OPTIMIZATION
    # ---------------------------------------------------------
    try:
        # Mục tiêu mặc định: Tối đa hóa tổng số token trong mạng (c = [1, 1, ...])
        # Đây là mục tiêu chung chung hợp lý nhất cho một tool tự động
        c = [1] * len(net.places)
        
        t0 = time.time()
        print("\n [Task 5] Optimizing (Max Total Tokens)...")
        best_m, best_val = maximize_over_reach(net, solver, c)
        dt = time.time() - t0
        
        if best_m:
            compact_m = {p: v for p, v in best_m.items() if v == 1}
            print(f" [Task 5] Found best value ({dt:.4f}s)")
            print(f"   - Best value: {best_val}")
            print(f"   - States: {compact_m}")
        else:
            print(f"❌ [Task 5] Cannot find feasible states.")
            
    except Exception as e:
        print(f"❌ [Task 5] Cannot optimize: {e}")

    print("\n" + "="*50)
    print("   PROCESS COMPLETION")
    print("="*50)

if __name__ == "__main__":
    main()