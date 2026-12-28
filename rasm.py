import random
import struct

W, H = 400, 300

# 1) Piksellar: pixels[y][x] = (R, G, B)
pixels = [[(15, 20, 50) for x in range(W)] for y in range(H)]   # tungi osmon

# 2) Qorli yer
for y in range(220, H):
    for x in range(W):
        pixels[y][x] = (235, 240, 255)

# 3) Yog'ayotgan qor
for _ in range(300):
    x, y = random.randrange(W), random.randrange(220)
    pixels[y][x] = (255, 255, 255)

# 4) BMP fayl yozish
padding = (4 - W * 3 % 4) % 4                 # har qator 4 ga bo'linishi kerak
size = 54 + (W * 3 + padding) * H

with open("rasm.bmp", "wb") as f:
    f.write(b"BM" + struct.pack("<IHHI", size, 0, 0, 54))
    f.write(struct.pack("<IiiHHIIiiII", 40, W, H, 1, 24, 0, 0, 0, 0, 0, 0))
    for row in reversed(pixels):              # BMP pastdan tepaga yoziladi
        for r, g, b in row:
            f.write(bytes((b, g, r)))         # tartib: BGR
        f.write(bytes(padding))

print("Tayyor: rasm.bmp")