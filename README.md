# MD Converter — Windows desktop

Ứng dụng desktop dùng mã nguồn MarkItDown có sẵn trong `markitdown-main/`.
Mục tiêu đóng gói: **chỉ một file `dist/MD Converter.exe`**, chạy trên Windows
10/11 x64, không cần cài Python, Microsoft Office hay LibreOffice trên máy dùng.

## Chức năng

- **Theo file:** chọn một hoặc nhiều tài liệu.
- **Theo folder:** quét các tài liệu được hỗ trợ; có tùy chọn gồm thư mục con.
- Chọn folder đầu ra, hoặc để trống để lưu vào folder `Markdown` trong folder
  nguồn hay cạnh file đầu tiên được chọn. Nếu `Markdown` đã tồn tại, dùng lại
  folder đó; chỉ tạo khi chưa có. File kết quả trùng tên được thêm `(2)`, `(3)`…
  để không ghi đè kết quả cũ.
- Studio A: nền kem, xanh cobalt, vàng nhấn theo phong cách comic. Danh sách
  mặc định ẩn; nút **Hiện danh sách** / **Ẩn danh sách** ưu tiên vùng xem trước.
- Giữ cấu trúc thư mục con khi chuyển cả folder. Folder đầu ra nằm trong folder
  nguồn sẽ được loại khỏi việc quét; không đi theo symlink/junction.
- Thanh tiến độ và phần trăm **số file đã xử lý / tổng số file**. Ví dụ 3/10 file
  là 30%. Một file lớn có thể mất lâu ở cùng một mức phần trăm: thư viện không
  cung cấp tiến độ bên trong từng file. 100% nghĩa là mọi file đã được thử xử lý;
  số file thành công và số lỗi luôn được hiển thị riêng.
- Lỗi một file không chặn các file còn lại; chọn dòng lỗi để xem chi tiết.
- Xem nội dung Markdown đã lưu; bản xem trước giới hạn 256.000 ký tự để giữ UI
  phản hồi, còn file đầu ra chứa đầy đủ nội dung.
- Sau khi có kết quả thành công, bấm đường dẫn hoặc **Mở folder kết quả** để mở
  folder đầu ra bằng Explorer.
- Tên trùng được thêm `(2)`, `(3)`…; không ghi đè tài liệu hay kết quả có sẵn.
- Giữ màu chữ và chữ gạch bỏ trong DOCX, PPTX và HTML có style nội tuyến.
  Chữ gạch bỏ dùng `~~…~~`; chữ có màu dùng HTML `<span style="color: #RRGGBB">`.
  Khi kết hợp, dùng `<del>` bên trong span. Trình đọc Markdown cần cho phép
  HTML/style để hiển thị màu. Bộ đọc PDF, DOC cũ và RTF chưa giữ màu/gạch bỏ.
  PPTX hỗ trợ màu run/đoạn trực tiếp. Chưa xử lý CSS ngoài/class của HTML.
