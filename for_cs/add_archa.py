"""Bomba joylariga bezakli archa qo'shadi. Ishlatish: python add_archa.py <xarita_snow.bsp>"""
import math
import random
import re
import struct
import sys
from pathlib import Path

W, H, LIFT = 128, 192, 4
SPRITE = "sprites/archa.spr"
# 255-rang shaffof bo'ladi
COLORS = {1: (16, 82, 40), 2: (28, 112, 52), 3: (235, 242, 255), 4: (92, 58, 30),
          5: (230, 30, 40), 6: (255, 215, 40), 7: (50, 140, 255), 8: (255, 80, 220), 255: (0, 0, 255)}


def draw_tree():
    rnd = random.Random(7)
    img = [[255] * W for _ in range(H)]

    def dot(x, y, r, color):
        for j in range(y - r, y + r + 1):
            for i in range(x - r, x + r + 1):
                if 0 <= i < W and 0 <= j < H and (i - x) ** 2 + (j - y) ** 2 <= r * r:
                    img[j][i] = color

    for y in range(160, H):  # tana
        img[y][56:72] = [4] * 16
    tiers = ((22, 75, 30), (48, 118, 45), (84, 166, 60))  # tepa, past, yarim kenglik
    for top, bottom, half in reversed(tiers):
        for y in range(top, bottom):
            w = int(half * (y - top + 4) / (bottom - top + 4))
            for x in range(64 - w, 64 + w):
                img[y][x] = 3 if y > bottom - 4 - rnd.randint(0, 3) else rnd.choice((1, 1, 2))
        for x in range(64 - half + 8, 64 + half - 8):  # girlyanda
            y = bottom - 14 + int(5 * math.sin(x / 9))
            img[y][x] = 6
        for n in range(-2, 3):  # o'yinchoqlar
            dot(64 + n * half // 3, bottom - 22 + abs(n) * 3, 4, rnd.choice((5, 6, 7, 8)))
    for k in range(10):  # yulduz
        a, b = math.pi * k / 5, math.pi * (k + 1) / 5
        ra, rb = (18, 7) if k % 2 == 0 else (7, 18)
        for s in range(20):
            x = 64 + (ra * math.sin(a) * (1 - s / 20) + rb * math.sin(b) * s / 20)
            y = 20 - (ra * math.cos(a) * (1 - s / 20) + rb * math.cos(b) * s / 20)
            for t in range(12):
                dot(int(64 + (x - 64) * t / 11), int(20 + (y - 20) * t / 11), 1, 6)
    return img


def write_sprite(path):
    palette = bytearray(768)
    for i, rgb in COLORS.items():
        palette[i * 3:i * 3 + 3] = bytes(rgb)
    data = b"IDSP" + struct.pack("<iiifiiifi", 2, 0, 3, math.hypot(W / 2, H), W, H, 1, 0.0, 0)
    data += struct.pack("<H", 256) + palette
    data += struct.pack("<iiiii", 0, -W // 2, H - LIFT, W, H)
    data += bytes(c for row in draw_tree() for c in row)
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(data)


def main(path):
    bsp = Path(path).resolve()
    data = bytearray(bsp.read_bytes())

    def lump(i):
        off, length = struct.unpack_from("<ii", data, 4 + i * 8)
        return data[off:off + length]

    planes, nodes, leaves, models = lump(1), lump(5), lump(10), lump(14)
    ents = lump(0).rstrip(b"\0").decode("latin1")

    def solid(p):
        n = struct.unpack_from("<i", models, 36)[0]
        while n >= 0:
            plane, front, back = struct.unpack_from("<ihh", nodes, n * 24)
            *normal, dist = struct.unpack_from("<4f", planes, plane * 20)
            n = front if sum(a * b for a, b in zip(normal, p)) >= dist else back
        return struct.unpack_from("<i", leaves, (-n - 1) * 28)[0] == -2

    def floor(x, y, z):
        for _ in range(512):
            if not solid((x, y, z)):
                break
            z += 1
        for _ in range(2048):
            if solid((x, y, z - 1)):
                break
            z -= 1
        return z

    spots = []
    for block in re.findall(r"\{[^{}]*\}", ents):
        keys = dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', block))
        if keys.get("classname") == "func_bomb_target":
            v = struct.unpack_from("<6f", models, int(keys["model"][1:]) * 64)
            spots.append(tuple((v[i] + v[i + 3]) / 2 for i in range(3)))
        elif keys.get("classname") == "info_bomb_target":
            spots.append(tuple(map(float, keys["origin"].split())))
    if not spots:
        sys.exit("Bu xaritada bomba joyi topilmadi")

    write_sprite(bsp.parent.parent / SPRITE)
    if SPRITE in ents:
        print("Archa allaqachon qo'shilgan, rasmi yangilandi")
        return
    for x, y, z in spots:
        z = floor(x, y, z) + LIFT
        ents += (f'\n{{\n"classname" "env_sprite"\n"model" "{SPRITE}"\n"origin" "{x:.0f} {y:.0f} {z:.0f}"\n'
                 '"rendermode" "4"\n"renderamt" "255"\n"scale" "1"\n"spawnflags" "1"\n}')
    new = ents.encode("latin1") + b"\n\0"
    data += b"\0" * (-len(data) % 4)
    struct.pack_into("<ii", data, 4, len(data), len(new))
    bsp.write_bytes(data + new)
    print(f"Tayyor: {len(spots)} ta archa qo'shildi")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])