#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Slide UsbGuard 1.3 kiểu buổi ra mắt sản phẩm: nền tối, chữ lớn, ảnh toàn trang,
ảnh app đặt trong khung laptop/màn hình, mỗi trang 1 ý.
Bản PowerPoint sửa được: chữ, hình, biểu đồ là đối tượng gốc.
Chuyển cảnh mờ dần chậm giữa các trang, các khối hiện lên lần lượt (tự chạy, không cần bấm).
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
ANH = HERE / "anh"          # ảnh minh hoạ (bìa, nhà máy, phòng máy chủ...), có trong git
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
    """Cắt ảnh đúng tỉ lệ khung (lấy giữa), tuỳ chọn chỉnh sáng."""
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
    im.save(out, quality=88)
    return out


# ---------------- Màu, chữ ----------------
def C(h):
    return RGBColor.from_string(h)

BG, BG2, PANEL, EDGE = C("05080F"), C("0B1324"), C("0F1A2E"), C("223352")
WHITE, SOFTW, MUTED, DIM = C("FFFFFF"), C("D6DEEA"), C("8A97AD"), C("5B6880")
BLUE, CYAN = C("2F7BFF"), C("6CC4FF")
# 3 màu thanh trạng thái lấy đúng từ src/Gui.cs
RED, GREEN, AMBER = C("C0392B"), C("27AE60"), C("D38400")
OK, BAD = C("34D399"), C("FF6B5E")
FONT, MONO = "Arial", "Courier New"
W, H = 13.333, 7.5
L, R = 0.75, 13.333 - 0.75
CW = R - L

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(W), Inches(H)
BLANK = prs.slide_layouts[6]


def _run(p, t, size, color, bold=False, font=FONT, spc=None):
    r = p.add_run()
    r.text = t
    f = r.font
    f.name, f.size, f.bold = font, Pt(size), bold
    f.color.rgb = color
    if spc is None and size >= 40:
        spc = -int(size * 1.5)          # chữ to thì khít lại như keynote
    if spc:
        r._r.get_or_add_rPr().set("spc", str(spc))
    return r


def text(s, x, y, w, h, paras, size=16, color=WHITE, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space=6, line=1.08, font=FONT):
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
            _run(p, t, o.get("size", size), o.get("color", color), o.get("bold", bold), o.get("font", font), o.get("spc"))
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
          size=14, color=WHITE, bold=True, align=PP_ALIGN.CENTER, radius=None, ml=0.1):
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
    if radius is not None:
        sh.adjustments[0] = radius
    flat(sh)
    tf = sh.text_frame
    tf.margin_left = tf.margin_right = Inches(ml)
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


def rbox(s, x, y, w, h, fill=PANEL, line=EDGE, radius=0.06, **kw):
    return shape(s, x, y, w, h, fill=fill, line=line, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=radius, **kw)


def _grad(sh, stops, kind="lin", angle=0):
    spPr = sh._element.spPr
    for tag in ("a:solidFill", "a:noFill", "a:gradFill"):
        for e in spPr.findall(qn(tag)):
            spPr.remove(e)
    g = etree.Element(qn("a:gradFill"), {"rotWithShape": "1"})
    gl = etree.SubElement(g, qn("a:gsLst"))
    for pos, col, a in stops:
        gs = etree.SubElement(gl, qn("a:gs"), {"pos": str(int(pos * 1000))})
        c = etree.SubElement(gs, qn("a:srgbClr"), {"val": col})
        etree.SubElement(c, qn("a:alpha"), {"val": str(int(a * 1000))})
    if kind == "lin":
        etree.SubElement(g, qn("a:lin"), {"ang": str(int(angle * 60000)), "scaled": "0"})
    else:
        p = etree.SubElement(g, qn("a:path"), {"path": "circle"})
        etree.SubElement(p, qn("a:fillToRect"), {"l": "50000", "t": "50000", "r": "50000", "b": "50000"})
    spPr.find(qn("a:prstGeom")).addnext(g)
    return sh


def gradient(sh, stops, angle=0):
    return _grad(sh, stops, "lin", angle)


def glow(s, cx, cy, w, h, col="2F7BFF", a=45):
    """Quầng sáng mềm phía sau vật thể chính."""
    sh = shape(s, cx - w / 2, cy - h / 2, w, h, fill=BLUE, kind=MSO_SHAPE.OVAL)
    return _grad(sh, [(0, col, a), (45, col, a * 0.35), (100, col, 0)], "path")


def line(s, x1, y1, x2, y2, color=EDGE, lw=1.0, arrow=False, dash=False):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb, c.line.width = color, Pt(lw)
    ln = c.line._get_or_add_ln()
    if dash:
        ln.append(ln.makeelement(qn("a:prstDash"), {"val": "dash"}))
    if arrow:
        ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return flat(c)


def picture(s, path, x, y, w=None, h=None):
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
    return pic, (x, y, pw, ph)


def bg_photo(s, name, dark=1.0, out=None):
    src = ANH / name
    if not src.exists():
        return shape(s, 0, 0, W, H, fill=BG2)
    f = fill_crop(src, W / H, _TMP / (out or name.replace(".png", ".jpg")), dark)
    return s.shapes.add_picture(str(f), 0, 0, Inches(W), Inches(H))


def veil(s, stops, angle=0):
    v = shape(s, 0, 0, W, H, fill=BG)
    return gradient(v, stops, angle)


def dot(s, cx, cy, d, fill, label=None, size=14, color=WHITE, line=None):
    return shape(s, cx - d / 2, cy - d / 2, d, d, fill=fill, line=line, kind=MSO_SHAPE.OVAL, label=label,
                 size=size, color=color)


def check(s, cx, cy, d=0.4, ok=True):
    return dot(s, cx, cy, d, C("123A2C") if ok else C("3E1614"), "✓" if ok else "✕", size=int(d * 32),
               color=OK if ok else BAD, line=OK if ok else BAD)


