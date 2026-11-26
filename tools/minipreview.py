import sys; sys.path.insert(0, '.')
from cakeya import vnfont as f
from PIL import Image
import statistics
chars = f.VI_CHARSET + f.BASIC_CHARSET
print([c for c in chars if not f.supported(c, True)])
print(statistics.mean(f.advance(c, True) for c in f.VI_LOWER_FULL), max(f.advance(c, True) for c in chars))
cols = 32
rows = (len(chars) + cols - 1) // cols
im = Image.new('L', (cols * 9, rows * 9), 150)
for i, c in enumerate(chars):
    r = f.render(c, True)
    for y in range(8):
        for x in range(8):
            im.putpixel(((i % cols) * 9 + x, (i // cols) * 9 + y), 0 if r[y] & (0x80 >> x) else 235)
im.resize((im.width * 4, im.height * 4), Image.NEAREST).save('work/mini.png')
