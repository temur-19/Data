"""Xaritaga yomg'ir qo'shadi. Ishlatish: python yomgir.py <xarita.bsp>"""
import re
import struct
import sys
from pathlib import Path

if len(sys.argv) != 2:
    sys.exit(__doc__)
bsp = Path(sys.argv[1])
data = bytearray(bsp.read_bytes())
if struct.unpack_from("<i", data)[0] != 30:
    sys.exit("Bu CS 1.6 xaritasi emas (.bsp kerak)")

off, size = struct.unpack_from("<ii", data, 4)
ents = data[off:off + size].rstrip(b"\0").decode("latin1")
ents = re.sub(r'\{[^{}]*"env_(snow|rain)"[^{}]*\}\s*', "", ents)  # qor va eski yomg'irni olib tashlash
ents += '\n{\n"classname" "env_rain"\n}\n'
text = ents.encode("latin1") + b"\0"
data += bytes(-len(data) % 4)
struct.pack_into("<ii", data, 4, len(data), len(text))
bsp.write_bytes(data + text)
print("Tayyor:", bsp)