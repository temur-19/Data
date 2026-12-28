"""Yangi yil to'plami. Ishlatish: python bayram.py <o'yin papkasi>   (qaytarish: ... --qaytar)"""
import math
import random
import re
import shutil
import struct
import sys
import wave
from pathlib import Path

MAP = "de_dust2_2x2_snow"
WHITE, ORANGE, BLACK, RED, BROWN = range(5)
COLORS = [(240, 245, 255), (255, 125, 20), (20, 20, 25), (220, 25, 35), (100, 65, 35)]


# ---------- 3D shakllar: (nuqta, normal) uchliklari ----------
def add(a, b): return [x + y for x, y in zip(a, b)]
def sub(a, b): return [x - y for x, y in zip(a, b)]
def mul(a, k): return [x * k for x in a]
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
def unit(a): return mul(a, 1 / (math.sqrt(dot(a, a)) or 1))


def tri(out, color, pts, inside):
    """Uchburchakni tashqi tomondan soat yo'nalishida yozadi (GoldSrc shuni kutadi)."""
    n = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))
    if dot(n, sub(pts[0], inside)) > 0:
        pts = [pts[0], pts[2], pts[1]]
        n = mul(n, -1)
    out.append((color, pts, unit(mul(n, -1))))


def sphere(out, color, center, r, seg=12, rings=8):
    def p(i, j):
        a, b = math.pi * j / rings, 2 * math.pi * i / seg
        return add(center, [r*math.sin(a)*math.cos(b), r*math.sin(a)*math.sin(b), r*math.cos(a)])
    for i in range(seg):
        for j in range(rings):
            if j:
                tri(out, color, [p(i, j), p(i+1, j), p(i, j+1)], center)
            if j < rings - 1:
                tri(out, color, [p(i+1, j), p(i+1, j+1), p(i, j+1)], center)


def cone(out, color, base, tip, r1, r2=0.0, seg=12):
    axis = unit(sub(tip, base))
    u = unit(cross(axis, [0, 0, 1] if abs(axis[2]) < 0.9 else [1, 0, 0]))
    v = cross(axis, u)
    mid = mul(add(base, tip), 0.5)
    def ring(c, r, i):
        a = 2 * math.pi * i / seg
        return add(c, add(mul(u, r * math.cos(a)), mul(v, r * math.sin(a))))
    for i in range(seg):
        tri(out, color, [ring(base, r1, i), ring(base, r1, i+1), ring(tip, r2, i)], mid)
        if r2:
            tri(out, color, [ring(base, r1, i+1), ring(tip, r2, i+1), ring(tip, r2, i)], mid)
        tri(out, color, [ring(base, r1, i), ring(base, r1, i+1), base], mid)


def snowman():  # +X tomonga qaraydi
    t = []
    sphere(t, WHITE, [0, 0, 18], 20)
    sphere(t, WHITE, [0, 0, 46], 14)
    sphere(t, WHITE, [0, 0, 66], 10)
    cone(t, ORANGE, [9, 0, 66], [22, 0, 65], 2.6)
    for y in (-3.5, 3.5):
        sphere(t, BLACK, [9, y, 69], 1.6, 6, 4)
    for z in (40, 46, 52):
        sphere(t, BLACK, [14 if z == 46 else 13, 0, z], 2, 6, 4)
    cone(t, RED, [0, 0, 55], [0, 0, 59], 10.5, 9.5)  # sharf
    cone(t, RED, [9, 6, 56], [14, 8, 42], 2.5, 2.5)
    cone(t, BLACK, [0, 0, 73], [0, 0, 75], 11, 11)   # shlyapa
    cone(t, BLACK, [0, 0, 75], [0, 0, 86], 7, 7)
    sphere(t, BLACK, [0, 0, 86], 4, 8, 4)
    for s in (-1, 1):
        cone(t, BROWN, [0, 12*s, 48], [4, 32*s, 60], 1.6, 0.8, 6)
    return t


