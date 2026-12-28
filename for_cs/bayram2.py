"""Qor uyumlari, yuradigan Santa, mushaklar. Ishlatish: python bayram2.py <o'yin papkasi> [--qaytar]
bayram.py shu papkada turishi kerak."""
import math
import random
import re
import shutil
import struct
import sys
from pathlib import Path

import for_cs.bayram as b

SKIN = len(b.COLORS)
b.COLORS.append((240, 180, 150))  # yuz rangi
ROOT, LEFT, RIGHT = range(3)
HIP = 20
FPS, SPEED, STEP = 10, 55, 32


def santa():
    """(suyak, uchburchaklar) ro'yxati. +X oldi tomon."""
    body, legs = [], {LEFT: [], RIGHT: []}
    b.cone(body, b.RED, [0, 0, 18], [0, 0, 50], 17, 10)
    b.cone(body, b.WHITE, [0, 0, 17], [0, 0, 22], 18, 17)
    b.cone(body, b.BLACK, [0, 0, 30], [0, 0, 34], 15, 14)
    b.sphere(body, SKIN, [0, 0, 57], 8.5)
    b.sphere(body, b.WHITE, [6, 0, 51], 6.5, 10, 6)          # soqol
    for y in (-3, 3):
        b.sphere(body, b.BLACK, [8, y, 59], 1.3, 6, 4)
    b.sphere(body, b.RED, [9, 0, 56], 1.6, 6, 4)
    b.cone(body, b.WHITE, [0, 0, 62], [0, 0, 65], 9, 8.5)
    b.cone(body, b.RED, [0, 0, 65], [-8, 0, 78], 8)
    b.sphere(body, b.WHITE, [-8, 0, 78], 3, 8, 5)
    b.sphere(body, b.BROWN, [-17, 0, 40], 12)                # sovg'a xaltasi
    for s in (-1, 1):
        b.cone(body, b.RED, [0, 10*s, 47], [4, 20*s, 31], 4.5, 3.5, 8)
        b.sphere(body, b.BLACK, [4, 20*s, 30], 4, 8, 5)
    for leg in legs.values():  # koordinatalar son suyagiga nisbatan
        b.cone(leg, b.RED, [0, 0, 0], [0, 0, -14], 6, 5, 8)
        b.cone(leg, b.BLACK, [0, 0, -13], [0, 0, -19], 5.5, 5.5, 8)
        b.sphere(leg, b.BLACK, [4, 0, -17], 3.5, 8, 5)
    return [(ROOT, body), (LEFT, legs[LEFT]), (RIGHT, legs[RIGHT])]


def pile():
    t, out = [], []
    b.sphere(t, b.WHITE, [0, 0, 0], 1, 14, 8)
    size = (52, 17, 15)
    for c, pts, n in t:
        out.append((c, [[p[i] * size[i] for i in range(3)] for p in pts], b.unit([n[i] / size[i] for i in range(3)])))
    return out


def channel(values, scale):
    """Animatsiya kanalini GoldSrc formatiga (RLE) o'giradi."""
    raw = [max(-32767, min(32767, round(v / scale))) for v in values]
    out = bytearray()
    for i in range(0, len(raw), 250):
        part = raw[i:i+250]
        out += struct.pack(f"<BB{len(part)}h", len(part), len(part), *part)
    return bytes(out)


