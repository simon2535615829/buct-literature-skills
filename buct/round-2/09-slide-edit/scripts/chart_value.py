"""Edit a single numeric point of an embedded, single-level category chart."""
from decimal import Decimal, InvalidOperation
from io import BytesIO
from pathlib import PurePosixPath
import posixpath
import re
from zipfile import ZipFile
from lxml import etree as ET

C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
X = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def number(value):
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"Expected a numeric chart value, found {value!r}") from exc
    if not result.is_finite():
        raise ValueError("Expected a finite chart value")
    return result


def cell_for(formula, index):
    sheet, sep, cells = formula.rpartition("!")
    match = re.fullmatch(r"\$?([A-Z]+)\$?([1-9]\d*)(?::\$?([A-Z]+)\$?([1-9]\d*))?", cells)
    if not sep or not match or "[" in sheet:
        raise ValueError(f"Unsupported chart reference: {formula}")
    col, row, endcol, endrow = match.groups()
    endcol, endrow = endcol or col, int(endrow or row)
    row = int(row)
    def colnum(s):
        n = 0
        for ch in s:
            n = 26*n + ord(ch)-64
        return n
    if col == endcol and 0 <= index <= endrow-row:
        address = col + str(row+index)
    elif row == endrow and 0 <= index <= colnum(endcol)-colnum(col):
        n = colnum(col) + index
        result = ""
        while n:
            n, digit = divmod(n-1, 26)
            result = chr(65+digit) + result
        address = result + str(row)
    else:
        raise ValueError("Expected one contiguous row or column of chart values")
    if sheet.startswith("'") and sheet.endswith("'"):
        sheet = sheet[1:-1].replace("''","'")
    return sheet, address


def chart_value(chart, change, replace=False):
    found = []
    addresses = []
    for series in chart._chartSpace.iter(C+"ser"):
        name = series.findtext("./"+C+"tx/"+C+"strRef/"+C+"strCache/"+C+"pt/"+C+"v") or series.findtext("./"+C+"tx/"+C+"v")
        cats = series.find(C+"cat")
        vals = series.find("./"+C+"val/"+C+"numRef")
        if cats is None or vals is None or cats.find(C+"multiLvlStrRef") is not None:
            raise ValueError("Requires a single-level category chart with linked numeric values")
        labels = {p.get("idx"):p.findtext(C+"v") for p in cats.iter(C+"pt")}
        formula = vals.findtext(C+"f")
        for p in vals.findall("./"+C+"numCache/"+C+"pt"):
            idx = p.get("idx")
            address = cell_for(formula, int(idx))
            addresses.append(address)
            value = p.find(C+"v")
            if (name == change.get("series",name) and labels.get(idx) == change.get("category",labels.get(idx))
                    and value is not None and number(value.text) == number(change["from"])):
                found.append((value,address))
    if len(found) != 1:
        raise ValueError("Expected one chart point matching series, category and previous value")
    value, (sheet, address) = found[0]
    if addresses.count((sheet,address)) != 1:
        raise ValueError("Point shares its workbook cell with another plotted value")
    book = chart.part.chart_workbook.xlsx_part
    if book is None:
        raise ValueError("Chart has no embedded workbook")
    with ZipFile(BytesIO(book.blob)) as z:
        workbook = ET.fromstring(z.read("xl/workbook.xml"))
        target_sheet = next(s for s in workbook.iter(X+"sheet") if s.get("name")==sheet)
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rel = next(r for r in rels if r.get("Id")==target_sheet.get(R+"id"))
        path = posixpath.normpath(posixpath.join("xl",rel.get("Target"))).lstrip("/")
        ws = ET.fromstring(z.read(path))
        cell = ws.find(".//"+X+"c[@r='"+address+"']")
        if cell is None or cell.get("t","n") != "n" or cell.find(X+"f") is not None:
            raise ValueError("Target must be an existing numeric constant in the embedded workbook")
        raw = cell.find(X+"v")
        if raw is None or number(raw.text) != number(value.text):
            raise ValueError("Embedded workbook and chart cache disagree")
        if replace:
            result = str(number(change["to"]))
            raw.text = result
            stream = BytesIO()
            with ZipFile(stream,"w") as dest:
                for entry in z.infolist():
                    dest.writestr(entry,ET.tostring(ws,encoding="UTF-8") if entry.filename==path else z.read(entry))
            book.blob = stream.getvalue()
            value.text = result
    return {"sheet":sheet, "cell":address, "value":value.text}
