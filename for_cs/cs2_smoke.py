"""Tutunni quyuq va katta qiladi. Ishlatish: python cs2_smoke.py <o'yin papkasi> [--qaytar]"""
import math
import random
import shutil
import struct
import sys
from pathlib import Path

COLOR = (200, 30, 30)         # kulrang uchun: (165, 168, 172)
SIZE = 256               # kattaroq tutun; juda katta bo'lsa 192
DENSITY = 1.0            # quyuqlik: 0.6 ... 1.0


def cloud(seed):
    rnd = random.Random(seed)
    half = SIZE / 2
    blobs = [(half, half, SIZE * 0.34, 1.0)]
    for _ in range(38):
        a, d = rnd.uniform(0, 6.283), rnd.uniform(0, SIZE * 0.3)
        blobs.append((half + d*math.cos(a), half + d*math.sin(a), rnd.uniform(SIZE*0.08, SIZE*0.18),
                      rnd.uniform(0.3, 0.7)))
    img = [0.0] * (SIZE * SIZE)
    for cx, cy, r, power in blobs:
        for y in range(max(0, int(cy-r)), min(SIZE, int(cy+r) + 1)):
            for x in range(max(0, int(cx-r)), min(SIZE, int(cx+r) + 1)):
                k = 1 - ((x-cx)**2 + (y-cy)**2) / (r*r)
                if k > 0:
                    p = y*SIZE + x
                    img[p] = 1 - (1 - img[p]) * (1 - min(1, k*2.2) * power)
    return bytes(int(255 * DENSITY * v) for v in img)


def main(args):
    if not args:
        sys.exit(__doc__)
    game = Path(args[0])
    target = game / "cstrike/sprites/gas_puff_01.spr"
    backup = target.with_name(target.name + ".cs2bak")
    if "--qaytar" in args:
        if not backup.exists():
            sys.exit("Zaxira nusxa yo'q")
        shutil.move(backup, target)
        sys.exit("Asliga qaytarildi")
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(game / "valve/sprites" / target.name, target)
    if not backup.exists():
        shutil.copy(target, backup)

    kind = struct.unpack_from("<i", backup.read_bytes(), 8)[0]
    frames = max(1, struct.unpack_from("<i", backup.read_bytes(), 28)[0])
    out = bytearray(b"IDSP" + struct.pack("<iiifiiifi", 2, kind, 2, SIZE * 0.71, SIZE, SIZE, frames, 0.0, 1))
    out += struct.pack("<H", 256) + bytes(COLOR) * 256
    shapes = [cloud(i) for i in range(min(frames, 4))]
    for f in range(frames):
        out += struct.pack("<iiiii", 0, -SIZE//2, SIZE//2, SIZE, SIZE) + shapes[f % len(shapes)]
    target.write_bytes(out)
    print(f"Tayyor: {frames} kadr")


if __name__ == "__main__":
    main(sys.argv[1:])