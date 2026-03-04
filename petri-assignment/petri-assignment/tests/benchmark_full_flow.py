import time
import os
import random
from typing import List

from petri_kit.pnml import load_pnml
from petri_kit.bdd import SymbolicReachability
from petri_kit.ilp_bdd import find_reachable_deadlock
from petri_kit.optimize import maximize_over_reach

# ==============================================================================
# 1. HELPER: TẠO FILE PNML MẪU (Để test Task 1 Parser)
# ==============================================================================
def create_pnml_content(places, transitions, arcs, initial_marking):
    """Hàm helper để sinh nội dung XML chuẩn PNML"""
    xml = ['<pnml><net>']
    
    # Places
    for p in places:
        tokens = initial_marking.get(p, 0)
        xml.append(f'<place id="{p}">')
        if tokens > 0:
            xml.append(f'<initialMarking><text>{tokens}</text></initialMarking>')
        xml.append('</place>')
    
    # Transitions
    for t in transitions:
        xml.append(f'<transition id="{t}"/>')
        
    # Arcs
    for idx, (src, tgt) in enumerate(arcs):
        xml.append(f'<arc id="a{idx}" source="{src}" target="{tgt}"/>')
        
    xml.append('</net></pnml>')
    return "".join(xml)

def generate_test_files():
    """Tạo 3 file PNML mẫu tại thư mục hiện tại"""
    files = []

    # --- MODEL 1: Dining Philosophers (N=5) - Có thể gây Deadlock ---
    # Logic: take_left -> take_right -> put_down
    N = 5
    places = []
    transitions = []
    arcs = []
    m0 = {}
    
    for i in range(N):
        fork_l = f"fork_{i}"
        fork_r = f"fork_{(i+1)%N}"
        idle = f"idle_{i}"
        wait = f"wait_{i}"
        eat = f"eat_{i}"
        
        places.extend([fork_l, idle, wait, eat]) # fork_r lặp lại nên set sẽ lọc (nhưng logic append list thì cần check)
        
        # Init marking
        m0[fork_l] = 1
        m0[idle] = 1
        
        # T1: Take Left
        t1 = f"take_L_{i}"
        transitions.append(t1)
        arcs.append((idle, t1)); arcs.append((fork_l, t1)); arcs.append((t1, wait))
        
        # T2: Take Right
        t2 = f"take_R_{i}"
        transitions.append(t2)
        arcs.append((wait, t2)); arcs.append((fork_r, t2)); arcs.append((t2, eat))
        
        # T3: Put Down
        t3 = f"put_{i}"
        transitions.append(t3)
        arcs.append((eat, t3)); arcs.append((t3, idle)); arcs.append((t3, fork_l)); arcs.append((t3, fork_r))

    places = list(set(places)) # Remove duplicates
    with open("philo_5.pnml", "w") as f:
        f.write(create_pnml_content(places, transitions, arcs, m0))
    files.append("philo_5.pnml")

    # --- MODEL 2: Simple Mutex (Resource Allocation) ---
    # 2 User tranh 1 Resource
    p_mutex = ["A_ready", "A_crit", "B_ready", "B_crit", "Res"]
    t_mutex = ["A_in", "A_out", "B_in", "B_out"]
    a_mutex = [
        ("A_ready", "A_in"), ("Res", "A_in"), ("A_in", "A_crit"),
        ("A_crit", "A_out"), ("A_out", "A_ready"), ("A_out", "Res"),
        ("B_ready", "B_in"), ("Res", "B_in"), ("B_in", "B_crit"),
        ("B_crit", "B_out"), ("B_out", "B_ready"), ("B_out", "Res")
    ]
    m0_mutex = {"A_ready": 1, "B_ready": 1, "Res": 1}
    with open("mutex.pnml", "w") as f:
        f.write(create_pnml_content(p_mutex, t_mutex, a_mutex, m0_mutex))
    files.append("mutex.pnml")

    # --- MODEL 3: Pipeline (Linear) ---
    # p0 -> t0 -> p1 -> t1 -> p2 -> ... -> p10
    L = 10
    p_pipe = [f"p{i}" for i in range(L+1)]
    t_pipe = [f"t{i}" for i in range(L)]
    a_pipe = []
    for i in range(L):
        a_pipe.append((f"p{i}", f"t{i}"))
        a_pipe.append((f"t{i}", f"p{i+1}"))
    m0_pipe = {"p0": 1}
    with open("pipeline.pnml", "w") as f:
        f.write(create_pnml_content(p_pipe, t_pipe, a_pipe, m0_pipe))
    files.append("pipeline.pnml")

    print(f"✅ Generated {len(files)} PNML files for benchmarking.")
    return files


