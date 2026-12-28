"""Osmonni bulutli qiladi. Ishlatish: python bulut.py <xarita.bsp> [--qaytar]"""
import math
import random
import re
import shutil
import struct
import sys
from pathlib import Path

SKY = (40, 46, 62)        # bulutning to'q joyi
CLOUD = (86, 93, 110)     # bulutning och joyi
COVER = 0.68              # och bulut miqdori
LIGHT = (0.30, 0.35, 0.47)  # xarita yorug'ligi (R G B). Ochroq: (0.42, 0.48, 0.64)
N = 256

rnd = random.Random(5)
P = list(range(256))
rnd.shuffle(P)
P *= 2
V = [rnd.random() for _ in range(256)]
# har tomon uchun rasm nuqtasini 3D yo'nalishga aylantirish (s, t -> x, y, z)
FACES = {"rt": lambda s, t: (1, -s, t), "lf": lambda s, t: (-1, s, t),
         "bk": lambda s, t: (s, 1, t), "ft": lambda s, t: (-s, -1, t),
         "up": lambda s, t: (-t, -s, 1), "dn": lambda s, t: (t, -s, -1)}


def noise(x, y, z):
    xi, yi, zi = math.floor(x), math.floor(y), math.floor(z)
    x, y, z = x - xi, y - yi, z - zi
    x, y, z = x*x*(3 - 2*x), y*y*(3 - 2*y), z*z*(3 - 2*z)
    xi, yi, zi = xi & 255, yi & 255, zi & 255

    def v(i, j, k):
        return V[P[P[P[xi + i] + yi + j] + zi + k]]

    def mix(a, b, k):
        return a + (b - a) * k

    return mix(mix(mix(v(0, 0, 0), v(1, 0, 0), x), mix(v(0, 1, 0), v(1, 1, 0), x), y),
               mix(mix(v(0, 0, 1), v(1, 0, 1), x), mix(v(0, 1, 1), v(1, 1, 1), x), y), z)


def color(x, y, z):
    length = math.sqrt(x*x + y*y + z*z)
    x, y, z = 2.5*x/length, 2.5*y/length, 5*z/length  # z: bulutlar yassiroq
    total = sum(noise(x*f, y*f, z*f) / f for f in (1, 2, 4, 8, 16)) / 1.9375
    k = min(1, max(0, (total - 0.72 + COVER*0.5) * 3.5))
    return bytes(int(SKY[i] + (CLOUD[i] - SKY[i]) * k) for i in (2, 1, 0))  # BGR


def make_sky(folder):
    folder.mkdir(parents=True, exist_ok=True)
    header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, N, N, 24, 0)
    for name, face in FACES.items():
        print("Chizilmoqda:", name)
        pixels = b"".join(color(*face(2*(px + .5)/N - 1, 2*(row + .5)/N - 1))
                          for row in range(N) for px in range(N))  # TGA pastdan boshlanadi
        (folder / f"bulut{name}.tga").write_bytes(header + pixels)


def main(args):
    if not args:
        sys.exit(__doc__)
    bsp = Path(args[0]).resolve()
    backup = bsp.with_name(bsp.name + ".skybak")
    if "--qaytar" in args:
        shutil.move(backup, bsp)
        sys.exit("Asliga qaytarildi")
    source = backup if backup.exists() else bsp  # qayta ishga tushirsa ikki marta qoraymaydi
    data = bytearray(source.read_bytes())
    if struct.unpack_from("<i", data)[0] != 30:
        sys.exit("Bu CS 1.6 xaritasi emas (.bsp kerak)")
    if not backup.exists():
        shutil.copy(bsp, backup)
    make_sky(bsp.parent.parent / "gfx/env")

    if "_snow" not in bsp.stem:  # qorli xarita allaqachon tungi
        start, length = struct.unpack_from("<ii", data, 4 + 8*8)  # yorug'lik bo'limi
        for c in range(3):
            table = bytes(int(v * LIGHT[c]) for v in range(256))
            data[start + c:start + length:3] = data[start + c:start + length:3].translate(table)
    off, size = struct.unpack_from("<ii", data, 4)
    ents = data[off:off + size].rstrip(b"\0").decode("latin1")
    ents, found = re.subn(r'"skyname"\s+"[^"]*"', '"skyname" "bulut"', ents, count=1)
    if not found:
        ents = ents.replace("{", '{\n"skyname" "bulut"', 1)
    text = ents.encode("latin1") + b"\0"
    data += bytes(-len(data) % 4)
    struct.pack_into("<ii", data, 4, len(data), len(text))
    bsp.write_bytes(data + text)
    print("Tayyor:", bsp)


if __name__ == "__main__":
    main(sys.argv[1:])