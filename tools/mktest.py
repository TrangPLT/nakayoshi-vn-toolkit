"""Fill chosen sheet rows with test text:  python tools/mktest.py out.csv ID=text ..."""
import sys; sys.path.insert(0, '.')
from cakeya import sheet
out = sys.argv[1]
vi = dict(a.split('=', 1) for a in sys.argv[2:])
rows = sheet.read_csv('translation/script_vi.csv')
i = rows[0].index('Vietnamese')
for r in rows[1:]:
    if r[0] in vi:
        r[i] = vi[r[0]].replace('\\n', '\n')
sheet.write_csv(out, rows)
