#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tạo tài liệu PDF giải thích ý tưởng và luồng hoạt động của mã nguồn UsbGuard."""

from pathlib import Path
import subprocess
import tempfile
import shutil
import textwrap

from docx import Document
from docx.shared import Cm, Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report" / "GIAI-THICH-CODE-UsbGuard.pdf"
NAVY = "17365D"
BLUE = "1F4E79"
TEAL = "0F6B78"
PALE = "EAF1F8"
PALE_TEAL = "E6F3F3"
LIGHT = "F4F6F8"
GRAY = "5B6573"
DARK = "1F2937"
WHITE = "FFFFFF"

def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)

def set_cell_margins(cell, top=90, start=100, bottom=90, end=100):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    mar = tc_pr.first_child_found_in("w:tcMar")
    if mar is None:
        mar = OxmlElement("w:tcMar")
        tc_pr.append(mar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = mar.find(qn("w:" + m))
        if node is None:
            node = OxmlElement("w:" + m)
            mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")

def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    tr_pr.append(el)

def set_run_font(run, name="Times New Roman", size=10.5, color=DARK, bold=False, italic=False):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor.from_string(color)
    run.bold = bold
    run.italic = italic

def format_paragraph(p, before=0, after=5, line=1.12, align=None, keep=False):
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if align is not None:
        p.alignment = align
    if keep:
        pf.keep_with_next = True

def add_text(doc, text, bold_lead=None, after=5, size=10.5, color=DARK, italic=False):
    p = doc.add_paragraph()
    format_paragraph(p, after=after)
    if bold_lead and text.startswith(bold_lead):
        r = p.add_run(bold_lead)
        set_run_font(r, size=size, color=NAVY, bold=True)
        r = p.add_run(text[len(bold_lead):])
        set_run_font(r, size=size, color=color, italic=italic)
    else:
        r = p.add_run(text)
        set_run_font(r, size=size, color=color, italic=italic)
    return p

def add_bullet(doc, text, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    format_paragraph(p, after=2, line=1.08)
    p.paragraph_format.left_indent = Cm(0.55 + 0.35 * level)
    p.paragraph_format.first_line_indent = Cm(-0.22)
    r = p.add_run(text)
    set_run_font(r, size=10, color=DARK)
    return p

def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    format_paragraph(p, before=8 if level == 1 else 5, after=5, line=1.0, keep=True)
    r = p.add_run(text)
    set_run_font(r, size=16 if level == 1 else 11.5, color=NAVY if level == 1 else TEAL, bold=True)
    return p

def add_callout(doc, title, text, fill=PALE):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = t.cell(0, 0)
    shade(cell, fill)
    set_cell_margins(cell, 130, 170, 130, 170)
    p = cell.paragraphs[0]
    format_paragraph(p, after=3)
    r = p.add_run(title)
    set_run_font(r, size=10, color=BLUE, bold=True)
    p2 = cell.add_paragraph()
    format_paragraph(p2, after=0, line=1.1)
    r = p2.add_run(text)
    set_run_font(r, size=10, color=DARK)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)

def add_table(doc, headers, rows, widths=None, font_size=8.6):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.style = "Table Grid"
    header = t.rows[0]
    set_repeat_table_header(header)
    for i, label in enumerate(headers):
        cell = header.cells[i]
        shade(cell, BLUE)
        set_cell_margins(cell, 75, 85, 75, 85)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        format_paragraph(p, after=0, line=1.0, align=WD_ALIGN_PARAGRAPH.LEFT)
        r = p.add_run(label)
        set_run_font(r, size=font_size, color=WHITE, bold=True)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            if ri % 2 == 1:
                shade(cells[i], LIGHT)
            set_cell_margins(cells[i], 65, 85, 65, 85)
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            p = cells[i].paragraphs[0]
            format_paragraph(p, after=0, line=1.0)
            r = p.add_run(str(val))
            set_run_font(r, size=font_size, color=DARK, bold=(i == 0))
    if widths:
        for i, width in enumerate(widths):
            t.columns[i].width = Cm(width)
        for row in t.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Cm(width)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)
    return t

def add_code(doc, text):
    t = doc.add_table(rows=1, cols=1)
    cell = t.cell(0, 0)
    shade(cell, "F1F3F5")
    set_cell_margins(cell, 100, 130, 100, 130)
    p = cell.paragraphs[0]
    format_paragraph(p, after=0, line=1.0)
    r = p.add_run(text)
    set_run_font(r, name="Consolas", size=8.3, color="273444")
    doc.add_paragraph().paragraph_format.space_after = Pt(1)

def add_excerpt(doc, filename, start, end):
    lines = (ROOT / "src" / filename).read_text(encoding="utf-8").splitlines()
    add_text(doc, f"Nguồn: src/{filename}, dòng {start}–{end}.", size=8, color=GRAY, italic=True, after=3)
    add_code(doc, textwrap.dedent("\n".join(lines[start - 1:end])))

def add_page_title(doc, eyebrow, title, intro):
    p = doc.add_paragraph()
    format_paragraph(p, before=0, after=2, line=1.0)
    r = p.add_run(eyebrow.upper())
    set_run_font(r, size=8, color=TEAL, bold=True)
    p = doc.add_paragraph()
    format_paragraph(p, after=5, line=1.0, keep=True)
    r = p.add_run(title)
    set_run_font(r, size=19, color=NAVY, bold=True)
    add_text(doc, intro, after=7, size=10.5, color=GRAY)

def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = paragraph.add_run("UsbGuard 1.3  •  Trang ")
    set_run_font(run, size=8, color=GRAY)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    paragraph._p.append(fld)