# ==============================================================================
# 2. MAIN BENCHMARK ENGINE
# ==============================================================================
def run_benchmark(filename):
    print(f"\n{'='*60}")
    print(f"=== Running Benchmark on: {filename} ===")
    print(f"{'='*60}")

    # --- TASK 1: PARSER ---
    try:
        t_start = time.time()
        net = load_pnml(filename)
        t_parse = time.time() - t_start
        print(f"1. Parsing PNML      : {t_parse:.6f} s")
        print(f"   - Places          : {len(net.places)}")
        print(f"   - Transitions     : {len(net.transitions)}")
    except Exception as e:
        print(f"❌ Failed to parse: {e}")
        return

    # --- TASK 3: SYMBOLIC REACHABILITY (BDD) ---
    # Đây là task quan trọng nhất để làm nền tảng cho task 4 và 5
    solver = None
    try:
        t_start = time.time()
        solver = SymbolicReachability(net)
        solver.compute_reachable_set()
        count = solver.count_states()
        t_bdd = time.time() - t_start
        print(f"3. BDD Reachability  : {t_bdd:.6f} s")
        print(f"   - Reachable States: {count}")
    except Exception as e:
        print(f"❌ BDD Failed: {e}")
        return

    # --- TASK 4: DEADLOCK DETECTION ---
    try:
        t_start = time.time()
        deadlock = find_reachable_deadlock(net, solver)
        t_dl = time.time() - t_start
        print(f"4. Deadlock Detection: {t_dl:.6f} s")
        if deadlock:
            # Chỉ in các place có token = 1 cho gọn
            compact_dl = {k: v for k, v in deadlock.items() if v == 1}
            print(f"   - Result          : FOUND! -> {compact_dl}")
        else:
            print(f"   - Result          : No deadlock found.")
    except Exception as e:
        print(f"❌ Deadlock Check Failed: {e}")

    # --- TASK 5: OPTIMIZATION ---
    # Tự sinh vector trọng số c (Random hoặc Uniform)
    # Ví dụ: Tối đa hóa tổng số token (c = [1, 1, ...])
    # Hoặc gán trọng số ngẫu nhiên từ 1 đến 10
    try:
        c = [random.randint(1, 5) for _ in net.places]
        # In tóm tắt vector c (nếu dài quá thì cắt bớt)
        c_str = str(c) if len(c) < 10 else str(c[:10]) + "..."
        
        print(f"5. Optimization      : (Objective c={c_str})")
        
        t_start = time.time()
        best_m, best_val = maximize_over_reach(net, solver, c)
        t_opt = time.time() - t_start
        
        print(f"   - Time            : {t_opt:.6f} s")
        if best_m:
            compact_m = {k: v for k, v in best_m.items() if v == 1}
            print(f"   - Best Marking    : {compact_m}")
            print(f"   - Best Value      : {best_val}")
        else:
            print(f"   - Result          : Optimization failed (None).")
            
    except Exception as e:
        print(f"❌ Optimization Failed: {e}")

# ==============================================================================
# 3. EXECUTION
# ==============================================================================
if __name__ == "__main__":
    # 1. Tạo file
    files = generate_test_files()
    
    # 2. Chạy benchmark từng file
    for f in files:
        run_benchmark(f)
        
    # 3. Dọn dẹp (Optional - xóa file sau khi chạy)
    # for f in files: os.remove(f)