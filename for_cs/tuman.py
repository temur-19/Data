"""Xaritaga tuman qo'shadi. Ishlatish: python tuman.py <xarita.bsp>"""
import struct
import sys
from pathlib import Path

DENSITY = "0.0017"      # 0.0008 = yengil, 0.0025 = quyuq
COLOR = "62 68 84"      # tungi bulutli osmonga mos kulrang

if len(sys.argv) != 2:
    sys.exit(__doc__)
src = Path(sys.argv[1])
data = bytearray(src.read_bytes())
if struct.unpack_from("<i", data)[0] != 30:
    sys.exit("Bu CS 1.6 xaritasi emas (.bsp kerak)")

off, size = struct.unpack_from("<ii", data, 4)
ents = data[off:off + size].rstrip(b"\0").decode("latin1")
ents += f'\n{{\n"classname" "env_fog"\n"density" "{DENSITY}"\n"rendercolor" "{COLOR}"\n}}\n'
text = ents.encode("latin1") + b"\0"

data += bytes(-len(data) % 4)
struct.pack_into("<ii", data, 4, len(data), len(text))
out = src.with_name(src.stem + "_tuman.bsp")
out.write_bytes(data + text)
nav = src.with_suffix(".nav")
if nav.exists():  # botlar uchun
    out.with_suffix(".nav").write_bytes(nav.read_bytes())
print("Tayyor:", out)