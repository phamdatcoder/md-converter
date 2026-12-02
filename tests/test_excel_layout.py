import importlib.util
from pathlib import Path
import tempfile
import unittest


@unittest.skipUnless(importlib.util.find_spec("ssf") and importlib.util.find_spec("openpyxl"), "Requires Excel dependencies")
class ExcelLayoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def sample(self):
        from desktop.smoke import excel_layout_sample
        return excel_layout_sample(self.root / "Báo cáo.xlsx")

    def parse(self, path):
        from bs4 import BeautifulSoup
        from desktop.excel_layout import convert_xlsx
        before = path.read_bytes()
        text = convert_xlsx(path)
        self.assertEqual(path.read_bytes(), before)
        return text, BeautifulSoup(text, "html.parser")

    def test_grid_spans_and_two_tables_stay_at_their_original_coordinates(self):
        text, html = self.parse(self.sample())
        table = html.find("table")
        rows = table.find_all("tr", recursive=False)
        self.assertEqual(len(rows), 9)
        self.assertEqual(len(table.select("colgroup col")), 7)
        self.assertEqual([cell.get_text() for cell in rows[0].find_all("td", recursive=False)], [""] * 7)
        title = rows[1].find_all("td", recursive=False)[1]
        self.assertEqual(title["colspan"], "4")
        self.assertEqual(title.get_text(), "BÁO CÁO ĐƠN HÀNG")
        self.assertIn("text-align: center", title["style"])
        self.assertIn("font-size: 18pt", str(title))
        self.assertEqual(rows[4].find("td")["rowspan"], "2")
        self.assertEqual(len(rows[5].find_all(["td", "th"], recursive=False)), 6)
        self.assertEqual([cell.get_text() for cell in rows[3].find_all("th")], ["Mặt hàng", "Tỷ lệ", "Đơn giá", "Trạng thái", "Ngày"])
        self.assertIn("height: 36pt", rows[4]["style"])
        self.assertIn("width: 215px", str(table.select("colgroup col")[1]))
        self.assertEqual(rows[4].select("td")[1].decode_contents(), "Sản phẩm<br/>Dòng hai")
        self.assertEqual(rows[5].select("td")[0].get_text(), "<literal> & dữ liệu")
        self.assertNotIn("background", text)
        self.assertNotIn("1000", text)

    def test_accents_strike_and_run_overrides_do_not_leak_to_other_text(self):
        text, html = self.parse(self.sample())
        self.assertIsNotNone(html.find("del", string="1,234.50"))
        self.assertIsNotNone(html.find("span", style="color: #FF0000"))
        blue = html.find("span", style="color: #0000FF")
        self.assertEqual(blue.get_text(), "Xanh")
        self.assertIsNone(blue.find("del"))
        self.assertIsNone(blue.find("strong"))
        self.assertIsNotNone(html.find("del", string="Đỏ "))
        for color in ["#000000", "#777777"]:
            self.assertNotIn("color: " + color, text)
        self.assertIn("Chữ xám", html.get_text())

    def test_dates_percent_leading_zeros_and_cached_or_uncached_formulas(self):
        text, html = self.parse(self.sample())
        for value in ["12.50%", "00042", "03/12/2026", "1,234.50", "=D5+1"]:
            self.assertIn(value, html.get_text())
        self.assertNotIn("=SUM(D5,0)", text)
        self.assertIn("chưa có kết quả", text)

    def test_hidden_and_empty_sheets_remain_in_workbook_order(self):
        text, _ = self.parse(self.sample())
        self.assertLess(text.index("## Đơn hàng"), text.index("## Ẩn"))
        self.assertLess(text.index("## Ẩn"), text.index("## Trống"))
        self.assertIn("Nội dung sheet ẩn", text)
        self.assertIn("Sheet trống", text)

    def test_hls_theme_tint_neutrals_and_near_black_filter(self):
        from openpyxl.styles import Color
        from desktop.excel_layout import accent_color, _xlsx_color
        self.assertEqual(_xlsx_color(Color(theme=0, tint=.5), ["FF0000"]), "#FF8080")
        for color in ["#000000", "#FFFFFF", "#777777", "#333333", "#1F2937", "#101040"]:
            self.assertIsNone(accent_color(color))
        for color in ["#FF0000", "#0000FF", "#008000", "#00B050"]:
            self.assertEqual(accent_color(color), color)

    def test_1904_dates_duration_and_number_format_color(self):
        from datetime import datetime, timedelta
        from openpyxl import Workbook
        from openpyxl.utils.datetime import CALENDAR_MAC_1904
        book = Workbook()
        book.epoch = CALENDAR_MAC_1904
        sheet = book.active
        sheet["A1"] = datetime(2026, 12, 3)
        sheet["A1"].number_format = "dd/mm/yyyy"
        sheet["B1"] = timedelta(hours=27, minutes=30)
        sheet["B1"].number_format = "[h]:mm"
        sheet["C1"] = -12.5
        sheet["C1"].number_format = "0.00;[Red](0.00)"
        path = self.root / "dates.xlsx"
        book.save(path)
        book.close()
        _, html = self.parse(path)
        self.assertIn("03/12/2026", html.get_text())
        self.assertIn("27:30", html.get_text())
        red = html.find("span", style="color: #FF0000")
        self.assertEqual(red.get_text(), "(12.50)")

    def test_unsupported_number_format_retains_value_with_explanation(self):
        from desktop.excel_layout import Cell, ValueFormatter
        warnings = set()
        text, _ = ValueFormatter().text(Cell(123, number_format='"unterminated'), warnings)
        self.assertEqual(text, "123")
        self.assertTrue(warnings)

    def test_conditional_font_comparisons_references_and_rule_priority(self):
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill
        from openpyxl.formatting.rule import CellIsRule, FormulaRule
        book = Workbook()
        sheet = book.active
        for row in [[-1, "Đỏ"], [2, "Xanh"], [3, "Dừng"]]:
            sheet.append(row)
        sheet.conditional_formatting.add("A1:A3", CellIsRule(operator="lessThan", formula=["0"], font=Font(color="FF0000", strike=True)))
        sheet.conditional_formatting.add("B1:B3", FormulaRule(formula=["$A1>0"], font=Font(color="0000FF")))
        sheet.conditional_formatting.add("B1:B3", FormulaRule(formula=['$B1="Dừng"'], font=Font(strike=True), fill=PatternFill("solid", fgColor="000000")))
        path = self.root / "conditional.xlsx"
        book.save(path)
        book.close()
        text, html = self.parse(path)
        self.assertIsNotNone(html.find("del", string="-1"))
        self.assertIsNotNone(html.find("span", style="color: #FF0000"))
        self.assertEqual(html.find("span", style="color: #0000FF").get_text(), "Xanh")
        self.assertIsNotNone(html.find("del", string="Dừng"))
        self.assertNotIn("background", text)

    @unittest.skipUnless(importlib.util.find_spec("xlwt"), "Requires XLS fixture writer on build machines")
    def test_legacy_xls_keeps_merges_borders_rich_text_and_formats(self):
        import xlwt
        from datetime import datetime
        from bs4 import BeautifulSoup
        from desktop.excel_layout import convert_xls
        book = xlwt.Workbook()
        sheet = book.add_sheet("Bảng cũ")
        red = xlwt.easyxf("font: colour red, struck_out on; align: horiz center; borders: left thin, right thin, top thin, bottom thin;")
        sheet.write_merge(0, 0, 0, 2, "Tiêu đề", red)
        sheet.write_merge(2, 3, 0, 0, "Nhóm", red)
        sheet.write(2, 1, 1234.5, xlwt.easyxf(num_format_str="#,##0.00"))
        sheet.write(3, 1, .125, xlwt.easyxf(num_format_str="0.0%"))
        sheet.write(2, 2, datetime(2026, 12, 3), xlwt.easyxf(num_format_str="dd/mm/yyyy"))
        blue = xlwt.Font()
        blue.colour_index = 12
        blue.struck_out = True
        sheet.write_rich_text(4, 0, ["Chữ ", ("xanh", blue)])
        sheet.col(0).width = 24 * 256
        book.add_sheet("Trống")
        path = self.root / "legacy.xls"
        book.save(path)
        before = path.read_bytes()
        result = convert_xls(path)
        self.assertEqual(path.read_bytes(), before)
        html = BeautifulSoup(result, "html.parser")
        self.assertEqual(html.find("td", colspan="3").get_text(), "Tiêu đề")
        self.assertEqual(html.find("td", rowspan="2").get_text(), "Nhóm")
        self.assertIsNotNone(html.find("del", string="xanh"))
        self.assertIn("color: #0000FF", result)
        self.assertIn("border-left: 1px solid", result)
        for value in ["1,234.50", "12.5%", "03/12/2026", "## Trống"]:
            self.assertIn(value, result)


if __name__ == "__main__":
    unittest.main()