def make_dot(path, source, png):
    path.write_text(source, encoding="utf-8")
    subprocess.run(["/Users/hungpham/homebrew/bin/dot", "-Tpng", "-Gdpi=170", str(path), "-o", str(png)], check=True)

def make_diagrams(tmp):
    arch_dot = tmp / "architecture.dot"
    arch_png = tmp / "architecture.png"
    arch = r'''
digraph G {
  graph [rankdir=TB, bgcolor="white", pad="0.15", nodesep="0.42", ranksep="0.38", fontname="Arial"];
  node [shape=box, style="rounded,filled", color="#9BB0C7", fillcolor="#EAF1F8", fontname="Arial", fontsize=11, margin="0.18,0.12"];
  edge [color="#51708F", penwidth=1.5, arrowsize=0.8];
  user [label="Quản trị viên\nCLI / GUI", fillcolor="#E6F3F3", color="#72A6A7"];
  settings [label="ConfigStore\nkhối mã hoá trong HKLM\n(chỉ dịch vụ ghi)"];
  worker [label="Worker\nWindows Service"];
  wake [label="Timer 2 giây\n+ sự kiện WMI"];
  enforce [label="Enforcer\nChính sách Windows"];
  inspect [label="UsbDisks\nNhận diện và gỡ USB"];
  device [label="Ổ lưu trữ USB\nBusType = 7"];
  {rank=same; settings; wake;}
  pipe [label="Control\nnamed pipe UsbGuard.Control"];
  {rank=same; enforce; inspect;}
  user -> pipe [label="lệnh + mật khẩu", fontsize=9, fontname="Arial"];
  pipe -> worker [label="dịch vụ kiểm mật khẩu", fontsize=9, fontname="Arial"];
  worker -> settings [label="đọc / ghi / tự sửa", fontsize=9, fontname="Arial", dir=both];
  wake -> worker;
  worker -> enforce [label="chặn / mở chặn"];
  worker -> inspect [label="quét và so whitelist"];
  inspect -> device [label="eject / vô hiệu hóa"];
  enforce -> device [label="chính sách", fontsize=9, fontname="Arial", style=dashed];
}
'''
    make_dot(arch_dot, arch, arch_png)

    flow_dot = tmp / "flow.dot"
    flow_png = tmp / "flow.png"
    flow = r'''
digraph G {
  graph [rankdir=TB, bgcolor="white", pad="0.12", nodesep="0.24", ranksep="0.28", fontname="Arial"];
  node [shape=box, style="rounded,filled", color="#9BB0C7", fillcolor="#EAF1F8", fontname="Arial", fontsize=10, margin="0.15,0.09"];
  edge [color="#51708F", penwidth=1.3, arrowsize=0.75, fontname="Arial", fontsize=9];
  start [label="Bắt đầu vòng Tick", fillcolor="#E6F3F3"];
  read [label="Kiểm khối cấu hình (ConfigStore.Verify),\nghi lại nếu bị sửa"];
  uninst [label="Đang gỡ cài đặt?", shape=diamond, fillcolor="#FFF4D6"];
  pause [label="Đang tạm dừng?", shape=diamond, fillcolor="#FFF4D6"];
  allow [label="Whitelist rỗng?", shape=diamond, fillcolor="#FFF4D6"];
  all [label="Bật các chính sách chặn"];
  some [label="Mở chính sách chung"];
  scan [label="Quét ổ đĩa, lọc BusType = USB"];
  match [label="ID khớp whitelist?", shape=diamond, fillcolor="#FFF4D6"];
  eject [label="Gỡ thiết bị không được phép\nvà ghi nhật ký"];
  next [label="Chờ WMI hoặc chu kỳ 2 giây", fillcolor="#E6F3F3"];
  stop [label="Dịch vụ tự dừng", fillcolor="#FCE8E6"];
  unpause [label="Mở chặn và nạp lại USB được phép"];
  start -> read -> uninst;
  uninst -> stop [label="Có"];
  uninst -> pause [label="Không"];
  pause -> unpause [label="Có"];
  pause -> allow [label="Không"];
  unpause -> next;
  allow -> all [label="Có"];
  allow -> some [label="Không"];
  all -> scan;
  some -> scan;
  scan -> match;
  match -> eject [label="Không"];
  match -> next [label="Có"];
  eject -> next;
  next -> start [label="lặp"];
}
'''
    make_dot(flow_dot, flow, flow_png)
    return arch_png, flow_png

