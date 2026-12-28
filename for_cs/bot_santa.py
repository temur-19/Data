"""Har bir o'yinchi/bot yoniga Santa qo'shadi. Ishlatish: python bot_santa.py <o'yin papkasi> [--qaytar]
bayram.py va bayram2.py shu papkada turishi kerak."""
import shutil
import struct
import sys
from pathlib import Path

import for_cs.bayram as b
import for_cs.bayram2 as s

SIZE, SIDE, FEET = 0.75, 42, -36  # o'lcham, yon tomonga masofa, oyoq balandligi


def add_santa(data):
    h = struct.unpack_from("<18i", data, 140)
    bonei = h[1]
    ntex, texi, texdata, nref, nfam, skini, nbody, bodyi = h[10:18]
    if not ntex:
        return None
    rot, pos = b.bone_matrix(struct.unpack_from("<32s8i6f", data, bonei)[9:15])  # asosiy suyak

    def local(v):  # model koordinatasidan suyak koordinatasiga
        return [sum(rot[r][c] * v[r] for r in range(3)) for c in range(3)]

    tris = []
    for bone, part in s.santa():
        hip = [0, 0 if bone == s.ROOT else (6 if bone == s.LEFT else -6), 0 if bone == s.ROOT else s.HIP]
        for color, pts, n in part:
            moved = []
            for p in pts:
                x, y, z = [(p[i] + hip[i]) * SIZE for i in range(3)]
                moved.append(local([x - pos[0], y + SIDE - pos[1], z + FEET - pos[2]]))
            tris.append((color, moved, local(n)))

    # tekstura ma'lumotidan oldin geometriyani joylaymiz
    d = bytearray(data[:texdata])
    def put(x):
        d.extend(bytes(-len(d) % 4))
        at = len(d)
        d.extend(x)
        return at
    d.extend(bytes(-len(d) % 4))
    block, model = b.model_block(tris, len(d), 0, nref)
    d.extend(block)
    body_at = put(data[bodyi:bodyi + nbody*76] + struct.pack("<64s3i", b"santa", 1, 1, model))
    skins = struct.unpack_from(f"<{nref*nfam}h", data, skini)
    skin_at = put(b"".join(struct.pack(f"<{nref+1}h", *skins[f*nref:(f+1)*nref], ntex) for f in range(nfam)))
    tex_at = put(data[texi:texi + ntex*80] + struct.pack("<64s4i", b"santa.bmp", 0, 64, 64, 0))
    d.extend(bytes(-len(d) % 4))
    new_texdata = len(d)
    d.extend(data[texdata:])
    for t in range(ntex):
        at = tex_at + t*80 + 76
        struct.pack_into("<i", d, at, struct.unpack_from("<i", d, at)[0] + new_texdata - texdata)
    struct.pack_into("<i", d, tex_at + ntex*80 + 76, len(d))
    d.extend(b.texture())
    struct.pack_into("<i", d, 72, len(d))
    struct.pack_into("<8i", d, 180, ntex + 1, tex_at, new_texdata, nref + 1, nfam, skin_at, nbody + 1, body_at)
    return bytes(d)


def main(args):
    if not args:
        sys.exit(__doc__)
    folder = Path(args[0]) / "cstrike/models/player"
    done = 0
    for path in folder.glob("*/*.mdl"):
        if path.stem.lower() != path.parent.name.lower():
            continue
        backup = path.with_name(path.name + ".bak3")
        if "--qaytar" in args:
            if backup.exists():
                shutil.move(backup, path)
                done += 1
            continue
        if not backup.exists():
            shutil.copy(path, backup)
        result = add_santa(backup.read_bytes())
        if result:
            path.write_bytes(result)
            done += 1
    print("Tayyor:", done, "ta model")


if __name__ == "__main__":
    main(sys.argv[1:])