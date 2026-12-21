
from dataclasses import dataclass, field
from collections import Counter

BLOCK = 4
DIRTY = {"M", "O"}

@dataclass
class Line:
    state: str
    data: list

@dataclass
class System:
    protocol: str
    cores: int = 4
    memory: dict = field(default_factory=dict)
    stats: Counter = field(default_factory=Counter)

    def __post_init__(self):
        self.caches = [dict() for _ in range(self.cores)]

    def _mem_block(self, tag):
        return self.memory.setdefault(tag, [0] * BLOCK)

    def _others(self, core, tag):
        return [(i, c[tag]) for i, c in enumerate(self.caches)
                if i != core and tag in c]

    def _write_back(self, tag, line):
        self.memory[tag] = line.data.copy()
        self.stats["xotiraga_yozish"] += 1

    def _fetch(self, tag, holders):
        if holders:
            best = min(holders, key=lambda h: "MOES".index(h[1].state))
            self.stats["keshdan_keshga"] += 1
            return best[1].data.copy()

        self.stats["xotiradan_oqish"] += 1
        return self._mem_block(tag).copy()

    def read(self, core, addr):
        tag, off = divmod(addr, BLOCK)
        line = self.caches[core].get(tag)

        if line:
            self.stats["hit"] += 1
            return line.data[off]

        self.stats["miss"] += 1
        self.stats["BusRd"] += 1
        holders = self._others(core, tag)
        data = self._fetch(tag, holders)

        for _, other in holders:
            if other.state == "M":
                if self.protocol == "MOESI":
                    other.state = "O"
                else:
                    self._write_back(tag, other)
                    other.state = "S"
            elif other.state == "E":
                other.state = "S"

        self.caches[core][tag] = Line("S" if holders else "E", data)
        return data[off]

    def write(self, core, addr, value):
        tag, off = divmod(addr, BLOCK)
        line = self.caches[core].get(tag)

        if line and line.state in ("M", "E"):
            self.stats["hit"] += 1
        else:
            holders = self._others(core, tag)

            if line:
                self.stats["hit"] += 1
                self.stats["BusUpgr"] += 1
            else:
                self.stats["miss"] += 1
                self.stats["BusRdX"] += 1
                data = self._fetch(tag, holders)
                for _, other in holders:
                    if other.state == "M" and self.protocol == "MESI":
                        self._write_back(tag, other)

                line = self.caches[core][tag] = Line("I", data)

            for i, _ in holders:
                del self.caches[i][tag]
                self.stats["bekor_qilish"] += 1

        line.state = "M"
        line.data[off] = value

    def evict(self, core, addr):
        tag = addr // BLOCK
        line = self.caches[core].pop(tag, None)

        if line and line.state in DIRTY:
            self._write_back(tag, line)

    def states(self, addr):
        tag = addr // BLOCK
        return " ".join(
            c[tag].state if tag in c else "I"
            for c in self.caches
        )

    def check(self):
        for tag in {t for c in self.caches for t in c}:
            lines = [c[tag] for c in self.caches if tag in c]
            st = [l.state for l in lines]

            if "M" in st or "E" in st:
                assert len(st) == 1

            assert st.count("O") <= 1
            assert all(l.data == lines[0].data for l in lines)

            if not DIRTY & set(st):
                assert lines[0].data == self._mem_block(tag)

def demo(protocol):
    s = System(protocol)
    steps = [("R", 0), ("W", 0), ("R", 1),
             ("R", 2), ("W", 1), ("R", 3)]

    for n, (op, core) in enumerate(steps, 1):
        if op == "R":
            s.read(core, 0)
        else:
            s.write(core, 0, n)

        s.check()
        print(n, core, op, s.states(0))

def producer_consumer(s):
    for i in range(100):
        s.write(0, 0, i)

        for core in (1, 2, 3):
            assert s.read(core, 0) == i

        s.check()

def migratory(s):
    for i in range(400):
        core = i % 4
        assert s.read(core, 0) == i
        s.write(core, 0, i + 1)
        s.check()

def private_data(s):
    for i in range(100):
        for core in range(4):
            s.write(core, core * BLOCK, i)

        s.check()

def false_sharing(s):
    for i in range(100):
        for core in range(4):
            s.write(core, core, i)

        s.check()

if __name__ == "__main__":
    demo("MESI")
    demo("MOESI")

    keys = [
        "miss", "BusRd", "BusRdX", "BusUpgr",
        "bekor_qilish", "keshdan_keshga",
        "xotiradan_oqish", "xotiraga_yozish"
    ]

    for test in (producer_consumer, migratory,
                 private_data, false_sharing):

        results = {}

        for p in ("MESI", "MOESI"):
            s = System(p)
            test(s)
            results[p] = s.stats

        print(f"\n=== {test.__name__} ===")
        print(f"{'Ko`rsatkich':<18}{'MESI':>8}{'MOESI':>8}")

        for k in keys:
            print(
                f"{k:<18}"
                f"{results['MESI'][k]:>8}"
                f"{results['MOESI'][k]:>8}"
            )