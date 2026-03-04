import pytest
import os
from petri_kit.pnml import load_pnml

def create_temp_pnml(filename, content):
    with open(filename, "w", encoding="utf-8") as f:
        f.write(content)

def test_pnml_basic_structure(tmp_path):
    """
    Test 1: Đọc một file PNML chuẩn đơn giản.
    p1 -> t1 -> p2
    """
    pnml_content = """
    <pnml>
      <net>
        <place id="p1"> <name><text>Start</text></name> <initialMarking><text>1</text></initialMarking> </place>
        <place id="p2"> <name><text>End</text></name> </place>
        <transition id="t1"> <name><text>Go</text></name> </transition>
        <arc id="a1" source="p1" target="t1"/>
        <arc id="a2" source="t1" target="p2"/>
      </net>
    </pnml>
    """
    f_path = tmp_path / "basic.pnml"
    create_temp_pnml(f_path, pnml_content)

    net = load_pnml(str(f_path))

    assert len(net.places) == 2
    assert len(net.transitions) == 1
  
    p1_idx = net.places.index("Start") 
    p2_idx = net.places.index("End")
    
    assert net.M0[p1_idx] == 1
    assert net.M0[p2_idx] == 0

def test_pnml_1safe_clamping(tmp_path):
    """
    Test 2: Kiểm tra tính năng '1-safe enforcement'.
    Nếu file PNML ghi weight=5, parser phải đưa về 1.
    """
    pnml_content = """
    <pnml>
      <net>
        <place id="p1"> <initialMarking><text>5</text></initialMarking> </place>
        <transition id="t1"/>
        <arc id="a1" source="p1" target="t1">
            <inscription><text>10</text></inscription>
        </arc>
      </net>
    </pnml>
    """
    f_path = tmp_path / "weight.pnml"
    create_temp_pnml(f_path, pnml_content)

    net = load_pnml(str(f_path))
    
    assert net.M0[0] == 1
    assert net.pre[0][0] == 1 

def test_pnml_broken_reference(tmp_path):
    """
    Test 3: File lỗi - Arc trỏ tới một ID không tồn tại.
    Parser nên bắn ra ValueError.
    """
    pnml_content = """
    <pnml>
      <net>
        <place id="p1"/>
        <arc id="a1" source="p1" target="GHOST_TRANSITION"/>
      </net>
    </pnml>
    """
    f_path = tmp_path / "broken.pnml"
    create_temp_pnml(f_path, pnml_content)

    with pytest.raises(ValueError, match="unknown ids"):
        load_pnml(str(f_path))