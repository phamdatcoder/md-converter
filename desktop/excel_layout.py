"""Read spreadsheet cells without flattening merged ranges or sheet geometry.

HTML tables inside Markdown carry spans and alignment. No source is saved,
no formulas are evaluated, and neither fills nor dark/neutral text colors are
copied. SSF formats stored values using Excel number-format codes.
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from html import escape
from pathlib import Path
import re


@dataclass
class Cell:
    value: object = None
    font: dict = field(default_factory=dict)
    runs: list | None = None
    number_format: str = "General"
    align: str | None = None
    vertical: str = "bottom"
    indent: int = 0
    borders: dict = field(default_factory=dict)
    formula: bool = False


@dataclass
class Sheet:
    name: str
    cells: dict = field(default_factory=dict)
    merges: list = field(default_factory=list)
    widths: dict = field(default_factory=dict)
    heights: dict = field(default_factory=dict)
    tables: list = field(default_factory=list)
    default_width: float = 64
    default_height: float = 15
    hidden: bool = False
    uncached_formulas: bool = False
    warnings: set = field(default_factory=set)


def accent_color(rgb: str | None) -> str | None:
    """Retain chromatic accents, excluding black, gray, white and near-black."""
    if not rgb or not re.fullmatch(r"#[0-9A-Fa-f]{6}", rgb):
        return None
    channels = [int(rgb[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    _, saturation, value = colorsys.rgb_to_hsv(*channels)
    return rgb.upper() if saturation >= .35 and value >= .5 else None


def _font_html(text: str, font: dict) -> str:
    text = escape(text, quote=False).replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>")
    for key, tag in [("b", "strong"), ("i", "em"), ("u", "u"), ("strike", "del")]:
        if font.get(key):
            text = f"<{tag}>" + text + f"</{tag}>"
    if font.get("vertAlign") in {"superscript", "subscript"}:
        tag = "sup" if font["vertAlign"] == "superscript" else "sub"
        text = f"<{tag}>" + text + f"</{tag}>"
    styles = []
    color = accent_color(font.get("color"))
    if color:
        styles.append("color: " + color)
    size = font.get("sz")
    if size and size != 11 and 0 < size <= 409:
        styles.append(f"font-size: {size:g}pt")
    return '<span style="' + "; ".join(styles) + '">' + text + "</span>" if styles else text


class ValueFormatter:
    def __init__(self, date1904=False):
        from ssf import SSF
        from openpyxl.utils.datetime import CALENDAR_MAC_1904, CALENDAR_WINDOWS_1900

        self.formatter = SSF(date1904=date1904, locale="en-US", errors="raise",
                             color_pre="\x01{rgb}\x02", color_post="\x03")
        self.epoch = CALENDAR_MAC_1904 if date1904 else CALENDAR_WINDOWS_1900

    def text(self, cell: Cell, warnings: set) -> tuple[str, str | None]:
        value = cell.value
        if value is None:
            return "", None
        if cell.formula:
            return str(value), None
        from openpyxl.utils.datetime import to_excel

        if isinstance(value, (datetime, date, time, timedelta)):
            value = to_excel(value, self.epoch)
        try:
            text = self.formatter.format(cell.number_format or "General", value)
            match = re.fullmatch(r"\x01([0-9A-Fa-f]{6})\x02(.*)\x03", text, re.S)
            return (match[2], "#" + match[1]) if match else (text, None)
        except (ValueError, TypeError, OverflowError, IndexError, KeyError, ZeroDivisionError):
            # Unsupported custom codes must never turn a source value into an empty cell.
            warnings.add("Một số định dạng số tùy chỉnh chưa được hỗ trợ; các ô đó giữ giá trị gốc.")
            return str(cell.value), None


def _cell_html(cell: Cell, formatter: ValueFormatter, warnings: set) -> str:
    if cell.runs is not None:
        return "".join(_font_html(text, dict(cell.font, **font)) for text, font in cell.runs)
    text, color = formatter.text(cell, warnings)
    font = dict(cell.font)
    if color:
        font["color"] = color
    return _font_html(text, font) if text else ""


def _render_sheet(sheet: Sheet, formatter: ValueFormatter) -> str:
    # Keep A1 as the origin: leading/internal blanks are part of the sheet layout.
    points = list(sheet.cells)
    points.extend((bottom, right) for _, _, bottom, right in sheet.merges)
    points.extend((bottom, right) for _, _, bottom, right, _ in sheet.tables)
    heading = "## " + re.sub(r"([\\`*_\[\]])", r"\\\1", escape(sheet.name, quote=False))
    if not points:
        return heading + "\n\n> Sheet trống."
    height, width = max(r for r, _ in points), max(c for _, c in points)
    anchors, covered = {}, set()
    for top, left, bottom, right in sheet.merges:
        anchors[(top, left)] = (bottom - top + 1, right - left + 1)
        covered.update((r, c) for r in range(top, bottom + 1) for c in range(left, right + 1)
                       if (r, c) != (top, left))
    warnings = set(sheet.warnings)
    table_width = sum(sheet.widths.get(c, sheet.default_width) for c in range(1, width + 1))
    lines = [f'<table style="border-collapse: collapse; table-layout: fixed; width: {table_width:g}px; font-size: 11pt;">', "<colgroup>"]
    lines.extend(f'<col style="width: {sheet.widths.get(c, sheet.default_width):g}px;">' for c in range(1, width + 1))
    lines.append("</colgroup>")
    for r in range(1, height + 1):
        row_style = f' style="height: {sheet.heights.get(r, sheet.default_height):g}pt;"'
        lines.append("<tr" + row_style + ">")
        for c in range(1, width + 1):
            if (r, c) in covered:
                continue
            cell = sheet.cells.get((r, c), Cell())
            rowspan, colspan = anchors.get((r, c), (1, 1))
            attrs = []
            if rowspan > 1:
                attrs.append(f'rowspan="{rowspan}"')
            if colspan > 1:
                attrs.append(f'colspan="{colspan}"')
            tables = [t for t in sheet.tables if t[0] <= r <= t[2] and t[1] <= c <= t[3]]
            header = any(t[4] and r == t[0] for t in tables)
            tag = "th" if header else "td"
            if header:
                attrs.append('scope="col"')
            align = cell.align
            if not align:
                align = "center" if isinstance(cell.value, bool) else "right" if isinstance(cell.value, (int, float, date, time, timedelta)) else "left"
            styles = ["white-space: pre-wrap", "vertical-align: " + cell.vertical, "text-align: " + align]
            if header:
                styles.append("font-weight: normal")
            if cell.indent:
                styles.append(f"padding-left: {cell.indent}em")
            if tables:
                styles.append("border: 1px solid")
            for side, border in cell.borders.items():
                if border:
                    thickness = 3 if border in {"thick", "double"} else 2 if border.startswith("medium") else 1
                    pattern = "double" if border == "double" else "dotted" if border in {"dotted", "hair"} else "dashed" if "dash" in border.lower() else "solid"
                    styles.append(f"border-{side}: {thickness}px {pattern}")
            attrs.append('style="' + "; ".join(styles) + ';"')
            lines.append("<" + tag + " " + " ".join(attrs) + ">" + _cell_html(cell, formatter, warnings) + "</" + tag + ">")
        lines.append("</tr>")
    lines.append("</table>")
    notes = []
    if sheet.hidden:
        notes.append("> Sheet này được ẩn trong file Excel gốc; nội dung vẫn được giữ ở đây.")
    if sheet.uncached_formulas:
        notes.append("> Một số công thức chưa có kết quả được lưu trong Excel; giữ nguyên công thức trong ô tương ứng.")
    notes.extend("> " + warning for warning in sorted(warnings))
    return heading + "\n\n" + "\n\n".join(notes + ["\n".join(lines)])


def _xlsx_theme(book) -> list:
    from defusedxml.ElementTree import fromstring

    if not book.loaded_theme:
        return []
    ns = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    scheme = fromstring(book.loaded_theme).find(".//" + ns + "clrScheme")
    if scheme is None:
        return []
    colors = {}
    for entry in scheme:
        color = next(iter(entry), None)
        if color is not None:
            colors[entry.tag.split("}")[-1]] = color.get("val") if color.tag == ns + "srgbClr" else color.get("lastClr")
    return [colors.get(name) for name in ("lt1", "dk1", "lt2", "dk2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink", "folHlink")]


def _xlsx_color(color, theme) -> str | None:
    from openpyxl.styles.colors import COLOR_INDEX

    if color is None:
        return None
    raw = None
    if color.type == "rgb":
        raw = color.rgb[-6:]
    elif color.type == "indexed" and 0 <= color.indexed < len(COLOR_INDEX):
        raw = COLOR_INDEX[color.indexed][-6:]
    elif color.type == "theme" and 0 <= color.theme < len(theme):
        raw = theme[color.theme]
    if not raw or not re.fullmatch(r"[0-9a-fA-F]{6}", raw):
        return None
    channels = [int(raw[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    if color.tint:
        hue, luminance, saturation = colorsys.rgb_to_hls(*channels)
        luminance = luminance * (1 + color.tint) if color.tint < 0 else luminance * (1 - color.tint) + color.tint
        channels = colorsys.hls_to_rgb(hue, luminance, saturation)
    return "#" + "".join(f"{round(channel * 255):02X}" for channel in channels)


def _xlsx_font(font, theme) -> dict:
    result = {key: getattr(font, key) for key in ("b", "i", "strike", "u", "sz", "vertAlign") if getattr(font, key) is not None}
    if font.color is not None:
        # Explicit black/auto overrides an inherited accent even when filtered later.
        result["color"] = _xlsx_color(font.color, theme)
    return result


def _conditional_fonts(original, sheet: Sheet, theme):
    """Apply simple cell-value/comparison rules using stored values, never eval."""
    from openpyxl.formula.translate import Translator, TranslatorError
    from openpyxl.utils.cell import coordinate_to_tuple, get_column_letter

    def operand(expression, origin, target):
        expression = Translator("=" + expression.lstrip("="), origin=origin).translate_formula(target)[1:].strip()
        if re.fullmatch(r"\$?[A-Za-z]{1,3}\$?\d+", expression):
            cell = sheet.cells.get(coordinate_to_tuple(expression.replace("$", "")))
            if cell is not None and cell.formula:
                raise ValueError("Uncached formula")
            return cell.value if cell is not None else None
        if re.fullmatch(r'"(?:[^"]|"")*"', expression):
            return expression[1:-1].replace('""', '"')
        return float(expression)

    def compare(left, right, operator):
        if isinstance(left, str) and isinstance(right, str):
            left, right = left.casefold(), right.casefold()
        return {"equal": lambda: left == right, "notEqual": lambda: left != right,
                "greaterThan": lambda: left > right, "lessThan": lambda: left < right,
                "greaterThanOrEqual": lambda: left >= right, "lessThanOrEqual": lambda: left <= right}[operator]()

    entries = []
    for formatting in original.conditional_formatting:
        ranges = sorted(formatting.sqref.ranges, key=lambda bounds: (bounds.min_row, bounds.min_col))
        if not ranges:
            continue
        origin = f"{get_column_letter(ranges[0].min_col)}{ranges[0].min_row}"
        entries.extend((rule, ranges, origin) for rule in original.conditional_formatting[formatting])
    if not entries:
        return
    for (r, c), cell in sheet.cells.items():
        applicable = [(rule, origin) for rule, ranges, origin in entries
                      if any(bounds.min_row <= r <= bounds.max_row and bounds.min_col <= c <= bounds.max_col for bounds in ranges)]
        # Higher-priority rules win per font property; lower-priority rules can
        # still supply a different property unless stopIfTrue was specified.
        updates = {}
        for rule, origin in sorted(applicable, key=lambda item: item[0].priority):
            try:
                target = f"{get_column_letter(c)}{r}"
                if cell.formula:
                    raise ValueError("Uncached formula")
                if rule.type == "cellIs":
                    values = [operand(value, origin, target) for value in rule.formula]
                    if rule.operator in {"between", "notBetween"}:
                        matched = values[0] <= cell.value <= values[1]
                        if rule.operator == "notBetween":
                            matched = not matched
                    else:
                        matched = compare(cell.value, values[0], rule.operator)
                elif rule.type == "expression":
                    expression = rule.formula[0].lstrip("=")
                    match = re.fullmatch(r'\s*(\$?[A-Za-z]{1,3}\$?\d+)\s*(<>|<=|>=|=|<|>)\s*(.+?)\s*', expression)
                    if not match:
                        raise ValueError("Unsupported expression")
                    left, operator, right = match.groups()
                    matched = compare(operand(left, origin, target), operand(right, origin, target),
                                      {"=": "equal", "<>": "notEqual", "<": "lessThan", ">": "greaterThan", "<=": "lessThanOrEqual", ">=": "greaterThanOrEqual"}[operator])
                else:
                    if rule.dxf is not None and rule.dxf.font is not None:
                        raise ValueError("Unsupported font rule")
                    continue
                if matched:
                    if rule.dxf is not None and rule.dxf.font is not None:
                        for key, value in _xlsx_font(rule.dxf.font, theme).items():
                            updates.setdefault(key, value)
                    if rule.stopIfTrue:
                        break
            except (ValueError, TypeError, IndexError, KeyError, TranslatorError):
                if rule.dxf is not None and rule.dxf.font is not None:
                    sheet.warnings.add("Một số quy tắc định dạng có điều kiện phức tạp chưa được áp dụng; giữ định dạng chữ trực tiếp của ô.")
        cell.font.update(updates)


def convert_xlsx(source: Path) -> str:
    from openpyxl import load_workbook
    from openpyxl.cell.rich_text import CellRichText, TextBlock
    from openpyxl.utils.cell import range_boundaries

    book = load_workbook(source, data_only=False, rich_text=True)
    cached = None
    try:
        cached = load_workbook(source, data_only=True, rich_text=True)
        formatter = ValueFormatter(book.epoch.year == 1904)
        theme = _xlsx_theme(book)
        sections = []
        for original in book:
            sheet = Sheet(original.title, hidden=original.sheet_state != "visible")
            sheet.default_width = (original.sheet_format.defaultColWidth or 8.43) * 7 + 5
            sheet.default_height = original.sheet_format.defaultRowHeight or 15
            for dimension in original.column_dimensions.values():
                if dimension.width:
                    for c in range(dimension.min or 1, (dimension.max or dimension.min or 1) + 1):
                        sheet.widths[c] = dimension.width * 7 + 5
            sheet.heights = {r: dim.height for r, dim in original.row_dimensions.items() if dim.height}
            for bounds in original.merged_cells.ranges:
                sheet.merges.append((bounds.min_row, bounds.min_col, bounds.max_row, bounds.max_col))
            for table in original.tables.values():
                left, top, right, bottom = range_boundaries(table.ref)
                sheet.tables.append((top, left, bottom, right, table.headerRowCount != 0))
            # Sparse cells avoid iterating a million empty rows left by formatting.
            for item in list(original._cells.values()):
                borders = {side: getattr(item.border, side).style for side in ("left", "right", "top", "bottom") if getattr(item.border, side) is not None}
                if item.value is None and not any(borders.values()):
                    continue
                value, formula = item.value, item.data_type == "f"
                if formula:
                    saved = cached[original.title].cell(item.row, item.column).value
                    if saved is not None:
                        value, formula = saved, False
                    else:
                        value = getattr(value, "text", value)
                        sheet.uncached_formulas = True
                alignment = item.alignment
                align = {"left": "left", "right": "right", "center": "center", "centerContinuous": "center", "justify": "justify", "distributed": "justify"}.get(alignment.horizontal)
                vertical = {"top": "top", "center": "middle", "bottom": "bottom"}.get(alignment.vertical, "bottom")
                cell = Cell(value, _xlsx_font(item.font, theme), number_format=item.number_format,
                            align=align, vertical=vertical, indent=int(alignment.indent or 0), borders=borders, formula=formula)
                if isinstance(value, CellRichText):
                    cell.runs = [(part.text, _xlsx_font(part.font, theme)) if isinstance(part, TextBlock) else (str(part), {}) for part in value]
                sheet.cells[(item.row, item.column)] = cell
            _conditional_fonts(original, sheet, theme)
            sections.append(_render_sheet(sheet, formatter))
        return "\n\n".join(sections)
    finally:
        book.close()
        if cached is not None:
            cached.close()


def convert_xls(source: Path) -> str:
    import xlrd

    book = xlrd.open_workbook(source, formatting_info=True)
    try:
        formatter = ValueFormatter(bool(book.datemode))
        sections = []
        for original in book.sheets():
            sheet = Sheet(original.name, hidden=bool(original.visibility))
            sheet.default_height = original.default_row_height / 20 or 15
            default = original.standardwidth or (original.defcolwidth or 8.43) * 256
            sheet.default_width = default / 256 * 7 + 5
            sheet.widths = {c + 1: dim.width / 256 * 7 + 5 for c, dim in original.colinfo_map.items()}
            sheet.heights = {r + 1: dim.height / 20 for r, dim in original.rowinfo_map.items() if dim.height and not dim.has_default_height}
            sheet.merges = [(top + 1, left + 1, bottom, right) for top, bottom, left, right in original.merged_cells]

            def font_info(index):
                font = book.font_list[index]
                rgb = book.colour_map.get(font.colour_index)
                return {"b": font.bold, "i": font.italic, "strike": font.struck_out, "u": font.underlined,
                        "sz": font.height / 20, "color": "#" + "".join(f"{c:02X}" for c in rgb) if rgb else None}

            for r in range(original.nrows):
                for c in range(original.row_len(r)):
                    item = original.cell(r, c)
                    xf = book.xf_list[item.xf_index]
                    names = {1: "thin", 2: "medium", 3: "dashed", 4: "dotted", 5: "thick", 6: "double", 7: "hair", 8: "mediumDashed", 9: "dashDot", 10: "mediumDashDot", 11: "dashDotDot", 12: "mediumDashDotDot", 13: "slantDashDot"}
                    borders = {side: names.get(getattr(xf.border, side + "_line_style")) for side in ("left", "right", "top", "bottom")}
                    if item.ctype in {xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK} and not any(borders.values()):
                        continue
                    value = item.value
                    if item.ctype == xlrd.XL_CELL_BOOLEAN:
                        value = bool(value)
                    elif item.ctype == xlrd.XL_CELL_ERROR:
                        value = xlrd.error_text_from_code.get(value, "#ERROR!")
                    elif item.ctype in {xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK}:
                        value = None
                    cell = Cell(value, font_info(xf.font_index), number_format=book.format_map[xf.format_key].format_str,
                                align={1: "left", 2: "center", 3: "right", 5: "justify", 6: "center", 7: "justify"}.get(xf.alignment.hor_align),
                                vertical={0: "top", 1: "middle", 2: "bottom"}.get(xf.alignment.vert_align, "bottom"),
                                indent=xf.alignment.indent_level, borders=borders)
                    runs = original.rich_text_runlist_map.get((r, c))
                    if runs:
                        stops = list(runs) + [(len(value), 0)]
                        cell.runs = []
                        if stops[0][0]:
                            cell.runs.append((value[:stops[0][0]], {}))
                        cell.runs.extend((value[start:end], font_info(font)) for (start, font), (end, _) in zip(stops, stops[1:]))
                    sheet.cells[(r + 1, c + 1)] = cell
            sections.append(_render_sheet(sheet, formatter))
        return "\n\n".join(sections)
    finally:
        book.release_resources()
