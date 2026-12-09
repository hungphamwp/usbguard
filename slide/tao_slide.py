#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Slide UsbGuard 1.3, bản PowerPoint sửa được (chữ, bảng, biểu đồ là đối tượng gốc).
Ít chữ, nhiều hình: ảnh chụp thật, sơ đồ vẽ bằng hình PowerPoint, số lớn, biểu đồ gốc.
Có chuyển cảnh mờ dần giữa các trang và hiệu ứng hiện lần lượt (tự chạy, không cần bấm).
Số liệu kiểm thử đọc từ tests/ket-qua qua report/ket_qua.py, không gõ tay.
Chạy: python3 slide/tao_slide.py  ->  slide/SLIDE-UsbGuard.pptx + .pdf (cần LibreOffice)
"""
import sys, pathlib, shutil, subprocess
from PIL import Image, ImageEnhance
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.oxml.ns import qn
from lxml import etree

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
ANH = HERE / "anh"          # ảnh chụp minh hoạ (bìa, nhà máy), có trong git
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
CPU = vn(max(K22["cpu_pct"], K25["cpu_pct"]), 2)
TC44_22, TC44_25 = ms(K22, "TC44"), ms(K25, "TC44")

# ---------------- Ảnh cắt sẵn ----------------
_TMP = HERE / "_anh"
_TMP.mkdir(exist_ok=True)
Image.open(ANH11 / "gui-quan-ly.png").crop((190, 57, 1090, 688)).save(_TMP / "gui.png")
Image.open(ANH11 / "setup-1-dieu-khoan.png").crop((342, 141, 938, 603)).save(_TMP / "setup.png")
Image.open(HINH / "e10-whitelist-chan-usb-la.png").crop((0, 0, 1280, 760)).save(_TMP / "e10.png")


def fill_crop(src, ratio, out, dark=1.0):
    """Cắt ảnh cho đúng tỉ lệ khung (lấy giữa), tuỳ chọn làm tối."""
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if w / h > ratio:
        nw = int(h * ratio)
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / ratio)
        im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    if dark != 1.0:
        im = ImageEnhance.Brightness(im).enhance(dark)
    im.save(out, quality=90)
    return out


# ---------------- Màu, chữ ----------------
def C(h):
    return RGBColor.from_string(h)

NAVY, NAVY2, INK, MUTED, RULE, SOFT = C("0B2545"), C("13315C"), C("1F2933"), C("66707A"), C("D5DAE1"), C("F2F4F7")
ACC, SKY, WHITE = C("1F5FBF"), C("8FB8F2"), C("FFFFFF")
# 3 màu thanh trạng thái lấy đúng từ src/Gui.cs
RED, GREEN, AMBER = C("C0392B"), C("27AE60"), C("D38400")
DGREEN = C("1E8449")
FONT, MONO = "Arial", "Courier New"
W, H = 13.333, 7.5
L, R = 0.7, 13.333 - 0.7
CW = R - L

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]


def _run(p, t, size, color, bold=False, font=FONT):
    r = p.add_run()
    r.text = t
    f = r.font
    f.name, f.size, f.bold = font, Pt(size), bold
    f.color.rgb = color
    return r


def text(s, x, y, w, h, paras, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space=6, line=1.1, font=FONT):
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
        for t, o in ([(para, {})] if isinstance(para, str) else para):
            _run(p, t, o.get("size", size), o.get("color", color), o.get("bold", bold), o.get("font", font))
    return tb


def flat(sh):
    spPr = sh._element.spPr
    for e in spPr.findall(qn("a:effectLst")):
        spPr.remove(e)
    spPr.append(spPr.makeelement(qn("a:effectLst"), {}))
    st = sh._element.find(qn("p:style"))
    if st is not None:
        sh._element.remove(st)
    return sh


def shape(s, x, y, w, h, fill=None, line=None, lw=1.0, kind=MSO_SHAPE.RECTANGLE, label=None,
          size=14, color=WHITE, bold=True, align=PP_ALIGN.CENTER, radius=None):
    sh = s.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb, sh.line.width = line, Pt(lw)
    if radius is not None and kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        sh.adjustments[0] = radius
    flat(sh)
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.word_wrap = True
    if label is not None:
        paras = [label] if isinstance(label, str) else label
        for i, para in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = align
            for t, o in ([(para, {})] if isinstance(para, str) else para):
                _run(p, t, o.get("size", size), o.get("color", color), o.get("bold", bold), o.get("font", FONT))
    return sh


def alpha(sh, val):
    """Độ trong suốt cho nền đặc (val 0..100 = độ đậm)."""
    clr = sh._element.spPr.find(qn("a:solidFill"))[0]
    clr.append(clr.makeelement(qn("a:alpha"), {"val": str(int(val * 1000))}))
    return sh


def gradient(sh, stops, angle=0):
    """stops: [(vị trí 0..100, 'RRGGBB', độ đậm 0..100)]."""
    spPr = sh._element.spPr
    for tag in ("a:solidFill", "a:noFill", "a:gradFill"):
        for e in spPr.findall(qn(tag)):
            spPr.remove(e)
    g = etree.SubElement(spPr, qn("a:gradFill"), {"rotWithShape": "1"})
    gl = etree.SubElement(g, qn("a:gsLst"))
    for pos, col, a in stops:
        gs = etree.SubElement(gl, qn("a:gs"), {"pos": str(pos * 1000)})
        c = etree.SubElement(gs, qn("a:srgbClr"), {"val": col})
        etree.SubElement(c, qn("a:alpha"), {"val": str(a * 1000)})
    etree.SubElement(g, qn("a:lin"), {"ang": str(angle * 60000), "scaled": "0"})
    # gradFill phải đứng ngay sau prstGeom
    geom = spPr.find(qn("a:prstGeom"))
    spPr.remove(g)
    geom.addnext(g)
    return sh


def line(s, x1, y1, x2, y2, color=RULE, lw=1.0, arrow=False, dash=False):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb, c.line.width = color, Pt(lw)
    ln = c.line._get_or_add_ln()
    if dash:
        ln.append(ln.makeelement(qn("a:prstDash"), {"val": "dash"}))
    if arrow:
        ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return flat(c)


def picture(s, path, x, y, w=None, h=None, border=None):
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
        pic.line.color.rgb, pic.line.width = border, Pt(0.75)
    return pic, (x, y, pw, ph)


def dot(s, cx, cy, d, fill, label=None, size=14, color=WHITE):
    return shape(s, cx - d / 2, cy - d / 2, d, d, fill=fill, kind=MSO_SHAPE.OVAL, label=label, size=size, color=color)


def check(s, cx, cy, d=0.42, ok=True):
    return dot(s, cx, cy, d, DGREEN if ok else RED, "✓" if ok else "✕", size=int(d * 34))


# ---------------- Chuyển cảnh + hiệu ứng ----------------
def transition(s):
    sld = s._element
    tr = etree.SubElement(sld, qn("p:transition"), {"spd": "med"})
    etree.SubElement(tr, qn("p:fade"))
    timing = sld.find(qn("p:timing"))
    if timing is not None:          # transition phải đứng trước timing
        sld.remove(tr)
        timing.addprevious(tr)


def animate(s, shapes, step=220, dur=500, start=150):
    """Các hình hiện mờ dần lần lượt khi vào trang, tự chạy."""
    if not shapes:
        return
    P = "http://schemas.openxmlformats.org/presentationml/2006/main"
    ids = iter(range(3, 1000))
    eff = []
    for i, sh in enumerate(shapes):
        a, b, c = next(ids), next(ids), next(ids)
        sid = sh.shape_id
        eff.append(f'''
<p:par><p:cTn id="{a}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" nodeType="withEffect">
 <p:stCondLst><p:cond delay="{start + i * step}"/></p:stCondLst><p:childTnLst>
 <p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>
  <p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>
  <p:to><p:strVal val="visible"/></p:to></p:set>
 <p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{c}" dur="{dur}"/><p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl></p:cBhvr></p:animEffect>
 </p:childTnLst></p:cTn></p:par>''')
    n = next(ids)
    xml = f'''<p:timing xmlns:p="{P}"><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>
<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>
<p:par><p:cTn id="{n}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst>
<p:par><p:cTn id="{n + 1}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{"".join(eff)}
</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>
</p:childTnLst></p:cTn>
<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>
<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>
</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'''
    # id phải duy nhất: đánh lại số cho n, n+1 không trùng các id hiệu ứng
    s._element.append(etree.fromstring(xml))


# ---------------- Khung trang ----------------
PHAN = {2: "Đặt vấn đề", 3: "Đặt vấn đề", 4: "Thiết kế", 5: "Thiết kế", 6: "Thiết kế", 7: "Thiết kế",
        8: "Thiết kế", 9: "Thiết kế", 10: "Triển khai", 11: "Triển khai", 12: "Triển khai",
        13: "Kiểm thử", 14: "Kiểm thử", 15: "Kiểm thử", 16: "Kiểm thử", 17: "Kiểm thử",
        18: "Kết luận", 19: "Kết luận"}
SLIDES = []


def page(n, title, dark=False, tw=None):
    s = prs.slides.add_slide(BLANK)
    if dark:
        bg = shape(s, 0, 0, W, H, fill=NAVY)
        gradient(bg, [(0, "0B2545", 100), (100, "163A6B", 100)], angle=45)
    fg, sub = (WHITE, SKY) if dark else (NAVY, ACC)
    shape(s, L, 0.55, 0.36, 0.06, fill=sub)
    text(s, L + 0.5, 0.45, 6, 0.3, PHAN[n].upper(), size=11, color=sub, bold=True)
    text(s, L, 0.78, tw or CW, 0.8, title, size=30, color=fg, bold=True, line=1.0)
    mc = C("8C9BB0") if dark else MUTED
    text(s, L, 7.0, 8, 0.3, "UsbGuard 1.3  ·  Seminar chuyên đề  ·  Trường Đại học Sài Gòn", size=10, color=mc)
    text(s, R - 1.5, 7.0, 1.5, 0.3, f"{n} / {TONG}", size=10, color=mc, align=PP_ALIGN.RIGHT)
    SLIDES.append(s)
    return s


def big_stat(s, x, y, w, value, label, vcol=NAVY, lcol=INK, vsize=44, lsize=15, align=PP_ALIGN.LEFT):
    a = text(s, x, y, w, 0.85, value, size=vsize, color=vcol, bold=True, align=align, line=1.0)
    b = text(s, x, y + vsize / 72 * 1.12, w, 0.8, label, size=lsize, color=lcol, align=align, line=1.1)
    return a, b


# =========================== 1. Bìa ===========================
s = prs.slides.add_slide(BLANK)
SLIDES.append(s)
anh_bia = ANH / "usb-cam.png"
if anh_bia.exists():
    s.shapes.add_picture(str(fill_crop(anh_bia, W / H, _TMP / "bia.jpg", 1.1)), 0, 0, Inches(W), Inches(H))
else:
    shape(s, 0, 0, W, H, fill=NAVY2)
ov = shape(s, 0, 0, W, H, fill=NAVY)
gradient(ov, [(0, "0B2545", 96), (42, "0B2545", 82), (75, "0B2545", 25), (100, "0B2545", 0)], angle=0)
shape(s, L, 0.62, 1.05, 0.8, fill=WHITE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
picture(s, HINH / "logo-sgu.png", L + 0.07, 0.66, w=0.91, h=0.72)
text(s, L + 1.3, 0.7, 6, 0.8, [[("TRƯỜNG ĐẠI HỌC SÀI GÒN", {"bold": True})],
                               [("Khoa Công nghệ Thông tin", {"color": C("C7D2E0")})]], size=14, color=WHITE, space=2)
t1 = text(s, L, 2.35, 7, 0.4, "SEMINAR CHUYÊN ĐỀ", size=14, color=SKY, bold=True)
t2 = text(s, L, 2.8, 8, 1.2, "UsbGuard 1.3", size=66, color=WHITE, bold=True, line=1.0)
t3 = text(s, L, 4.05, 6.6, 1.2, "Ngăn cắm USB trên Windows bằng dịch vụ không tắt được", size=24,
          color=C("DCE4EE"), line=1.15)
t4 = shape(s, L, 5.35, 1.0, 0.07, fill=SKY)
t5 = text(s, L, 5.6, 7, 1.0, [[("Phạm Văn Hưng", {"bold": True, "color": WHITE, "size": 18})],
                              [("MSSV 3120410225  ·  Tháng 12 năm 2026", {"color": C("C7D2E0")})]], size=15, space=4)
animate(s, [t1, t2, t3, t4, t5], step=180)

# =========================== 2. Vấn đề ===========================
s = page(2, "1 chiếc USB đủ làm lộ dữ liệu cả công ty", tw=6.2)
anh_nm = ANH / "nha-may.png"
px, pw = 7.35, W - 7.35
if anh_nm.exists():
    s.shapes.add_picture(str(fill_crop(anh_nm, pw / H, _TMP / "nm.jpg")), Inches(px), 0, Inches(pw), Inches(H))
else:
    shape(s, px, 0, pw, H, fill=NAVY2)
cap = shape(s, px, H - 1.25, pw, 1.25, fill=NAVY)
gradient(cap, [(0, "0B2545", 0), (100, "0B2545", 92)], angle=90)
text(s, px + 0.4, H - 0.85, pw - 0.8, 0.6, [[("Stuxnet, 2010: ", {"bold": True}),
                                             ("sâu máy tính theo USB vào nhà máy hạt nhân Natanz, phá hỏng máy ly tâm.", {})]],
     size=13, color=WHITE, line=1.15)
items = [("Vài phút", "để chép hết tài liệu nội bộ ra 1 chiếc USB"),
         ("Vượt air-gap", "mã độc theo USB vào cả mạng tách khỏi Internet"),
         ("Home, Pro", "không có công cụ chặn USB; GPO, Intune cần Enterprise")]
shs = []
for i, (a, b) in enumerate(items):
    y = 2.35 + i * 1.45
    shs.append(shape(s, L, y + 0.08, 0.07, 1.05, fill=[RED, AMBER, ACC][i]))
    shs += list(big_stat(s, L + 0.35, y, 5.9, a, b, vsize=32, lsize=16, lcol=MUTED))
animate(s, shs, step=160)

# =========================== 3. Mục tiêu ===========================
s = page(3, "4 mục tiêu, đo được bằng kiểm thử", dark=True)
goals = [("≤ 2", "giây từ lúc cắm USB tới lúc bị chặn"),
         ("0", "gián đoạn chuột, bàn phím, máy in"),
         ("1052", "mã lỗi Windows trả về khi Admin cố tắt"),
         ("3", "chế độ, đổi chế độ phải có mật khẩu")]
gw = (CW - 0.6) / 4
shs = []
for i, (v, lab) in enumerate(goals):
    x = L + i * (gw + 0.2)
    box = shape(s, x, 2.3, gw, 3.4, fill=WHITE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06)
    alpha(box, 8)
    box.line.color.rgb, box.line.width = C("3A5A86"), Pt(1)
    n = text(s, x + 0.3, 2.65, gw - 0.6, 0.4, f"Mục tiêu {i + 1}",
             size=12, color=SKY, bold=True)
    v1 = text(s, x + 0.3, 3.1, gw - 0.6, 1.1, v, size=54, color=WHITE, bold=True, line=1.0)
    l1 = text(s, x + 0.3, 4.35, gw - 0.6, 1.2, lab, size=16, color=C("C7D2E0"), line=1.2)
    shs.append((box, n, v1, l1))
animate(s, [e for g in shs for e in g], step=90)

# =========================== 4. Kiến trúc 3 tầng ===========================
s = page(4, "3 lớp chặn nối tiếp: lọt lớp này vẫn còn lớp sau")
yc = 3.2
usb = shape(s, L, yc - 0.55, 1.5, 1.1, fill=NAVY, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.18,
            label=[[("USB", {"size": 22})], [("cắm vào", {"size": 13, "bold": False})]])
walls = [("Tầng 1", "Tắt driver", "USBSTOR Start = 4", C("1F5FBF")),
         ("Tầng 2", "Chính sách", "Deny_All = 1", C("164A96")),
         ("Tầng 3", "Cấm cài lớp 08", "chuột, phím vẫn chạy", C("0B2545"))]
shs = [usb]
wx0, ww, wg = 2.95, 0.5, 2.15
for i, (a, b, c, col) in enumerate(walls):
    x = wx0 + i * wg
    shs.append(line(s, x - wg + ww + (0.25 if i == 0 else 0.1) - (0.75 if i == 0 else 0), yc, x - 0.1, yc,
                    C("9AA5B1"), 2.0, arrow=True) if i else line(s, L + 1.6, yc, x - 0.1, yc, C("9AA5B1"), 2.0, arrow=True))
    w_ = shape(s, x, 1.95, ww, 2.5, fill=col, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3)
    t = text(s, x - 0.85, 4.6, ww + 1.7, 1.2, [[(a, {"color": ACC, "bold": True, "size": 12})],
                                             [(b, {"bold": True, "color": NAVY, "size": 17})],
                                             [(c, {"color": MUTED, "size": 13})]],
             align=PP_ALIGN.CENTER, space=2)
    shs += [w_, t]
xe = wx0 + 2 * wg + ww
shs.append(line(s, xe + 0.1, yc, xe + 1.0, yc, C("9AA5B1"), 2.0, arrow=True))
pc = shape(s, xe + 1.1, yc - 0.9, 2.55, 1.8, fill=SOFT, line=RULE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08,
           label=[[("This PC", {"color": NAVY, "size": 17})],
                  [("Không có ổ USB", {"color": RED, "size": 15})]])
shs.append(pc)
svc = shape(s, L, 6.0, CW, 0.75, fill=NAVY, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2,
            label=[[("Dịch vụ chạy quyền SYSTEM canh liên tục  ·  ", {"bold": True}),
                    (f"ai sửa Registry để mở lại, tự đặt lại sau {giay(K22['tu_sua_ms'])}", {"bold": False})]],
            size=15)
shs.append(svc)
animate(s, shs, step=150)

# =========================== 5. 3 chế độ ===========================
s = page(5, "3 chế độ: nhìn màu là biết máy đang ở đâu")
modes = [(RED, "ĐANG CHẶN TẤT CẢ USB LƯU TRỮ", "Chặn tất cả", "Mặc định sau khi cài",
          [("USB Mass Storage", "Bị chặn", RED), ("Ổ cứng di động", "Bị chặn", RED)]),
         (GREEN, "CHỈ CHO PHÉP 1 USB TRONG DANH SÁCH", "Danh sách cho phép", "Theo số serial",
          [("USB của phòng kế toán", "Được phép", DGREEN), ("USB lạ", "Bị chặn", RED)]),
         (AMBER, "ĐANG TẠM DỪNG CHẶN", "Tạm dừng", "1 đến 1.440 phút, hết giờ tự chặn lại",
          [("USB Mass Storage", "Dùng được", DGREEN), ("Ổ cứng di động", "Dùng được", DGREEN)])]
mw = (CW - 0.8) / 3
shs = []
for i, (col, bar, name, note, rows) in enumerate(modes):
    x = L + i * (mw + 0.4)
    win = shape(s, x, 1.95, mw, 2.75, fill=WHITE, line=RULE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
    tb = shape(s, x, 1.95, mw, 0.32, fill=SOFT, line=RULE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3,
               label="UsbGuard 1.3 - Quản lý chặn USB", size=9, color=MUTED, bold=False, align=PP_ALIGN.LEFT)
    hb = shape(s, x + 0.12, 2.38, mw - 0.24, 0.72, fill=col, label=bar, size=12, align=PP_ALIGN.LEFT)
    grp = [win, tb, hb]
    for j, (dev, st, sc) in enumerate(rows):
        yy = 3.3 + j * 0.55
        grp.append(text(s, x + 0.25, yy, mw - 1.7, 0.3, dev, size=12, color=INK))
        grp.append(shape(s, x + mw - 1.45, yy - 0.04, 1.2, 0.34, fill=sc, kind=MSO_SHAPE.ROUNDED_RECTANGLE,
                         radius=0.5, label=st, size=11))
        grp.append(line(s, x + 0.25, yy + 0.43, x + mw - 0.25, yy + 0.43, SOFT, 0.75))
    grp.append(text(s, x, 4.95, mw, 0.45, name, size=21, color=NAVY, bold=True))
    grp.append(text(s, x, 5.45, mw, 0.6, note, size=15, color=MUTED))
    shs.append(grp)
k = text(s, L, 6.3, CW, 0.4, [[("Đổi chế độ nào cũng phải nhập mật khẩu quản trị, ", {"bold": True, "color": NAVY}),
                               ("không cần khởi động lại.", {"color": INK})]], size=15)
animate(s, [e for g in shs for e in g] + [k], step=45)

# =========================== 6. Không tắt được ===========================
s = page(6, "Thử tắt UsbGuard: bị từ chối, hoặc tự sống lại", dark=True)
tries = [("Administrator", "sc stop UsbGuard", "FAILED 1052", "dịch vụ không cho dừng", RED),
         ("Người dùng thường", "sc stop | config | delete", "FAILED 5", "không có quyền", RED),
         ("Administrator", "taskkill /F /IM UsbGuard.exe", f"Chạy lại sau {giay(K22['chay_lai_ms'])}", "Windows tự khởi động lại", GREEN),
         ("Administrator", "sc config UsbGuard start= disabled", "FAILED 5", "không chuyển được sang Disabled", RED)]
tw, th = (CW - 0.35) / 2, 1.85
shs = []
for i, (who, cmd, res, why, col) in enumerate(tries):
    x, y = L + (i % 2) * (tw + 0.35), 1.95 + (i // 2) * (th + 0.3)
    term = shape(s, x, y, tw, th, fill=C("0A1628"), line=C("2B4A75"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.05)
    bar = shape(s, x, y, tw, 0.34, fill=C("1A2F4F"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3,
                label=f"  {who}", size=11, color=C("9FB3CC"), bold=False, align=PP_ALIGN.LEFT)
    dots = [dot(s, x + tw - 0.25 - k * 0.22, y + 0.17, 0.11, c) for k, c in enumerate([C("5C6B80")] * 3)]
    c1 = text(s, x + 0.3, y + 0.55, tw - 0.6, 0.4, [[("PS> ", {"color": C("6FA0E8")}), (cmd, {})]],
              size=16, color=C("E6EDF5"), font=MONO)
    c2 = text(s, x + 0.3, y + 1.08, tw - 0.6, 0.5, [[(res, {"bold": True, "color": col, "size": 22}),
                                                    ("   " + why, {"color": C("9FB3CC"), "size": 13})]],
              size=14, font=FONT)
    shs += [term, bar, c1, c2]
note = text(s, L, 6.4, CW, 0.4, [[("Cách gỡ duy nhất: ", {"bold": True, "color": WHITE}),
                                  ("UsbGuard.exe uninstall", {"font": MONO, "color": SKY}),
                                  (" và nhập đúng mật khẩu.", {"color": C("C7D2E0")})]], size=15)
animate(s, shs + [note], step=110)

# =========================== 7. Bản 1.3 ===========================
s = page(7, "Bản 1.3: Admin hết đường sửa cấu hình trong Registry")
hw = (CW - 0.5) / 2
shs = []
for side, (x, tag, col, bg) in enumerate([(L, "Bản 1.2.1", RED, "FDF1F0"), (L + hw + 0.5, "Bản 1.3", DGREEN, "EEF8F1")]):
    panel = shape(s, x, 1.85, hw, 4.35, fill=C(bg), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
    tg = shape(s, x + 0.3, 2.1, 1.55, 0.42, fill=col, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5, label=tag, size=14)
    shs += [panel, tg]
# trái: admin -> regedit -> cấu hình (mở)
x = L + 0.3
b1 = shape(s, x, 3.0, 1.6, 0.8, fill=WHITE, line=RULE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15,
           label="Admin", color=NAVY, size=15)
a1 = line(s, x + 1.65, 3.4, x + 2.25, 3.4, RED, 2, arrow=True)
b2 = shape(s, x + 2.3, 3.0, 1.55, 0.8, fill=WHITE, line=RULE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15,
           label="regedit", color=NAVY, size=15)
a2 = line(s, x + 3.9, 3.4, x + 4.5, 3.4, RED, 2, arrow=True)
b3 = shape(s, x + 4.55, 2.85, 1.25, 1.1, fill=WHITE, line=RED, lw=1.5, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12,
           label=[[("Mật khẩu", {"size": 12})], [("Danh sách", {"size": 12})]], color=RED)
t1 = text(s, x, 4.4, hw - 0.6, 1.6, [[("Sửa thẳng được mã băm mật khẩu và danh sách cho phép.", {})],
                                     [("Tự cho phép USB của mình, không cần mật khẩu cũ.", {"color": MUTED})]],
          size=15, space=8, line=1.15)
shs += [b1, a1, b2, a2, b3, t1]
# phải: admin -> regedit X ; GUI -> pipe -> dịch vụ -> cấu hình DPAPI
x = L + hw + 0.8
c1 = shape(s, x, 2.75, 1.25, 0.6, fill=WHITE, line=RULE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15,
           label="Admin", color=NAVY, size=13)
c2 = line(s, x + 1.3, 3.05, x + 1.85, 3.05, RED, 2, arrow=True)
c3 = dot(s, x + 2.15, 3.05, 0.5, RED, "✕", size=18)
c4 = text(s, x + 2.5, 2.88, 3.0, 0.4, "regedit bị từ chối", size=13, color=RED, bold=True)
d1 = shape(s, x, 3.65, 1.25, 0.6, fill=WHITE, line=RULE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15,
           label="Giao diện", color=NAVY, size=13)
d2 = line(s, x + 1.3, 3.95, x + 1.75, 3.95, DGREEN, 2, arrow=True)
d3 = shape(s, x + 1.8, 3.65, 1.35, 0.6, fill=WHITE, line=RULE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15,
           label="Named pipe", color=NAVY, size=13)
d4 = line(s, x + 3.2, 3.95, x + 3.6, 3.95, DGREEN, 2, arrow=True)
d5 = shape(s, x + 3.65, 3.5, 1.65, 0.9, fill=DGREEN, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12,
           label=[[("Dịch vụ", {"size": 13})], [("SYSTEM · DPAPI", {"size": 11, "bold": False})]])
t2 = text(s, x - 0.3, 4.75, hw - 0.6, 1.3, [[("Cấu hình mã hoá, chỉ SYSTEM được ghi. ", {}),
                                             (f"Bị ghi đè thì tự ghi lại sau {giay(TC44_22)}.", {"color": MUTED})]],
          size=15, line=1.15)
shs += [c1, c2, c3, c4, d1, d2, d3, d4, d5, t2]
ft = text(s, L, 6.45, CW, 0.4, [[("Kiểm chứng: ", {"bold": True, "color": NAVY}),
                                 ("7 ca TC41 đến TC47 đạt trên Server 2022 và 2025.", {})]], size=15)
animate(s, shs + [ft], step=90)

# =========================== 8. Mật khẩu ===========================
s = page(8, "Mật khẩu: dò thử là bị khoá, khoá càng lúc càng lâu")
shs = []
for i, (v, lab) in enumerate([("600.000", "vòng băm PBKDF2-SHA256"), ("16 byte", "muối ngẫu nhiên mỗi máy"),
                              ("1 giờ", "khoá sau lần nhập sai thứ 12")]):
    y = 1.95 + i * 1.55
    shs.append(shape(s, L, y + 0.08, 0.07, 1.1, fill=ACC))
    shs += list(big_stat(s, L + 0.35, y, 4.4, v, lab, vsize=38, lsize=15, lcol=MUTED))
cd = CategoryChartData()
cd.categories = [f"Lần {i}" for i in range(5, 13)]
cd.add_series("Phút bị khoá", (0.5, 1, 2, 4, 8, 16, 32, 60))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(5.6), Inches(2.2), Inches(R - 5.6), Inches(4.3), cd)
ch = gf.chart
ch.has_legend = ch.has_title = False
pl = ch.plots[0]
pl.gap_width = 45
pl.has_data_labels = True
dl = pl.data_labels
dl.number_format, dl.number_format_is_linked = '[<1]"30 giây";0" phút"', False
dl.position = XL_LABEL_POSITION.OUTSIDE_END
dl.font.size, dl.font.name, dl.font.color.rgb, dl.font.bold = Pt(11), FONT, INK, True
ser = pl.series[0]
ser.format.fill.solid()
ser.format.fill.fore_color.rgb = ACC
pt = ser.points[7]
pt.format.fill.solid()
pt.format.fill.fore_color.rgb = RED
ch.category_axis.tick_labels.font.size = Pt(11)
ch.category_axis.tick_labels.font.name = FONT
ch.category_axis.format.line.color.rgb = RULE
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
cap = text(s, 5.6, 1.85, R - 5.6, 0.35, "Thời gian bị khoá sau mỗi lần nhập sai liên tiếp", size=14, color=NAVY, bold=True)
animate(s, shs + [cap, gf], step=150)

# =========================== 9. Gỡ cài ===========================
s = page(9, "Gỡ cài đặt: 5 bước, máy trở về như chưa cài")
steps = [("Xác thực", "UAC + mật khẩu"), ("Dịch vụ kiểm", "đúng thì tự dừng"), ("Chờ dừng", "tối đa 20 giây"),
         ("Trả lại", "bật lại USB"), ("Dọn", "xoá dấu vết")]
sw = CW / 5
yc = 2.55
shs = [line(s, L + sw / 2, yc, R - sw / 2, yc, RULE, 3)]
for i, (a, b) in enumerate(steps):
    cx = L + sw * i + sw / 2
    shs.append(dot(s, cx, yc, 0.8, DGREEN if i == 4 else NAVY, str(i + 1), size=22))
    shs.append(text(s, cx - sw / 2, yc + 0.6, sw, 0.8, [[(a, {"bold": True, "color": NAVY, "size": 18})],
                                                        [(b, {"color": MUTED, "size": 14})]],
                    align=PP_ALIGN.CENTER, space=3))
# trước / sau
rows = [("USBSTOR Start", "4", "3"), ("Deny_All", "1", "xoá"), ("Khoá cấu hình UsbGuard", "có", "xoá")]
by = 4.55
shs.append(text(s, L, by - 0.45, 4, 0.35, "Registry trước và sau khi gỡ", size=14, color=NAVY, bold=True))
for i, (k_, a, b) in enumerate(rows):
    y = by + i * 0.55
    shs.append(text(s, L, y + 0.05, 3.6, 0.35, k_, size=15, color=INK, font=MONO))
    shs.append(shape(s, L + 3.8, y, 1.0, 0.4, fill=C("FDF1F0"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5,
                     label=a, size=13, color=RED))
    shs.append(line(s, L + 4.9, y + 0.2, L + 5.5, y + 0.2, MUTED, 1.5, arrow=True))
    shs.append(shape(s, L + 5.6, y, 1.0, 0.4, fill=C("EEF8F1"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5,
                     label=b, size=13, color=DGREEN))
st_ = big_stat(s, 8.9, 4.25, R - 8.9, giay(K22["go_ms"]), "gỡ xong trên Server 2022. Chỉ xoá đúng mục UsbGuard tạo.",
               vcol=DGREEN, vsize=44, lsize=15, lcol=MUTED)
animate(s, shs + list(st_), step=70)

# =========================== 10. GUI ===========================
s = page(10, "Giao diện quản lý: mọi việc trong 1 cửa sổ")
pic, (gx, gy, gw_, gh_) = picture(s, _TMP / "gui.png", L, 1.8, w=7.4, h=5.0, border=RULE)
marks = [(0.03, 0.115, "1"), (0.03, 0.235, "2"), (0.03, 0.43, "3"), (0.03, 0.83, "4")]
shs = [pic]
for fx, fy, n in marks:
    shs.append(dot(s, gx - 0.05, gy + fy * gh_, 0.42, ACC, n, size=15))
legend = [("Thanh màu", "báo máy đang ở chế độ nào"),
          ("3 tab", "USB đang cắm, danh sách cho phép, nhật ký"),
          ("Danh sách USB", "thấy ngay USB nào bị chặn, USB nào được phép"),
          ("Nút thao tác", "cho phép 1 USB bằng 1 lần bấm; mọi nút đều hỏi mật khẩu")]
for i, (a, b) in enumerate(legend):
    y = 2.0 + i * 1.15
    shs.append(dot(s, 8.65, y + 0.2, 0.42, ACC, str(i + 1), size=15))
    shs.append(text(s, 9.05, y, R - 9.05, 1.0, [[(a, {"bold": True, "color": NAVY, "size": 17})], [(b, {"color": MUTED})]],
                    size=14, space=2))
animate(s, shs, step=120)

# =========================== 11. USB lạ ===========================
s = page(11, "Cắm USB lạ: 1 thông báo, không có ổ đĩa")
pic, (ex, ey, ew, eh) = picture(s, _TMP / "e10.png", L, 1.8, w=8.0, h=4.7, border=RULE)
ring = shape(s, ex + ew * 0.25, ey + eh * 0.32, ew * 0.5, eh * 0.4, line=RED, lw=3, kind=MSO_SHAPE.ROUNDED_RECTANGLE,
             radius=0.08)
shs = [pic, ring]
res = [(False, "Không có ổ trong This PC", "không đọc, không ghi, không chạy được tệp"),
       (True, "USB được phép vẫn dùng", "chỉ USB lạ bị gỡ"),
       (True, "Thông báo tiếng Việt", "ghi rõ tên thiết bị bị chặn")]
for i, (ok, a, b) in enumerate(res):
    y = 2.05 + i * 1.35
    shs.append(check(s, 9.2, y + 0.25, 0.5, ok))
    shs.append(text(s, 9.65, y, R - 9.65, 1.1, [[(a, {"bold": True, "color": NAVY, "size": 17})], [(b, {"color": MUTED})]],
                    size=14, space=3))
shs.append(text(s, L, 6.62, 8, 0.3, "Ảnh chụp ca E10 trên Windows 11", size=11, color=MUTED))
animate(s, shs, step=150)

# =========================== 12. Bộ cài ===========================
s = page(12, "Bộ cài setup.exe: 4 bước như mọi phần mềm")
pic, _ = picture(s, _TMP / "setup.png", L, 1.85, w=5.2, h=4.1, border=RULE)
steps = ["Điều khoản", "Mật khẩu", "Cài dịch vụ", "Đang chặn"]
shs = [pic]
cw_ = (R - 6.3 + 3 * 0.12) / 4
for i, t in enumerate(steps):
    x = 6.3 + i * (cw_ - 0.12)
    shs.append(shape(s, x, 2.2, cw_, 1.05, fill=DGREEN if i == 3 else [ACC, C("164A96"), NAVY][i],
                     kind=MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON, label=t, size=12))
shs.append(text(s, 6.3, 3.65, R - 6.3, 0.9, [[("Mật khẩu quản trị tối thiểu 8 ký tự. Có lối tắt ở Start Menu và Desktop. ", {"color": INK}),
                                             ("Cài xong là chặn ngay, không cần khởi động lại.", {"color": MUTED})]],
                size=15, line=1.2))
code = shape(s, 6.3, 4.85, R - 6.3, 1.1, fill=C("0A1628"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08,
             label=[[("Cài hàng loạt cho bộ phận IT", {"color": C("9FB3CC"), "size": 12, "bold": False})],
                    [("UsbGuard-Setup-1.3.0.exe /VERYSILENT /ADMINPW=...", {"font": MONO, "size": 14, "color": C("E6EDF5"), "bold": False})]],
             align=PP_ALIGN.LEFT)
code.text_frame.margin_left = Inches(0.3)
shs.append(code)
animate(s, shs, step=150)

# =========================== 13. Kim tự tháp kiểm thử ===========================
s = page(13, "Kiểm thử 4 cấp: tất cả các ca đều đạt")
levels = [("Máy thật", "7/7", "bản 1.1.0, USB vật lý", DGREEN),
          ("Cắm USB thật", f"{W10['dat']}/{W10['tong']}", "Windows 10 và 11, máy ảo QEMU", C("1F5FBF")),
          ("Tích hợp", f"{K22['dat']}/{K22['tong']}", "Windows Server 2022 và 2025", C("164A96")),
          ("Unit test", f"{U22['dat']}/{U22['tong']}", "mật khẩu, khoá chống dò, danh sách", NAVY)]
cx, top, lh = 3.75, 1.85, 1.05
shs = []
for i, (a, v, note, col) in enumerate(levels):
    wtop, wbot = 1.0 + i * 1.1, 1.0 + (i + 1) * 1.1
    y = top + i * (lh + 0.05)
    tz = shape(s, cx - wbot / 2, y, wbot, lh, fill=col, kind=MSO_SHAPE.TRAPEZOID,
               label=[[(v, {"size": 22})], [(a, {"size": 12, "bold": False})]])
    tz.adjustments[0] = 0.55 / min(wbot, lh)
    shs.append(tz)
    shs.append(line(s, cx + wbot / 2 + 0.15, y + lh / 2, 7.6, y + lh / 2, RULE, 1, dash=True))
    shs.append(text(s, 7.75, y + lh / 2 - 0.35, R - 7.75, 0.75, [[(a, {"bold": True, "color": NAVY, "size": 17})],
                                                                [(note, {"color": MUTED})]], size=14, space=2))
shs.append(text(s, L, 6.6, CW, 0.3, "Chạy tự động trên GitHub Actions; số trong slide đọc thẳng từ tệp kết quả.",
                size=12, color=MUTED))
animate(s, shs, step=110)

# =========================== 14. Server ===========================
s = page(14, f"Windows Server: {K22['dat']}/{K22['tong']} ca đạt, nhẹ và tự hồi phục", dark=True)
kp = [(f"{K22['dat']}/{K22['tong']}", "ca tích hợp đạt"), ("1052", "Admin dừng bị từ chối"),
      (f"{RAM_MAX} MB", "RAM cao nhất (yêu cầu < 50)"), (f"{CPU}%", "CPU trung bình (yêu cầu < 1)")]
shs = []
for i, (v, lab) in enumerate(kp):
    x = L + i * (CW / 4)
    shs += list(big_stat(s, x, 1.85, CW / 4 - 0.2, v, lab, vcol=WHITE, lcol=C("AEBBCC"), vsize=38, lsize=14))
cd = CategoryChartData()
cd.categories = ["Bị taskkill, chạy lại", "Sửa Registry, tự đặt lại", "Ghi đè cấu hình, tự ghi lại"]
cd.add_series("Server 2022", (K22["chay_lai_ms"] / 1000, K22["tu_sua_ms"] / 1000, TC44_22 / 1000))
cd.add_series("Server 2025", (K25["chay_lai_ms"] / 1000, K25["tu_sua_ms"] / 1000, TC44_25 / 1000))
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(L), Inches(3.55), Inches(CW), Inches(3.25), cd)
ch = gf.chart
ch.has_title = False
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.TOP
ch.legend.include_in_layout = False
ch.legend.font.size, ch.legend.font.color.rgb, ch.legend.font.name = Pt(12), WHITE, FONT
pl = ch.plots[0]
pl.gap_width, pl.overlap = 60, -10
pl.has_data_labels = True
dl = pl.data_labels
dl.number_format, dl.number_format_is_linked = '0.0', False
dl.position = XL_LABEL_POSITION.OUTSIDE_END
dl.font.size, dl.font.color.rgb, dl.font.bold, dl.font.name = Pt(12), WHITE, True, FONT
for ser, col in zip(pl.series, (SKY, C("F5B041"))):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = col
    for j, v in enumerate(ser.values):
        tf_ = ser.points[j].data_label.text_frame
        tf_.text = vn(v) + " giây"
        r_ = tf_.paragraphs[0].runs[0].font
        r_.size, r_.bold, r_.color.rgb, r_.name = Pt(12), True, WHITE, FONT
        ser.points[j].data_label.position = XL_LABEL_POSITION.OUTSIDE_END
ca_ = ch.category_axis
ca_.tick_labels.font.size, ca_.tick_labels.font.color.rgb, ca_.tick_labels.font.name = Pt(13), WHITE, FONT
ca_.format.line.color.rgb = C("3A5A86")
ca_.reverse_order = True
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
animate(s, shs + [gf], step=120)

# =========================== 15. E2E ===========================
s = page(15, f"Cắm USB thật: {W10['dat']}/{W10['tong']} ca đạt trên Windows 10 và 11")
kb = [("E03", "Chặn tất cả: cắm vào, không có ổ"), ("E05", "Chuột, bàn phím vẫn chạy"),
      ("E06", "Tạm dừng: USB dùng được ngay"), ("E10", "USB lạ bị gỡ, USB được phép vẫn dùng"),
      ("E14", "Kill dịch vụ: sống lại, vẫn chặn"), ("E16", "Gỡ đúng mật khẩu: USB dùng lại"),
      ("E19", "Cho phép là USB tự hiện lại")]
shs = []
c10, c11 = 7.55, 9.05
shs.append(text(s, c10 - 0.7, 1.85, 1.4, 0.3, "Windows 10", size=13, color=MUTED, bold=True, align=PP_ALIGN.CENTER))
shs.append(text(s, c11 - 0.7, 1.85, 1.4, 0.3, "Windows 11", size=13, color=MUTED, bold=True, align=PP_ALIGN.CENTER))
for i, (ma, mo) in enumerate(kb):
    ca(W10, ma), ca(W11, ma)
    y = 2.3 + i * 0.6
    row = [shape(s, L, y, 0.75, 0.42, fill=SOFT, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3, label=ma, size=13, color=NAVY),
           text(s, L + 0.95, y + 0.06, 5.2, 0.35, mo, size=15, color=INK),
           check(s, c10, y + 0.21, 0.4), check(s, c11, y + 0.21, 0.4)]
    shs.append(row)
# môi trường
env = [("Máy ảo QEMU", ACC), ("Cắm nóng USB bằng device_add", C("164A96")), ("Cài bằng setup.exe thật", NAVY)]
ex_ = []
for i, (t, col) in enumerate(env):
    y = 2.4 + i * 1.3
    ex_.append(shape(s, 10.2, y, R - 10.2, 0.95, fill=col, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12, label=t, size=13))
    if i:
        ex_.append(line(s, 10.2 + (R - 10.2) / 2, y - 0.33, 10.2 + (R - 10.2) / 2, y - 0.02, MUTED, 1.5, arrow=True))
animate(s, [e for r_ in shs for e in (r_ if isinstance(r_, list) else [r_])] + ex_, step=60)

# =========================== 16. 3 lỗi ===========================
s = page(16, "3 lỗi chỉ lộ ra khi cắm USB thật, đã sửa hết")
bugs = [("USB đang mở tệp", "Windows không cho tháo ổ", "Khoá, tháo ổ rồi mới rút"),
        ("pnputil trả mã 3010", "Thiết bị tắt hẳn, cho phép vẫn không lên", "Ghi nhận 3010, bỏ chặn thì bật lại"),
        ("Cắm lần đầu lúc đang chặn", "Cho phép xong vẫn không có ổ", "Xoá nút thiết bị, quét lại phần cứng")]
bw = (CW - 0.8) / 3
shs = []
for i, (t, bad, fix) in enumerate(bugs):
    x = L + i * (bw + 0.4)
    shs.append(text(s, x, 1.95, bw, 0.45, t, size=19, color=NAVY, bold=True))
    shs.append(shape(s, x, 2.6, bw, 1.35, fill=C("FDF1F0"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08,
                     label=[[("LỖI", {"size": 11, "color": RED})], [(bad, {"size": 15, "bold": False, "color": INK})]],
                     align=PP_ALIGN.LEFT))
    shs.append(shape(s, x + bw / 2 - 0.3, 4.05, 0.6, 0.45, fill=RULE, kind=MSO_SHAPE.DOWN_ARROW))
    shs.append(shape(s, x, 4.6, bw, 1.35, fill=C("EEF8F1"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08,
                     label=[[("ĐÃ SỬA", {"size": 11, "color": DGREEN})], [(fix, {"size": 15, "bold": False, "color": INK})]],
                     align=PP_ALIGN.LEFT))
for sh in shs:
    if sh.has_text_frame and sh.shape_type == 1:
        sh.text_frame.margin_left = Inches(0.25)
shs.append(text(s, L, 6.35, CW, 0.4, "Máy chủ CI không có cổng USB nên không thấy 3 lỗi này. Đó là lý do có cấp kiểm thử cắm USB thật.",
                size=14, color=MUTED))
animate(s, shs, step=100)

# =========================== 17. Dòng thời gian ===========================
s = page(17, "Góp ý từ người dùng thật dẫn tới 4 lần nâng cấp")
vers = [("v1.1.0", "Thử trên máy thật", "7/7 kịch bản đạt"),
        ("v1.2", "Tự cắm lại cổng", "USB hiện lại khi được phép"),
        ("v1.2.1", "Chặn tắt dịch vụ", "không đổi sang Disabled được"),
        ("v1.3", "Khoá cấu hình", "mã hoá DPAPI, chỉ dịch vụ ghi")]
vw = CW / 4
yl = 3.3
shs = []
bar = shape(s, L, yl - 0.05, CW, 0.1, fill=RULE)
gradient(bar, [(0, "1F5FBF", 100), (100, "1E8449", 100)], angle=0)
shs.append(bar)
for i, (v, a, b) in enumerate(vers):
    x = L + i * vw
    last = i == 3
    col = DGREEN if last else NAVY
    shs.append(dot(s, x + 0.35, yl, 0.7 if last else 0.5, col))
    shs.append(text(s, x, 2.0, vw - 0.2, 0.7, v, size=34 if last else 28, color=col, bold=True))
    shs.append(text(s, x, 4.0, vw - 0.3, 1.4, [[(a, {"bold": True, "color": NAVY, "size": 18})], [(b, {"color": MUTED})]],
                    size=15, space=4))
tot = shape(s, L, 5.75, CW, 0.75, fill=SOFT, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.2,
            label=[[("Bản 1.3:  ", {"color": NAVY}),
                    (f"unit {U22['dat']}/{U22['tong']}  ·  tích hợp {K22['dat']}/{K22['tong']}  ·  cắm USB {W10['dat']}/{W10['tong']}",
                     {"color": DGREEN})]], size=17)
animate(s, shs + [tot], step=110)

# =========================== 18. 6/6 ===========================
s = page(18, "6/6 yêu cầu của đề tài đã đáp ứng")
cd = CategoryChartData()
cd.categories = ["Đạt"]
cd.add_series("Yêu cầu", (6,))
gf = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(L), Inches(1.9), Inches(4.4), Inches(4.4), cd)
ch = gf.chart
ch.has_legend = ch.has_title = False
ch.plots[0].series[0].points[0].format.fill.solid()
ch.plots[0].series[0].points[0].format.fill.fore_color.rgb = DGREEN
hole = ch.plots[0]._element
hs = hole.find(qn("c:holeSize"))
if hs is None:
    hs = etree.SubElement(hole, qn("c:holeSize"))
hs.set("val", "72")
mid = text(s, L, 3.55, 4.4, 1.2, [[("6/6", {"size": 60, "bold": True, "color": DGREEN})]], align=PP_ALIGN.CENTER)
req = [("Chặn USB trong 2 giây", "E03, E10"), ("Chuột, bàn phím không ảnh hưởng", "E05"),
       ("3 chế độ hoạt động", f"{K22['dat']}/{K22['tong']} tích hợp"), ("Mật khẩu quản trị", f"{U22['dat']}/{U22['tong']} unit test"),
       ("Không tắt được", "1052, 5, tự chạy lại"), ("Nhẹ máy", f"RAM {RAM_MAX} MB, CPU {CPU}%")]
shs = [gf, mid]
for i, (a, b) in enumerate(req):
    y = 1.95 + i * 0.75
    shs.append(check(s, 5.95, y + 0.25, 0.42))
    shs.append(text(s, 6.35, y + 0.06, 3.9, 0.4, a, size=16, color=NAVY, bold=True))
    shs.append(text(s, 10.0, y + 0.09, R - 10.0, 0.4, b, size=13, color=MUTED, align=PP_ALIGN.RIGHT))
    shs.append(line(s, 6.35, y + 0.62, R, y + 0.62, SOFT, 0.75))
animate(s, shs, step=70)

# =========================== 19. Hạn chế ===========================
s = page(19, "Còn thiếu gì, và hướng làm tiếp")
pairs = [("Admin dùng quyền SYSTEM (PsExec), Safe Mode vẫn vượt được", "Driver lọc chế độ nhân"),
         ("Chưa có chữ ký số, SmartScreen còn cảnh báo", "Chứng chỉ ký mã cho bộ cài"),
         ("Quản lý từng máy một", "Máy chủ quản lý tập trung, xác thực 2 yếu tố"),
         ("Chưa chặn điện thoại (MTP), CD/DVD, Bluetooth; ít loại USB đã thử", "Mở rộng loại thiết bị, thử thêm USB thật")]
shs = [text(s, L, 1.85, 5.5, 0.4, "HẠN CHẾ", size=13, color=RED, bold=True),
       text(s, 7.6, 1.85, 5, 0.4, "HƯỚNG PHÁT TRIỂN", size=13, color=DGREEN, bold=True)]
for i, (a, b) in enumerate(pairs):
    y = 2.35 + i * 1.08
    shs.append(shape(s, L, y, 5.9, 0.88, fill=C("FDF1F0"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12,
                     label=a, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT))
    shs.append(line(s, 6.7, y + 0.44, 7.45, y + 0.44, MUTED, 2, arrow=True))
    shs.append(shape(s, 7.6, y, R - 7.6, 0.88, fill=C("EEF8F1"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12,
                     label=b, size=15, color=DGREEN, align=PP_ALIGN.LEFT))
for sh in shs:
    if sh.shape_type == 1:
        sh.text_frame.margin_left = Inches(0.25)
animate(s, shs, step=90)

# =========================== 20. Cảm ơn ===========================
s = prs.slides.add_slide(BLANK)
SLIDES.append(s)
if anh_bia.exists():
    s.shapes.add_picture(str(_TMP / "bia.jpg"), 0, 0, Inches(W), Inches(H))
ov = shape(s, 0, 0, W, H, fill=NAVY)
if anh_bia.exists():
    gradient(ov, [(0, "0B2545", 97), (60, "0B2545", 88), (100, "0B2545", 55)], angle=0)
t1 = text(s, L, 2.5, 11, 1.0, "Cảm ơn thầy cô đã lắng nghe", size=50, color=WHITE, bold=True)
t2 = text(s, L, 3.6, 11, 0.6, "Rất mong nhận được câu hỏi và góp ý để hoàn thiện sản phẩm", size=21, color=C("C7D2E0"))
t3 = shape(s, L, 4.55, 1.0, 0.07, fill=SKY)
t4 = text(s, L, 4.85, 10, 1.0, [[("Phạm Văn Hưng  ·  MSSV 3120410225", {"bold": True})],
                                [("github.com/hungphamwp/usbguard", {"color": SKY})]], size=17, color=WHITE, space=6)
animate(s, [t1, t2, t3, t4], step=200)

if len(prs.slides) != TONG:
    raise SystemExit(f"[LỖI] Số slide {len(prs.slides)} khác {TONG}")
for s in prs.slides:
    transition(s)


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
