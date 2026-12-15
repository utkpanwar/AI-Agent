import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from src.csv_loader import issues_from_table

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def _col_index(col_letters: str) -> int:
    index = 0
    for ch in col_letters:
        index = index * 26 + (ord(ch.upper()) - 64)
    return index - 1


def _read_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    shared: list[str] = []
    data = zf.read("xl/sharedStrings.xml")
    root = ET.fromstring(data)
    for si in root.findall(".//m:si", NS):
        direct = si.find("m:t", NS)
        if direct is not None:
            shared.append(direct.text or "")
            continue
        parts = [node.text or "" for node in si.findall(".//m:t", NS)]
        shared.append("".join(parts))
    return shared


def read_xlsx_rows(path: Path) -> list[list[str]]:
    with zipfile.ZipFile(path, "r") as zf:
        shared = _read_shared_strings(zf)
        sheet = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
        table: list[list[str]] = []
        for row in sheet.findall(".//m:sheetData/m:row", NS):
            cells: dict[int, str] = {}
            for cell in row.findall("m:c", NS):
                ref = cell.get("r", "")
                letters = "".join(ch for ch in ref if ch.isalpha())
                if not letters:
                    continue
                col_i = _col_index(letters)
                value_node = cell.find("m:v", NS)
                if value_node is None or value_node.text is None:
                    continue
                if cell.get("t") == "s":
                    cells[col_i] = shared[int(value_node.text)]
                else:
                    text = value_node.text
                    if text.endswith(".0") and text.replace(".0", "").isdigit():
                        text = text[:-2]
                    cells[col_i] = text
            if not cells:
                continue
            max_i = max(cells)
            table.append([cells.get(i, "") for i in range(max_i + 1)])
    return table


def load_issues_from_xlsx(path: Path, config: dict):
    rows = read_xlsx_rows(path)
    if not rows:
        return []
    headers = [h.strip() for h in rows[0]]
    return issues_from_table(headers, rows[1:], config)