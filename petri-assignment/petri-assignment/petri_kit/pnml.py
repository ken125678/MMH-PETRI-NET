from lxml import etree
from .model import PetriNet

def _get_text(elem, default=None):
    if elem is None:
        return default
    # PNML may nest <text>
    t = elem.find(".//{*}text")
    if t is not None and t.text is not None:
        return t.text.strip()
    if elem.text:
        return elem.text.strip()
    return default

def load_pnml(path: str) -> PetriNet:
    tree = etree.parse(path)
    root = tree.getroot()

    # Namespaces agnostic
    places = []
    transitions = []
    place_id_to_idx = {}
    trans_id_to_idx = {}

    # Collect places
    for p in root.findall(".//{*}place"):
        pid = p.get("id")
        if pid is None:
            raise ValueError("Place without id")
        place_id_to_idx[pid] = len(places)
        places.append(_get_text(p.find(".//{*}name")) or pid)

    # Collect transitions
    for t in root.findall(".//{*}transition"):
        tid = t.get("id")
        if tid is None:
            raise ValueError("Transition without id")
        trans_id_to_idx[tid] = len(transitions)
        transitions.append(_get_text(t.find(".//{*}name")) or tid)

    P, T = len(places), len(transitions)
    pre = [[0]*T for _ in range(P)]
    post = [[0]*T for _ in range(P)]
    M0 = [0]*P

    # Initial markings
    for p in root.findall(".//{*}place"):
        pid = p.get("id")
        pidx = place_id_to_idx[pid]
        init = p.find(".//{*}initialMarking")
        if init is not None:
            val = int(_get_text(init, "0") or "0")
            M0[pidx] = 1 if val > 0 else 0

    # Arcs
    for a in root.findall(".//{*}arc"):
        src = a.get("source")
        tgt = a.get("target")
        w = int(_get_text(a.find(".//{*}inscription"), "1") or "1")
        if w != 0:
            w = 1  # clamp for 1-safe
        if src in place_id_to_idx and tgt in trans_id_to_idx:
            pidx = place_id_to_idx[src]
            tidx = trans_id_to_idx[tgt]
            pre[pidx][tidx] = 1
        elif src in trans_id_to_idx and tgt in place_id_to_idx:
            tidx = trans_id_to_idx[src]
            pidx = place_id_to_idx[tgt]
            post[pidx][tidx] = 1
        else:
            raise ValueError(f"Arc connects unknown ids: {src}->{tgt}")

    net = PetriNet(places, transitions, pre, post, M0)
    net.check_consistency()
    return net
