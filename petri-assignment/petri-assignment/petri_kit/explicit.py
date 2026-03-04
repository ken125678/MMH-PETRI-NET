from collections import deque
from typing import Set
from .model import PetriNet

def _enabled(M_bits: int, in_bits: int) -> bool:
    return (M_bits & in_bits) == in_bits

def _fire(M_bits: int, in_bits: int, out_bits: int) -> int:
    return (M_bits & ~in_bits) | out_bits

def explicit_reach(net: PetriNet) -> Set[int]:
    seen = set()
    q = deque()
    M0 = net.M0_bits()
    seen.add(M0)
    q.append(M0)
    for inb, outb in net.trans_io_bits():  # warm any JIT
        _ = (inb, outb)

    while q:
        M = q.popleft()
        for inb, outb in net.trans_io_bits():
            if _enabled(M, inb):
                M2 = _fire(M, inb, outb)
                if M2 not in seen:
                    seen.add(M2)
                    q.append(M2)
    return seen

def is_dead_marking(net: PetriNet, M_bits: int) -> bool:
    for inb, _ in net.trans_io_bits():
        if _enabled(M_bits, inb):
            return False
    return True
