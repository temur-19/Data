"""CS 1.6 xaritasini tungi qorli qiladi. Ishlatish: python snow_map.py <xarita.bsp yo'li>"""
import re
import shutil
import struct
import sys
from pathlib import Path

NIGHT = (0.35, 0.40, 0.55)  # yorug'lik (R, G, B). Juda qorong'i bo'lsa oshiring
WALL_SNOW = 0.25            # devorlardagi qirov: 0 = yo'q, 1 = oppoq
SKY = "space"               # tungi osmon
SKIP = ("sky", "!", "{", "+", "aaatrigger", "clip", "origin", "null")


def read_wads(game_dir):
    found = {}
    for folder in (game_dir, game_dir.parent / "valve"):
        for wad in folder.glob("*.wad"):
            data = wad.read_bytes()
            if data[:4] != b"WAD3":
                continue
            count, table = struct.unpack_from("<ii", data, 4)
            for i in range(count):
                pos, size = struct.unpack_from("<ii", data, table + i * 32)
                kind = data[table + i * 32 + 12]
                name = data[table + i * 32 + 16: table + i * 32 + 32]
                if kind == 0x43:
                    key = name.split(b"\0")[0].decode("latin1").lower()
                    found.setdefault(key, data[pos:pos + size])
    return found


def tex_name(mip):
    return mip[:16].split(b"\0")[0].decode("latin1")


def mip_size(mip):
    w, h = struct.unpack_from("<II", mip, 16)
    pixels = sum((w >> i) * (h >> i) for i in range(4))
    return 40 + pixels + 2 + 768 + 2


def recolor(mip, strength, new_name=None):
    """strength=None bo'lsa to'liq qor, aks holda oq rang bilan aralashtirish."""
    out = bytearray(mip)
    w, h, first = struct.unpack_from("<III", out, 16)
    pal = first + sum((w >> i) * (h >> i) for i in range(4)) + 2
    for i in range(pal, pal + 768, 3):
        r, g, b = out[i:i + 3]
        if strength is None:
            lum = 0.3 * r + 0.59 * g + 0.11 * b
            base = 185 + lum * 0.27
            rgb = (base - 8, base - 2, base + 10)
        else:
            rgb = tuple(c + (t - c) * strength for c, t in zip((r, g, b), (220, 230, 255)))
        out[i:i + 3] = bytes(max(0, min(255, int(c))) for c in rgb)
    if new_name:
        out[:16] = new_name.encode("latin1")[:15].ljust(16, b"\0")
    return bytes(out)


def main(path):
    src = Path(path).resolve()
    data = src.read_bytes()
    if struct.unpack_from("<i", data)[0] != 30:
        sys.exit("Bu CS 1.6 (BSP v30) xaritasi emas")
    lumps = []
    for i in range(15):
        off, length = struct.unpack_from("<ii", data, 4 + i * 8)
        lumps.append(bytearray(data[off:off + length]))

    # 1) Teksturalarni o'qish (BSP ichidan yoki WAD fayllardan)
    tex = lumps[2]
    count = struct.unpack_from("<i", tex)[0]
    offsets = struct.unpack_from(f"<{count}i", tex, 4)
    wads = read_wads(src.parent.parent)
    mips, missing = [], []
    for off in offsets:
        if off < 0:
            mips.append(None)
            continue
        head = bytes(tex[off:off + 40])
        if struct.unpack_from("<I", head, 24)[0]:
            mips.append(bytes(tex[off:off + mip_size(head)]))
        elif tex_name(head).lower() in wads:
            mips.append(wads[tex_name(head).lower()])
        else:
            missing.append(tex_name(head))
            mips.append(head)

    def paintable(i):
        m = mips[i]
        return m and len(m) > 40 and not tex_name(m).lower().startswith(SKIP)

    # 2) Yerga (tepaga qaragan yuzalarga) alohida qorli tekstura
    planes, texinfo, faces = lumps[1], lumps[6], lumps[7]
    original_count = len(mips)
    snow_tex, snow_info = {}, {}
    for f in range(0, len(faces), 20):
        plane, side = struct.unpack_from("<HH", faces, f)
        info = struct.unpack_from("<H", faces, f + 10)[0]
        nz = struct.unpack_from("<f", planes, plane * 20 + 8)[0]
        if (-nz if side else nz) < 0.7:
            continue
        mt = struct.unpack_from("<i", texinfo, info * 40 + 32)[0]
        if mt >= original_count or not paintable(mt):
            continue
        if mt not in snow_tex:
            snow_tex[mt] = len(mips)
            mips.append(recolor(mips[mt], None, f"sn{len(snow_tex):03d}_snow"))
        if info not in snow_info:
            snow_info[info] = len(texinfo) // 40
            entry = bytearray(texinfo[info * 40:info * 40 + 40])
            struct.pack_into("<i", entry, 32, snow_tex[mt])
            texinfo += entry
        struct.pack_into("<H", faces, f + 10, snow_info[info])

    # 3) Devorlarga yengil qirov
    for i in range(original_count):
        if paintable(i):
            mips[i] = recolor(mips[i], WALL_SNOW)

    # 4) Teksturalarni qayta yig'ish
    body, new_offsets, pos = bytearray(), [], 4 + 4 * len(mips)
    for m in mips:
        if m is None:
            new_offsets.append(-1)
            continue
        new_offsets.append(pos + len(body))
        body += m + b"\0" * (-len(m) % 4)
    lumps[2] = struct.pack(f"<i{len(mips)}i", len(mips), *new_offsets) + body

    # 5) Tun
    light = lumps[8]
    for c in range(3):
        light[c::3] = light[c::3].translate(bytes(int(v * NIGHT[c]) for v in range(256)))

    # 6) Tungi osmon va yog'ayotgan qor
    ents = lumps[0].rstrip(b"\0").decode("latin1")
    ents, changed = re.subn(r'"skyname"\s+"[^"]*"', f'"skyname" "{SKY}"', ents, count=1)
    if not changed:
        ents = ents.replace("{", f'{{\n"skyname" "{SKY}"', 1)
    ents += '\n{\n"classname" "env_snow"\n}\n'
    lumps[0] = ents.encode("latin1") + b"\0"

    header, payload, pos = struct.pack("<i", 30), bytearray(), 4 + 15 * 8
    for lump in lumps:
        header += struct.pack("<ii", pos + len(payload), len(lump))
        payload += bytes(lump) + b"\0" * (-len(lump) % 4)

    out = src.with_name(src.stem + "_snow.bsp")
    out.write_bytes(header + payload)
    nav = src.with_suffix(".nav")
    if nav.exists():  # botlar uchun
        shutil.copy(nav, out.with_suffix(".nav"))
    if missing:
        print("Topilmagan teksturalar:", ", ".join(missing))
    print("Tayyor:", out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])