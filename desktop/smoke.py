"""Run actual converters from source or inside the EXE without opening a window."""

import argparse
import json
import tempfile
import threading
import zipfile
from pathlib import Path

from .conversion import collect_jobs, run_batch


def excel_layout_sample(target: Path) -> Path:
    """A workbook with merged headings, two tables and independently styled sheets."""
    from datetime import datetime
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.table import Table, TableStyleInfo
    from openpyxl.cell.rich_text import CellRichText, TextBlock
    from openpyxl.cell.text import InlineFont

    book = Workbook()
    sheet = book.active
    sheet.title = "Đơn hàng"
    sheet.merge_cells("B2:E2")
    sheet["B2"] = "BÁO CÁO ĐƠN HÀNG"
    sheet["B2"].font = Font(b=True, sz=18, color="FF0000")
    sheet["B2"].alignment = Alignment(horizontal="center")
    sheet.merge_cells("A5:A6")
    sheet["A5"] = "Nhóm A"
    for address, value in {"B4": "Mặt hàng", "C4": "Tỷ lệ", "D4": "Đơn giá",
                           "B5": "Sản phẩm\nDòng hai", "C5": .125, "D5": 1234.5,
                           "B6": "<literal> & dữ liệu", "C6": 42, "D6": "=SUM(D5,0)",
                           "F4": "Trạng thái", "G4": "Ngày", "F6": "Chữ xám",
                           "G5": "Xác nhận", "G6": datetime(2026, 12, 3),
                           "A9": "Sau bảng", "B9": "=D5+1"}.items():
        sheet[address] = value
    sheet["C5"].number_format = "0.00%"
    sheet["C6"].number_format = "00000"
    sheet["D5"].number_format = sheet["D6"].number_format = "#,##0.00"
    sheet["D5"].font = Font(color="FF0000", strike=True)
    sheet["F5"] = CellRichText("Đỏ ", TextBlock(InlineFont(color="0000FF", strike=False, b=False), "Xanh"),
                               TextBlock(InlineFont(color="000000", strike=False), " Đen"))
    sheet["F5"].font = Font(color="FF0000", b=True, strike=True)
    sheet["F6"].font = Font(color="777777")
    sheet["G6"].number_format = "dd/mm/yyyy"
    sheet["Z1000"].fill = PatternFill("solid", fgColor="000000")
    for name, ref in [("Orders", "B4:D6"), ("Status", "F4:G6")]:
        table = Table(displayName=name, ref=ref)
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        sheet.add_table(table)
    sheet.column_dimensions["B"].width = 30
    sheet.column_dimensions["F"].width = 24
    sheet.row_dimensions[5].height = 36
    hidden = book.create_sheet("Ẩn")
    hidden["A1"] = "Nội dung sheet ẩn"
    hidden.sheet_state = "hidden"
    book.create_sheet("Trống")
    book.save(target)
    book.close()
    # Add a real saved formula result, as Excel would. Leave B9 uncached.
    from xml.etree import ElementTree as ET
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(target) as original:
        files = [(item, original.read(item)) for item in original.infolist()]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as output:
        for item, data in files:
            if item.filename == "xl/worksheets/sheet1.xml":
                root = ET.fromstring(data)
                root.find('.//s:c[@r="D6"]/s:v', ns).text = "1234.5"
                data = ET.tostring(root, encoding="utf-8")
            output.writestr(item, data)
    return target


