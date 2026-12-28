"""Tutun granatasi tutunini qizil qiladi. Ishlatish: python red_smoke.py <o'yin papkasi>"""
import shutil
import sys
from pathlib import Path

NAME = "gas_puff_01.spr"
RED = (255, 25, 25)

if len(sys.argv) != 2:
    sys.exit(__doc__)
game = Path(sys.argv[1])
target = game / "cstrike" / "sprites" / NAME
backup = target.with_name(NAME + ".bak")
source = next((p for p in (backup, target, game / "valve" / "sprites" / NAME) if p.exists()), None)
if source is None:
    sys.exit(f"{NAME} topilmadi")

data = bytearray(source.read_bytes())
if data[:4] != b"IDSP":
    sys.exit("Bu sprite fayli emas")
target.parent.mkdir(parents=True, exist_ok=True)
if source == target:
    shutil.copy(target, backup)  # asl nusxa

for i in range(42, 42 + 768, 3):  # palitra
    r, g, b = data[i:i + 3]
    lum = max(r, g, b) / 255
    data[i:i + 3] = bytes(int(c * lum) for c in RED)
target.write_bytes(data)
print("Tayyor:", target)