# ---------- MDL yozish ----------
def texture():
    pal = bytearray(768)
    for i, c in enumerate(COLORS):
        pal[i*3:i*3+3] = bytes(c)
    return bytes(min(x // 8, len(COLORS) - 1) for y in range(64) for x in range(64)) + pal


def model_block(tris, base, bone, skin):
    """base manzilidan boshlanadigan bitta model: (baytlar, model_offset)."""
    verts, norms, cmds = {}, {}, bytearray()
    for color, pts, n in tris:
        ni = norms.setdefault(tuple(round(x, 2) for x in n), len(norms))
        cmds += struct.pack("<h", 3)
        for p in pts:
            vi = verts.setdefault(tuple(round(x, 3) for x in p), len(verts))
            cmds += struct.pack("<4h", vi, ni, color * 8 + 4, 32)
    cmds += struct.pack("<h", 0)
    out = bytearray()
    def put(b):
        out.extend(bytes(-(base + len(out)) % 4))
        at = base + len(out)
        out.extend(b)
        return at
    vinfo = put(bytes([bone]) * len(verts))
    ninfo = put(bytes([bone]) * len(norms))
    vi = put(b"".join(struct.pack("<3f", *v) for v in verts))
    ni = put(b"".join(struct.pack("<3f", *n) for n in norms))
    ti = put(cmds)
    mesh = put(struct.pack("<5i", len(tris), ti, skin, len(norms), 0))
    model = put(struct.pack("<64sif10i", b"bayram", 0, 0, 1, mesh, len(verts), vinfo, vi,
                            len(norms), ninfo, ni, 0, 0))
    return bytes(out), model


def build_mdl(tris):
    d = bytearray(244)
    def put(b):
        d.extend(bytes(-len(d) % 4))
        at = len(d)
        d.extend(b)
        return at
    bone = put(struct.pack("<32s8i12f", b"root", -1, 0, *[-1]*6, *[0]*6, *[1]*6))
    anim = put(bytes(12))
    seq = bytearray(176)
    struct.pack_into("<32sf", seq, 0, b"idle", 1.0)
    struct.pack_into("<i", seq, 56, 1)
    struct.pack_into("<6f", seq, 96, -40, -40, 0, 40, 40, 95)
    struct.pack_into("<2i", seq, 120, 1, anim)
    seqi = put(seq)
    group = put(struct.pack("<32s64sii", b"default", b"", 0, 0))
    block, model = model_block(tris, len(d), 0, 0)
    d.extend(block)
    body = put(struct.pack("<64s3i", b"body", 1, 1, model))
    skin = put(struct.pack("<h", 0))
    tex = put(bytes(80))
    texdata = put(texture())
    struct.pack_into("<64s4i", d, tex, b"ranglar.bmp", 0, 64, 64, texdata)
    struct.pack_into("<4si64si", d, 0, b"IDST", 10, b"qorbobo.mdl", len(d))
    struct.pack_into("<15f", d, 76, 0, 0, 60, -40, -40, 0, 40, 40, 95, -40, -40, 0, 40, 40, 95)
    struct.pack_into("<18i", d, 140, 1, bone, 0, 0, 0, 0, 1, seqi, 1, group,
                     1, tex, texdata, 1, 1, skin, 1, body)
    return bytes(d)


# ---------- o'yinchi boshiga qalpoq ----------
def bone_matrix(v):
    x, y, z, rx, ry, rz = v
    sx, cx, sy, cy, sz, cz = (math.sin(rx), math.cos(rx), math.sin(ry), math.cos(ry),
                              math.sin(rz), math.cos(rz))
    return ([[cy*cz, sx*sy*cz-cx*sz, cx*sy*cz+sx*sz],
             [cy*sz, sx*sy*sz+cx*cz, cx*sy*sz-sx*cz],
             [-sy, sx*cy, cx*cy]], [x, y, z])


def add_hat(data):
    h = struct.unpack_from("<18i", data, 140)
    nbones, bonei = h[0], h[1]
    ntex, texi, texdata, nref, nfam, skini, nbody, bodyi = h[10:18]
    if not ntex:
        return None
    bones = [struct.unpack_from("<32s8i6f", data, bonei + i*112) for i in range(nbones)]
    head = next((i for i, b in enumerate(bones) if b"Head" in b[0] and b"Nub" not in b[0]), None)
    if head is None:
        return None
    up, i = [0, 0, 1], head  # dunyodagi "tepa" bosh suyagi koordinatasida
    chain = []
    while i >= 0:
        chain.append(bone_matrix(bones[i][9:15]))
        i = bones[i][1]
    for rot, _ in reversed(chain):
        up = [sum(rot[r][c] * up[r] for r in range(3)) for c in range(3)]
    pts = []
    for b in range(nbody):
        nmodels, _, mi = struct.unpack_from("<3i", data, bodyi + b*76 + 64)
        for m in range(nmodels):
            nv, vinfo, vi = struct.unpack_from("<3i", data, mi + m*112 + 80)
            pts += [list(struct.unpack_from("<3f", data, vi + k*12))
                    for k in range(nv) if data[vinfo + k] == head]
    if not pts:
        return None
    heights = [dot(p, up) for p in pts]
    top = max(heights)
    crown = [p for p, z in zip(pts, heights) if z > top - 4]
    c = [(min(a) + max(a)) / 2 for a in zip(*crown)]
    c = add(c, mul(up, top - 2.5 - dot(c, up)))
    side = [sub(sub(p, c), mul(up, dot(sub(p, c), up))) for p in crown]
    r = min(max(math.sqrt(dot(s, s)) for s in side) + 0.6, 7)
    lean = unit(cross(up, [1, 0, 0] if abs(up[0]) < 0.9 else [0, 1, 0]))
    bend = add(c, add(mul(up, 5), mul(lean, 1)))
    tip = add(c, add(mul(up, 7.5), mul(lean, 6)))
    hat = []
    cone(hat, RED, c, bend, r, r * 0.45, 10)
    cone(hat, RED, bend, tip, r * 0.45, 0.4, 10)
    cone(hat, WHITE, sub(c, mul(up, 0.6)), add(c, mul(up, 1.4)), r + 0.5, r + 0.3, 10)
    sphere(hat, WHITE, tip, 1.5, 8, 5)

    # o'yin texturedataindex dan keyingisini xotirada saqlamaydi: geometriyani undan oldin qo'yamiz
    d = bytearray(data[:texdata])
    def put(b):
        d.extend(bytes(-len(d) % 4))
        at = len(d)
        d.extend(b)
        return at
    d.extend(bytes(-len(d) % 4))
    block, model = model_block(hat, len(d), head, nref)
    d.extend(block)
    parts = data[bodyi:bodyi + nbody*76] + struct.pack("<64s3i", b"qalpoq", 1, 1, model)
    body_at = put(parts)
    skins = struct.unpack_from(f"<{nref*nfam}h", data, skini)
    skin_at = put(b"".join(struct.pack(f"<{nref+1}h", *skins[f*nref:(f+1)*nref], ntex) for f in range(nfam)))
    tex_at = put(data[texi:texi + ntex*80] + struct.pack("<64s4i", b"qalpoq.bmp", 0, 64, 64, 0))
    d.extend(bytes(-len(d) % 4))
    new_texdata = len(d)
    d.extend(data[texdata:])
    for t in range(ntex):
        at = tex_at + t*80 + 76
        struct.pack_into("<i", d, at, struct.unpack_from("<i", d, at)[0] + new_texdata - texdata)
    struct.pack_into("<i", d, tex_at + ntex*80 + 76, len(d))
    d.extend(texture())
    struct.pack_into("<i", d, 72, len(d))
    struct.pack_into("<8i", d, 180, ntex + 1, tex_at, new_texdata, nref + 1, nfam, skin_at, nbody + 1, body_at)
    return bytes(d)


def whiten(data):
    d = bytearray(data)
    ntex, texi = struct.unpack_from("<2i", d, 180)
    for t in range(ntex):
        name, _, w, h, at = struct.unpack_from("<64s4i", d, texi + t*80)
        name = name.split(b"\0")[0].lower()
        if any(k in name for k in (b"hand", b"glove", b"finger", b"thumb", b"skin", b"arm", b"sleeve")):
            continue
        for i in range(at + w*h, at + w*h + 768, 3):
            lum = sum(d[i:i+3]) / 3
            d[i:i+3] = bytes((int(200 + lum*0.2), int(208 + lum*0.18), 255 if lum > 80 else 235))
    return bytes(d)


# ---------- tovush va mushakbozlik ----------
def crunch(path, seed):
    rnd = random.Random(seed)
    buf, level = bytearray(), 0.0
    for i in range(5500):
        env = math.sin(math.pi * i / 5500) ** 0.6 * math.exp(-i / 3000)
        if i % 90 == 0:
            level = rnd.random() ** 2
        buf.append(int(128 + 110 * env * level * rnd.uniform(-1, 1)))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(22050)
        w.writeframes(bytes(buf))


def firework(path):
    size, frames, rnd = 128, 24, random.Random(3)
    colors = [(255, 60, 60), (60, 255, 90), (80, 160, 255), (255, 220, 60)]
    pal = bytearray(768)
    for c, rgb in enumerate(colors):
        for s in range(32):
            i = 1 + c*32 + s
            pal[i*3:i*3+3] = bytes(v * (s+1) // 32 for v in rgb)
    out = bytearray(b"IDSP" + struct.pack("<iiifiiifi", 2, 2, 1, 91.0, size, size, frames, 0.0, 1))
    out += struct.pack("<H", 256) + pal
    sparks = [(rnd.uniform(0, 6.283), rnd.uniform(0.6, 1.0)) for _ in range(60)]
    for f in range(frames):
        img, t = bytearray(size*size), f / (frames - 1)
        color = (f // 12) % 4
        t = (f % 12) / 11
        for a, speed in sparks:
            for tail in range(6):
                k = max(t - tail * 0.04, 0)
                d = 58 * speed * (1 - (1 - k) ** 2)
                x, y = int(64 + d*math.cos(a)), int(64 + d*math.sin(a) + 14*k*k)
                shade = int(31 * (1 - t*0.8) * (1 - tail/7))
                for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                    if 0 <= x+dx < size and 0 <= y+dy < size:
                        p = (y+dy)*size + x+dx
                        img[p] = max(img[p], 1 + color*32 + shade)
        out += struct.pack("<iiiii", 0, -64, 64, size, size) + img
    path.write_bytes(out)


# ---------- xarita ----------
def patch_map(bsp):
    data = bytearray(bsp.read_bytes())
    def lump(i):
        off, n = struct.unpack_from("<ii", data, 4 + i*8)
        return data[off:off+n]
    planes, nodes, leaves, models = lump(1), lump(5), lump(10), lump(14)
    ents = lump(0).rstrip(b"\0").decode("latin1")
    if "models/qorbobo.mdl" in ents:
        return

    def solid(p):
        n = struct.unpack_from("<i", models, 36)[0]
        while n >= 0:
            plane, front, back = struct.unpack_from("<ihh", nodes, n*24)
            *nv, dist = struct.unpack_from("<4f", planes, plane*20)
            n = front if dot(nv, p) >= dist else back
        return struct.unpack_from("<i", leaves, (-n-1)*28)[0] == -2

    def floor(x, y, z):
        for _ in range(2048):
            if solid((x, y, z-1)):
                break
            z -= 1
        return z

    blocks = [dict(re.findall(r'"([^"]*)"\s+"([^"]*)"', b)) for b in re.findall(r"\{[^{}]*\}", ents)]
    def origins(cls):
        return [list(map(float, b["origin"].split())) for b in blocks if b.get("classname") == cls]
    spawns = origins("info_player_start") + origins("info_player_deathmatch")

    new = []
    for cls in ("info_player_start", "info_player_deathmatch"):
        team = origins(cls)
        if not team:
            continue
        x, y, z = team[0]
        for dist in (90, 130, 180, 240, 70):
            spot = None
            for a in range(0, 360, 30):
                px, py = x + dist*math.cos(math.radians(a)), y + dist*math.sin(math.radians(a))
                if any(solid((px+dx, py+dy, z+dz)) for dx in (-25, 0, 25) for dy in (-25, 0, 25) for dz in (0, 40)):
                    continue
                fz = floor(px, py, z)
                if abs(fz - (z - 36)) < 40 and all(math.dist((px, py), s[:2]) > 60 for s in spawns):
                    spot = (px, py, fz, (a + 180) % 360)
                    break
            if spot:
                px, py, fz, yaw = spot
                new.append({"classname": "env_sprite", "model": "models/qorbobo.mdl",
                            "origin": f"{px:.0f} {py:.0f} {fz:.0f}", "angles": f"0 {yaw} 0", "scale": "1"})
                break

    for b in blocks:
        if b.get("classname") == "func_bomb_target":
            v = struct.unpack_from("<6f", models, int(b["model"][1:]) * 64)
            x, y, z = [(v[i] + v[i+3]) / 2 for i in range(3)]
            for _ in range(512):
                if not solid((x, y, z)):
                    break
                z += 1
            top = z
            while top < z + 450 and not solid((x, y, top + 8)):
                top += 8
            new.append({"classname": "env_sprite", "model": "sprites/mushak.spr", "origin": f"{x:.0f} {y:.0f} {top:.0f}",
                        "rendermode": "5", "renderamt": "255", "scale": "2.5", "framerate": "10", "spawnflags": "1"})

    for e in new:
        ents += "\n{\n" + "".join(f'"{k}" "{v}"\n' for k, v in e.items()) + "}"
    text = ents.encode("latin1") + b"\n\0"
    data += bytes(-len(data) % 4)
    struct.pack_into("<ii", data, 4, len(data), len(text))
    bsp.write_bytes(data + text)
    print("Xaritaga qo'shildi:", len(new), "ta obyekt")


def main(args):
    if not args:
        sys.exit(__doc__)
    cs = Path(args[0]) / "cstrike"
    sounds = [f"sound/player/pl_{k}{i}.wav" for k in ("step", "dirt", "tile") for i in range(1, 5)]
    players = [p.relative_to(cs).as_posix() for p in (cs / "models/player").glob("*/*.mdl")
               if p.stem.lower() == p.parent.name.lower()]
    grenades = [f"models/{k}_hegrenade.mdl" for k in "vpw"]
    bsp = f"maps/{MAP}.bsp"

    if "--qaytar" in args:
        for rel in sounds + players + grenades + [bsp]:
            target = cs / rel
            backup = target.with_name(target.name + ".bak")
            if backup.exists():
                shutil.move(backup, target)
            elif rel in sounds and target.exists():
                target.unlink()
        sys.exit("Asliga qaytarildi")
    if not (cs / bsp).exists():
        sys.exit(f"{cs / bsp} topilmadi")

    def original(rel):
        target = cs / rel
        backup = target.with_name(target.name + ".bak")
        if target.exists() and not backup.exists():
            shutil.copy(target, backup)
        source = backup if backup.exists() else cs.parent / "valve" / rel
        return source.read_bytes() if source.exists() else None

    for d in ("models", "sprites", "sound/player"):
        (cs / d).mkdir(parents=True, exist_ok=True)
    (cs / "models/qorbobo.mdl").write_bytes(build_mdl(snowman()))
    firework(cs / "sprites/mushak.spr")
    for i, rel in enumerate(sounds):
        original(rel)
        crunch(cs / rel, i)
    for label, rels, change in (("Qor to'pi", grenades, whiten), ("Qalpoq", players, add_hat)):
        done = 0
        for rel in rels:
            data = original(rel)
            result = change(data) if data else None
            if result:
                (cs / rel).write_bytes(result)
                done += 1
        print(f"{label}: {done}/{len(rels)} ta model")
    original(bsp)
    patch_map(cs / bsp)
    print("Tayyor!")


if __name__ == "__main__":
    main(sys.argv[1:])