def laptop(s, img, x, y, w):
    """Khung laptop phẳng; trả về (các hình, toạ độ màn hình)."""
    iw, ih = Image.open(img).size
    pad = 0.13
    sw = w - 2 * pad
    sh_ = sw * ih / iw
    bez = rbox(s, x, y, w, sh_ + pad * 2 + 0.05, fill=C("0B0D12"), line=C("3A404C"), radius=0.035, lw=1.25)
    pic = s.shapes.add_picture(str(img), Inches(x + pad), Inches(y + pad + 0.02), Inches(sw), Inches(sh_))
    by = y + sh_ + pad * 2 + 0.05
    base = shape(s, x - w * 0.07, by, w * 1.14, 0.17, fill=C("B8BEC8"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    gradient(base, [(0, "DDE2E9", 100), (55, "A9B0BB", 100), (100, "5E6572", 100)], angle=90)
    notch = shape(s, x + w / 2 - w * 0.09, by, w * 0.18, 0.06, fill=C("7D8592"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    return [bez, pic, base, notch], (x + pad, y + pad + 0.02, sw, sh_)


def monitor(s, img, x, y, w):
    iw, ih = Image.open(img).size
    pad = 0.11
    sw = w - 2 * pad
    sh_ = sw * ih / iw
    bez = rbox(s, x, y, w, sh_ + pad * 2, fill=C("0B0D12"), line=C("3A404C"), radius=0.025, lw=1.25)
    pic = s.shapes.add_picture(str(img), Inches(x + pad), Inches(y + pad), Inches(sw), Inches(sh_))
    by = y + sh_ + pad * 2
    neck = shape(s, x + w / 2 - 0.35, by, 0.7, 0.42, fill=C("8E96A3"))
    gradient(neck, [(0, "5E6572", 100), (100, "A9B0BB", 100)], angle=90)
    foot = shape(s, x + w / 2 - 1.3, by + 0.42, 2.6, 0.1, fill=C("A9B0BB"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.5)
    return [bez, pic, neck, foot], (x + pad, y + pad, sw, sh_)


# ---------------- Chuyển cảnh + hiệu ứng ----------------
def transition(s):
    sld = s._element
    tr = etree.SubElement(sld, qn("p:transition"), {"spd": "slow"})
    etree.SubElement(tr, qn("p:fade"))
    timing = sld.find(qn("p:timing"))
    if timing is not None:          # transition phải đứng trước timing
        sld.remove(tr)
        timing.addprevious(tr)


def animate(s, shapes, step=160, dur=700, start=200):
    """Các hình mờ dần và nhích lên nhẹ (kiểu Ascend), lần lượt, tự chạy khi vào trang."""
    if not shapes:
        return
    P = "http://schemas.openxmlformats.org/presentationml/2006/main"
    ids = iter(range(3, 5000))
    eff = []
    for i, sh in enumerate(shapes):
        a, b, c, d, e = (next(ids) for _ in range(5))
        sid = sh.shape_id
        tg = f'<p:tgtEl><p:spTgt spid="{sid}"/></p:tgtEl>'
        eff.append(f'''
<p:par><p:cTn id="{a}" presetID="42" presetClass="entr" presetSubtype="0" fill="hold" nodeType="withEffect">
 <p:stCondLst><p:cond delay="{start + i * step}"/></p:stCondLst><p:childTnLst>
 <p:set><p:cBhvr><p:cTn id="{b}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>{tg}
  <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>
 <p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{c}" dur="{dur}"/>{tg}</p:cBhvr></p:animEffect>
 <p:anim calcmode="lin" valueType="num"><p:cBhvr><p:cTn id="{d}" dur="{dur}" decel="100000" fill="hold"/>{tg}
  <p:attrNameLst><p:attrName>ppt_x</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst>
  <p:tav tm="0"><p:val><p:strVal val="#ppt_x"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="#ppt_x"/></p:val></p:tav></p:tavLst></p:anim>
 <p:anim calcmode="lin" valueType="num"><p:cBhvr><p:cTn id="{e}" dur="{dur}" decel="100000" fill="hold"/>{tg}
  <p:attrNameLst><p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst>
  <p:tav tm="0"><p:val><p:strVal val="#ppt_y+.04"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="#ppt_y"/></p:val></p:tav></p:tavLst></p:anim>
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
    s._element.append(etree.fromstring(xml))


def flatten(items):
    out = []
    for it in items:
        if isinstance(it, (list, tuple)):
            out += flatten(it)
        else:
            out.append(it)
    return out


# ---------------- Khung trang ----------------
SLIDES = []


def footer(s, n):
    text(s, L, 7.02, 6, 0.25, "UsbGuard 1.3", size=10, color=DIM, bold=True)
    text(s, R - 1.5, 7.02, 1.5, 0.25, f"{n:02d}", size=10, color=DIM, align=PP_ALIGN.RIGHT)


def kicker(s, label, y=0.5):
    return text(s, L, y, 8, 0.3, [[(label.upper(), {"spc": 200})]], size=12, color=CYAN, bold=True)


def page(n, label, title, sub=None, glow_at=(10.5, 1.0), photo=None, photo_dark=0.45, tw=None, title_size=36):
    s = prs.slides.add_slide(BLANK)
    shape(s, 0, 0, W, H, fill=BG)
    if photo:
        bg_photo(s, photo, photo_dark, out=f"p{n}.jpg")
        veil(s, [(0, "05080F", 92), (55, "05080F", 70), (100, "05080F", 35)], angle=0)
    if glow_at:
        glow(s, glow_at[0], glow_at[1], 9, 6, "2F7BFF", 30)
    kicker(s, label)
    text(s, L, 0.85, tw or CW, 1.0, title, size=title_size, color=WHITE, bold=True, line=1.0)
    if sub:
        text(s, L, 0.85 + title_size / 72 * 1.25, tw or CW, 0.5, sub, size=17, color=MUTED)
    footer(s, n)
    SLIDES.append(s)
    return s


def stat(s, x, y, w, value, label, vsize=60, lsize=15, vcol=WHITE, lcol=MUTED, unit=None, align=PP_ALIGN.LEFT):
    runs = [(value, {"size": vsize, "bold": True, "color": vcol})]
    if unit:
        runs.append((" " + unit, {"size": int(vsize * 0.42), "bold": True, "color": vcol}))
    a = text(s, x, y, w, vsize / 72 * 1.2, [runs], align=align, line=1.0)
    b = text(s, x, y + vsize / 72 * 1.18, w, 0.9, label, size=lsize, color=lcol, align=align, line=1.15)
    return a, b


def dark_chart(ch, size=12):
    ch.font.color.rgb = WHITE
    ch.font.size = Pt(size)
    ch.font.name = FONT


# =========================== 1. Bìa ===========================
s = prs.slides.add_slide(BLANK)
SLIDES.append(s)
shape(s, 0, 0, W, H, fill=BG)
bg_photo(s, "usb-cam.png", 1.05, out="bia.jpg")
veil(s, [(0, "05080F", 97), (38, "05080F", 85), (70, "05080F", 25), (100, "05080F", 0)], angle=0)
veil(s, [(0, "05080F", 0), (70, "05080F", 0), (100, "05080F", 85)], angle=90)
lg = shape(s, L, 0.6, 0.62, 0.5, fill=WHITE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.15)
picture(s, HINH / "logo-sgu.png", L + 0.04, 0.62, w=0.54, h=0.46)
text(s, L + 0.8, 0.66, 7, 0.5, [[("TRƯỜNG ĐẠI HỌC SÀI GÒN  ·  KHOA CÔNG NGHỆ THÔNG TIN", {"spc": 100})]],
     size=12, color=SOFTW, bold=True, anchor=MSO_ANCHOR.MIDDLE)
t1 = text(s, L, 2.05, 7, 0.4, [[("SEMINAR CHUYÊN ĐỀ", {"spc": 300})]], size=14, color=CYAN, bold=True)
t2 = text(s, L, 2.45, 12, 1.8, [[("UsbGuard ", {}), ("1.3", {"color": CYAN})]], size=104, color=WHITE, bold=True, line=0.95)
t3 = text(s, L, 4.25, 7.2, 1.0, "Ngăn cắm USB trên Windows bằng dịch vụ không tắt được", size=26, color=SOFTW, line=1.12)
t4 = text(s, L, 5.75, 7, 0.9, [[("Phạm Văn Hưng", {"bold": True, "color": WHITE, "size": 18})],
                               [("MSSV 3120410225  ·  Tháng 12 năm 2026", {"color": MUTED})]], size=14, space=4)
animate(s, [t1, t2, t3, t4], step=260, dur=900)

# =========================== 2. Vấn đề ===========================
s = prs.slides.add_slide(BLANK)
SLIDES.append(s)
shape(s, 0, 0, W, H, fill=BG)
bg_photo(s, "nha-may.png", 0.8, out="nm.jpg")
veil(s, [(0, "05080F", 96), (45, "05080F", 80), (100, "05080F", 15)], angle=0)
kicker(s, "Đặt vấn đề")
a = text(s, L, 1.2, 8, 1.6, "1 chiếc USB.", size=96, color=WHITE, bold=True, line=1.0)
b = text(s, L, 2.75, 6.6, 1.4, [[("Đủ để sâu Stuxnet vào nhà máy hạt nhân Natanz năm 2010, ", {"color": WHITE}),
                                 ("dù mạng ở đó tách hẳn khỏi Internet.", {"color": MUTED})]], size=24, line=1.15)
facts = [("Vài phút", "để chép hết tài liệu nội bộ ra 1 chiếc USB"),
         ("Home, Pro", "không có công cụ chặn USB; GPO, Intune cần bản Enterprise và máy chủ")]
fs = []
for i, (v, lab) in enumerate(facts):
    x = L + i * 3.6
    fs.append(line(s, x, 4.75, x + 3.2, 4.75, BLUE, 2))
    fs += stat(s, x, 4.95, 3.3, v, lab, vsize=30, lsize=14)
footer(s, 2)
animate(s, [a, b] + fs, step=220, dur=800)

# =========================== 3. Mục tiêu ===========================
s = page(3, "Đặt vấn đề", "4 cam kết, đo được bằng kiểm thử", glow_at=(6.6, 4.6))
goals = [("≤ 2", "giây", "từ lúc cắm USB tới lúc bị chặn"),
         ("0", None, "gián đoạn chuột, bàn phím, máy in"),
         ("1052", None, "mã lỗi Windows trả về khi Admin cố tắt"),
         ("3", None, "chế độ, đổi chế độ phải có mật khẩu")]
gw = CW / 4
shs = []
for i, (v, u, lab) in enumerate(goals):
    x = L + i * gw
    shs.append(line(s, x, 3.35, x + gw - 0.35, 3.35, BLUE if i else CYAN, 2.5))
    shs.append(text(s, x, 3.55, gw, 0.3, f"Cam kết {i + 1}", size=12, color=CYAN, bold=True))
    shs += stat(s, x, 3.95, gw - 0.2, v, lab, vsize=72, lsize=16, unit=u)
animate(s, shs, step=110)

# =========================== 4. Ra mắt sản phẩm ===========================
s = page(4, "Giới thiệu", "UsbGuard 1.3", glow_at=None, title_size=40,
         sub=f"Dịch vụ Windows viết bằng C# trên .NET 4.8: {SO_TEP} tệp, {vn(SO_DONG)} dòng mã")
gl = glow(s, W / 2, 4.2, 10, 5.5, "2F7BFF", 55)
lx, ly, lw_ = 3.45, 2.05, 6.45
dev, (sx, sy, sw, sh_) = laptop(s, _TMP / "gui.png", lx, ly, lw_)
calls = [("Thanh màu", "máy đang ở chế độ nào", 0.12, 0.115, "L", 2.6),
         ("3 tab", "USB đang cắm, danh sách, nhật ký", 0.06, 0.2, "L", 4.0),
         ("Danh sách USB", "USB nào bị chặn, USB nào được phép", 0.62, 0.33, "R", 2.6),
         ("Nút thao tác", "cho phép 1 USB bằng 1 lần bấm, luôn hỏi mật khẩu", 0.5, 0.95, "R", 4.6)]
cs = []
for a_, b_, fx, fy, side, yy in calls:
    px, py = sx + fx * sw, sy + fy * sh_
    if side == "L":
        tx, ex = L, 3.05
    else:
        tx, ex = 10.35, 10.25
    grp = [line(s, ex, yy + 0.2, px, py, CYAN, 1), dot(s, px, py, 0.14, CYAN),
           text(s, tx, yy, 2.3, 1.0, [[(a_, {"bold": True, "size": 17})], [(b_, {"color": MUTED, "size": 13})]],
                align=PP_ALIGN.RIGHT if side == "L" else PP_ALIGN.LEFT, space=2)]
    cs.append(grp)
animate(s, dev + flatten(cs), step=110, start=300)

# =========================== 5. 3 lớp chặn ===========================
s = page(5, "Thiết kế", "3 lớp chặn nối tiếp", sub="Lọt lớp này, vẫn còn lớp sau.",
         photo="cong-usb.png", photo_dark=0.55, glow_at=None)
usb = rbox(s, L, 3.25, 1.45, 1.1, fill=C("16233B"), line=CYAN, radius=0.2,
           label=[[("USB", {"size": 22})], [("cắm vào", {"size": 12, "bold": False, "color": MUTED})]])
layers = [("Tầng 1", "Tắt driver", "USBSTOR Start = 4"), ("Tầng 2", "Chính sách", "Deny_All = 1"),
          ("Tầng 3", "Cấm cài lớp 08", "chuột, phím vẫn chạy")]
cw_, gap = 2.3, 0.4
x0 = L + 1.45 + gap + 0.15
shs = [usb, line(s, L + 1.5, 3.8, x0 - 0.05, 3.8, CYAN, 2, arrow=True)]
for i, (a_, b_, c_) in enumerate(layers):
    x = x0 + i * (cw_ + gap)
    card = rbox(s, x, 2.55, cw_, 2.5, fill=C("0E182B"), line=EDGE, radius=0.05)
    bar = shape(s, x, 2.55, cw_, 0.07, fill=[CYAN, BLUE, C("1E4FD8")][i])
    t = text(s, x + 0.25, 2.85, cw_ - 0.4, 2.0, [[(a_, {"color": CYAN, "size": 12, "bold": True})],
                                                [(b_, {"bold": True, "size": 22})],
                                                [(c_, {"color": SOFTW, "size": 12, "font": MONO if "=" in c_ else FONT})]],
             space=8)
    shs += [card, bar, t]
    if i < 2:
        shs.append(line(s, x + cw_ + 0.04, 3.8, x + cw_ + gap - 0.04, 3.8, CYAN, 2, arrow=True))
xe = x0 + 3 * cw_ + 2 * gap
shs.append(line(s, xe + 0.05, 3.8, xe + 0.42, 3.8, BAD, 2, arrow=True))
shs.append(text(s, xe + 0.5, 3.35, R - xe - 0.5, 1.0, [[("Không có", {"size": 19, "bold": True, "color": BAD})],
                                                     [("ổ USB", {"size": 19, "bold": True, "color": BAD})]], space=0))
svc = rbox(s, L, 5.55, CW, 0.85, fill=C("0E182B"), line=EDGE, radius=0.15,
           label=[[("Dịch vụ quyền SYSTEM canh liên tục.  ", {"bold": True}),
                   (f"Ai sửa Registry để mở lại, tự đặt lại sau {giay(K22['tu_sua_ms'])}.", {"bold": False, "color": SOFTW})]],
           size=16)
shs.append(svc)
animate(s, shs, step=120)

# =========================== 6. 3 chế độ ===========================
s = page(6, "Thiết kế", "3 chế độ. Nhìn màu là biết.", sub="Đổi chế độ nào cũng phải nhập mật khẩu, không cần khởi động lại.",
         glow_at=None)
modes = [(RED, "C0392B", "ĐANG CHẶN TẤT CẢ USB LƯU TRỮ", "Chặn tất cả", "Mặc định sau khi cài",
          [("USB Mass Storage", "Bị chặn", RED), ("Ổ cứng di động", "Bị chặn", RED)]),
         (GREEN, "27AE60", "CHỈ CHO PHÉP 1 USB TRONG DANH SÁCH", "Danh sách cho phép", "Chỉ USB có serial trong danh sách",
          [("USB phòng kế toán", "Được phép", GREEN), ("USB lạ", "Bị chặn", RED)]),
         (AMBER, "D38400", "ĐANG TẠM DỪNG CHẶN", "Tạm dừng", "1 đến 1.440 phút, hết giờ tự chặn lại",
          [("USB Mass Storage", "Dùng được", GREEN), ("Ổ cứng di động", "Dùng được", GREEN)])]
mw = (CW - 0.7) / 3
shs = []
for i, (col, hx, bar, name, note, rows) in enumerate(modes):
    x = L + i * (mw + 0.35)
    g = glow(s, x + mw / 2, 3.6, mw + 1.2, 3.2, hx, 40)
    win = shape(s, x, 2.3, mw, 2.65, fill=WHITE, kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
    tb = text(s, x + 0.15, 2.38, mw - 0.3, 0.25, "UsbGuard 1.3 - Quản lý chặn USB", size=9, color=C("6B7280"))
    hb = shape(s, x + 0.12, 2.68, mw - 0.24, 0.72, fill=col, label=bar, size=12, align=PP_ALIGN.LEFT)
    grp = [g, win, tb, hb]
    for j, (dev_, st, sc) in enumerate(rows):
        yy = 3.62 + j * 0.58
        grp.append(text(s, x + 0.25, yy + 0.04, mw - 1.7, 0.3, dev_, size=12, color=C("1F2933")))
        grp.append(shape(s, x + mw - 1.45, yy, 1.2, 0.36, fill=sc, kind=MSO_SHAPE.ROUNDED_RECTANGLE,
                         radius=0.5, label=st, size=11))
    grp.append(text(s, x, 5.25, mw, 0.45, name, size=24, bold=True))
    grp.append(text(s, x, 5.75, mw, 0.6, note, size=15, color=MUTED))
    shs.append(grp)
animate(s, flatten(shs), step=55)

# =========================== 7. Không tắt được ===========================
s = page(7, "Thiết kế", "Admin gõ lệnh tắt. Windows từ chối.", glow_at=(3.0, 4.2))
big = text(s, L, 2.2, 5.6, 2.3, "1052", size=170, color=WHITE, bold=True, line=0.9)
cap = text(s, L, 4.6, 5.0, 1.2, [[("mã lỗi khi Administrator chạy ", {}), ("sc stop UsbGuard", {"font": MONO, "color": CYAN})]],
           size=17, color=MUTED, line=1.2)
term = rbox(s, 6.55, 2.1, R - 6.55, 4.35, fill=C("070C16"), line=EDGE, radius=0.04)
tbar = shape(s, 6.55, 2.1, R - 6.55, 0.38, fill=C("111A2B"), kind=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.3,
             label="  Windows PowerShell", size=11, color=MUTED, bold=False, align=PP_ALIGN.LEFT)
tries = [("sc stop UsbGuard", "FAILED 1052", BAD, "Admin"),
         ("sc config UsbGuard start= disabled", "FAILED 5", BAD, "Admin"),
         ("sc stop UsbGuard", "FAILED 5", BAD, "người dùng thường"),
         ("taskkill /F /IM UsbGuard.exe", f"chạy lại sau {giay(K22['chay_lai_ms'])}", OK, "Admin")]
ts = []
for i, (cmd, res, col, who) in enumerate(tries):
    y = 2.72 + i * 0.9
    ts.append(text(s, 6.85, y, R - 7.1, 0.85, [[("PS> ", {"color": BLUE}), (cmd, {"color": SOFTW})],
                                              [(res, {"color": col, "bold": True}), (f"   {who}", {"color": DIM, "font": FONT, "size": 12})]],
                   size=15, font=MONO, space=3))
ft = text(s, L, 6.25, 5.6, 0.5, [[("Cách gỡ duy nhất: ", {"color": WHITE, "bold": True}),
                                  ("uninstall + đúng mật khẩu", {"color": CYAN})]], size=15)
animate(s, [big, cap, term, tbar] + ts + [ft], step=170)

# =========================== 8. Bản 1.3 ===========================
s = page(8, "Thiết kế", "Bản 1.3: Admin không sửa được cấu hình", glow_at=(9.8, 4.2))
hw = (CW - 0.5) / 2
shs = []
for x, tag, col in [(L, "Bản 1.2.1", BAD), (L + hw + 0.5, "Bản 1.3", OK)]:
    shs.append(rbox(s, x, 2.0, hw, 4.25, fill=C("0B1426"), line=EDGE, radius=0.04))
    shs.append(text(s, x + 0.35, 2.25, 3, 0.4, [[(tag.upper(), {"spc": 150})]], size=13, color=col, bold=True))
x = L + 0.35
nb = lambda xx, yy, ww, t_, c_=EDGE, f_=C("16233B"): rbox(s, xx, yy, ww, 0.7, fill=f_, line=c_, radius=0.2, label=t_, size=14)
shs += [nb(x, 3.0, 1.5, "Admin"), line(s, x + 1.55, 3.35, x + 2.05, 3.35, BAD, 2, arrow=True),
        nb(x + 2.1, 3.0, 1.5, "regedit"), line(s, x + 3.65, 3.35, x + 4.15, 3.35, BAD, 2, arrow=True),
        nb(x + 4.2, 3.0, 1.35, "Cấu hình", BAD),
        text(s, x, 4.15, hw - 0.7, 1.9, [[("Sửa thẳng mã băm mật khẩu và danh sách cho phép.", {})],
                                         [("Tự cho phép USB của mình, không cần mật khẩu.", {"color": MUTED})]],
             size=16, space=10, line=1.15)]
x = L + hw + 0.85
shs += [nb(x, 2.85, 1.25, "Admin"), line(s, x + 1.3, 3.2, x + 1.75, 3.2, BAD, 2, arrow=True),
        dot(s, x + 2.05, 3.2, 0.48, C("3E1614"), "✕", size=17, color=BAD, line=BAD),
        text(s, x + 2.42, 3.05, 2.5, 0.35, "regedit bị từ chối", size=14, color=BAD, bold=True),
        nb(x, 3.75, 1.25, "Giao diện"), line(s, x + 1.3, 4.1, x + 1.65, 4.1, OK, 2, arrow=True),
        nb(x + 1.7, 3.75, 1.4, "Named pipe"), line(s, x + 3.15, 4.1, x + 3.5, 4.1, OK, 2, arrow=True),
        rbox(s, x + 3.55, 3.6, 1.65, 1.0, fill=C("123A2C"), line=OK, radius=0.15,
             label=[[("Dịch vụ", {"size": 14})], [("SYSTEM · DPAPI", {"size": 11, "bold": False, "color": SOFTW})]]),
        text(s, x, 4.95, hw - 0.7, 1.2, [[("Cấu hình mã hoá, chỉ SYSTEM được ghi. ", {}),
                                         (f"Bị ghi đè thì tự ghi lại sau {giay(TC44_22)}.", {"color": MUTED})]],
             size=16, line=1.15)]
shs.append(text(s, L, 6.45, CW, 0.35, [[("Kiểm chứng: ", {"bold": True, "color": CYAN}),
                                        ("7 ca TC41 đến TC47 đạt trên Windows Server 2022 và 2025.", {"color": SOFTW})]], size=14))
animate(s, shs, step=80)

# =========================== 9. Mật khẩu ===========================
s = page(9, "Thiết kế", "Mật khẩu: dò thử là bị khoá", glow_at=(3.2, 4.0))
shs = list(stat(s, L, 2.0, 5.2, "600.000", "vòng băm PBKDF2-SHA256 cho mỗi lần kiểm tra", vsize=96, lsize=16))
shs += stat(s, L, 4.55, 2.4, "16", "byte muối ngẫu nhiên", vsize=48, lsize=14, unit="byte")
shs += stat(s, L + 2.6, 4.55, 2.6, "60", "khoá sau lần sai thứ 12", vsize=48, lsize=14, unit="phút", vcol=BAD)
cd = CategoryChartData()
cd.categories = [f"Lần {i}" for i in range(5, 13)]
cd.add_series("Phút bị khoá", (0.5, 1, 2, 4, 8, 16, 32, 60))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(6.3), Inches(2.35), Inches(R - 6.3), Inches(4.2), cd)
ch = gf.chart
dark_chart(ch, 11)
ch.has_legend = ch.has_title = False
pl = ch.plots[0]
pl.gap_width = 40
pl.has_data_labels = True
dl = pl.data_labels
dl.number_format, dl.number_format_is_linked = '[<1]"30 giây";0" phút"', False
dl.position = XL_LABEL_POSITION.OUTSIDE_END
dl.font.size, dl.font.color.rgb, dl.font.bold = Pt(11), WHITE, True
ser = pl.series[0]
ser.format.fill.solid()
ser.format.fill.fore_color.rgb = BLUE
pt = ser.points[7]
pt.format.fill.solid()
pt.format.fill.fore_color.rgb = BAD
ch.category_axis.tick_labels.font.color.rgb = MUTED
ch.category_axis.format.line.color.rgb = EDGE
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
cap = text(s, 6.3, 2.0, R - 6.3, 0.35, "Thời gian bị khoá sau mỗi lần nhập sai liên tiếp", size=14, color=SOFTW, bold=True)
animate(s, shs + [cap, gf], step=150)

# =========================== 10. Gỡ cài ===========================
s = page(10, "Thiết kế", "Gỡ cài đặt: máy trở về như chưa cài", glow_at=(10.5, 5.5))
steps = [("Xác thực", "UAC + mật khẩu"), ("Dịch vụ kiểm", "đúng thì tự dừng"), ("Chờ dừng", "tối đa 20 giây"),
         ("Trả lại", "bật lại USB"), ("Dọn", "xoá dấu vết")]
sw_ = CW / 5
yc = 2.75
bar = shape(s, L + sw_ / 2, yc - 0.03, CW - sw_, 0.06, fill=BLUE)
gradient(bar, [(0, "2F7BFF", 100), (100, "34D399", 100)])
shs = [bar]
for i, (a_, b_) in enumerate(steps):
    cx = L + sw_ * i + sw_ / 2
    last = i == 4
    shs.append(dot(s, cx, yc, 0.78, C("123A2C") if last else C("0E1E3A"), str(i + 1), size=22,
                   color=OK if last else WHITE, line=OK if last else BLUE))
    shs.append(text(s, cx - sw_ / 2, yc + 0.6, sw_, 0.9, [[(a_, {"bold": True, "size": 19})], [(b_, {"color": MUTED, "size": 14})]],
                    align=PP_ALIGN.CENTER, space=3))
rows = [("USBSTOR Start", "4", "3"), ("Deny_All", "1", "xoá"), ("Khoá cấu hình", "có", "xoá")]
by = 4.95
shs.append(text(s, L, by - 0.5, 5, 0.35, "Registry trước và sau khi gỡ", size=14, color=CYAN, bold=True))
for i, (k_, a_, b_) in enumerate(rows):
    y = by + i * 0.55
    shs.append(text(s, L, y + 0.05, 3.0, 0.35, k_, size=15, color=SOFTW, font=MONO))
    shs.append(rbox(s, L + 3.1, y, 0.95, 0.4, fill=C("3E1614"), line=None, radius=0.5, label=a_, size=13, color=BAD))
    shs.append(line(s, L + 4.15, y + 0.2, L + 4.7, y + 0.2, MUTED, 1.5, arrow=True))
    shs.append(rbox(s, L + 4.8, y, 0.95, 0.4, fill=C("123A2C"), line=None, radius=0.5, label=b_, size=13, color=OK))
shs += stat(s, 8.3, 4.4, R - 8.3, vn(K22["go_ms"] / 1000), "để gỡ xong trên Server 2022. Chỉ xoá đúng mục UsbGuard tạo ra.",
            vsize=88, lsize=15, unit="giây", vcol=OK)
animate(s, shs, step=70)

# =========================== 11. USB lạ ===========================
s = page(11, "Triển khai", "Cắm USB lạ: không có ổ đĩa", sub="Ảnh chụp thật ca E10 trên Windows 11", glow_at=None)
gl = glow(s, 4.6, 4.3, 9, 5, "2F7BFF", 45)
dev, (sx, sy, sw, sh_) = monitor(s, _TMP / "e10.png", L, 1.95, 7.6)
ring = shape(s, sx + sw * 0.25, sy + sh_ * 0.32, sw * 0.5, sh_ * 0.4, line=BAD, lw=3, kind=MSO_SHAPE.ROUNDED_RECTANGLE)
ring.adjustments[0] = 0.08
res = [(False, "Không có ổ trong This PC", "không đọc, không ghi, không chạy tệp"),
       (True, "USB được phép vẫn dùng", "chỉ USB lạ bị gỡ"),
       (True, "Thông báo tiếng Việt", "ghi rõ tên thiết bị bị chặn")]
shs = dev + [ring]
for i, (ok, a_, b_) in enumerate(res):
    y = 2.3 + i * 1.35
    shs.append(check(s, 9.0, y + 0.25, 0.5, ok))
    shs.append(text(s, 9.45, y, R - 9.45, 1.1, [[(a_, {"bold": True, "size": 18})], [(b_, {"color": MUTED})]],
                    size=14, space=3))
animate(s, shs, step=140)

# =========================== 12. Bộ cài ===========================
s = page(12, "Triển khai", "Cài như mọi phần mềm, chặn ngay sau khi cài", glow_at=(3.5, 4.5))
dev, _ = monitor(s, _TMP / "setup.png", L, 2.0, 5.0)
steps = ["Điều khoản", "Mật khẩu", "Cài đặt", "Đang chặn"]
cw_ = (R - 6.35 + 3 * 0.1) / 4
shs = dev
for i, t in enumerate(steps):
    x = 6.35 + i * (cw_ - 0.1)
    col = [C("1B3A6B"), C("1F4FA8"), BLUE, C("1F9D6B")][i]
    shs.append(shape(s, x, 2.15, cw_, 0.95, fill=col, kind=MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON,
                     label=t, size=12))
shs.append(text(s, 6.35, 3.45, R - 6.35, 1.0, [[("Mật khẩu quản trị từ 8 ký tự. ", {}),
                                               ("Có lối tắt ở Start Menu và Desktop, không cần khởi động lại.", {"color": MUTED})]],
                size=16, line=1.2))
code = rbox(s, 6.35, 4.75, R - 6.35, 1.2, fill=C("070C16"), line=EDGE, radius=0.08, align=PP_ALIGN.LEFT, ml=0.3,
            label=[[("Cài hàng loạt cho bộ phận IT", {"color": MUTED, "size": 12, "bold": False})],
                   [("UsbGuard-Setup-1.3.0.exe /VERYSILENT /ADMINPW=...", {"font": MONO, "size": 14, "color": CYAN, "bold": False})]])
shs.append(code)
animate(s, shs, step=130)

# =========================== 13. 100% ===========================
s = prs.slides.add_slide(BLANK)
SLIDES.append(s)
shape(s, 0, 0, W, H, fill=BG)
bg_photo(s, "may-chu.png", 0.7, out="mc.jpg")
veil(s, [(0, "05080F", 30), (60, "05080F", 75), (100, "05080F", 97)], angle=90)
kicker(s, "Kiểm thử")
a = text(s, 0, 1.0, W, 2.6, "100%", size=190, color=WHITE, bold=True, align=PP_ALIGN.CENTER, line=0.9)
b = text(s, 0, 3.6, W, 0.6, "số ca kiểm thử đạt, ở cả 4 cấp", size=24, color=SOFTW, align=PP_ALIGN.CENTER)
lv = [(f"{U22['dat']}/{U22['tong']}", "unit test"), (f"{K22['dat']}/{K22['tong']}", "tích hợp, Server 2022 và 2025"),
      (f"{W10['dat']}/{W10['tong']}", "cắm USB, Windows 10 và 11"), ("7/7", "máy thật, bản 1.1.0")]
shs = [a, b]
for i, (v, lab) in enumerate(lv):
    x = L + i * (CW / 4)
    shs.append(line(s, x + 0.2, 4.75, x + CW / 4 - 0.2, 4.75, BLUE, 1.5))
    shs += stat(s, x, 4.95, CW / 4, v, lab, vsize=44, lsize=14, align=PP_ALIGN.CENTER)
shs.append(text(s, 0, 6.5, W, 0.3, "Chạy tự động trên GitHub Actions; số trong slide đọc thẳng từ tệp kết quả.",
                size=12, color=MUTED, align=PP_ALIGN.CENTER))
footer(s, 13)
animate(s, shs, step=160, dur=800)

# =========================== 14. Server ===========================
s = page(14, "Kiểm thử", "Windows Server: nhẹ, và tự hồi phục", glow_at=(6.6, 5.5))
kp = [(f"{K22['dat']}/{K22['tong']}", None, "ca tích hợp đạt"), ("1052", None, "Admin dừng bị từ chối"),
      (RAM_MAX, "MB", "RAM cao nhất (giới hạn 50 MB)"), (CPU, "%", "CPU trung bình (giới hạn 1%)")]
shs = []
for i, (v, u, lab) in enumerate(kp):
    x = L + i * (CW / 4)
    shs += stat(s, x, 1.95, CW / 4 - 0.2, v, lab, vsize=50, lsize=14, unit=u)
cd = CategoryChartData()
cd.categories = ["Bị taskkill, chạy lại", "Sửa Registry, tự đặt lại", "Ghi đè cấu hình, tự ghi lại"]
cd.add_series("Server 2022", (K22["chay_lai_ms"] / 1000, K22["tu_sua_ms"] / 1000, TC44_22 / 1000))
cd.add_series("Server 2025", (K25["chay_lai_ms"] / 1000, K25["tu_sua_ms"] / 1000, TC44_25 / 1000))
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(L), Inches(3.6), Inches(CW), Inches(3.2), cd)
ch = gf.chart
dark_chart(ch, 13)
ch.has_title = False
ch.has_legend = True
ch.legend.position = XL_LEGEND_POSITION.TOP
ch.legend.include_in_layout = False
ch.legend.font.size, ch.legend.font.color.rgb = Pt(12), SOFTW
pl = ch.plots[0]
pl.gap_width, pl.overlap = 55, -10
pl.has_data_labels = True
for ser, col in zip(pl.series, (CYAN, BLUE)):
    ser.format.fill.solid()
    ser.format.fill.fore_color.rgb = col
    for j, v in enumerate(ser.values):
        dl_ = ser.points[j].data_label
        dl_.text_frame.text = vn(v) + " giây"
        f_ = dl_.text_frame.paragraphs[0].runs[0].font
        f_.size, f_.bold, f_.color.rgb, f_.name = Pt(12), True, WHITE, FONT
        dl_.position = XL_LABEL_POSITION.OUTSIDE_END
ca_ = ch.category_axis
ca_.tick_labels.font.color.rgb = SOFTW
ca_.format.line.color.rgb = EDGE
ca_.reverse_order = True
ch.value_axis.visible = False
ch.value_axis.has_major_gridlines = False
animate(s, shs + [gf], step=120)

# =========================== 15. E2E ===========================
s = page(15, "Kiểm thử", f"Cắm USB thật: {W10['dat']}/{W10['tong']} trên Windows 10 và 11", glow_at=(10.8, 4.5))
kb = [("E03", "Chặn tất cả: cắm vào, không có ổ"), ("E05", "Chuột, bàn phím vẫn chạy"),
      ("E06", "Tạm dừng: USB dùng được ngay"), ("E10", "USB lạ bị gỡ, USB được phép vẫn dùng"),
      ("E14", "Kill dịch vụ: sống lại, vẫn chặn"), ("E16", "Gỡ đúng mật khẩu: USB dùng lại"),
      ("E19", "Cho phép là USB tự hiện lại")]
c10, c11 = 7.45, 8.85
shs = [text(s, c10 - 0.7, 1.95, 1.4, 0.3, "Windows 10", size=13, color=MUTED, bold=True, align=PP_ALIGN.CENTER),
       text(s, c11 - 0.7, 1.95, 1.4, 0.3, "Windows 11", size=13, color=MUTED, bold=True, align=PP_ALIGN.CENTER)]
for i, (ma, mo) in enumerate(kb):
    ca(W10, ma), ca(W11, ma)
    y = 2.4 + i * 0.6
    shs += [rbox(s, L, y, 0.8, 0.42, fill=C("16233B"), line=None, radius=0.3, label=ma, size=13, color=CYAN),
            text(s, L + 1.0, y + 0.07, 5.3, 0.35, mo, size=16),
            check(s, c10, y + 0.21, 0.4), check(s, c11, y + 0.21, 0.4)]
env = [("Máy ảo QEMU", "Windows 10 và 11"), ("Cắm nóng USB", "lệnh device_add"), ("Bộ cài thật", "chạy setup.exe")]
for i, (a_, b_) in enumerate(env):
    y = 2.45 + i * 1.35
    shs.append(rbox(s, 9.9, y, R - 9.9, 1.0, fill=C("0E182B"), line=EDGE, radius=0.12, align=PP_ALIGN.LEFT, ml=0.25,
                    label=[[(a_, {"size": 15})], [(b_, {"size": 12, "bold": False, "color": MUTED})]]))
    if i:
        shs.append(line(s, 9.9 + (R - 9.9) / 2, y - 0.33, 9.9 + (R - 9.9) / 2, y - 0.03, CYAN, 1.5, arrow=True))
animate(s, shs, step=55)

# =========================== 16. 3 lỗi ===========================
s = page(16, "Kiểm thử", "3 lỗi chỉ lộ ra khi cắm USB thật", sub="Đã sửa cả 3. Máy chủ CI không có cổng USB nên không thấy.",
         glow_at=(6.6, 5.0))
bugs = [("USB đang mở tệp", "Windows không cho tháo ổ", "Khoá, tháo ổ rồi mới rút"),
        ("pnputil trả mã 3010", "Thiết bị tắt hẳn, cho phép vẫn không lên", "Ghi nhận 3010, bỏ chặn thì bật lại"),
        ("Cắm lần đầu lúc đang chặn", "Cho phép xong vẫn không có ổ", "Xoá nút thiết bị, quét lại phần cứng")]
bw = (CW - 0.7) / 3
shs = []
for i, (t, bad, fix) in enumerate(bugs):
    x = L + i * (bw + 0.35)
    shs.append(text(s, x, 2.3, bw, 0.45, t, size=20, bold=True))
    shs.append(rbox(s, x, 2.95, bw, 1.3, fill=C("1E0F12"), line=C("5A2320"), radius=0.08, align=PP_ALIGN.LEFT, ml=0.25,
                    label=[[("LỖI", {"size": 11, "color": BAD})], [(bad, {"size": 15, "bold": False, "color": SOFTW})]]))
    shs.append(shape(s, x + bw / 2 - 0.25, 4.35, 0.5, 0.4, fill=EDGE, kind=MSO_SHAPE.DOWN_ARROW))
    shs.append(rbox(s, x, 4.85, bw, 1.3, fill=C("0D2219"), line=C("1F5A40"), radius=0.08, align=PP_ALIGN.LEFT, ml=0.25,
                    label=[[("ĐÃ SỬA", {"size": 11, "color": OK})], [(fix, {"size": 15, "bold": False, "color": WHITE})]]))
animate(s, shs, step=100)

# =========================== 17. Dòng thời gian ===========================
s = page(17, "Kiểm thử", "Góp ý thật, 4 lần nâng cấp", glow_at=(10.8, 3.4))
vers = [("v1.1.0", "Thử trên máy thật", "7/7 kịch bản đạt"),
        ("v1.2", "Tự cắm lại cổng", "USB hiện lại khi được phép"),
        ("v1.2.1", "Chặn tắt dịch vụ", "không đổi sang Disabled được"),
        ("v1.3", "Khoá cấu hình", "mã hoá DPAPI, chỉ dịch vụ ghi")]
vw = CW / 4
yl = 3.45
bar = shape(s, L, yl - 0.03, CW, 0.06, fill=BLUE)
gradient(bar, [(0, "1B3A6B", 100), (70, "2F7BFF", 100), (100, "34D399", 100)])
shs = [bar]
for i, (v, a_, b_) in enumerate(vers):
    x = L + i * vw
    last = i == 3
    shs.append(text(s, x, 2.0, vw - 0.1, 1.0, v, size=54 if last else 40, color=OK if last else WHITE, bold=True))
    shs.append(dot(s, x + 0.3, yl, 0.62 if last else 0.36, C("123A2C") if last else BG, line=OK if last else BLUE))
    shs.append(text(s, x, 4.0, vw - 0.3, 1.4, [[(a_, {"bold": True, "size": 19})], [(b_, {"color": MUTED})]],
                    size=15, space=4))
tot = rbox(s, L, 5.75, CW, 0.8, fill=C("0E182B"), line=EDGE, radius=0.3,
           label=[[("Bản 1.3:   ", {"color": WHITE}),
                   (f"unit {U22['dat']}/{U22['tong']}   ·   tích hợp {K22['dat']}/{K22['tong']}   ·   cắm USB {W10['dat']}/{W10['tong']}",
                    {"color": OK})]], size=18)
animate(s, shs + [tot], step=110)

# =========================== 18. 6/6 ===========================
s = page(18, "Kết luận", "Đáp ứng đủ yêu cầu đề tài", glow_at=None)
gl = glow(s, 3.0, 4.25, 6, 6, "34D399", 30)
cd = CategoryChartData()
cd.categories = ["Đạt"]
cd.add_series("Yêu cầu", (6,))
gf = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(L + 0.1), Inches(2.15), Inches(4.3), Inches(4.3), cd)
ch = gf.chart
ch.has_legend = ch.has_title = False
p0 = ch.plots[0].series[0].points[0]
p0.format.fill.solid()
p0.format.fill.fore_color.rgb = OK
p0.format.line.fill.background()
pe = ch.plots[0]._element
hs = pe.find(qn("c:holeSize"))
if hs is None:
    hs = etree.SubElement(pe, qn("c:holeSize"))
hs.set("val", "80")
mid = text(s, L + 0.1, 3.65, 4.3, 1.4, "6/6", size=80, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
req = [("Chặn USB trong 2 giây", "E03, E10"), ("Chuột, bàn phím không ảnh hưởng", "E05"),
       ("3 chế độ hoạt động", f"{K22['dat']}/{K22['tong']} tích hợp"), ("Mật khẩu quản trị", f"{U22['dat']}/{U22['tong']} unit test"),
       ("Không tắt được", "1052, 5, tự chạy lại"), ("Nhẹ máy", f"RAM {RAM_MAX} MB, CPU {CPU}%")]
shs = [gl, gf, mid]
for i, (a_, b_) in enumerate(req):
    y = 2.1 + i * 0.75
    shs.append(check(s, 5.95, y + 0.25, 0.4))
    shs.append(text(s, 6.4, y + 0.07, 4.3, 0.4, a_, size=17, bold=True))
    shs.append(text(s, 10.3, y + 0.1, R - 10.3, 0.4, b_, size=12, color=MUTED, align=PP_ALIGN.RIGHT))
    shs.append(line(s, 6.4, y + 0.62, R, y + 0.62, EDGE, 0.75))
animate(s, shs, step=75)

# =========================== 19. Hạn chế ===========================
s = page(19, "Kết luận", "Còn thiếu gì, và làm gì tiếp", glow_at=(10.5, 5.0))
pairs = [("Admin dùng quyền SYSTEM (PsExec), Safe Mode vẫn vượt được", "Driver lọc chế độ nhân"),
         ("Chưa có chữ ký số, SmartScreen còn cảnh báo", "Chứng chỉ ký mã cho bộ cài"),
         ("Quản lý từng máy một", "Máy chủ quản lý tập trung, xác thực 2 yếu tố"),
         ("Chưa chặn điện thoại (MTP), CD/DVD, Bluetooth; ít loại USB đã thử", "Mở rộng loại thiết bị, thử thêm USB thật")]
shs = [text(s, L, 2.0, 5.5, 0.4, [[("HẠN CHẾ", {"spc": 150})]], size=13, color=BAD, bold=True),
       text(s, 7.55, 2.0, 5, 0.4, [[("HƯỚNG PHÁT TRIỂN", {"spc": 150})]], size=13, color=OK, bold=True)]
for i, (a_, b_) in enumerate(pairs):
    y = 2.5 + i * 1.08
    shs.append(rbox(s, L, y, 5.9, 0.88, fill=C("1E0F12"), line=C("5A2320"), radius=0.12, ml=0.25,
                    label=a_, size=14, color=SOFTW, bold=False, align=PP_ALIGN.LEFT))
    shs.append(line(s, 6.75, y + 0.44, 7.4, y + 0.44, CYAN, 2, arrow=True))
    shs.append(rbox(s, 7.55, y, R - 7.55, 0.88, fill=C("0D2219"), line=C("1F5A40"), radius=0.12, ml=0.25,
                    label=b_, size=15, color=WHITE, align=PP_ALIGN.LEFT))
animate(s, shs, step=90)

# =========================== 20. Cảm ơn ===========================
s = prs.slides.add_slide(BLANK)
SLIDES.append(s)
shape(s, 0, 0, W, H, fill=BG)
bg_photo(s, "van-phong.png", 0.75, out="vp.jpg")
veil(s, [(0, "05080F", 55), (100, "05080F", 92)], angle=90)
glow(s, W / 2, 3.3, 11, 4.5, "2F7BFF", 35)
t1 = text(s, 0, 1.9, W, 1.5, "Cảm ơn thầy cô", size=88, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
t2 = text(s, 0, 3.7, W, 0.6, "đã lắng nghe. Rất mong nhận được câu hỏi và góp ý.", size=24, color=SOFTW, align=PP_ALIGN.CENTER)
t3 = text(s, 0, 5.2, W, 1.0, [[("Phạm Văn Hưng  ·  MSSV 3120410225", {"bold": True, "color": WHITE})],
                              [("github.com/hungphamwp/usbguard", {"color": CYAN})]], size=17, align=PP_ALIGN.CENTER, space=6)
animate(s, [t1, t2, t3], step=280, dur=900)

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