def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix="usbguard-explain-"))
    arch_png, flow_png = make_diagrams(temp)
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(1.8)
    sec.bottom_margin = Cm(1.7)
    sec.left_margin = Cm(2.0)
    sec.right_margin = Cm(2.0)
    sec.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor.from_string(DARK)
    for style_name in ("List Bullet", "List Bullet 2"):
        st = doc.styles[style_name]
        st.font.name = "Times New Roman"
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        st.font.size = Pt(10)

    header = sec.header.paragraphs[0]
    format_paragraph(header, after=0, line=1)
    r = header.add_run("SEMINAR CHUYÊN ĐỀ  |  GIẢI THÍCH MÃ NGUỒN")
    set_run_font(r, size=8, color=GRAY, bold=True)
    add_page_number(sec.footer.paragraphs[0])

    # Trang bìa
    p = doc.add_paragraph()
    format_paragraph(p, before=36, after=12, line=1.0, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("TRƯỜNG ĐẠI HỌC SÀI GÒN\nKHOA CÔNG NGHỆ THÔNG TIN")
    set_run_font(r, size=13, color=NAVY, bold=True)
    p = doc.add_paragraph()
    format_paragraph(p, before=37, after=8, line=1.0, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("TÀI LIỆU GIẢI THÍCH MÃ NGUỒN")
    set_run_font(r, size=22, color=NAVY, bold=True)
    p = doc.add_paragraph()
    format_paragraph(p, after=18, line=1.0, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("Ý tưởng • Kiến trúc • Nguyên lý hoạt động")
    set_run_font(r, size=14, color=TEAL, bold=True)
    p = doc.add_paragraph()
    format_paragraph(p, before=12, after=8, line=1.2, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("UsbGuard")
    set_run_font(r, size=30, color=BLUE, bold=True)
    p = doc.add_paragraph()
    format_paragraph(p, after=18, line=1.1, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("Ứng dụng quản lý quyền sử dụng USB lưu trữ\ntrên máy tính Windows")
    set_run_font(r, size=15, color=DARK)
    cover = doc.add_table(rows=1, cols=1)
    cover.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = cover.cell(0, 0)
    shade(c, PALE)
    set_cell_margins(c, 200, 250, 200, 250)
    p = c.paragraphs[0]
    format_paragraph(p, after=4, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("PHIÊN BẢN MÃ NGUỒN: 1.3")
    set_run_font(r, size=11, color=NAVY, bold=True)
    p = c.add_paragraph()
    format_paragraph(p, after=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("C# • .NET Framework 4.8 • Windows Service")
    set_run_font(r, size=10, color=GRAY)
    p = doc.add_paragraph()
    format_paragraph(p, before=60, after=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("Tài liệu được viết dựa trên mã nguồn trong thư mục src/")
    set_run_font(r, size=9, color=GRAY, italic=True)

    # Trang 2
    doc.add_page_break()
    add_page_title(doc, "01  |  Ý tưởng thiết kế", "UsbGuard giải quyết vấn đề gì?", "Ứng dụng kiểm soát thiết bị lưu trữ USB trên một máy Windows bằng các cơ chế sẵn có của hệ điều hành, đồng thời duy trì trạng thái chính sách khi dịch vụ đang chạy.")
    add_heading(doc, "Ý tưởng cốt lõi", 2)
    add_text(doc, "Không xem mọi thiết bị USB là giống nhau. UsbGuard tập trung vào USB Mass Storage (USB flash disk và ổ lưu trữ dùng giao tiếp USB), nhận diện ổ qua thuộc tính bus của Windows rồi áp dụng chính sách theo chế độ quản trị.")
    add_bullet(doc, "Khi cần chặn toàn bộ: áp chính sách hệ thống để Windows không tải hoặc không cho truy cập driver lưu trữ USB.")
    add_bullet(doc, "Khi cần cho phép một số thiết bị: để Windows nhận ổ, so ID của ổ với whitelist rồi gỡ những ổ không được phép.")
    add_bullet(doc, "Khi tạm dừng: trả các chính sách về trạng thái mở, bật lại thiết bị đã bị UsbGuard vô hiệu hóa và tự quay lại chế độ trước đó khi hết hạn.")
    add_callout(doc, "Phạm vi", "Ứng dụng nhắm đến thiết bị lưu trữ USB. Mã lớp Mass Storage là Class 08; chuột và bàn phím USB thuộc lớp khác nên không bị chặn bởi danh sách lớp này.")
    p = doc.add_paragraph()
    format_paragraph(p, before=3, after=1, align=WD_ALIGN_PARAGRAPH.CENTER)
    p.add_run().add_picture(str(arch_png), height=Cm(13.0))
    p = doc.add_paragraph()
    format_paragraph(p, after=0, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("Hình 1. Kiến trúc tổng quát: giao diện gửi lệnh qua named pipe; dịch vụ kiểm mật khẩu, giữ cấu hình và áp dụng chính sách.")
    set_run_font(r, size=8, color=GRAY, italic=True)

    # Trang 3
    doc.add_page_break()
    add_page_title(doc, "02  |  Cơ chế chặn", "Chính sách hệ thống và xử lý từng thiết bị", "Mã nguồn kết hợp việc đặt chính sách toàn cục với việc kiểm tra thiết bị đang cắm. Cách phối hợp này giúp xử lý cả ổ mới xuất hiện và ổ đã được Windows nhận trước đó.")
    add_heading(doc, "Nhóm 1: đặt chính sách chặn trên Windows", 2)
    add_table(doc, ["Cơ chế", "Tác dụng trong code", "Nơi thực hiện"], [
        ["USBSTOR và UASPStor", "Đặt Start = 4 để Windows không nạp driver lưu trữ USB khi chặn toàn bộ.", "Enforcer.Block()"],
        ["Removable Storage Access", "Đặt Deny_All cùng các cờ cấm đọc, ghi và chạy trên lớp ổ đĩa rời.", "Enforcer.Block()"],
        ["Device Installation Restrictions", "Từ chối cài các ID lớp USB Mass Storage (Class 08), gồm các giao thức BOT/UAS.", "Enforcer.Block()"],
    ], widths=[3.4, 8.5, 4.2], font_size=8.2)
    add_text(doc, "Enforcer ghi các giá trị trong HKLM. Khi bỏ chặn, Enforcer.Unblock() khôi phục driver về giá trị mặc định mà ứng dụng dùng (Start = 3), xóa các giá trị do UsbGuard thêm và giữ lại các mục chính sách khác của quản trị viên.", after=6)
    add_heading(doc, "Nhóm 2: quét và gỡ ổ không được phép", 2)
    add_text(doc, "UsbDisks dùng SetupAPI để liệt kê giao diện ổ đĩa, gọi IOCTL_STORAGE_QUERY_PROPERTY để đọc mô tả lưu trữ và BusType. Chỉ thiết bị có BusType = 7 (USB) được đưa vào danh sách ổ USB. Mã không dựa riêng vào tên ổ hoặc ký tự ổ đĩa.")
    add_bullet(doc, "ID được lấy từ nút đĩa, thiết bị USB cha và serial nếu có; Whitelist.Matches() so khớp không phân biệt chữ hoa/thường.")
    add_bullet(doc, "Khi cần gỡ, code thử CM_Request_Device_Eject ở nút đĩa rồi nút USB cha. Độ sâu tối đa là 2, vì vậy không gỡ hub và không làm rớt các thiết bị khác cùng hub.")
    add_bullet(doc, "Nếu Windows từ chối eject, code có thể dismount và khóa volume; bước dự phòng cuối dùng pnputil để vô hiệu hóa đúng thiết bị, đồng thời lưu ID để bật lại sau.")
    add_callout(doc, "Lý do cần cả hai nhóm", "Chính sách hệ thống ngăn thiết bị được tải hoặc truy cập; quét và eject xử lý ổ đã gắn trước đó, trường hợp chính sách chưa có hiệu lực tức thì, hoặc chế độ chỉ cho phép theo danh sách.", fill=PALE_TEAL)

    # Trang 4
    doc.add_page_break()
    add_page_title(doc, "03  |  Vòng đời dịch vụ", "Worker kiểm tra gì và vào lúc nào?", "Worker kế thừa ServiceBase. Sau khi Windows Service Control Manager khởi chạy tiến trình, Worker thực hiện một lần ngay, lặp theo timer 2 giây và nhận thêm sự kiện WMI khi có ổ đĩa mới.")
    p = doc.add_paragraph()
    format_paragraph(p, after=1, align=WD_ALIGN_PARAGRAPH.CENTER)
    p.add_run().add_picture(str(flow_png), width=Cm(8.4))
    p = doc.add_paragraph()
    format_paragraph(p, after=4, align=WD_ALIGN_PARAGRAPH.CENTER)
    r = p.add_run("Hình 2. Luồng rút gọn của Worker.Tick().")
    set_run_font(r, size=8, color=GRAY, italic=True)
    add_heading(doc, "Ba chế độ hoạt động", 2)
    add_table(doc, ["Trạng thái cấu hình", "Hành động của Worker"], [
        ["Whitelist rỗng\nCHẶN TẤT CẢ", "Gọi Enforcer.Block(); mọi ổ USB được quét đều không khớp danh sách rỗng nên bị xử lý như thiết bị không được phép."],
        ["Whitelist có mục\nDANH SÁCH CHO PHÉP", "Gọi Enforcer.Unblock(); giữ các ID khớp và eject các ổ USB còn lại. Thiết bị đã bị vô hiệu hóa mà vừa được cho phép sẽ được bật lại."],
        ["PauseUntil còn ở tương lai\nTẠM DỪNG", "Bỏ chính sách chặn, thả volume đang khóa, bật lại thiết bị do ứng dụng vô hiệu hóa và thử nạp lại USB đang cắm."],
    ], widths=[5.1, 11], font_size=8.25)
    add_text(doc, "Nếu không khởi tạo được WMI, Worker vẫn chạy vòng timer 2 giây. Một khóa đồng bộ và cờ _busy ngăn 2 lần Tick chạy chồng lên nhau; lỗi từng vòng được ghi log để dịch vụ còn cơ hội thử lại ở chu kỳ sau.", after=0)

    # Trang 5
    doc.add_page_break()
    add_page_title(doc, "04  |  Cấu trúc mã nguồn", "Mỗi nhóm file đảm nhiệm phần nào?", "Điểm bắt đầu đọc hợp lý là Program.cs để hiểu cách chọn chế độ chạy, sau đó đọc Worker.cs để thấy luồng nghiệp vụ, rồi lần theo các lớp được Worker gọi.")
    add_table(doc, ["File", "Vai trò"], [
        ["Program.cs", "Điểm vào chương trình; điều hướng đến service, giao diện, CLI hoặc chế độ console."],
        ["Worker.cs", "Vòng kiểm tra nền, timer/WMI, chọn chế độ, ghi log và thông báo người dùng."],
        ["Enforcer.cs", "Bật/tắt các chính sách Windows và trạng thái driver USB."],
        ["UsbDisks.cs", "Liệt kê ổ, đọc BusType/ID, eject, dismount và bật lại thiết bị."],
        ["UsbPorts.cs", "Tìm hub/cổng USB để nhận biết và nạp lại thiết bị đã bị eject."],
        ["ConfigData.cs, ConfigStore.cs", "Gói cấu hình thành 1 khối, mã hoá DPAPI, giữ bản trong bộ nhớ dịch vụ và ghi lại nếu khối trong Registry bị sửa hoặc xoá."],
        ["Control.cs", "Kênh điều khiển named pipe UsbGuard.Control: GUI/CLI gửi lệnh, dịch vụ kiểm mật khẩu rồi mới ghi cấu hình."],
        ["Settings.cs, Acl.cs, Reg.cs", "Đọc/ghi khoá Registry; đặt chủ sở hữu SYSTEM, Administrators chỉ đọc; lấy lại quyền sở hữu khi bị chiếm."],
        ["Auth.cs, AdminAuth.cs, Password.cs", "Băm/kiểm tra mật khẩu, khóa sau nhiều lần sai và nhập mật khẩu ẩn."],
        ["Installer.cs", "Cài/gỡ Windows Service, đặt quyền và cấu hình khởi động lại khi tiến trình lỗi."],
        ["Cli.cs, Gui.cs", "Các giao diện quản trị dòng lệnh và cửa sổ; dùng chung cấu hình và xác thực."],
        ["Native.cs, Sys.cs", "Khai báo Win32 API và gọi tiện ích Windows như sc.exe, pnputil.exe."],
        ["Log.cs, Constants.cs", "Ghi file/Event Log và chứa tên dịch vụ, chuỗi cấu hình cố định."],
    ], widths=[4.1, 12], font_size=8.1)
    add_heading(doc, "Cách các lớp liên kết", 2)
    add_text(doc, "Program chọn lối chạy. Worker điều phối và không tự xử lý chi tiết Registry hay thiết bị. Enforcer thay đổi chính sách; UsbDisks hỏi Windows về ổ và thao tác với devnode. Từ bản 1.3, chỉ dịch vụ đọc và ghi cấu hình (ConfigStore); CLI, GUI và trình gỡ không ghi Registry mà gửi lệnh qua Control. Cách chia này giúp cùng một quy tắc whitelist và một bộ đếm mật khẩu sai được dùng cho mọi giao diện.")
    add_callout(doc, "Từ khóa khi đọc source", "Worker.Tick() → Enforcer.Block()/Unblock() → UsbDisks.Scan()/Eject() → Settings và Whitelist. Đây là đường đi chính để lần theo câu hỏi “cắm USB thì chương trình làm gì?”")

    # Trang 6
    doc.add_page_break()
    add_page_title(doc, "05  |  Cấu hình và xác thực", "Cấu hình là 1 khối mã hoá, chỉ dịch vụ ghi", "Ứng dụng chạy trong phiên dịch vụ nên không phụ thuộc một cửa sổ giao diện đang mở. Từ bản 1.3, các cài đặt quản trị nằm trong 1 khối nhị phân mã hoá (giá trị Config của HKLM\\SOFTWARE\\UsbGuard).")
    add_table(doc, ["Giá trị", "Ý nghĩa"], [
        ["Config (REG_BINARY)", "Khối mã hoá DPAPI dưới tài khoản SYSTEM, chứa: AuthHash (chuỗi băm mật khẩu), Whitelist, PauseUntil (thời điểm UTC hết tạm dừng), AuthFails và AuthLockUntil (số lần sai, hạn khoá)."],
        ["DisabledDevices", "ID thiết bị đã bị UsbGuard vô hiệu hóa để ứng dụng có thể bật lại (không ảnh hưởng quyền quản trị)."],
        ["SeenUsb", "Thông tin hub/cổng USB được dùng để tìm thiết bị đã eject nhưng vẫn đang cắm."],
    ], widths=[4.2, 11.9], font_size=8.2)
    add_heading(doc, "Mật khẩu quản trị", 2)
    add_bullet(doc, "Auth.Hash tạo muối ngẫu nhiên 16 byte và dùng PBKDF2-HMAC-SHA256 với 600.000 vòng; khi kiểm tra, code so sánh kết quả theo cách không dừng sớm theo byte.")
    add_bullet(doc, "Sau 4 lần sai đầu, các lần sai tiếp theo tạo thời gian khóa tăng dần, tối đa 1 giờ. Bộ đếm nằm trong khối cấu hình do dịch vụ giữ, nên đóng rồi mở lại giao diện không xóa khóa.")
    add_bullet(doc, "Khi không truyền mật khẩu theo tham số, Password hỏi trong console và không hiện ký tự đã gõ. Các lệnh thay đổi cấu hình cần quyền Administrator; mật khẩu được gửi qua named pipe và chính dịch vụ gọi AdminAuth để kiểm.")
    add_text(doc, "Acl.LockKey bỏ quyền kế thừa, đặt chủ sở hữu là SYSTEM, cho SYSTEM toàn quyền và Administrators chỉ đọc; Users không đọc được. Ở bản 1.2.1, Administrators có toàn quyền nên mở regedit là sửa được mã băm và whitelist; bản 1.3 sửa lỗi này (mục 07).")
    add_callout(doc, "Giới hạn bảo mật", "Máy Windows cục bộ vẫn do Administrator kiểm soát. Administrator có thể chạy lệnh dưới quyền SYSTEM, thay tệp chương trình hoặc can thiệp từ Safe Mode; UsbGuard không phải driver chống can thiệp ở kernel. Khuyến nghị người dùng hằng ngày dùng tài khoản Standard User.", fill="FFF4D6")

    # Trang 7
    doc.add_page_break()
    add_page_title(doc, "06  |  Dịch vụ và gỡ cài đặt", "“Không tắt được” được triển khai ra sao?", "Mục tiêu là ngăn dừng dịch vụ bằng thao tác Stop thông thường và phục hồi nếu tiến trình gặp sự cố; việc gỡ cài đặt hợp lệ vẫn có luồng xác thực rõ ràng.")
    add_heading(doc, "Khi dịch vụ đang hoạt động", 2)
    add_bullet(doc, "Worker đặt CanStop = false, nên Service Control Manager từ chối control Stop thông thường (thường báo lỗi 1052). Người dùng thường cũng không có quyền quản trị để gửi các lệnh quản lý dịch vụ.")
    add_bullet(doc, "Installer cấu hình dịch vụ tự khởi động và dùng sc failure để Windows chạy lại dịch vụ sau lỗi tiến trình, lần thử đầu sau 5 giây.")
    add_bullet(doc, "Trong vòng Tick, Installer.RepairServiceConfig kiểm tra kiểu khởi động và cấu hình phục hồi; nếu có thay đổi, ứng dụng thử khôi phục Automatic và chính sách restart.")
    add_heading(doc, "Luồng gỡ cài đặt có kiểm soát", 2)
    add_code(doc, "UsbGuard.exe uninstall\n  → kiểm tra quyền Administrator\n  → gửi lệnh uninstall + mật khẩu qua pipe UsbGuard.Control\n  → dịch vụ kiểm mật khẩu, đặt Settings.Frozen, mở khoá ACL\n  → dịch vụ tự gọi Stop()\n  → xóa service, bỏ chính sách chặn, bật lại thiết bị\n  → xóa cấu hình và file cài đặt")
    add_text(doc, "Installer.Uninstall không gửi lệnh Stop thông thường và không tự kiểm mật khẩu. Nó gửi lệnh qua Control; dịch vụ kiểm mật khẩu, bật cờ Frozen trong bộ nhớ (không ghi gì thêm), trả quyền ghi khoá cấu hình rồi tự dừng. Trình gỡ chờ tối đa 20 giây cho dịch vụ dừng, sau đó xóa service, gọi Enforcer.Unblock(), bật lại thiết bị UsbGuard từng vô hiệu hóa, cố nạp lại USB đang cắm rồi xóa cấu hình. Bản 1.2.1 dùng cờ Uninstalling trong Registry; bản 1.3 bỏ cờ này vì Administrator có thể tự ghi cờ để làm dịch vụ dừng.")
    add_callout(doc, "Diễn giải chính xác", "Cơ chế này làm dịch vụ khó bị dừng nhầm hoặc dừng bởi người dùng thường. Nó không thể bảo đảm bất khả xâm phạm trước quản trị viên máy tính có quyền cao nhất; luồng uninstall của sản phẩm yêu cầu mật khẩu, còn Administrator có thể can thiệp sâu vào Windows.", fill=PALE_TEAL)

    # Trang mới: bảo vệ cấu hình 1.3
    doc.add_page_break()
    add_page_title(doc, "07  |  Bảo vệ cấu hình (bản 1.3)", "Vì sao Administrator không sửa được bằng regedit?", "Nhóm kiểm thử phát hiện ở bản 1.2.1: Administrator mở regedit sửa được mã băm mật khẩu và whitelist, tức là tự đặt mật khẩu mới hoặc tự cho phép USB. Bản 1.3 chặn lỗi này bằng 4 lớp.")
    add_table(doc, ["Lớp", "Cách làm trong code"], [
        ["1. Mã hoá", "ConfigStore.Protect() dùng ProtectedData (DPAPI) với entropy riêng, chạy dưới tài khoản SYSTEM; chỉ SYSTEM giải mã được. Regedit chỉ thấy 1 khối nhị phân."],
        ["2. Quyền khoá", "Acl.LockKey: chủ sở hữu SYSTEM, Administrators chỉ đọc. Lệnh reg add, reg delete, Set-Acl của Administrator đều bị từ chối (Access is denied)."],
        ["3. Kênh lệnh", "GUI/CLI không ghi Registry, mà gửi lệnh qua named pipe UsbGuard.Control (chỉ SYSTEM và Administrators kết nối được, chặn truy cập qua mạng). Client kiểm PID của đầu pipe phải là PID dịch vụ UsbGuard."],
        ["4. Tự sửa", "Dịch vụ giữ bản cấu hình trong bộ nhớ. Mỗi chu kỳ 2 giây, ConfigStore.Verify() so khối trong Registry với khối đã ghi; khác hoặc bị xoá thì ghi lại, xoá giá trị dạng chữ bị thêm vào; nếu bị chiếm quyền sở hữu thì dùng SeTakeOwnership, SeRestore lấy lại."],
    ], widths=[3.0, 13.1], font_size=8.2)
    add_heading(doc, "Đọc code: ConfigStore.Verify()", 2)
    add_excerpt(doc, "ConfigStore.cs", 113, 132)
    add_text(doc, "Same() so từng byte của khối hiện có với _blob (khối dịch vụ ghi lần cuối). Kẻ tấn công chép đè khối cũ (phát lại), ghi khối giả hoặc xoá hẳn đều làm Same() trả false, và Save(_cfg) ghi lại bản trong bộ nhớ. Không đọc được cấu hình lúc khởi động thì dịch vụ chặn mọi USB (an toàn khi lỗi).")
    add_callout(doc, "Đã kiểm thử", "Các ca TC41 đến TC47 chạy trên Windows Server 2022 và 2025 trong CI: sửa, xoá, đổi quyền đều bị từ chối; chiếm quyền sở hữu rồi ghi mã băm giả thì dịch vụ dọn lại khoảng 1 đến 2 giây và mật khẩu giả không dùng được; mật khẩu thật vẫn dùng bình thường.", fill=PALE_TEAL)

    # Trang 8
    doc.add_page_break()
    add_page_title(doc, "08  |  Kịch bản hoạt động", "Ví dụ: chỉ cho phép một USB", "Kịch bản này minh họa cách một thay đổi cấu hình đi qua CLI, kênh điều khiển của dịch vụ và vòng kiểm tra.")
    add_table(doc, ["Bước", "Điều xảy ra"], [
        ["1. Liệt kê", "Quản trị viên chạy UsbGuard.exe devices để xem ID USB đang cắm; lệnh có thể liệt kê cả thiết bị đang bị chặn."],
        ["2. Thêm whitelist", "Chạy whitelist add với ID cần cho phép. CLI kiểm tra quyền, hỏi mật khẩu nếu chưa truyền, rồi gửi lệnh wl-add qua pipe; dịch vụ kiểm mật khẩu và lưu khối cấu hình mới."],
        ["3. Worker đọc lại", "Trong lần Tick tiếp theo, whitelist không rỗng nên Worker mở chính sách toàn cục, quét thiết bị và so các ID."],
        ["4. Phân loại", "ID khớp được giữ lại; ID không khớp bị eject. Nếu eject bị từ chối, code thử khóa/dismount volume rồi mới tới phương án vô hiệu hóa."],
        ["5. Tạm dừng khi cần", "Lệnh pause đặt một mốc hết hạn. Trong khoảng này Worker mở chặn; hết giờ thì tự trở lại chế độ whitelist."],
    ], widths=[3.2, 12.9], font_size=8.2)
    add_heading(doc, "Một số lệnh quản trị", 2)
    add_code(doc, "UsbGuard.exe status\nUsbGuard.exe devices\nUsbGuard.exe whitelist list\nUsbGuard.exe whitelist add <ID>\nUsbGuard.exe pause 15\nUsbGuard.exe resume")
    add_text(doc, "Có thể bỏ mật khẩu khỏi đối số để chương trình hỏi trực tiếp. Khi nhập ID chứa ký tự đặc biệt như dấu &, hãy đặt ID trong dấu nháy phù hợp với shell đang sử dụng.")
    add_heading(doc, "Những giới hạn cần nhớ", 2)
    add_bullet(doc, "Whitelist so khớp chuỗi trong ID; nếu dùng VID/PID, 2 thiết bị cùng model có thể cùng được phép. Serial phân biệt thiết bị tốt hơn nếu nhà sản xuất cung cấp serial ổn định.")
    add_bullet(doc, "Mục tiêu hiện tại là USB Mass Storage; không nên suy rộng rằng ứng dụng quản lý mọi giao thức USB như điện thoại/MTP hoặc CD/DVD.")
    add_bullet(doc, "Việc eject, dismount, nạp lại và chính sách driver phụ thuộc vào trạng thái Windows và quyền hệ thống; kịch bản cần USB vật lý phải được xác nhận trên máy có cổng USB.")
    add_callout(doc, "Tóm ý", "Luồng cần nắm: cấu hình xác định chế độ → Worker đánh thức bởi timer/WMI → Enforcer kiểm soát chính sách toàn cục → UsbDisks xử lý từng ổ → log và trạng thái phục vụ quản trị.")

    # Trang 9: trích code thật để người đọc lần theo luồng điều khiển.
    doc.add_page_break()
    add_page_title(doc, "09  |  Đọc code từng bước", "Từ điểm vào đến lựa chọn chế độ", "Các đoạn dưới được trích trực tiếp từ mã nguồn. Đọc điều kiện trước, sau đó theo lời gọi hàm để hiểu trách nhiệm của từng lớp.")
    add_heading(doc, "1. Chọn giao diện hay Windows Service", 2)
    add_excerpt(doc, "Program.cs", 22, 31)
    add_text(doc, "Khi không có đối số, Program kiểm tra Environment.UserInteractive. Nếu người dùng mở ứng dụng từ desktop, chương trình chạy Gui.Launch(). Khi Windows khởi động ứng dụng như dịch vụ, nó tạo Worker và giao Worker cho ServiceBase.Run(). Vì vậy cùng một file EXE có thể đóng 2 vai trò: giao diện quản lý và tiến trình dịch vụ.")
    add_heading(doc, "2. Chọn chế độ chặn theo whitelist", 2)
    add_excerpt(doc, "Worker.cs", 194, 206)
    add_text(doc, "cfg là bản cấu hình dịch vụ đang giữ trong bộ nhớ (ConfigStore). Whitelist.Count = 0 là điều kiện chặn toàn bộ nên gọi Enforcer.Block(). Nếu danh sách có mục, Worker phải mở chính sách chung bằng Enforcer.Unblock(); nếu vẫn khóa driver thì ngay cả USB nằm trong whitelist cũng không sử dụng được.")
    add_text(doc, "AfterUnblock() thử cho Windows nhận lại thiết bị sau khi vừa chuyển từ trạng thái chặn. Sau nhánh này, code tiếp tục quét các ổ USB và xử lý từng ổ theo kết quả so khớp ID.")
    add_callout(doc, "Điểm cần nhớ", "CLI và GUI thay đổi cấu hình; Worker đọc cấu hình rồi thi hành. Đóng cửa sổ quản lý không đồng nghĩa dừng Windows Service.", fill=PALE_TEAL)

    # Trang 10
    doc.add_page_break()
    add_page_title(doc, "10  |  Đọc code từng bước", "Vì sao thiết bị được cho phép hoặc bị gỡ?", "Có 2 câu hỏi riêng: ổ này có phải USB không, và nếu là USB thì ID của nó có được cho phép không? UsbDisks trả lời câu đầu; Whitelist trả lời câu sau.")
    add_heading(doc, "1. Nhận diện USB qua mô tả do Windows trả về", 2)
    add_text(doc, "Trong UsbDisks.Inspect(), code mở handle chỉ để hỏi thuộc tính, gọi IOCTL_STORAGE_QUERY_PROPERTY rồi đọc BusType từ STORAGE_DEVICE_DESCRIPTOR. Thuộc tính UsbDisk.IsUsb kiểm tra BusType == UsbDisks.BusTypeUsb; hằng BusTypeUsb bằng 7. UsbDisks.Scan() chỉ giữ các ổ có IsUsb = true.")
    add_text(doc, "Các bước này xuất hiện tại src/UsbDisks.cs: dòng 19, 70, 97 và 133–164. ID thiết bị và serial được gom vào danh sách Ids; danh sách đó là đầu vào cho hàm so khớp bên dưới.", size=9, color=GRAY, italic=True)
    add_heading(doc, "2. So khớp whitelist", 2)
    add_excerpt(doc, "Whitelist.cs", 19, 32)
    add_text(doc, "Vòng ngoài duyệt từng mục được cho phép; mục không hợp lệ bị bỏ qua. Vòng trong tìm mục đó trong các ID của thiết bị bằng IndexOf và không phân biệt hoa/thường. Chỉ cần 1 lần tìm thấy thì trả về true; đi hết các mục mà không có kết quả thì trả về false.")
    add_table(doc, ["Ví dụ", "Kết quả"], [
        ["ID chứa VID_0951&PID_1666; whitelist có VID_0951&PID_1666", "Khớp; được phép."],
        ["ID khác toàn bộ mục whitelist, hoặc whitelist rỗng", "Không khớp; Worker yêu cầu gỡ ổ."],
    ], widths=[12, 4.1], font_size=8.2)
    add_callout(doc, "3. Thiết bị không khớp sẽ đi đâu?", "Worker gọi UsbDisks.Eject(): thử eject → nếu thất bại, dismount/khóa volume và thử lại → nếu vẫn cần, vô hiệu hóa thiết bị bằng pnputil. Ổ đã bị khóa sẽ được giữ khóa để ngăn truy cập và được thử lại ở vòng sau. Mở chặn sẽ thả khóa và khôi phục các thiết bị ứng dụng từng vô hiệu hóa.")

    # Trang 11
    doc.add_page_break()
    add_page_title(doc, "11  |  Đọc code từng bước", "Mật khẩu được lưu và kiểm tra như thế nào?", "Auth chỉ làm việc với phép băm; AdminAuth kết hợp phép băm với trạng thái số lần sai và thời hạn khóa để phục vụ các thao tác quản trị.")
    add_heading(doc, "1. Tạo chuỗi băm để lưu", 2)
    add_excerpt(doc, "Auth.cs", 19, 25)
    add_text(doc, "salt là 16 byte ngẫu nhiên cho mỗi lần băm. Derive() tạo kết quả PBKDF2 32 byte; Iterations hiện bằng 600000. Các byte được đổi sang Base64 để lưu thành chuỗi gồm nhãn thuật toán, số vòng, salt và kết quả băm, ngăn cách bằng dấu $. Cùng mật khẩu nhưng salt khác nhau sẽ tạo chuỗi lưu khác nhau.")
    add_heading(doc, "2. Kiểm tra khi người quản trị nhập mật khẩu", 2)
    add_bullet(doc, "AdminAuth đọc AuthLockUntil; nếu còn trong thời gian khóa thì từ chối trước khi kiểm tra mật khẩu.")
    add_bullet(doc, "Auth.Verify tách chuỗi đã lưu, kiểm tra định dạng và số vòng, đọc lại salt rồi băm mật khẩu vừa nhập bằng đúng tham số đó.")
    add_bullet(doc, "ConstantTimeEquals so sánh 2 kết quả theo vòng lặp không dừng ngay khi có byte khác. Khớp thì AdminAuth xóa bộ đếm sai và có thể nâng cấp hash cũ; không khớp thì tăng AuthFails và tính thời gian khóa.")
    add_heading(doc, "3. Thời gian khóa tăng dần", 2)
    add_excerpt(doc, "Auth.cs", 52, 57)
    add_text(doc, "FreeAttempts = 4: 4 lần sai đầu chưa khóa. Lần sai thứ 5 khóa 30 giây; mỗi lần sai tiếp theo nhân đôi, đến mức trần 3600 giây. Bộ đếm nằm trong khối cấu hình do dịch vụ giữ; khóa Gate trong AdminAuth tuần tự hóa các lần kiểm tra đến từ nhiều giao diện cùng lúc.")
    add_callout(doc, "Đường đọc source để ôn lại", "Program → Worker.Tick → Enforcer / UsbDisks → Whitelist. Với một lệnh quản trị: Cli hoặc Gui → ControlClient → (pipe) → ControlServer trong dịch vụ → AdminAuth → Auth → ConfigStore. Với gỡ cài đặt: Installer.Uninstall → lệnh uninstall qua pipe → dịch vụ kiểm mật khẩu và tự dừng → khôi phục USB.", fill=PALE_TEAL)
    add_text(doc, "Các đoạn trích tương ứng mã nguồn 1.3 được đọc khi tạo tài liệu. Tài liệu giải thích cơ chế; không coi nội dung này là kết quả kiểm thử mới trên Windows.", size=8.5, color=GRAY, italic=True, after=0)

    docx = temp / "explanation.docx"
    doc.save(docx)
    soffice = "/Users/hungpham/homebrew/bin/soffice"
    subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(temp), str(docx)], check=True, capture_output=True, text=True)
    pdf_temp = temp / "explanation.pdf"
    if not pdf_temp.exists():
        raise RuntimeError("LibreOffice không tạo được PDF")
    shutil.copy2(pdf_temp, OUT)
    print(f"Đã tạo: {OUT} ({OUT.stat().st_size:,} byte)")
    shutil.rmtree(temp, ignore_errors=True)

if __name__ == "__main__":
    main()

