import sys, pathlib
# Ensure project root is importable when running `pytest` from anywhere
ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest
from petri_kit.pnml import load_pnml

HERE = pathlib.Path(__file__).parent

@pytest.fixture(scope="session")
def tiny_deadlock_net():
    return load_pnml(str(HERE / "models" / "tiny_deadlock.pnml"))

@pytest.fixture(scope="session")
def tiny_nondead_net():
    return load_pnml(str(HERE / "models" / "tiny_nondead.pnml"))
