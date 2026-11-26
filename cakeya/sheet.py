"""Read / write the translation spreadsheet as CSV (Google Sheets import/export) or XLSX (pure stdlib)."""
import csv, io, os, re, zipfile
from xml.sax.saxutils import escape

COLUMNS = ["ID", "Type", "Mode", "Address", "Bytes", "Cells", "Max/line", "Japanese", "Vietnamese", "Notes"]


def read_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        return [row for row in csv.reader(f)]


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, lineterminator="\r\n").writerows(rows)


# ---------------------------------------------------------------- xlsx
def _col(n):
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def _sheet_xml(rows, widths, freeze=True):
    pane = ('<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/>' if freeze else "")
    sheet = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
             '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
             '<sheetViews><sheetView workbookViewId="0">%s</sheetView></sheetViews>' % pane,
             "<cols>" + "".join('<col min="%d" max="%d" width="%d" customWidth="1"/>' % (i + 1, i + 1, w)
                                for i, w in enumerate(widths)) + "</cols><sheetData>"]
    for r, row in enumerate(rows):
        cells = []
        for c, v in enumerate(row):
            if v is None or v == "":
                continue
            style = ' s="1"' if r == 0 else ' s="2"'
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                cells.append('<c r="%s%d"%s><v>%s</v></c>' % (_col(c), r + 1, style, v))
            else:
                cells.append('<c r="%s%d"%s t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
                             % (_col(c), r + 1, style, escape(str(v))))
        sheet.append('<row r="%d">%s</row>' % (r + 1, "".join(cells)))
    sheet.append("</sheetData></worksheet>")
    return "".join(sheet)


def write_xlsx(path, rows, widths=None, sheet_name="Script", extra_first=None):
    """rows -> the main sheet.  extra_first: optional list of (name, rows, widths) tabs placed before it."""
    widths = widths or [9, 8, 7, 9, 6, 6, 8, 48, 56, 30]
    sheets = list(extra_first or []) + [(sheet_name, rows, widths)]
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
              '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
              '<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
              '<fill><patternFill patternType="solid"><fgColor rgb="FFDDEBF7"/></patternFill></fill></fills>'
              '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
              '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
              '<cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
              '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
              '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf>'
              '</cellXfs></styleSheet>')
    n = len(sheets)
    wb = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
          + "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(nm), i + 1, i + 1)
                    for i, (nm, _, _) in enumerate(sheets)) + "</sheets></workbook>")
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    wbrels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
              + "".join('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>'
                        % (i + 1, i + 1) for i in range(n))
              + '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>' % (n + 1))
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
          + "".join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1) for i in range(n))
          + '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/></Types>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("xl/workbook.xml", wb)
        z.writestr("xl/_rels/workbook.xml.rels", wbrels)
        z.writestr("xl/styles.xml", styles)
        for i, (nm, rws, wd) in enumerate(sheets):
            z.writestr("xl/worksheets/sheet%d.xml" % (i + 1), _sheet_xml(rws, wd, freeze=(i == n - 1)))


def _text_of(node, ns):
    return "".join(t.text or "" for t in node.iter("{%s}t" % ns))


def read_xlsx(path):
    import xml.etree.ElementTree as ET
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            shared = [_text_of(si, ns) for si in root.findall("{%s}si" % ns)]
        names = sorted((n for n in z.namelist() if n.startswith("xl/worksheets/sheet")),
                       key=lambda n: int("".join(ch for ch in n if ch.isdigit()) or 0))
        root = None
        for name in names:
            cand = ET.fromstring(z.read(name))
            first = next(cand.iter("{%s}c" % ns), None)
            if first is not None:
                if first.get("t") == "s":
                    txt = shared[int(first.find("{%s}v" % ns).text)]
                else:
                    txt = _text_of(first, ns)
                if txt.strip() == "ID":
                    root = cand
                    break
        if root is None:
            root = ET.fromstring(z.read(names[0]))
    rows = []
    for row in root.iter("{%s}row" % ns):
        cells = {}
        for c in row.findall("{%s}c" % ns):
            ref = c.get("r")
            col = 0
            for ch in re.match(r"[A-Z]+", ref).group(0):
                col = col * 26 + ord(ch) - 64
            col -= 1
            t = c.get("t")
            if t == "s":
                v = shared[int(c.find("{%s}v" % ns).text)]
            elif t == "inlineStr":
                v = _text_of(c, ns)
            else:
                ve = c.find("{%s}v" % ns)
                v = ve.text if ve is not None and ve.text is not None else ""
            cells[col] = v
        n = max(cells) + 1 if cells else 0
        rows.append([cells.get(i, "") for i in range(n)])
    return rows


def read_table(path):
    ext = os.path.splitext(path)[1].lower()
    rows = read_xlsx(path) if ext in (".xlsx", ".xlsm") else read_csv(path)
    if not rows:
        return []
    head = [h.strip() for h in rows[0]]
    out = []
    for r in rows[1:]:
        r = list(r) + [""] * (len(head) - len(r))
        out.append({head[i]: r[i] for i in range(len(head))})
    return out


def write_table(path, rows):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".xlsx":
        from . import guide
        write_xlsx(path, rows, extra_first=[("Instructions", guide.ROWS, [26, 120])])
    else:
        write_csv(path, rows)