- Excel `.xlsx` và `.xls` xuất từng sheet theo đúng thứ tự thành **bảng HTML
  trong file Markdown**, giữ ô gộp bằng `rowspan`/`colspan`, vị trí ô, khoảng
  trống đầu/giữa sheet, căn lề, xuống dòng, độ rộng cột và chiều cao hàng gần
  bản gốc. Giữ đường viền ô và vùng Excel Table, hàng tiêu đề, vị trí các bảng
  nằm cạnh nhau hoặc trên/dưới nhau; không tự lấy dòng đầu sheet làm tiêu đề.
  Giữ chữ đậm/nghiêng/gạch chân/gạch bỏ, cỡ chữ và rich text từng phần trong ô.
  Chỉ giữ **màu chữ nhấn** như đỏ, xanh; bỏ đen/xám/trắng và màu gần đen, không
  sao chép màu nền, fill hoặc các dải nền của Table Style. Màu nhấn được lọc theo
  độ bão hòa tối thiểu 35% và độ sáng HSV tối thiểu 50%, bao gồm đỏ `#FF0000`,
  xanh dương `#0000FF`, xanh lá `#008000`. Chữ bị bỏ màu vẫn giữ đầy đủ nội dung.
  XLSX hỗ trợ màu RGB/indexed/theme và tint theo HLS; áp dụng màu/gạch bỏ từ
  conditional formatting dạng so sánh giá trị và biểu thức so sánh đơn giản.
  Quy tắc phức tạp chưa hỗ trợ được ghi chú, giữ định dạng chữ trực tiếp.
  Số, phần trăm, tiền tệ, mã có số 0 đầu và ngày/giờ dùng mã định dạng Excel
  qua [SSF](https://ssf.readthedocs.io/en/latest/ssf.html); dấu phân cách mặc
  định theo quy ước `en-US`, mã locale trong format
  được xử lý nếu có. Công thức XLSX dùng kết quả đã lưu; nếu chưa có cache,
  giữ nguyên công thức và ghi chú, không tính lại hoặc bỏ trống. Sheet ẩn và
  sheet trống vẫn được xuất. File gốc không bị sửa.
  **Trình đọc cần hỗ trợ bảng HTML và style** để hiển thị đủ ô gộp/màu/căn lề;
  app vẫn xem trước mã Markdown. Chưa tái tạo biểu đồ, ảnh, hình vẽ, xoay chữ,
  trạng thái hàng/cột ẩn hoặc đầy đủ mọi quy tắc định dạng có điều kiện. Cỡ cột
  được quy đổi gần đúng từ đơn vị Excel; không cam kết khớp từng pixel với Excel.
- PDF nhận diện cấp đề mục bằng bookmark và trang đích trong tài liệu; khi thiếu
  bookmark, suy luận từ cỡ chữ so với font nội dung. Ghép tiêu đề bị xuống dòng,
  tách đoạn theo khoảng cách dòng, giữ chữ đậm/nghiêng và inline code. Khối code
  dùng font monospace được xuất thành fenced code với thụt lề tương đối.
- Chỉ dựng bảng PDF khi có nhiều hàng/cột có nội dung; khung nền một cột và
  khối code không bị biến thành bảng. Ô nhiều dòng dùng `<br>`. Phát hiện form
  không viền chỉ áp dụng cho PDF không có tín hiệu đề mục/code và phải giữ đủ
  số ký tự chữ/số của trang. Đầu/cuối trang lặp lại được giữ trong comment
  `PDF header` / `PDF footer`; comment `PDF page` ghi số trang để đối chiếu.
- Hình raster trong PDF được giữ đúng vị trí giữa các đoạn chữ. Các ảnh có vùng
  chiều dọc chồng nhau được ghép thành một PNG trên khung rộng bằng trang gốc,
  giữ tỷ lệ kích thước, căn trái/phải và khoảng cách ngang khi hiển thị Markdown.
  Dựng ảnh ở 144 dpi từ PDF để giữ phép xoay, mặt nạ và chữ đè bên trong vùng ảnh;
  tôn trọng vùng trang đã cắt. Các cụm ảnh trên/dưới và chú thích vẫn theo thứ tự
  dọc của trang. Khi lưu trong app, ảnh nằm trong folder `<tên file>_assets/`
  cạnh file `.md`, được liên kết bằng đường dẫn tương đối. Tên trùng được đổi
  tự động, không ghi đè ảnh cũ. **Khi sao chép/chia sẻ Markdown, mang theo cả
  folder ảnh.** Không cần trình đọc hỗ trợ data URI. Vùng xem trước trong app
  vẫn là mã Markdown; mở bằng trình đọc Markdown để xem ảnh.
  Chưa chuyển chữ trong ảnh thành văn bản tìm kiếm. Văn bản nằm cạnh ảnh có
  thể được chuyển thành đoạn riêng; Markdown không giữ chính xác chữ bao quanh
  ảnh hoặc khoảng cách dọc như trang in.
  Trang không có lớp chữ được giữ và ghi cảnh báo cần OCR. Chưa nhận diện đầy
  đủ sơ đồ vector, link, màu chữ PDF hoặc thứ tự đọc nhiều cột. Đây không phải
  tái tạo bố cục trang in. Khi dùng engine dự phòng, đầu file có cảnh báo.
- **Dừng** và đóng cửa sổ khi đang chạy đều chờ file hiện tại hoàn tất trước
  khi ngừng, giữ những kết quả đã lưu.

## Định dạng

| Loại | Phần mở rộng | Ghi chú |
| --- | --- | --- |
| Word | `.docx` | Chuyển văn bản, tiêu đề, danh sách, bảng bằng MarkItDown |
| Word cũ | `.doc` | Word 97–2003 không mã hóa; trích xuất văn bản chính, không giữ style/hình ảnh. RTF mang đuôi DOC cũng được đọc |
| Excel | `.xlsx`, `.xls` | Bảng HTML trong Markdown; giữ ô gộp, bố cục ô/bảng, màu chữ nhấn và chữ gạch bỏ |
| PDF | `.pdf` | Khôi phục đề mục/code/bảng từ lớp chữ, giữ hình raster; chưa tích hợp OCR |
| PowerPoint | `.pptx` | Không hỗ trợ định dạng `.ppt` cũ |
| Trang web lưu trên máy | `.html`, `.htm`, `.xhtml` | Chuyển sang Markdown |
| Văn bản và dữ liệu | `.txt`, `.csv`, `.tsv`, `.json`, `.xml`, `.rtf` | Đầu ra UTF-8 |
| Ebook, notebook, email | `.epub`, `.ipynb`, `.msg` | Chuyển nội dung văn bản |

Không hỗ trợ file có mật khẩu, OCR ảnh, âm thanh hoặc video trong bản này.
Chuyển đổi tài liệu cục bộ không cần API key. App không chủ động tải tài liệu
lên dịch vụ AI; một số converter của thư viện gốc có thể truy cập tài nguyên
được tham chiếu trong tài liệu. Markdown ưu tiên nội dung và cấu trúc, không
tái tạo bố cục trang in. Các font mã cũ VNI/TCVN3 trong DOC chưa được chuyển mã.

## Build một EXE

Máy **build** cần Python 3.12–3.14 x64 có Tcl/Tk và Internet để tải dependency
lần đầu. Máy **chạy EXE** không cần các công cụ này.

Chạy từ PowerShell trong folder này:

```powershell
.\build.ps1
```

Nếu Python chưa nằm trong PATH, truyền đường dẫn:

```powershell
.\build.ps1 -Python 'C:\Path\To\Python\python.exe'
```

Nếu PowerShell chặn script, có thể mở một process chỉ áp dụng ExecutionPolicy
cho lần build này:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

Script tạo `.venv-build/` riêng, cài engine từ **source trong folder hiện tại**,
chạy unit test và chuyển đổi các tài liệu mẫu thật, thu thập license, build
bằng PyInstaller, rồi chạy kiểm tra chuyển đổi từ chính EXE. `dist/` chỉ được
coi là build thành công khi chứa duy nhất `MD Converter.exe` và các kiểm tra
đều đạt. Không xóa dữ liệu cũ trong `dist/` tự động; hãy chuyển file không liên
quan ra ngoài nếu script báo có file thừa.

```powershell
# Những lần build sau, khi dependency đã được cài:
.\build.ps1 -SkipInstall
```

`MDConverter.spec` đóng gói Python, Tcl/Tk, ONNX model của Magika, các thư viện
đọc tài liệu và license vào EXE. File có thể lớn; lần mở đầu sẽ giải nén các thư
viện vào thư mục tạm rồi tự dọn sau khi đóng. Đây là cơ chế one-file của
[PyInstaller](https://pyinstaller.org/en/stable/usage.html), không cần phân phối
thêm file bên cạnh EXE. EXE chưa được ký số.

Nếu EXE cũ đang chạy, Windows khóa file trong `dist/`; bản build đã kiểm tra
sẽ được lưu ở `release/MD Converter.exe`. Đóng bản cũ rồi mở bản mới này.
Script kiểm tra từng ảnh icon nhúng trong EXE khớp chính xác ICO comic gốc.

Kết quả kiểm tra lưu trong `.build-tools/source-smoke.json`,
`.build-tools/exe-smoke.json`, `.build-tools/source-gui-smoke.json` và
`.build-tools/exe-gui-smoke.json`; phiên bản dependency đã dùng được lưu ở
`.build-tools/requirements-resolved.txt`. Khi cần build lại đúng phiên bản,
dùng file phiên bản này làm constraints cho pip. Chỉ có file spec/script trong
repo không đồng nghĩa EXE đã được build hoặc kiểm tra thành công.

## Chạy từ source và kiểm thử

```powershell
.\.venv-build\Scripts\python.exe app.py
.\.venv-build\Scripts\python.exe -m unittest discover -s tests -v
.\.venv-build\Scripts\python.exe tools/check_gui.py
.\.venv-build\Scripts\python.exe app.py --self-test --fixtures markitdown-main/packages/markitdown/tests/test_files --report .build-tools/manual-smoke.json
.\.venv-build\Scripts\python.exe tools/check_pdf_samples.py --input pdf_test --output pdf_test/Markdown_checked
```

`check_pdf_samples.py` yêu cầu folder đầu ra mới, xuất các file Markdown và
`verification.json` với thống kê từng trang: đề mục từ bookmark/font, code,
bảng, ảnh, header/footer, cảnh báo OCR và ký tự chữ/số có thể bị thiếu. Script
kiểm tra SHA-256 để xác nhận PDF gốc không bị sửa. So sánh lượng ký tự theo
trang chỉ phát hiện một số trường hợp mất chữ; không chứng minh đúng thứ tự
đọc hay đầy đủ ngữ nghĩa, và không kiểm chứng chữ nằm trong hình.
Script dùng cùng cách lưu PNG và liên kết tương đối như app. Hàm
`extract_pdf()`/`convert_pdf()` trả chuỗi Markdown tự chứa bằng data URI cho
các bên gọi trực tiếp; `save_markdown()` tách những ảnh này khi lưu PDF.

Unit test của batch và parser DOC chỉ dùng thư viện chuẩn; có thể chạy khi chưa
cài MarkItDown. Smoke test cần toàn bộ dependency để kiểm tra các converter
thật. Bộ đọc DOC dựa trên [đặc tả MS-DOC của Microsoft](https://learn.microsoft.com/en-us/openspecs/office_file_formats/ms-doc/01d5d8c4-cf9c-4ef9-80fd-439e763cfe01).

`tools/check_gui.py` kiểm tra cửa sổ Tk thật với backend văn bản mô phỏng, gồm
chọn file/folder, trạng thái lỗi, tiến độ, nút mở folder, dừng và kích thước nhỏ
nhất. Ảnh kiểm tra nằm trong `.build-tools/gui-*.png`. Kiểm tra này không xác
nhận các thư viện đọc Word/Excel/PDF hoạt động; việc đó thuộc smoke test dùng
MarkItDown thật ở trên.

Build còn kiểm tra cửa sổ thật: mở và hủy hộp chọn file native, bấm Bắt đầu để
chuyển DOCX/XLSX/XLS/PDF/PPTX trong luồng nền, rồi chuyển folder có thư mục con.
Nếu máy có TortoiseGit, kiểm tra tái tạo việc shell extension nạp bản
`MSVCP140.dll` cũ. App nạp C++ runtime đi kèm EXE trước khi mở giao diện để tránh
xung đột DLL dẫn đến crash ONNX Runtime. Không cần thay đổi hay gỡ TortoiseGit.
EXE được build và kiểm tra ở `.build-tools/release/` trước khi chép vào `dist/`.

## Cấu trúc mã nguồn

- `app.py`: điểm khởi động source/EXE.
- `desktop/gui.py`: giao diện native tiếng Việt bằng Tk/ttk.
- `desktop/studio.py`: bố cục Studio A, component comic và font tiếng Việt.
- `desktop/assets/`: icon Windows và biểu tượng app; tái tạo bằng
  `python tools/make_icon.py` (cần Pillow trên máy phát triển).
- `desktop/conversion.py`: quét folder, chuyển đổi nền, tiến độ, lưu an toàn.
- `desktop/legacy_doc.py`: đọc văn bản DOC Word 97–2003.
- `desktop/excel_layout.py`: giữ lưới sheet, ô gộp, bảng, kiểu chữ và định dạng số Excel.
- `desktop/smoke.py`: kiểm tra converter từ source và EXE.
- `tests/`: kiểm thử batch và DOC.
- `build.ps1`, `MDConverter.spec`: quy trình build Windows một file.
- `markitdown-main/`: giữ nguyên thư viện gốc và license MIT.
