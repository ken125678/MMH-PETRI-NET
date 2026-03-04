# Symbolic & Algebraic Reasoning in Petri Nets (CO2011 mini-stack)

**Semester:** 1 (2025 - 2026)  
**Subject:** Mathematical Modeling - CO2011  
**Group:** Ai_thich_thi_vo (Group 13)

## Group Members

| Student ID | Full Name | Role |
| 2452073 | Nguyen Van Quang Anh | Leader / Dev |
| 2452357 | Nguyen Hong Huy Hoang | Member / Dev |
| 2452326 | Nguyen Trung Hau | Member / Report |
| 2352896 | Nguyen Van Hoang Phat | Member / Report |
| 2352839 | Tran Thanh Nguyen | Member / Dev |

---

This repo implements the assignment pipeline for **1-safe Petri nets**:

1. PNML parsing → internal model
2. Explicit reachability (BFS)
3. BDD-backed reachability set (sets represented symbolically with BDD cubes)
4. ILP + BDD deadlock detection (falls back to BDD-only if an ILP solver is unavailable)
5. Optimization over reachable markings (max `c^T M`) via ILP+BDD oracle (falls back to enumeration)

## Quick start

```bash
#============== Create virtual environment==============
# Create environment
python3 -m venv .venv

# Activate environment
# Linux/MaxOS:
. .venv/bin/activate  
# Windows: 
.venv\Scripts\activate

#============== Install dependencies ===============
pip install -r requirements.txt

#---- IMPORTANT ------
# Ensure you are in the correct directory
cd petri-assignment # there are THREE levels which have the same name petri-assignment 

#=============== USAGE GUIDE ====================
# Check all tests
pytest -q

# Check specific test
pytest tests/test_scalability.py # same with other files

# Run specific scalability test with verbose output
pytest -k "scalability" -s -v # same with other files (NOTICE: inside the scope " " you need to type correctly the specific name of one test, for example "scenarios" to test file test_complex_scenarios.py) or
pytest tests/test_scalability.py -s -v

#----- NOTE ON RESULTS DISCREPANCY -----
# You may observe different Optimization Results when running main.py vs benchmark_full_flow.py for the same model. This is the expected behaviour

# Benchmark (generate randomly vector weighted c - dynamic test)
python -m tests.benchmark_full_flow  

# Benchmark verified
python tests/benchmark_full_flow_verified.py  
# or
python -m tests.benchmark_full_flow_verified  

# User input (generate vector weighted c = 1 - static test)
python main.py
# >> Input PNML file path:
# Input file path or if you want to take the file inside folder tests then:
"tên file".pnml

# Quickly run
python main.py philo_5.pnml # same with other files