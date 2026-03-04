#!/usr/bin/env bash
set -euo pipefail

ROOT="petri-assignment"

# Create directories
mkdir -p "$ROOT"/petri_kit
mkdir -p "$ROOT"/tests/models

# Top-level files
cat > "$ROOT/README.md" <<'EOF'
# Petri Assignment

Skeleton project structure for Petri net tooling with tests.
EOF

cat > "$ROOT/requirements.txt" <<'EOF'
pytest
EOF

cat > "$ROOT/pytest.ini" <<'EOF'
[pytest]
pythonpath = .
testpaths = tests
EOF

# Package files
cat > "$ROOT/petri_kit/__init__.py" <<'EOF'
# -*- coding: utf-8 -*-
"""petri_kit package."""
__all__ = ["model", "pnml", "explicit", "bddreach", "ilp_bdd", "optimize"]
EOF

for f in model.py pnml.py explicit.py bddreach.py ilp_bdd.py optimize.py; do
  cat > "$ROOT/petri_kit/$f" <<'EOF'
# -*- coding: utf-8 -*-
"""Module placeholder."""
EOF
done

# Tests
cat > "$ROOT/tests/conftest.py" <<'EOF'
# -*- coding: utf-8 -*-
"""pytest configuration placeholder."""
EOF

cat > "$ROOT/tests/test_reachability.py" <<'EOF'
def test_placeholder_reachability():
    assert True
EOF

cat > "$ROOT/tests/test_deadlock.py" <<'EOF'
def test_placeholder_deadlock():
    assert True
EOF

cat > "$ROOT/tests/test_optimization.py" <<'EOF'
def test_placeholder_optimization():
    assert True
EOF

# PNML models (empty placeholders; replace with real PNML as needed)
: > "$ROOT/tests/models/tiny_deadlock.pnml"
: > "$ROOT/tests/models/tiny_nondead.pnml"

# Done
echo "Created skeleton in: $ROOT"
find "$ROOT" -maxdepth 3 -type d -print | sed 's|[^/]*/|  |g;s|^|DIR |'