def build_mdl(parts, bones, frames, bbox):
    """bones: [(nom, ota, joy)], frames[suyak][6 kanal] = qiymatlar ro'yxati."""
    d = bytearray(244)
    def put(x):
        d.extend(bytes(-len(d) % 4))
        at = len(d)
        d.extend(x)
        return at
    scale = [0.25]*3 + [0.001]*3
    bone_at = put(b"".join(struct.pack("<32s8i12f", n.encode(), p, 0, *[-1]*6, *pos, 0, 0, 0, *scale)
                           for n, p, pos in bones))
    anim = put(bytes(12 * len(bones)))
    count = 1
    for i, (_, _, pos) in enumerate(bones):
        base = list(pos) + [0, 0, 0]
        for k, values in enumerate(frames[i]):
            if values is None:
                continue
            count = len(values)
            at = put(channel([v - base[k] for v in values], scale[k]))
            struct.pack_into("<H", d, anim + i*12 + k*2, at - (anim + i*12))
    seq = bytearray(176)
    struct.pack_into("<32sfi", seq, 0, b"yurish", float(FPS), 1)  # 1 = takrorlanadi
    struct.pack_into("<i", seq, 56, count)
    struct.pack_into("<6f", seq, 96, *bbox)
    struct.pack_into("<2i", seq, 120, 1, anim)
    seq_at = put(seq)
    group = put(struct.pack("<32s64sii", b"default", b"", 0, 0))

    # har bir qism alohida mesh, hammasi bitta model ichida
    verts, norms, vb, nb, meshes = [], [], bytearray(), bytearray(), []
    for bone, tris in parts:
        index, start, cmds = {}, len(norms), bytearray()
        local = {}
        for color, pts, n in tris:
            key = tuple(round(x, 2) for x in n)
            if key not in local:
                local[key] = len(norms)
                norms.append(key)
                nb.append(bone)
            cmds += struct.pack("<h", 3)
            for p in pts:
                v = tuple(round(x, 3) for x in p)
                if v not in index:
                    index[v] = len(verts)
                    verts.append(v)
                    vb.append(bone)
                cmds += struct.pack("<4h", index[v], local[key], color*8 + 4, 32)
        meshes.append((len(tris), put(cmds + bytes(2)), 0, len(norms) - start, 0))
    vinfo, ninfo = put(vb), put(nb)
    vi = put(b"".join(struct.pack("<3f", *v) for v in verts))
    ni = put(b"".join(struct.pack("<3f", *n) for n in norms))
    mesh_at = put(b"".join(struct.pack("<5i", *m) for m in meshes))
    model = put(struct.pack("<64sif10i", b"m", 0, 0, len(meshes), mesh_at, len(verts), vinfo, vi,
                            len(norms), ninfo, ni, 0, 0))
    body = put(struct.pack("<64s3i", b"body", 1, 1, model))
    skin = put(struct.pack("<h", 0))
    tex = put(bytes(80))
    texdata = put(b.texture())
    struct.pack_into("<64s4i", d, tex, b"ranglar.bmp", 0, 64, 64, texdata)
    struct.pack_into("<4si64si", d, 0, b"IDST", 10, b"bayram.mdl", len(d))
    struct.pack_into("<15f", d, 76, 0, 0, 40, *bbox, *bbox)
    struct.pack_into("<18i", d, 140, len(bones), bone_at, 0, 0, 0, 0, 1, seq_at, 1, group,
                     1, tex, texdata, 1, 1, skin, 1, body)
    return bytes(d)


class World:
    def __init__(self, data):
        def lump(i):
            off, n = struct.unpack_from("<ii", data, 4 + i*8)
            return data[off:off+n]
        self.planes, self.nodes, self.leaves, self.models = lump(1), lump(5), lump(10), lump(14)
        self.ents = lump(0).rstrip(b"\0").decode("latin1")

    def solid(self, x, y, z):
        n = struct.unpack_from("<i", self.models, 36)[0]
        while n >= 0:
            plane, front, back = struct.unpack_from("<ihh", self.nodes, n*24)
            nx, ny, nz, dist = struct.unpack_from("<4f", self.planes, plane*20)
            n = front if nx*x + ny*y + nz*z >= dist else back
        return struct.unpack_from("<i", self.leaves, (-n-1)*28)[0] in (-2, -6)  # devor yoki osmon

    def floor(self, x, y, z):
        if self.solid(x, y, z):
            return None
        for _ in range(100):
            if self.solid(x, y, z - 4):
                while not self.solid(x, y, z - 1):
                    z -= 1
                return z
            z -= 4
        return None

    def fits(self, x, y, z):
        return not any(self.solid(x+dx, y+dy, z+dz) for dx in (-14, 0, 14) for dy in (-14, 0, 14) for dz in (20, 70))

    def walkable(self, spawns):
        """{(i, j): pol balandligi} va qo'shnilar."""
        cells, links, queue = {}, {}, []
        for x, y, z in spawns:
            key = (round(x / STEP), round(y / STEP))
            h = self.floor(key[0]*STEP, key[1]*STEP, z)
            if h is not None and key not in cells:
                cells[key] = h
                queue.append(key)
        while queue and len(cells) < 20000:
            i, j = key = queue.pop()
            links.setdefault(key, [])
            for n in ((i+1, j), (i-1, j), (i, j+1), (i, j-1)):
                h = self.floor(n[0]*STEP, n[1]*STEP, cells[key] + 19)
                if h is None or cells[key] - h > 40 or not self.fits(n[0]*STEP, n[1]*STEP, h):
                    continue
                if n not in cells:
                    cells[n] = h
                    queue.append(n)
                if abs(cells[n] - h) < 19:
                    links[key].append(n)
        return cells, links


