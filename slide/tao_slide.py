#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Slide UsbGuard 1.3, bản PowerPoint sửa được (chữ, bảng, biểu đồ là đối tượng gốc).
Kiểu trình bày báo cáo: nền trắng, tiêu đề là câu kết luận, kẻ mảnh, 1 màu nhấn.
Số liệu kiểm thử đọc từ tests/ket-qua qua report/ket_qua.py, không gõ tay.
Chạy: python3 slide/tao_slide.py  ->  slide/SLIDE-UsbGuard.pptx + .pdf (cần LibreOffice)
"""
import sys, pathlib, shutil, subprocess
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.oxml.ns import qn

HERE = pathlib.Path(__file__).parent.resolve()
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "report"))
import ket_qua as kq

K22, K25 = kq.tich_hop(2022), kq.tich_hop(2025)
W10, W11 = kq.e2e(10), kq.e2e(11)
U22, U25 = kq.unit(2022), kq.unit(2025)
for _d in (K22, K25, W10, W11, U22, U25):
    if _d["dat"] != _d["tong"]:
        raise SystemExit(f"[LỖI] Có ca không đạt: {_d['_tep']}")
SO_TEP, SO_DONG = len(kq.ma_nguon()), sum(n for _, n in kq.ma_nguon())
HINH = ROOT / "report" / "hinh"
ANH11 = ROOT / "tests" / "ket-qua" / "e2e-usb" / "anh-windows-11"
TONG = 20


def ca(d, ma):
    c = d["theo_ma"][ma]
    if not c["dat"]:
        raise SystemExit(f"[LỖI] {ma} không đạt trong {d['_tep']}")
    return c


def ms(d, ma, mau=r"(\d+) ms"):
    v = kq.so_ms(ca(d, ma)["chi_tiet"], mau)
    if v is None:
        raise SystemExit(f"[LỖI] Không đọc được số ms của {ma}")
    return v


def vn(x, nd=1):
    if isinstance(x, int):
        return f"{x:,}".replace(",", ".")
    return f"{x:.{nd}f}".replace(".", ",")


def giay(v):
    return vn(v / 1000, 1) + " giây"


RAM_MAX = vn(max(K22["ram_max_mb"], K25["ram_max_mb"]))
RAM_MIN = vn(min(K22["ram_tb_mb"], K25["ram_tb_mb"]))
CPU = vn(max(K22["cpu_pct"], K25["cpu_pct"]), 2)
TC44_22, TC44_25 = ms(K22, "TC44"), ms(K25, "TC44")

# Ảnh cắt sẵn từ ảnh chụp thật
_ANH = HERE / "_anh"
_ANH.mkdir(exist_ok=True)
Image.open(HINH / "e10-whitelist-chan-usb-la.png").crop((330, 250, 970, 570)).save(_ANH / "e10-cat.png")
Image.open(ANH11 / "gui-quan-ly.png").crop((190, 57, 1090, 688)).save(_ANH / "gui.png")
Image.open(ANH11 / "setup-1-dieu-khoan.png").crop((342, 141, 938, 603)).save(_ANH / "setup.png")

# ---------------- Bảng màu, chữ ----------------
def C(h):
    return RGBColor.from_string(h)

NAVY, INK, MUTED, RULE, SOFT = C("0B2545"), C("1F2933"), C("66707A"), C("C9CED6"), C("F2F4F7")
ACC, RED, GREEN, AMBER, WHITE = C("1F5FBF"), C("B42318"), C("137A3E"), C("B54708"), C("FFFFFF")
FONT, MONO = "Arial", "Courier New"
W, H = 13.333, 7.5
L, R = 0.65, 13.333 - 0.65
CW = R - L

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]

PHAN = {2: "Đặt vấn đề", 3: "Đặt vấn đề", 4: "Thiết kế", 5: "Thiết kế", 6: "Thiết kế", 7: "Thiết kế",
        8: "Thiết kế", 9: "Thiết kế", 10: "Triển khai", 11: "Triển khai", 12: "Triển khai",
        13: "Kiểm thử", 14: "Kiểm thử", 15: "Kiểm thử", 16: "Kiểm thử", 17: "Kiểm thử",
        18: "Kết luận", 19: "Kết luận"}


def _run(p, text, size, color, bold=False, font=FONT, italic=False):
    r = p.add_run()
    r.text = text
    f = r.font
    f.name, f.size, f.bold, f.italic = font, Pt(size), bold, italic
    f.color.rgb = color
    return r


def text(s, x, y, w, h, paras, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space=6, line=1.12, font=FONT):
    """paras: chuỗi, hoặc list đoạn; mỗi đoạn là chuỗi hoặc list (chữ, {tuỳ chọn})."""
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    if isinstance(paras, str):
        paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line
        if i:
            p.space_before = Pt(space)
        runs = [(para, {})] if isinstance(para, str) else para
        for t, o in runs:
            _run(p, t, o.get("size", size), o.get("color", color), o.get("bold", bold),
                 o.get("font", font), o.get("italic", False))
    return tb


def flat(sh):
    """Bỏ bóng đổ theo theme (LibreOffice/PowerPoint vẽ bóng cho hình mặc định)."""
    spPr = sh._element.spPr
    for e in spPr.findall(qn("a:effectLst")):
        spPr.remove(e)
    spPr.append(spPr.makeelement(qn("a:effectLst"), {}))
    st = sh._element.find(qn("p:style"))
    if st is not None:
        sh._element.remove(st)
    return sh


def rect(s, x, y, w, h, fill=None, line=None, lw=0.75, shape=MSO_SHAPE.RECTANGLE):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
    return flat(sh)


def hline(s, x, y, w, color=RULE, lw=0.75):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(y), Inches(x + w), Inches(y))
    c.line.color.rgb, c.line.width = color, Pt(lw)
    return flat(c)


def vline(s, x, y, h, color=RULE, lw=0.75):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(y), Inches(x), Inches(y + h))
    c.line.color.rgb, c.line.width = color, Pt(lw)
    return flat(c)


def arrow(s, x1, y1, x2, y2, color=MUTED, lw=1.25):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb, c.line.width = color, Pt(lw)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return flat(c)


def picture(s, path, x, y, w=None, h=None, border=True):
    """Đặt ảnh vừa khung (x, y, w, h), giữ tỉ lệ, căn giữa."""
    iw, ih = Image.open(path).size
    if w and h:
        k = min(w / iw, h / ih)
        pw, ph = iw * k, ih * k
        x, y = x + (w - pw) / 2, y + (h - ph) / 2
    elif w:
        pw, ph = w, w * ih / iw
    else:
        pw, ph = h * iw / ih, h
    pic = s.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(pw), Inches(ph))
    if border:
        pic.line.color.rgb, pic.line.width = RULE, Pt(0.75)
    return x, y, pw, ph


def _cell(c, paras, size, color, bold, fill, align, font=FONT):
    c.fill.solid()
    c.fill.fore_color.rgb = fill
    c.margin_left = c.margin_right = Inches(0.12)
    c.margin_top = c.margin_bottom = Inches(0.06)
    c.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf = c.text_frame
    tf.word_wrap = True
    if isinstance(paras, str):
        paras = [[(paras, {})]]
    elif isinstance(paras, list) and paras and isinstance(paras[0], tuple):
        paras = [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for t, o in para:
            _run(p, t, o.get("size", size), o.get("color", color), o.get("bold", bold), o.get("font", font))


def _borders(cell, color="C9CED6", sides=("B",), w=9525):
    tcPr = cell._tc.get_or_add_tcPr()
    for side in ("L", "R", "T", "B"):
        tag = qn(f"a:ln{side}")
        for old in tcPr.findall(tag):
            tcPr.remove(old)
        ln = tcPr.makeelement(tag, {"w": str(w if side in sides else 0)})
        if side in sides:
            sf = ln.makeelement(qn("a:solidFill"), {})
            sf.append(sf.makeelement(qn("a:srgbClr"), {"val": color}))
            ln.append(sf)
        else:
            ln.append(ln.makeelement(qn("a:noFill"), {}))
        tcPr.append(ln)


def table(s, x, y, widths, rows, size=15, row_h=0.5, head_h=0.48, aligns=None, head=True):
    """Bảng kiểu báo cáo: tiêu đề chữ đậm trên nền xám nhạt, kẻ ngang mảnh, không kẻ dọc."""
    n, m = len(rows), len(widths)
    shp = s.shapes.add_table(n, m, Inches(x), Inches(y), Inches(sum(widths)),
                             Inches(head_h + row_h * (n - 1)))
    tbl = shp.table
    tblPr = tbl._tbl.tblPr
    for k in ("firstRow", "bandRow"):
        tblPr.set(k, "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is not None:
        sid.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # No Style, Table Grid -> ta tự kẻ
    for j, wd in enumerate(widths):
        tbl.columns[j].width = Inches(wd)
    aligns = aligns or [PP_ALIGN.LEFT] * m
    for i, row in enumerate(rows):
        tbl.rows[i].height = Inches(head_h if (i == 0 and head) else row_h)
        for j in range(m):
            v = row[j] if j < len(row) else ""
            if i == 0 and head:
                _cell(tbl.cell(i, j), v, size - 2, MUTED, True, SOFT, aligns[j])
                _borders(tbl.cell(i, j), "0B2545", ("B",), 12700)
            else:
                _cell(tbl.cell(i, j), v, size, INK, False, WHITE, aligns[j])
                _borders(tbl.cell(i, j), "C9CED6", ("B",), 9525)
    return shp


def DAT(t="Đạt"):
    return [(t, {"bold": True, "color": GREEN})]


def slide(n, title, sub=None):
    s = prs.slides.add_slide(BLANK)
    text(s, L, 0.42, 6, 0.3, PHAN[n], size=12, color=ACC, bold=True)
    text(s, L, 0.72, CW, 0.75, title, size=27, color=NAVY, bold=True, anchor=MSO_ANCHOR.TOP, line=1.0)
    yb = 1.42
    if sub:
        text(s, L, 1.38, CW, 0.4, sub, size=15, color=MUTED)
        yb = 1.86
    hline(s, L, yb, CW, NAVY, 1.0)
    # chân trang
    hline(s, L, 7.0, CW, RULE, 0.5)
    text(s, L, 7.08, 8, 0.3, "UsbGuard 1.3  ·  Seminar chuyên đề  ·  Trường Đại học Sài Gòn", size=10, color=MUTED)
    text(s, R - 2, 7.08, 2, 0.3, f"{n} / {TONG}", size=10, color=MUTED, align=PP_ALIGN.RIGHT)
    return s


def num_list(s, x, y, w, items, size=16, gap=0.18, num_color=ACC, lead_color=NAVY):
    """Danh sách có tiêu đề đậm + mô tả. items: (tiêu đề, mô tả)."""
    paras = []
    for i, (a, b) in enumerate(items):
        paras.append([(a, {"bold": True, "color": lead_color, "size": size + 1})])
        paras.append([(b, {"color": INK})])
    tb = text(s, x, y, w, 4.8, paras, size=size, space=0, line=1.15)
    tf = tb.text_frame
    for i, p in enumerate(tf.paragraphs):
        p.space_before = Pt(0 if i == 0 else (gap * 72 if i % 2 == 0 else 3))
    return tb


# =========================== 1. Bìa ===========================
s = prs.slides.add_slide(BLANK)
rect(s, 7.55, 0, W - 7.55, H, fill=NAVY)
picture(s, HINH / "logo-sgu.png", L, 0.6, h=0.95, border=False)
text(s, L + 1.4, 0.68, 5, 0.9, [[("Trường Đại học Sài Gòn", {"bold": True, "color": NAVY})],
                                 "Khoa Công nghệ Thông tin"], size=15, space=2)
text(s, L, 2.3, 6.6, 0.35, "Seminar chuyên đề", size=15, color=ACC, bold=True)
text(s, L, 2.7, 6.6, 1.0, "UsbGuard 1.3", size=54, color=NAVY, bold=True, line=1.0)
text(s, L, 3.75, 6.5, 1.3, "Ngăn cắm USB trên Windows bằng dịch vụ không tắt được",
     size=24, color=INK, line=1.15)
hline(s, L, 5.25, 1.2, ACC, 2.5)
text(s, L, 5.5, 6.6, 1.2, [[("Sinh viên thực hiện: ", {"color": MUTED}), ("Phạm Văn Hưng", {"bold": True})],
                           [("MSSV: ", {"color": MUTED}), ("3120410225", {})],
                           [("Thời gian: ", {"color": MUTED}), ("Tháng 12 năm 2026", {})]], size=15, space=4)
picture(s, _ANH / "gui.png", 8.05, 1.35, w=4.75, h=3.6, border=False)
text(s, 8.05, 5.25, 4.75, 1.0, [[("Giao diện quản lý trên Windows 11", {"bold": True, "color": WHITE})],
                               [("Ảnh chụp từ lần kiểm thử cắm USB thật", {"color": C("AEBBCC")})]],
     size=13, space=3)

# =========================== 2. Vấn đề ===========================
s = slide(2, "1 chiếc USB, vài phút, và dữ liệu đã ra khỏi công ty")
cols = [("Rò rỉ dữ liệu", "USB nhỏ, chép hàng chục GB tài liệu nội bộ trong vài phút, không để lại dấu vết trên mạng."),
        ("Đưa mã độc vào", "USB mang mã độc vượt qua cả mạng tách biệt với Internet (air-gapped)."),
        ("Bài học Stuxnet", "Năm 2010, sâu Stuxnet theo USB vào nhà máy Natanz, phá hỏng máy ly tâm làm giàu uranium.")]
cw = (CW - 0.8) / 3
for i, (a, b) in enumerate(cols):
    x = L + i * (cw + 0.4)
    if i:
        vline(s, x - 0.2, 1.95, 2.3)
    text(s, x, 1.95, cw, 0.5, a, size=20, color=NAVY, bold=True)
    text(s, x, 2.5, cw, 1.8, b, size=17, color=INK, line=1.2)
rect(s, L, 4.75, CW, 1.85, fill=SOFT)
rect(s, L, 4.75, 0.07, 1.85, fill=ACC)
text(s, L + 0.4, 4.95, CW - 0.7, 1.6,
     [[("Khoảng trống", {"bold": True, "color": NAVY, "size": 18})],
      "Windows Home và Pro không có công cụ chặn USB đi kèm. GPO, Intune chỉ tiện trên bản Enterprise và cần máy chủ quản lý.",
      [("Cần 1 phần mềm tự chạy trên từng máy, người dùng không tự tắt được.", {"bold": True})]],
     size=17, space=6, line=1.15)

# =========================== 3. Mục tiêu ===========================
s = slide(3, "4 mục tiêu, mỗi mục đều đo được bằng kiểm thử")
table(s, L, 1.75, [3.1, 5.9, 3.03], [
    ["Mục tiêu", "Chỉ tiêu đạt", "Kiểm bằng"],
    [[("Chặn ngay khi cắm", {"bold": True})], "Ổ USB, ổ cứng di động, đầu đọc thẻ không hiện trong This PC, chậm nhất 2 giây", "Ca E03, E10 cắm USB thật"],
    [[("Không gián đoạn", {"bold": True})], "Chuột, bàn phím vẫn dùng được: chỉ chặn thiết bị lưu trữ (lớp USB 08)", "Ca E05 cắm USB thật"],
    [[("Không tắt được", {"bold": True})], "Admin dừng nhận lỗi 1052, người dùng thường nhận lỗi 5, bị kill thì tự chạy lại", "Kiểm thử tích hợp TC08 đến TC11"],
    [[("Quản trị có mật khẩu", {"bold": True})], "3 chế độ: chặn tất cả, danh sách cho phép, tạm dừng có hạn giờ; đổi chế độ phải nhập mật khẩu", "Unit test, TC35 đến TC37"],
], size=16, row_h=1.15, head_h=0.5)

# =========================== 4. Kiến trúc 3 tầng ===========================
s = slide(4, "3 lớp chặn nối tiếp: lọt lớp này vẫn còn lớp sau")
y0, bh = 2.05, 2.05
text(s, L, y0 + 0.75, 1.35, 0.6, "USB cắm vào", size=16, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
tangs = [("Tầng 1", "Tắt driver", "USBSTOR, UASPStor đặt Start = 4: Windows không nạp driver ổ USB"),
         ("Tầng 2", "Chính sách", "Removable Storage Deny_All = 1: cấm đọc, ghi, chạy tệp"),
         ("Tầng 3", "Cấm cài thiết bị", "Cấm cài mọi thiết bị lưu trữ lớp 08; chuột, phím thuộc lớp khác")]
bx, bw, gap = L + 1.6, 2.65, 0.45
for i, (a, b, c) in enumerate(tangs):
    x = bx + i * (bw + gap)
    rect(s, x, y0, bw, bh, fill=WHITE, line=NAVY, lw=1.0)
    rect(s, x, y0, bw, 0.08, fill=ACC)
    text(s, x + 0.2, y0 + 0.25, bw - 0.4, 0.3, a, size=12, color=ACC, bold=True)
    text(s, x + 0.2, y0 + 0.55, bw - 0.4, 0.4, b, size=18, color=NAVY, bold=True)
    text(s, x + 0.2, y0 + 1.0, bw - 0.4, 1.0, c, size=13.5, color=INK, line=1.15)
    arrow(s, x - gap + 0.05, y0 + bh / 2, x - 0.05, y0 + bh / 2)
xe = bx + 3 * (bw + gap) - gap
arrow(s, xe + 0.05, y0 + bh / 2, xe + gap - 0.05, y0 + bh / 2)
text(s, xe + gap - 0.05, y0 + 0.7, R - xe - gap + 0.05, 0.7, "Không có ổ trong This PC", size=16, color=GREEN, bold=True,
     align=PP_ALIGN.CENTER)
rect(s, L, 4.55, CW, 1.25, fill=NAVY)
text(s, L + 0.35, 4.72, CW - 0.7, 1.0,
     [[("Dịch vụ UsbGuard canh liên tục dưới quyền SYSTEM", {"bold": True, "size": 18})],
      [(f"USB lọt qua thì gỡ ngay (ổ đang mở tệp thì buộc tháo). Ai sửa Registry để mở lại, dịch vụ đặt lại sau {giay(K22['tu_sua_ms'])} (Server 2022).", {})]],
     size=15, color=WHITE, space=5)
text(s, L, 6.05, CW, 0.4, f"Mã nguồn: {SO_TEP} tệp C#, {vn(SO_DONG)} dòng, .NET Framework 4.8, không cần cài thêm thư viện.",
     size=14, color=MUTED)

# =========================== 5. 3 chế độ ===========================
s = slide(5, "3 chế độ hoạt động, nhìn màu là biết máy đang ở chế độ nào")
modes = [(RED, "Chặn tất cả", "Mặc định sau khi cài", "Mọi USB lưu trữ cắm vào đều bị chặn. Bật đủ 3 tầng."),
         (ACC, "Danh sách cho phép", "Khi có ít nhất 1 USB được phép", "Chỉ USB đúng số serial trong danh sách dùng được, USB khác vẫn bị gỡ."),
         (AMBER, "Tạm dừng", "Từ 1 đến 1.440 phút", "Mở mọi USB để chép dữ liệu. Hết giờ tự quay về chế độ trước đó.")]
for i, (col, a, b, c) in enumerate(modes):
    x = L + i * (cw + 0.4)
    rect(s, x, 1.95, cw, 0.09, fill=col)
    text(s, x, 2.25, cw, 0.5, a, size=22, color=NAVY, bold=True)
    text(s, x, 2.8, cw, 0.4, b, size=15, color=col, bold=True)
    text(s, x, 3.3, cw, 1.6, c, size=17, color=INK, line=1.2)
hline(s, L, 5.25, CW)
text(s, L, 5.45, CW, 1.0, [[("Đổi chế độ nào cũng cần mật khẩu quản trị. ", {"bold": True}),
                           ("Không phải khởi động lại dịch vụ hay máy; dịch vụ đọc cấu hình mới ngay.", {})]],
     size=17, color=INK)

# =========================== 6. Không tắt được ===========================
s = slide(6, "Thử tắt UsbGuard: hoặc bị từ chối, hoặc tự chạy lại")
M = {"font": MONO, "size": 14}
table(s, L, 1.75, [2.35, 4.6, 5.08], [
    ["Ai thử", "Lệnh", "Kết quả"],
    ["Administrator", [("sc stop UsbGuard", M)], [("Lỗi 1052", {"bold": True, "color": RED}), (": dịch vụ đặt CanStop = false", {})]],
    ["Người dùng thường", [("sc stop | config | delete", M)], [("Lỗi 5", {"bold": True, "color": RED}), (": phân quyền dịch vụ chặn", {})]],
    ["Administrator", [("taskkill /F /IM UsbGuard.exe", M)], [("Tự chạy lại", {"bold": True, "color": GREEN}), (f" sau {giay(K22['chay_lai_ms'])} (2022), {giay(K25['chay_lai_ms'])} (2025)", {})]],
    ["Administrator", [("sc config UsbGuard start= disabled", M)], [("Lỗi 5", {"bold": True, "color": RED}), (": không đổi sang Disabled được", {})]],
    ["Quản trị viên", [("UsbGuard.exe uninstall", M)], [("Gỡ được", {"bold": True, "color": NAVY}), (" khi nhập đúng mật khẩu: cách duy nhất", {})]],
], size=15, row_h=0.72, head_h=0.48)
text(s, L, 6.2, CW, 0.5, "UsbGuard là phần mềm quản lý công khai: hiện trong Services, có trình gỡ; không giấu mình như rootkit.",
     size=14, color=MUTED)

# =========================== 7. Bản 1.3 ===========================
s = slide(7, "Bản 1.3: Admin không còn sửa được cấu hình trong Registry")
rect(s, L, 1.8, 3.75, 4.85, fill=SOFT)
rect(s, L, 1.8, 0.07, 4.85, fill=RED)
text(s, L + 0.35, 2.0, 3.2, 4.5,
     [[("Lỗi ở bản 1.2.1", {"bold": True, "color": RED, "size": 18})],
      "Admin mở regedit, sửa mã băm mật khẩu và danh sách cho phép.",
      "Kết quả: tự đặt mật khẩu mới, tự cho phép USB của mình mà không cần biết mật khẩu cũ.",
      [("Người dùng phát hiện và báo lỗi.", {"color": MUTED, "size": 14})]], size=16, space=10, line=1.2)
num_list(s, 4.85, 1.85, 7.8, [
    ("1.  Mã hoá DPAPI dưới tài khoản SYSTEM", "Mật khẩu, danh sách cho phép, hạn tạm dừng gộp 1 khối cấu hình; chỉ SYSTEM giải mã được."),
    ("2.  Khoá Registry chỉ SYSTEM được ghi", "Administrators chỉ đọc: reg add, reg delete, Set-Acl đều bị từ chối."),
    ("3.  Mọi lệnh đi qua named pipe", "Giao diện và dòng lệnh gửi yêu cầu; dịch vụ tự kiểm mật khẩu rồi mới ghi."),
    ("4.  Tự ghi lại khi bị đụng", f"Ai chiếm quyền rồi ghi đè khối giả: dịch vụ dọn và ghi lại sau {giay(TC44_22)} (Server 2022)."),
], size=15, gap=0.16)
text(s, 4.85, 6.25, 7.8, 0.4, [[("Kiểm chứng: ", {"bold": True, "color": NAVY}),
                               ("7 ca TC41 đến TC47 đạt trên Server 2022 và 2025.", {})]], size=15)

# =========================== 8. Mật khẩu ===========================
s = slide(8, "Mật khẩu: khó dò offline, khó đoán online")
num_list(s, L, 1.85, 4.6, [
    ("600.000 vòng PBKDF2-SHA256", "Mỗi lần thử tốn thời gian, dò hàng loạt rất chậm."),
    ("Muối ngẫu nhiên 16 byte", "Cùng mật khẩu, mỗi máy ra mã băm khác nhau."),
    ("So sánh thời gian hằng", "Không lộ mật khẩu qua thời gian phản hồi."),
    ("Mã băm SHA1 cũ tự nâng cấp", "Ở lần nhập đúng kế tiếp."),
], size=15, gap=0.2)
cd = CategoryChartData()
cd.categories = [str(i) for i in range(5, 13)]
cd.add_series("Phút bị khoá", (0.5, 1, 2, 4, 8, 16, 32, 60))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(5.7), Inches(2.15), Inches(R - 5.7), Inches(4.0), cd)
ch = gf.chart
ch.has_legend = False
ch.has_title = False
pl = ch.plots[0]
pl.gap_width = 55
pl.has_data_labels = True
dl = pl.data_labels
dl.number_format, dl.number_format_is_linked = '[<1]"0,5";0', False
dl.position = XL_LABEL_POSITION.OUTSIDE_END
dl.font.size, dl.font.name, dl.font.color.rgb, dl.font.bold = Pt(12), FONT, INK, True
ser = pl.series[0]
ser.format.fill.solid()
ser.format.fill.fore_color.rgb = ACC
ca_ax, va = ch.category_axis, ch.value_axis
ca_ax.tick_labels.font.size, ca_ax.tick_labels.font.name = Pt(12), FONT
ca_ax.format.line.color.rgb = RULE
va.visible = False
va.has_major_gridlines = False
text(s, 5.7, 1.8, R - 5.7, 0.35, "Thời gian khoá (phút) sau mỗi lần nhập sai liên tiếp", size=14, color=NAVY, bold=True)
text(s, 5.7, 6.2, R - 5.7, 0.4, "Lần nhập sai thứ 5 đến 12. Dịch vụ tự đếm, dùng chung cho giao diện, dòng lệnh và trình gỡ.",
     size=12.5, color=MUTED)

# =========================== 9. Gỡ cài ===========================
s = slide(9, "Gỡ cài đặt: 5 bước, máy trở về như chưa cài")
steps = [("Xác thực", "Quyền Admin (UAC), gửi mật khẩu qua named pipe"),
         ("Dịch vụ kiểm", "Đúng mật khẩu: trả quyền khoá cấu hình, tự dừng"),
         ("Chờ dừng", "Tối đa 20 giây tới khi dịch vụ STOPPED"),
         ("Trả lại", "USBSTOR Start = 3, xoá Deny_All, bật lại USB bị chặn"),
         ("Dọn", "Xoá khoá Registry và thư mục cài")]
sw = CW / 5
yc = 2.35
hline(s, L + sw / 2, yc, CW - sw, RULE, 1.5)
for i, (a, b) in enumerate(steps):
    cx = L + sw * i + sw / 2
    o = rect(s, cx - 0.32, yc - 0.32, 0.64, 0.64, fill=NAVY if i < 4 else GREEN, shape=MSO_SHAPE.OVAL)
    tf = o.text_frame
    tf.margin_left = tf.margin_right = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    _run(p, str(i + 1), 18, WHITE, True)
    text(s, cx - sw / 2 + 0.1, yc + 0.6, sw - 0.2, 0.45, a, size=18, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    text(s, cx - sw / 2 + 0.15, yc + 1.1, sw - 0.3, 1.4, b, size=15, color=INK, align=PP_ALIGN.CENTER, line=1.2)
rect(s, L, 5.0, CW, 1.4, fill=SOFT)
rect(s, L, 5.0, 0.07, 1.4, fill=ACC)
text(s, L + 0.4, 5.2, CW - 0.7, 1.1,
     [[("Chỉ xoá đúng mục do UsbGuard tạo", {"bold": True, "color": NAVY, "size": 17})],
      f"Không đụng chính sách USB quản trị viên đặt từ trước. Gỡ xong sau {giay(K22['go_ms'])} (Server 2022)."],
     size=16, space=5)

# =========================== 10. GUI ===========================
s = slide(10, "Giao diện quản lý: 1 cửa sổ làm đủ mọi việc")
picture(s, _ANH / "gui.png", L, 1.75, w=7.0, h=4.95)
num_list(s, 8.05, 1.85, R - 8.05, [
    ("Thanh màu theo chế độ", "Đỏ là chặn tất cả, xanh là danh sách cho phép, vàng là tạm dừng."),
    ("Cho phép 1 USB bằng 1 nút", "Chọn USB đang cắm, không cần rút ra cắm lại."),
    ("3 tab", "USB đang cắm, danh sách cho phép, nhật ký."),
    ("Mọi thao tác hỏi mật khẩu", "Dịch vụ kiểm; sai 5 lần liên tiếp thì khoá."),
], size=15, gap=0.22)

# =========================== 11. USB lạ ===========================
s = slide(11, "Cắm USB lạ: hiện 1 thông báo, ổ đĩa không xuất hiện")
picture(s, _ANH / "e10-cat.png", L, 1.85, w=7.0, h=4.2)
text(s, L, 6.3, 7.0, 0.4, "Ảnh từ ca E10: máy đã cho phép 1 USB, cắm thêm USB khác thì bị chặn.", size=12.5, color=MUTED)
num_list(s, 8.05, 1.85, R - 8.05, [
    ("Thông báo tiếng Việt", "Ghi đúng tên thiết bị và cách xin cấp quyền."),
    ("Không có ổ trong This PC", "Không đọc, không ghi, không chạy được tệp."),
    ("USB được phép vẫn dùng", "Chỉ USB lạ bị gỡ; USB trong danh sách hoạt động bình thường."),
], size=15, gap=0.25)

# =========================== 12. Bộ cài ===========================
s = slide(12, "Bộ cài setup.exe: cài như 1 phần mềm bình thường")
picture(s, _ANH / "setup.png", L, 1.85, w=5.6, h=4.4)
num_list(s, 6.75, 1.85, R - 6.75, [
    ("1.  Chọn thư mục", "Mặc định trong Program Files."),
    ("2.  Đặt mật khẩu quản trị", "Nhập 2 lần, ít nhất 8 ký tự."),
    ("3.  Cài dịch vụ", "Dịch vụ chạy ngay, chặn USB từ lúc này."),
    ("4.  Xong", "Có lối tắt ở Start Menu và Desktop."),
], size=15, gap=0.16)
rect(s, 6.75, 5.55, R - 6.75, 0.85, fill=SOFT)
text(s, 6.95, 5.62, R - 7.15, 0.75, [[("Cài hàng loạt cho bộ phận IT", {"bold": True, "color": NAVY, "size": 13})],
                                    [("UsbGuard-Setup-1.3.0.exe /VERYSILENT /ADMINPW=...", {"font": MONO, "size": 12})]],
     size=14, space=3)


# =========================== 13. Kiểm thử 4 cấp ===========================
def kpi_row(s, y, items, h=1.55):
    kw = CW / len(items)
    for i, (big, lab, note) in enumerate(items):
        x = L + i * kw
        if i:
            vline(s, x, y + 0.05, h - 0.1)
        pad = 0 if i == 0 else 0.3
        text(s, x + pad, y, kw - pad - 0.15, 0.75, big, size=38, color=NAVY, bold=True, line=1.0)
        text(s, x + pad, y + 0.78, kw - pad - 0.15, 0.35, lab, size=15, color=INK, bold=True)
        text(s, x + pad, y + 1.12, kw - pad - 0.15, 0.6, note, size=13, color=MUTED, line=1.1)


s = slide(13, "Kiểm thử 4 cấp, tất cả các ca đều đạt")
kpi_row(s, 1.85, [(f"{U22['dat']}/{U22['tong']}", "Unit test", "Server 2022 và 2025"),
                  (f"{K22['dat']}/{K22['tong']}", "Tích hợp", "Server 2022 và 2025"),
                  (f"{W10['dat']}/{W10['tong']}", "Cắm USB thật", "Windows 10 và 11"),
                  ("7/7", "Máy thật", "Bản 1.1.0, USB vật lý")])
table(s, L, 3.85, [2.4, 6.8, 2.83], [
    ["Cấp", "Kiểm cái gì", "Kết quả"],
    ["Unit test", "Băm mật khẩu, khoá chống dò, so khớp danh sách cho phép", DAT(f"{U22['dat']}/{U22['tong']} đạt")],
    ["Tích hợp", "Cài thật, thử tắt, sửa Registry, đo RAM và CPU, gỡ cài", DAT(f"{K22['dat']}/{K22['tong']} đạt")],
    ["Cắm USB thật", "Cài bằng setup.exe, cắm và rút USB vào máy ảo", DAT(f"{W10['dat']}/{W10['tong']} đạt")],
    ["Máy thật", "Thành viên nhóm thử với USB vật lý", DAT("7/7 đạt")],
], size=14, row_h=0.52, head_h=0.42)
text(s, L, 6.55, CW, 0.35, "Chạy tự động trên GitHub Actions; số liệu trong slide đọc thẳng từ tệp kết quả của lần chạy cuối.",
     size=12, color=MUTED)

# =========================== 14. Server ===========================
s = slide(14, f"Windows Server 2022 và 2025: {K22['dat']}/{K22['tong']} ca tích hợp đạt")
kpi_row(s, 1.85, [(f"{K22['dat']}/{K22['tong']}", "Ca đạt", "Trên cả 2 bản Windows Server"),
                  ("1052", "Mã lỗi khi dừng", "Admin gửi sc stop, dịch vụ vẫn chạy"),
                  (f"{RAM_MAX} MB", "RAM cao nhất", "Yêu cầu dưới 50 MB"),
                  (f"{CPU}%", "CPU trung bình", "Yêu cầu dưới 1%")])
table(s, L, 4.0, [6.43, 2.8, 2.8], [
    ["Đo trong kiểm thử tích hợp", "Server 2022", "Server 2025"],
    ["Bị taskkill, dịch vụ chạy lại sau", [(giay(K22['chay_lai_ms']), {"bold": True})], [(giay(K25['chay_lai_ms']), {"bold": True})]],
    ["Sửa Registry để mở USB, tự đặt lại sau", [(giay(K22['tu_sua_ms']), {"bold": True})], [(giay(K25['tu_sua_ms']), {"bold": True})]],
    ["Ghi đè cấu hình giả (TC44), dọn sau", [(giay(TC44_22), {"bold": True})], [(giay(TC44_25), {"bold": True})]],
], size=16, row_h=0.62, head_h=0.45, aligns=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER])

# =========================== 15. E2E ===========================
s = slide(15, f"Cắm USB thật: {W10['dat']}/{W10['tong']} ca đạt trên Windows 10 và 11")
kb = [("E03", "Chặn tất cả: cắm USB không có ổ, không ghi được"),
      ("E05", "Chuột, bàn phím vẫn chạy"),
      ("E06", "Tạm dừng: USB đang cắm dùng được ngay"),
      ("E10", "Danh sách cho phép: USB lạ bị gỡ, USB được phép dùng được"),
      ("E14", "Kill dịch vụ khi đang cắm: chạy lại, USB vẫn bị chặn"),
      ("E16", "Gỡ đúng mật khẩu: USB dùng lại được"),
      ("E19", "USB đã bị Windows tháo: cho phép là tự hiện lại")]
rows = [["Ca", "Kịch bản (7 trong 21 ca)", "Windows 10", "Windows 11"]]
for ma, mo in kb:
    ca(W10, ma), ca(W11, ma)
    rows.append([[(ma, {"bold": True, "color": NAVY})], mo, DAT(), DAT()])
table(s, L, 1.75, [1.0, 7.83, 1.6, 1.6], rows, size=15, row_h=0.57, head_h=0.45,
      aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER])
text(s, L, 6.45, CW, 0.4, "Máy ảo QEMU, USB cắm nóng bằng lệnh device_add, cài bằng đúng setup.exe gửi người dùng.",
     size=12.5, color=MUTED)

# =========================== 16. 3 lỗi ===========================
s = slide(16, "3 lỗi chỉ lộ ra khi cắm USB thật, đã sửa")
table(s, L, 1.75, [3.3, 4.6, 4.13], [
    ["Tình huống", "Biểu hiện", "Cách sửa"],
    [[("USB đang mở tệp", {"bold": True})], "Windows từ chối tháo ổ khi bật lại chặn", "Khoá và tháo ổ trước rồi mới eject"],
    [[("pnputil trả mã 3010", {"bold": True})], "Thiết bị bị tắt hẳn, cho phép lại vẫn không lên", "Ghi nhận mã 3010; bỏ chặn thì bật lại thiết bị"],
    [[("Cắm lần đầu lúc đang chặn", {"bold": True})], "Windows ghi “cài thất bại”; cho phép xong vẫn không có ổ", "Xoá nút thiết bị rồi quét lại phần cứng"],
], size=16, row_h=1.0, head_h=0.48)
rect(s, L, 5.35, CW, 1.15, fill=SOFT)
rect(s, L, 5.35, 0.07, 1.15, fill=AMBER)
text(s, L + 0.4, 5.5, CW - 0.7, 0.9,
     [[("Vì sao cần cấp kiểm thử cắm USB thật? ", {"bold": True, "color": NAVY}),
       ("Máy Windows Server trên CI không có USB nên không thấy 3 lỗi này.", {})]], size=16, anchor=MSO_ANCHOR.MIDDLE)

# =========================== 17. Dòng thời gian ===========================
s = slide(17, "Góp ý từ người dùng thật dẫn tới 4 lần nâng cấp")
vers = [("v1.1.0", "Thử trên máy thật", "7/7 kịch bản đạt; phát hiện USB bị Windows tháo không tự hiện lại."),
        ("v1.2", "Tự rút ra cắm lại cổng", "Nhớ hub, số cổng; cho phép là USB hiện lại (E19, E20)."),
        ("v1.2.1", "Chặn tắt hẳn dịch vụ", "Admin đổi dịch vụ sang Disabled bị từ chối (TC38 đến TC40)."),
        ("v1.3", "Khoá cấu hình", "Báo lỗi sửa được Registry dẫn tới mã hoá DPAPI, chỉ dịch vụ ghi (TC41 đến TC47).")]
vw = CW / 4
yl = 2.55
hline(s, L, yl, CW, NAVY, 1.5)
for i, (v, a, b) in enumerate(vers):
    x = L + i * vw
    last = i == 3
    rect(s, x, yl - 0.11, 0.22, 0.22, fill=GREEN if last else NAVY, shape=MSO_SHAPE.OVAL)
    text(s, x, 1.85, vw - 0.3, 0.5, v, size=24, color=GREEN if last else NAVY, bold=True)
    text(s, x, 2.85, vw - 0.35, 0.45, a, size=17, color=NAVY, bold=True)
    text(s, x, 3.35, vw - 0.35, 1.6, b, size=15, color=INK, line=1.2)
hline(s, L, 5.3, CW)
text(s, L, 5.5, CW, 1.0,
     [[("Mỗi lỗi được tái hiện bằng ca kiểm thử trước (ca không đạt), sửa xong mới đạt. ", {}),
       (f"Bản 1.3: unit {U22['dat']}/{U22['tong']}, tích hợp {K22['dat']}/{K22['tong']}, cắm USB {W10['dat']}/{W10['tong']}.", {"bold": True})]],
     size=16)

# =========================== 18. 6/6 yêu cầu ===========================
s = slide(18, "6/6 yêu cầu của đề tài đã đáp ứng")
table(s, L, 1.75, [4.2, 6.03, 1.8], [
    ["Yêu cầu", "Bằng chứng", "Kết quả"],
    ["Chặn USB trong 2 giây", "Ca E03, E10 đạt trên Windows 10 và 11", DAT()],
    ["Không ảnh hưởng chuột, bàn phím", "Ca E05 đạt", DAT()],
    ["3 chế độ hoạt động", f"{K22['dat']}/{K22['tong']} ca tích hợp", DAT()],
    ["Mật khẩu quản trị", f"{U22['dat']}/{U22['tong']} unit test, TC35 đến TC37", DAT()],
    ["Không tắt được", "Lỗi 1052, lỗi 5, tự chạy lại khi bị kill", DAT()],
    ["Nhẹ: CPU dưới 1%, RAM dưới 50 MB", f"RAM {RAM_MIN} đến {RAM_MAX} MB, CPU {CPU}%", DAT()],
], size=16, row_h=0.66, head_h=0.48, aligns=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER])

# =========================== 19. Hạn chế ===========================
s = slide(19, "Còn thiếu gì, và làm tiếp ra sao")
hw = (CW - 0.8) / 2
text(s, L, 1.85, hw, 0.45, "Hạn chế", size=20, color=RED, bold=True)
text(s, L + hw + 0.8, 1.85, hw, 0.45, "Hướng phát triển", size=20, color=GREEN, bold=True)
vline(s, L + hw + 0.4, 1.9, 4.5)
lim = ["Admin chạy lệnh dưới quyền SYSTEM (PsExec), thay tệp exe hoặc vào Safe Mode vẫn vượt được",
       "Chưa có chữ ký số: SmartScreen còn cảnh báo khi cài",
       "Chưa chặn điện thoại (MTP), ổ CD/DVD, Bluetooth",
       "Mới thử máy thật với ít loại USB"]
dev = ["Driver lọc chế độ nhân: chống cả Admin có quyền SYSTEM",
       "Mua chứng chỉ ký mã cho bộ cài",
       "Máy chủ quản lý tập trung nhiều máy",
       "Xác thực 2 yếu tố cho quản trị viên"]
for col_x, items in ((L, lim), (L + hw + 0.8, dev)):
    paras = [[("•  ", {"color": MUTED}), (t, {})] for t in items]
    text(s, col_x, 2.5, hw, 4.0, paras, size=17, space=14, line=1.2)

# =========================== 20. Cảm ơn ===========================
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, W, H, fill=NAVY)
lg = rect(s, L, 0.6, 1.25, 1.0, fill=WHITE)
picture(s, HINH / "logo-sgu.png", L + 0.08, 0.63, w=1.09, h=0.94, border=False)
text(s, L, 2.6, 10, 1.0, "Cảm ơn thầy cô đã lắng nghe", size=48, color=WHITE, bold=True)
text(s, L, 3.65, 10, 0.6, "Rất mong nhận được câu hỏi và góp ý để hoàn thiện sản phẩm", size=20, color=C("C7D2E0"))
hline(s, L, 4.6, 1.2, C("6FA0E8"), 2.5)
text(s, L, 4.9, 10, 1.0, [[("Phạm Văn Hưng  ·  MSSV 3120410225", {"bold": True})],
                          [("github.com/hungphamwp/usbguard", {"color": C("9FC2F5")})]], size=17, color=WHITE, space=6)
text(s, L, 7.0, 8, 0.3, "UsbGuard 1.3  ·  Seminar chuyên đề  ·  Trường Đại học Sài Gòn", size=10, color=C("8C9BB0"))

if len(prs.slides) != TONG:
    raise SystemExit(f"[LỖI] Số slide {len(prs.slides)} khác {TONG}")


def main():
    out = HERE / "SLIDE-UsbGuard.pptx"
    prs.save(out)
    print("Đã tạo", out)
    soffice = shutil.which("soffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(HERE), str(out)],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("Đã tạo", HERE / "SLIDE-UsbGuard.pdf")
    else:
        print("[CẢNH BÁO] Không có LibreOffice, bỏ qua bản PDF")


if __name__ == "__main__":
    main()