def image_layout_pdf(target: Path) -> Path:
    """PDF with two unequal images side by side and another below the caption."""
    import zlib

    image = zlib.compress(bytes([200, 100, 40]) * 4)
    stream = (b"BT /F1 12 Tf 72 700 Td (Before figures.) Tj ET "
              b"q 100 0 0 100 72 500 cm /Im1 Do Q "
              b"q 200 0 0 130 300 470 cm /Im1 Do Q "
              b"BT /F1 12 Tf 72 440 Td (Caption between rows.) Tj ET "
              b"q 80 0 0 80 100 250 cm /Im1 Do Q "
              b"BT /F1 12 Tf 72 200 Td (After figures.) Tj ET")
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Count 1 /Kids [5 0 R] >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
               b"<< /Type /XObject /Subtype /Image /Width 2 /Height 2 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /FlateDecode /Length "
               + str(len(image)).encode() + b" >>\nstream\n" + image + b"\nendstream",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Resources << /Font << /F1 3 0 R >> /XObject << /Im1 4 0 R >> >> /Contents 6 0 R >>",
               f"<< /Length {len(stream)} >>\nstream\n".encode() + stream + b"\nendstream"]
    data, offsets = bytearray(b"%PDF-1.4\n"), [0]
    for number, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{number} 0 obj\n".encode() + obj + b"\nendobj\n")
    xref = len(data)
    data.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        data.extend(f"{offset:010d} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    target.write_bytes(data)
    return target


def linebreak_pdf(target: Path) -> Path:
    """Small real PDF with prose lines and a ruled table with a multiline cell."""
    streams=[
        b"BT /F1 12 Tf 72 740 Td (First line) Tj 0 -18 Td (Second line) Tj 0 -18 Td (Third line) Tj ET",
        b"72 500 300 160 re S 222 500 m 222 660 l S 72 580 m 372 580 l S "
        b"BT /F1 12 Tf 84 640 Td (Header 1) Tj ET "
        b"BT /F1 12 Tf 234 640 Td (Header 2) Tj ET "
        b"BT /F1 12 Tf 84 560 Td (Cell first) Tj 0 -18 Td (Cell second) Tj ET "
        b"BT /F1 12 Tf 234 560 Td (Other cell) Tj ET "
        b"BT /F1 12 Tf 72 470 Td (Below table) Tj ET",
    ]
    objects=[b"<< /Type /Catalog /Pages 2 0 R >>",b"",b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    children=[]
    for stream in streams:
        page_id=len(objects)+1;content_id=page_id+1
        children.append(f"{page_id} 0 R")
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>".encode())
        objects.append(f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"\nendstream")
    objects[1]=f"<< /Type /Pages /Count {len(children)} /Kids [{' '.join(children)}] >>".encode()
    data=bytearray(b"%PDF-1.4\n")
    offsets=[0]
    for number,obj in enumerate(objects,1):
        offsets.append(len(data));data.extend(f"{number} 0 obj\n".encode()+obj+b"\nendobj\n")
    xref=len(data)
    data.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:data.extend(f"{offset:010d} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    target.write_bytes(data)
    return target


def formatting_samples(root: Path, fixtures: Path) -> list[Path]:
    """Real files verifying rich text survives both source and frozen builds."""
    word=root/"Rich Word.docx"
    xml='''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:rPr><w:color w:val="FF0000"/><w:strike/></w:rPr><w:t>Định dạng</w:t></w:r></w:p></w:body></w:document>'''
    with zipfile.ZipFile(fixtures/"test.docx") as original,zipfile.ZipFile(word,"w") as target:
        for item in original.infolist():
            target.writestr(item,xml.encode() if item.filename=="word/document.xml" else original.read(item))
    html=root/"Rich HTML.html"
    html.write_text('<meta charset="utf-8"><p style="color:red;text-decoration:line-through">Định dạng</p>',encoding="utf-8")
    from openpyxl import Workbook
    from openpyxl.styles import Font
    book=Workbook();book.active["A1"]="Định dạng";book.active["A1"].font=Font(color="FF0000",strike=True)
    excel=root/"Rich Excel.xlsx";book.save(excel);book.close()
    from pptx import Presentation
    from pptx.util import Inches
    from pptx.dml.color import RGBColor
    deck=Presentation();slide=deck.slides.add_slide(deck.slide_layouts[6])
    run=slide.shapes.add_textbox(Inches(1),Inches(1),Inches(4),Inches(2)).text_frame.paragraphs[0].add_run()
    run.text="Định dạng";run.font.color.rgb=RGBColor(255,0,0);run._r.get_or_add_rPr().set("strike","sngStrike")
    slides=root/"Rich PowerPoint.pptx";deck.save(slides)
    return [word,html,excel,slides]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixtures", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    report = {"passed": False, "checks": [], "errors": []}
    # Files from the upstream repository exercise the real document libraries.
    fixture_names = [
        "test.docx", "test.xlsx", "test.xls", "test.pdf", "test.pptx", "test.epub",
        "test.json", "test_blog.html", "test_notebook.ipynb", "test_rss.xml",
        "test_outlook_msg.msg",
    ]
    try:
        sources = [args.fixtures.resolve() / name for name in fixture_names]
        missing = [str(path) for path in sources if not path.is_file()]
        if missing:
            raise ValueError("Missing smoke fixtures: " + ", ".join(missing))
        with tempfile.TemporaryDirectory(prefix="md-converter-check-") as temporary:
            root = Path(temporary)
            rich_files=formatting_samples(root,args.fixtures.resolve())
            sources.extend(rich_files)
            excel_layout = excel_layout_sample(root / "Excel layout.xlsx")
            sources.append(excel_layout)
            pdf_lines=linebreak_pdf(root/"PDF line breaks.pdf")
            sources.append(pdf_lines)
            pdf_images = image_layout_pdf(root / "PDF image layout.pdf")
            sources.append(pdf_images)
            for name, content in {
                "Tiếng Việt.txt": "Nội dung kiểm thử tiếng Việt: Nguyễn Thị Phương Thảo.",
                "sample.csv": "Tên,Giá\nTài liệu,100\n",
                "sample.tsv": "Tên\tGiá\nTài liệu\t100\n",
                "sample.rtf": r"{\rtf1\ansi Hello from RTF\par Second paragraph}",
            }.items():
                path = root / name
                path.write_text(content, encoding="utf-8")
                sources.append(path)
            events = []
            jobs = collect_jobs(sources)
            output = root / "Kết quả"
            run_batch(jobs, output, events.append, threading.Event())
            for event in events:
                if event.kind == "result":
                    report["checks"].append({"file": str(event.job.source), "passed": not event.error, "error": event.error})
                    if event.error:
                        report["errors"].append(f"{event.job.relative}: {event.error}")
                elif event.kind == "fatal":
                    report["errors"].append(event.error)
            final = events[-1]
            if final.kind != "done" or final.percent != 100 or final.succeeded != len(sources):
                report["errors"].append("Batch did not finish every real-file conversion successfully.")
            vietnamese = output / "Tiếng Việt.md"
            if not vietnamese.exists() or "Nguyễn Thị Phương Thảo" not in vietnamese.read_text(encoding="utf-8"):
                report["errors"].append("Vietnamese text was not preserved.")
            for path in rich_files:
                result=output/(path.stem+".md")
                text=result.read_text(encoding="utf-8") if result.exists() else ""
                good='color: #FF0000' in text and '<del>Định dạng</del>' in text and 'MDFMT' not in text
                report["checks"].append({"file":path.name,"passed":good,"check":"font color and strikethrough preserved"})
                if not good:report["errors"].append(f"Rich text formatting lost in {path.name}")
            result = (output / "Excel layout.md").read_text(encoding="utf-8")
            from bs4 import BeautifulSoup
            html = BeautifulSoup(result, "html.parser")
            good = (html.find("td", colspan="4") is not None and html.find("td", rowspan="2") is not None
                    and len(html.select("th")) == 5 and "12.50%" in html.get_text()
                    and "00042" in html.get_text() and "03/12/2026" in html.get_text()
                    and html.find("del", string="1,234.50") is not None
                    and "=D5+1" in html.get_text() and "=SUM(D5,0)" not in html.get_text()
                    and "color: #000000" not in result and "color: #777777" not in result
                    and "background" not in result and "## Trống" in result and "## Ẩn" in result)
            report["checks"].append({"file": excel_layout.name, "passed": good,
                                     "check": "Excel merged ranges, table positions, accent colors, strike, number formats and sheet coverage"})
            if not good:
                report["errors"].append("Excel layout, formatting or sheet contents were lost.")
            result=(output/"PDF line breaks.md").read_text(encoding="utf-8") if (output/"PDF line breaks.md").exists() else ""
            good="First line\\\nSecond line\\\nThird line" in result and "Cell first<br>Cell second" in result and "Below table" in result
            report["checks"].append({"file":pdf_lines.name,"passed":good,"check":"PDF hard line breaks and multiline table cell"})
            if not good:report["errors"].append("PDF line breaks or table structure were lost.")
            result = (output / "PDF image layout.md").read_text(encoding="utf-8")
            from PIL import Image
            from urllib.parse import unquote
            import re

            links = re.findall(r"^\[pdf-image-\d+-\d+\]: <([^>]+)>$", result, re.M)
            good = (len(links) == 2 and "data:image" not in result
                    and result.index("Before figures.") < result.index("![Hình gốc")
                    < result.index("Caption between rows.") < result.index("![Hình gốc", result.index("![Hình gốc") + 1)
                    < result.index("After figures."))
            if good:
                with Image.open(output / unquote(links[0])) as image:
                    good = (image.size == (1200, 260)
                            and image.getpixel((150, 50)) == (200, 100, 40)
                            and image.getpixel((500, 50)) == (255, 255, 255)
                            and image.getpixel((650, 250)) == (200, 100, 40))
            report["checks"].append({"file": pdf_images.name, "passed": good,
                                     "check": "PDF image positions, relative sizes and local PNG links"})
            if not good:
                report["errors"].append("PDF image layout or local image links were lost.")
            report["passed"] = not report["errors"]
    except Exception as error:
        report["errors"].append(str(error))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if report["passed"] else 1
