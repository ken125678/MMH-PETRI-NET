from dataclasses import dataclass
from typing import List, Dict, Tuple

@dataclass
class PetriNet:
    places: List[str]
    transitions: List[str]
    pre: List[List[int]]   # |P| x |T|, 0/1 for 1-safe
    post: List[List[int]]  # |P| x |T|, 0/1
    M0: List[int]          # length |P|, 0/1

    def check_consistency(self) -> None:
        P, T = len(self.places), len(self.transitions)
        assert len(self.pre) == P and len(self.post) == P, "Pre/Post must have |P| rows"
        for r in self.pre + self.post:
            assert len(r) == T, "Pre/Post must have |T| columns"
        assert len(self.M0) == P, "M0 length must be |P|"
        for v in self.M0:
            assert v in (0,1), "1-safe: M0 must be 0/1"

    # ---- Bitset helpers for fast explicit BFS ----
    def place_bits(self) -> Dict[str, int]:
        return {p: i for i, p in enumerate(self.places)}

    def trans_io_bits(self) -> List[Tuple[int, int]]:
        Pbits = self.place_bits()
        io = []
        for t_idx in range(len(self.transitions)):
            inb = 0
            outb = 0
            for p_idx, p in enumerate(self.places):
                if self.pre[p_idx][t_idx]:
                    inb |= (1 << Pbits[p])
                if self.post[p_idx][t_idx]:
                    outb |= (1 << Pbits[p])
            io.append((inb, outb))
        return io

    def M0_bits(self) -> int:
        b = 0
        for i, v in enumerate(self.M0):
            if v:
                b |= (1 << i)
        return b

    # Convert bitset to dict {place:0/1}
    def bits_to_marking(self, bits: int) -> Dict[str, int]:
        return {p: 1 if (bits >> i) & 1 else 0 for i, p in enumerate(self.places)}