def route(links, start, goal):
    prev, queue = {start: None}, [start]
    for k in queue:
        for n in links.get(k, []):
            if n not in prev:
                prev[n] = k
                queue.append(n)
    if goal not in prev:
        return []
    path = []
    while goal != start:
        path.append(goal)
        goal = prev[goal]
    return path[::-1]


def walk(cells, links, start, rnd):
    path, here = [start], start
    keys = sorted(cells)
    for _ in range(200):
        if len(path) * STEP > SPEED * 90:
            break
        goal = rnd.choice(keys)
        step = route(links, here, goal)
        if step and route(links, goal, start):
            path += step
            here = goal
    path += route(links, here, start)
    points = [(i*STEP, j*STEP, cells[i, j]) for i, j in path]
    out = []
    for p, q in zip(points, points[1:]):
        n = max(1, round(math.dist(p[:2], q[:2]) / (SPEED / FPS)))
        out += [[p[k] + (q[k] - p[k]) * t / n for k in range(3)] for t in range(n)]
    return out


def santa_model(points, origin):
    n = len(points)
    def avg(i, k, w=4):
        return sum(points[(i + d) % n][k] for d in range(-w, w+1)) / (2*w + 1)
    smooth = [[avg(i, k) for k in range(3)] for i in range(n)]
    pos = [[p[k] - origin[k] for p in smooth] for k in range(3)]
    yaw = [math.atan2(smooth[(i+3) % n][1] - smooth[i-3][1], smooth[(i+3) % n][0] - smooth[i-3][0]) for i in range(n)]
    swing = [0.55 * math.sin(i * 0.9) for i in range(n)]
    bones = [("root", -1, (0, 0, 0)), ("chap", 0, (0, 6, HIP)), ("ong", 0, (0, -6, HIP))]
    frames = [[pos[0], pos[1], pos[2], None, None, yaw],
              [None]*4 + [swing, None],
              [None]*4 + [[-s for s in swing], None]]
    box = [min(pos[k]) - 40 for k in range(3)] + [max(pos[k]) + 90 for k in range(3)]
    return build_mdl(santa(), bones, frames, box)


def patch(cs, bsp):
    data = bytearray(bsp.read_bytes())
    w = World(data)
    rnd = random.Random(2027)
    spawns = []
    for block in re.findall(r"\{[^{}]*\}", w.ents):
        k = dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', block))
        if k.get("classname") in ("info_player_start", "info_player_deathmatch"):
            spawns.append(tuple(map(float, k["origin"].split())))
    cells, links = w.walkable(spawns)
    if not cells:
        sys.exit("Yuradigan joy topilmadi")
    new = []

    # 1) devor tagida qor uyumlari
    piles = []
    for key in rnd.sample(sorted(cells), len(cells)):
        x, y, z = key[0]*STEP, key[1]*STEP, cells[key]
        for dx, dy, yaw in ((1, 0, 90), (-1, 0, 90), (0, 1, 0), (0, -1, 0)):
            d = next((d for d in range(8, 41, 2) if w.solid(x+dx*d, y+dy*d, z+8)), None)
            if d is None or not w.solid(x+dx*d, y+dy*d, z+44):
                continue
            px, py = x + dx*(d-3), y + dy*(d-3)
            # uyum burchakdan chiqib ketmasin
            if not all(w.solid(px + dx*6 + dy*s, py + dy*6 + dx*s, z+8) for s in (-40, 40)):
                continue
            if len(piles) < 90 and all(math.dist((px, py, z), p) > 90 for p in piles):
                piles.append((px, py, z))
                new.append({"classname": "env_sprite", "model": "models/uyum.mdl",
                            "origin": f"{px:.0f} {py:.0f} {z:.0f}", "angles": f"0 {yaw} 0", "scale": "1"})

    def sky(x, y, z, limit):
        top = z + 72
        while top < z + limit and not w.solid(x, y, top + 16):
            top += 16
        return top

    # 2) hamma joyda mushak
    shots = []
    for key in rnd.sample(sorted(cells), len(cells)):
        x, y = key[0]*STEP, key[1]*STEP
        if len(shots) < 24 and all(math.dist((x, y), s) > 420 for s in shots):
            shots.append((x, y))
            new.append({"classname": "env_sprite", "model": "sprites/mushak.spr",
                        "origin": f"{x} {y} {sky(x, y, cells[key], 520):.0f}", "rendermode": "5", "renderamt": "255",
                        "scale": f"{rnd.uniform(1.2, 2.4):.1f}", "framerate": str(rnd.randint(7, 14)), "spawnflags": "1"})

    # 3) Santa: model ichidagi animatsiya yo'l bo'ylab yuradi, obyektning o'zi esa osmonda turadi
    path = walk(cells, links, min(cells, key=lambda c: math.dist((c[0]*STEP, c[1]*STEP), spawns[0][:2])), rnd)
    if len(path) > 20:
        mx, my = (sum(p[k] for p in path) / len(path) for k in (0, 1))
        near = min(cells, key=lambda c: math.dist((c[0]*STEP, c[1]*STEP), (mx, my)))
        origin = (near[0]*STEP, near[1]*STEP, sky(near[0]*STEP, near[1]*STEP, cells[near], 600) - 80)
        (cs / "models/santa.mdl").write_bytes(santa_model(path, origin))
        new.append({"classname": "env_sprite", "model": "models/santa.mdl",
                    "origin": " ".join(f"{v:.0f}" for v in origin), "framerate": "1", "scale": "1"})

    ents = w.ents + "".join("\n{\n" + "".join(f'"{k}" "{v}"\n' for k, v in e.items()) + "}" for e in new)
    text = ents.encode("latin1") + b"\n\0"
    data += bytes(-len(data) % 4)
    struct.pack_into("<ii", data, 4, len(data), len(text))
    bsp.write_bytes(data + text)
    print(f"Tayyor: {len(piles)} ta uyum, {len(shots)} ta mushak, Santa yo'li {len(path)//FPS} soniya")


def main(args):
    if not args:
        sys.exit(__doc__)
    cs = Path(args[0]) / "cstrike"
    bsp = cs / "maps" / f"{b.MAP}.bsp"
    backup = bsp.with_name(bsp.name + ".bak2")
    if "--qaytar" in args:
        shutil.copy(backup, bsp)
        sys.exit("Asliga qaytarildi")
    if not bsp.exists():
        sys.exit(f"{bsp} topilmadi")
    if not backup.exists():
        shutil.copy(bsp, backup)
    shutil.copy(backup, bsp)  # qayta ishga tushirsa ham ikki marta qo'shilmaydi
    (cs / "models").mkdir(exist_ok=True)
    (cs / "sprites").mkdir(exist_ok=True)
    b.firework(cs / "sprites/mushak.spr")
    (cs / "models/uyum.mdl").write_bytes(
        build_mdl([(0, pile())], [("root", -1, (0, 0, 0))], [[None]*6], (-55, -20, -16, 55, 20, 16)))
    patch(cs, bsp)


if __name__ == "__main__":
    main(sys.argv[1:])