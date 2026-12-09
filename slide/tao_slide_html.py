#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Slide UsbGuard 1.3 bản trình chiếu (HTML 1920x1080 -> PDF + PPTX).
Số liệu kiểm thử đọc từ tests/ket-qua qua report/ket_qua.py, không gõ tay.
Chạy: python3 slide/tao_slide_html.py
"""
import sys, pathlib, shutil, subprocess, html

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
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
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


def img(p):
    p = pathlib.Path(p)
    if not p.is_absolute():
        p = HINH / p
    if not p.exists():
        raise SystemExit(f"[LỖI] Thiếu ảnh {p}")
    return p.as_uri()


e = html.escape

_ANH = HERE / "_anh"
_ANH.mkdir(exist_ok=True)
from PIL import Image as _Im
_Im.open(HINH / "e10-whitelist-chan-usb-la.png").crop((330, 250, 970, 570)).save(_ANH / "e10-cat.png")
_Im.open(ANH11 / "gui-quan-ly.png").crop((190, 57, 1090, 688)).save(_ANH / "gui.png")
_Im.open(ANH11 / "setup-1-dieu-khoan.png").crop((342, 141, 938, 603)).save(_ANH / "setup.png")

# ---------------- Biểu tượng (nét, khung 24) ----------------
IC = {
    "usb": '<rect x="7" y="9" width="10" height="13" rx="2"/><path d="M9 9V3h6v6M11 5.5v1M13 5.5v1"/>',
    "lock": '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "key": '<circle cx="7.5" cy="15.5" r="3.5"/><path d="m10 13 9-9M16 7l3 3M14 9l2 2"/>',
    "alert": '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    "bug": '<rect x="8" y="6" width="8" height="14" rx="4"/><path d="M12 20v-9M3 13h5M16 13h5M4 7l4 3M20 7l-4 3M4 19l4-3M20 19l-4-3M9 3l1.5 2M15 3l-1.5 2"/>',
    "server": '<rect x="3" y="3" width="18" height="8" rx="2"/><rect x="3" y="13" width="18" height="8" rx="2"/><path d="M7 7h.01M7 17h.01"/>',
    "monitor": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "x": '<path d="M18 6 6 18M6 6l12 12"/>',
    "refresh": '<path d="M3 12a9 9 0 0 1 15-6.7L21 8M21 3v5h-5M21 12a9 9 0 0 1-15 6.7L3 16M3 21v-5h5"/>',
    "terminal": '<path d="m4 17 6-6-6-6M12 19h8"/>',
    "mouse": '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 7v4"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "pause": '<rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/>',
    "list": '<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
    "ban": '<circle cx="12" cy="12" r="10"/><path d="m4.9 4.9 14.2 14.2"/>',
    "cpu": '<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
    "plug": '<path d="M12 22v-5M9 8V2M15 8V2M18 8v5a4 4 0 0 1-4 4h-4a4 4 0 0 1-4-4V8z"/>',
    "db": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14a9 3 0 0 0 18 0V5M3 12a9 3 0 0 0 18 0"/>',
    "leak": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M7 10l5 5 5-5M12 15V3"/>',
    "zap": '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
    "box": '<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="m3 8 9 5 9-5M12 13v8"/>',
    "trash": '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.7 9a1 1 0 0 1-.6 0C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.2-2.7a1.2 1.2 0 0 1 1.6 0C14.5 3.8 17 5 19 5a1 1 0 0 1 1 1z"/>',
    "shieldok": '<path d="M20 13c0 5-3.5 7.5-7.7 9a1 1 0 0 1-.6 0C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.2-2.7a1.2 1.2 0 0 1 1.6 0C14.5 3.8 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
    "edit": '<path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>',
    "git": '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="9" r="3"/><path d="M6 9v6M18 12a6 6 0 0 1-6 6H9"/>',
}


def ic(name, size=40, color="currentColor", sw=2):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">{IC[name]}</svg>')


def chip(name, mau, nen, size=76, isz=40):
    return (f'<div class="chip" style="width:{size}px;height:{size}px;background:{nen};color:{mau}">'
            f'{ic(name, isz)}</div>')


PHAN = ["Đặt vấn đề", "Thiết kế", "Triển khai", "Kiểm thử", "Kết luận"]

CSS = r"""
@page { size: 1920px 1080px; margin: 0; }
:root{
  --navy:#0a1628; --navy2:#10213d; --ink:#0f1b2d; --muted:#5b6778; --line:#e2e7ef; --bg:#f4f7fb; --card:#fff;
  --blue:#2563eb; --blue2:#e8efff; --cyan:#06b6d4; --cyan2:#e0f7fb;
  --red:#e5484d; --red2:#fdecec; --green:#16a34a; --green2:#e6f6ec; --amber:#d97706; --amber2:#fdf3e1;
  --violet:#7c3aed; --violet2:#f1ebff;
  --mono: "JetBrains Mono", Menlo, "SF Mono", Consolas, monospace;
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Be Vietnam Pro",sans-serif;color:var(--ink);-webkit-print-color-adjust:exact;print-color-adjust:exact}
.s{width:1920px;height:1080px;position:relative;overflow:hidden;background:var(--bg);page-break-after:always;padding:150px 110px 120px;display:flex;flex-direction:column}
.s.dark{background:radial-gradient(1200px 700px at 85% 10%,#1b3a6b 0%,rgba(27,58,107,0) 60%),radial-gradient(900px 600px at 0% 100%,#0e3b4f 0%,rgba(14,59,79,0) 60%),var(--navy);color:#e8eef7}
.s.dark::before{content:"";position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:64px 64px;pointer-events:none}
.hd{position:absolute;left:110px;right:110px;top:52px;display:flex;align-items:center;justify-content:space-between}
.pill{display:inline-flex;align-items:center;gap:12px;font-size:21px;font-weight:600;color:var(--blue);background:var(--blue2);padding:8px 20px 8px 14px;border-radius:999px}
.pill i{display:inline-block;width:30px;height:30px;border-radius:50%;background:var(--blue);color:#fff;font-style:normal;font-size:16px;text-align:center;line-height:30px}
.dark .pill{background:rgba(96,165,250,.14);color:#93c5fd}.dark .pill i{background:#3b82f6}
.pg{font-size:20px;color:#94a0b1;font-weight:500;letter-spacing:1px}
h1{font-size:56px;line-height:1.12;font-weight:800;letter-spacing:-1.2px;max-width:1650px;position:relative}
h1 em{font-style:normal;color:var(--blue)} .dark h1 em{color:#60a5fa}
.sub{font-size:27px;color:var(--muted);margin-top:16px;line-height:1.45;max-width:1500px}
.dark .sub{color:#9fb0c8}
.body{position:relative;flex:1;margin-top:44px;min-height:0;display:flex;flex-direction:column;justify-content:center;padding-bottom:30px}
.ft{position:absolute;left:110px;right:110px;bottom:40px;display:flex;gap:10px;align-items:center}
.ft div{flex:1;height:6px;border-radius:3px;background:#dbe2ec}
.ft div.on{background:linear-gradient(90deg,var(--blue),var(--cyan))}
.ft div.qua{background:#a9bde0}
.dark .ft div{background:rgba(255,255,255,.12)} .dark .ft div.qua{background:rgba(147,197,253,.45)}
.ft span{font-size:18px;color:#94a0b1;margin-left:20px;white-space:nowrap}
.card{background:var(--card);border-radius:24px;box-shadow:0 1px 2px rgba(15,27,45,.06),0 12px 32px rgba(15,27,45,.07);padding:48px}
.dark .card{background:rgba(255,255,255,.05);box-shadow:none;border:1px solid rgba(255,255,255,.1)}
.chip{border-radius:20px;display:flex;align-items:center;justify-content:center;flex:none}
.grid{display:grid;gap:32px}
.t{font-size:34px;font-weight:700;line-height:1.25}
.p{font-size:27px;line-height:1.5;color:var(--muted)} .dark .p{color:#a9b7cc}
.mono{font-family:var(--mono)}
.big{font-weight:800;letter-spacing:-3px;line-height:1}
.shot{border-radius:16px;box-shadow:0 30px 60px rgba(10,22,40,.25),0 0 0 1px rgba(15,27,45,.08);display:block}
.tag{display:inline-flex;align-items:center;gap:8px;font-size:20px;font-weight:700;padding:6px 16px;border-radius:999px}
.ok{color:var(--green)}
.term{background:#0b1220;border-radius:20px;padding:30px 36px;font-family:var(--mono);font-size:22px;line-height:1.6;color:#d6dde6;box-shadow:0 30px 60px rgba(10,22,40,.25)}
.term .bar{display:flex;gap:9px;margin-bottom:18px}.term .bar b{width:14px;height:14px;border-radius:50%;display:block}
.term div{white-space:pre}
.term .c{color:#6b7a90}.term .pr{color:#60a5fa}.term .r{color:#ff7b72}.term .g{color:#56d364}.term .y{color:#e3b341}
table{border-collapse:separate;border-spacing:0;width:100%}
th{font-size:20px;color:var(--muted);font-weight:600;text-align:left;padding:0 22px 16px;text-transform:uppercase;letter-spacing:1px}
td{font-size:25px;padding:20px 22px;border-top:1px solid var(--line);vertical-align:middle;line-height:1.35;background:#fff}
tr:first-child td{border-top:none}
.tbl{background:#fff;border-radius:22px;overflow:hidden;box-shadow:0 1px 2px rgba(15,27,45,.06),0 12px 32px rgba(15,27,45,.07);padding:28px 18px 10px}
.yes{display:inline-flex;width:44px;height:44px;border-radius:50%;background:var(--green2);color:var(--green);align-items:center;justify-content:center}
.gon td{padding-top:12px;padding-bottom:12px}
.num{font-family:var(--mono);font-size:21px;color:var(--muted)}
"""


def ft(phan):
    o = "".join(f'<div class="{"on" if i == phan else ("qua" if i < phan else "")}"></div>' for i in range(len(PHAN)))
    return f'<div class="ft">{o}<span>{PHAN[phan]}</span></div>'


def trang(n, phan, tieu_de, noi_dung, sub=None, dark=False):
    sb = f'<div class="sub">{sub}</div>' if sub else ""
    return f'''<section class="s{" dark" if dark else ""}">
<div class="hd"><span class="pill"><i>{phan + 1}</i>{PHAN[phan]}</span><span class="pg">UsbGuard 1.3 &nbsp;·&nbsp; {n:02d} / {TONG}</span></div>
<h1>{tieu_de}</h1>{sb}
<div class="body">{noi_dung}</div>{ft(phan)}</section>'''


S = []

# =============== 1. BÌA ===============
S.append(f'''<section class="s dark" style="padding:0">
<div style="position:absolute;left:110px;top:90px;display:flex;align-items:center;gap:22px">
  <div style="background:#fff;border-radius:50%;padding:6px;display:flex"><img src="{img('logo-sgu.png')}" style="height:76px"></div>
  <div style="font-size:23px;line-height:1.45"><b style="color:#fff">Trường Đại học Sài Gòn</b><br><span style="color:#9fb0c8">Khoa Công nghệ Thông tin · Seminar chuyên đề</span></div>
</div>
<div style="position:absolute;left:110px;top:300px;width:900px">
  <span class="tag" style="background:rgba(96,165,250,.15);color:#93c5fd;font-size:22px">{ic("shieldok", 26)} UsbGuard 1.3</span>
  <div style="font-size:74px;font-weight:800;line-height:1.08;letter-spacing:-2px;margin-top:30px;color:#fff">Ngăn cắm USB trên Windows bằng <span style="background:linear-gradient(90deg,#60a5fa,#22d3ee);-webkit-background-clip:text;color:transparent">dịch vụ không tắt được</span></div>
  <div style="font-size:28px;color:#a9b7cc;margin-top:34px;line-height:1.5">Cắm USB lạ: ổ đĩa không hiện, không chép được dữ liệu.<br>Chuột, bàn phím vẫn dùng bình thường.</div>
</div>
<div style="position:absolute;left:110px;bottom:96px;display:flex;gap:56px;font-size:24px;line-height:1.5">
  <div><span style="color:#7d8ea8;font-size:19px;letter-spacing:1px">SINH VIÊN THỰC HIỆN</span><br><b style="color:#fff">Phạm Văn Hưng</b> · MSSV 3120410225</div>
  <div><span style="color:#7d8ea8;font-size:19px;letter-spacing:1px">THỜI GIAN</span><br><b style="color:#fff">Tháng 12 năm 2026</b></div>
</div>
<div style="position:absolute;right:70px;top:230px;width:820px;height:640px">
  <div style="position:absolute;inset:-80px;border-radius:50%;background:radial-gradient(circle,rgba(59,130,246,.45),rgba(59,130,246,0) 62%)"></div>
  <img class="shot" src="{img(_ANH / 'gui.png')}" style="position:absolute;left:0;top:0;width:820px;border-radius:12px;box-shadow:0 50px 100px rgba(0,0,0,.55),0 0 0 1px rgba(255,255,255,.12)">
  <div style="position:absolute;left:-70px;bottom:-30px;background:#fff;color:var(--ink);border-radius:18px;padding:18px 24px;display:flex;gap:16px;align-items:center;box-shadow:0 20px 50px rgba(0,0,0,.4)">{chip("shieldok", "var(--green)", "var(--green2)", 56, 30)}<div><b style="font-size:22px">Dịch vụ đang chạy</b><br><span style="font-size:18px;color:var(--muted)">Không tắt được · tự chạy lại</span></div></div>
</div>
</section>''')

# =============== 2. VẤN ĐỀ ===============
def the_van_de(icon, mau, nen, tieu, noi):
    return f'''<div class="card" style="display:flex;flex-direction:column;gap:26px">{chip(icon, mau, nen)}
<div class="t">{tieu}</div><div class="p">{noi}</div></div>'''

S.append(trang(2, 0, "1 chiếc USB, vài phút, và <em>dữ liệu đã ra khỏi công ty</em>", f'''
<div class="grid" style="grid-template-columns:repeat(3,1fr);min-height:420px">
 {the_van_de("leak", "var(--red)", "var(--red2)", "Rò rỉ dữ liệu", "USB nhỏ, chép hàng chục GB tài liệu nội bộ trong vài phút, không để lại dấu vết trên mạng.")}
 {the_van_de("bug", "var(--amber)", "var(--amber2)", "Đưa mã độc vào", "USB đưa mã độc vượt qua cả mạng tách biệt Internet (air-gapped).")}
 {the_van_de("zap", "var(--violet)", "var(--violet2)", "Bài học Stuxnet", "Năm 2010, sâu Stuxnet theo USB vào nhà máy Natanz, phá hỏng máy ly tâm.")}
</div>
<div style="margin-top:36px;border-radius:22px;padding:36px 44px;background:linear-gradient(100deg,#0a1628,#16305a);color:#fff;display:flex;align-items:center;gap:36px">
 {chip("monitor", "#93c5fd", "rgba(96,165,250,.16)", 84, 44)}
 <div><div style="font-size:31px;font-weight:700">Windows Home / Pro không có công cụ chặn USB đi kèm</div>
 <div style="font-size:24px;color:#a9b7cc;margin-top:8px">GPO, Intune chỉ tiện trên bản Enterprise và cần máy chủ quản lý. Cần 1 phần mềm tự chạy trên từng máy, người dùng không tự tắt được.</div></div>
</div>'''))

# =============== 3. MỤC TIÊU ===============
def muc_tieu(so, dv, icon, mau, nen, tieu, noi):
    return f'''<div class="card" style="display:flex;gap:34px;align-items:flex-start">{chip(icon, mau, nen, 84, 44)}
<div style="flex:1"><div style="display:flex;align-items:baseline;gap:14px"><span class="big" style="font-size:70px;color:{mau}">{so}</span><span style="font-size:25px;color:var(--muted);font-weight:600">{dv}</span></div>
<div class="t" style="margin-top:16px">{tieu}</div><div class="p" style="margin-top:8px">{noi}</div></div></div>'''

S.append(trang(3, 0, "4 mục tiêu, <em>mỗi mục đo được</em> bằng kiểm thử", f'''
<div class="grid" style="grid-template-columns:1fr 1fr;flex:1;grid-auto-rows:1fr">
 {muc_tieu("≤ 2", "giây", "ban", "var(--red)", "var(--red2)", "Chặn ngay khi cắm", "Ổ USB, ổ cứng di động, đầu đọc thẻ không hiện trong This PC.")}
 {muc_tieu("0", "gián đoạn", "mouse", "var(--green)", "var(--green2)", "Không đụng chuột, bàn phím", "Chỉ chặn thiết bị lưu trữ (lớp USB 08).")}
 {muc_tieu("1052", "· 5", "shield", "var(--blue)", "var(--blue2)", "Không tắt được", "Admin dừng nhận lỗi 1052, người dùng thường lỗi 5; bị kill thì tự chạy lại.")}
 {muc_tieu("3", "chế độ", "key", "var(--violet)", "var(--violet2)", "Quản trị có mật khẩu", "Chặn tất cả, chỉ cho phép danh sách, tạm dừng có hạn giờ.")}
</div>'''))

# =============== 4. KIẾN TRÚC 3 TẦNG ===============
def tang(so, ten, dong, mau, nen, icon):
    return f'''<div class="card" style="flex:1;padding:34px;border-top:8px solid {mau}">
<div style="display:flex;align-items:center;gap:16px">{chip(icon, mau, nen, 64, 34)}<div style="font-size:21px;font-weight:700;color:{mau};letter-spacing:1px">TẦNG {so}</div></div>
<div class="t" style="margin-top:20px;font-size:29px">{ten}</div>
<div class="p" style="margin-top:10px;font-size:23px">{dong}</div></div>'''

mui = f'<div style="display:flex;align-items:center;color:#9aa8bb">{ic("zap", 0)}<svg width="46" height="30" viewBox="0 0 46 30"><path d="M2 15h34M28 6l10 9-10 9" fill="none" stroke="#9aa8bb" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg></div>'
S.append(trang(4, 1, "3 lớp chặn nối tiếp: <em>lọt lớp này còn lớp sau</em>", f'''
<div style="display:flex;align-items:stretch;gap:14px;min-height:440px">
 <div style="width:170px;border-radius:22px;background:var(--navy);color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px">{ic("usb", 64, "#fff", 1.8)}<b style="font-size:24px">USB cắm vào</b></div>
 {mui}{tang(3, "Cấm cài thiết bị", "Cấm cài mọi thiết bị lớp lưu trữ (08). Chuột, phím thuộc lớp khác nên không bị ảnh hưởng.", "var(--violet)", "var(--violet2)", "box")}
 {mui}{tang(1, "Tắt driver", "USBSTOR, UASPStor đặt Start = 4: Windows không nạp driver ổ USB.", "var(--blue)", "var(--blue2)", "cpu")}
 {mui}{tang(2, "Chính sách", "Removable Storage Deny_All = 1: cấm đọc, ghi, chạy.", "var(--cyan)", "var(--cyan2)", "lock")}
 {mui}
 <div style="width:220px;border-radius:22px;background:var(--red2);color:var(--red);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:14px;text-align:center;padding:20px">{ic("ban", 60, "var(--red)")}<b style="font-size:25px">Không có ổ đĩa trong This PC</b></div>
</div>
<div style="margin-top:34px;border-radius:22px;padding:30px 40px;background:var(--navy);color:#fff;display:flex;align-items:center;gap:32px">
 {chip("refresh", "#67e8f9", "rgba(34,211,238,.14)", 76, 40)}
 <div style="flex:1"><div style="font-size:29px;font-weight:700">Dịch vụ UsbGuard canh liên tục dưới quyền SYSTEM</div>
 <div style="font-size:23px;color:#a9b7cc;margin-top:6px">USB lọt qua thì gỡ ngay (ổ đang mở tệp thì buộc tháo). Ai sửa Registry để mở lại, dịch vụ đặt lại sau {giay(K22['tu_sua_ms'])} (Server 2022).</div></div>
 <div style="text-align:right;font-size:21px;color:#a9b7cc;line-height:1.5"><b style="font-size:40px;color:#fff">{SO_TEP}</b> tệp C#<br><b style="color:#fff">{vn(SO_DONG)}</b> dòng · .NET 4.8</div>
</div>'''))

# =============== 5. 3 CHẾ ĐỘ ===============
def che_do(icon, mau, nen, ten, khi, mo):
    return f'''<div class="card" style="flex:1;padding:0;overflow:hidden">
<div style="background:{mau};color:#fff;padding:40px;display:flex;align-items:center;gap:22px">{ic(icon, 54, "#fff")}<div style="font-size:38px;font-weight:800">{ten}</div></div>
<div style="padding:40px 40px 48px"><span class="tag" style="background:{nen};color:{mau};font-size:22px">{khi}</span><div class="p" style="margin-top:26px;color:var(--ink);font-size:29px">{mo}</div></div></div>'''

S.append(trang(5, 1, "3 chế độ, <em>nhìn màu là biết</em> máy đang ở đâu", f'''
<div style="display:flex;gap:34px">
 {che_do("ban", "var(--red)", "var(--red2)", "Chặn tất cả", "Mặc định sau khi cài", "Mọi USB lưu trữ cắm vào đều bị chặn. Bật đủ 3 tầng.")}
 {che_do("list", "var(--green)", "var(--green2)", "Danh sách cho phép", "Có ít nhất 1 USB được phép", "Chỉ USB đúng số serial trong danh sách dùng được, USB khác vẫn bị gỡ.")}
 {che_do("pause", "var(--amber)", "var(--amber2)", "Tạm dừng", "1 đến 1.440 phút", "Mở mọi USB để chép dữ liệu. Hết giờ tự quay về chế độ cũ.")}
</div>
<div class="card" style="margin-top:34px;display:flex;align-items:center;gap:28px;padding:30px 40px">
 {chip("key", "var(--blue)", "var(--blue2)", 64, 34)}
 <div class="p" style="color:var(--ink);font-size:26px">Đổi chế độ nào cũng cần <b>mật khẩu quản trị</b>. Không phải khởi động lại dịch vụ hay máy. Hết giờ tạm dừng, máy tự quay về chế độ trước đó.</div>
</div>'''))

# =============== 6. KHÔNG TẮT ĐƯỢC ===============
def thu(icon, mau, nen, cach, kq_):
    return f'''<div class="card" style="display:flex;gap:22px;align-items:center;padding:24px 30px">{chip(icon, mau, nen, 60, 30)}
<div><div style="font-size:24px;font-weight:700">{cach}</div><div style="font-size:22px;color:var(--muted);margin-top:4px">{kq_}</div></div></div>'''

S.append(trang(6, 1, "Thử tắt UsbGuard: <em>bị chặn hoặc tự chạy lại</em>", f'''
<div style="display:flex;gap:40px;height:100%">
 <div class="term" style="flex:1.25;font-size:21px;line-height:1.55">
<div class="bar"><b style="background:#ff5f57"></b><b style="background:#febc2e"></b><b style="background:#28c840"></b></div>
<div><span class="c"># Administrator</span></div>
<div><span class="pr">PS&gt;</span> sc stop UsbGuard</div>
<div class="r">[SC] ControlService FAILED 1052</div>
<div><span class="c"># Người dùng thường</span></div>
<div><span class="pr">PS&gt;</span> sc stop | sc config | sc delete</div>
<div class="r">[SC] OpenService FAILED 5: Access is denied</div>
<div><span class="c"># Administrator ép tắt tiến trình</span></div>
<div><span class="pr">PS&gt;</span> taskkill /F /IM UsbGuard.exe</div>
<div class="y">Windows chạy lại dịch vụ sau {giay(K22['chay_lai_ms'])}</div>
<div><span class="c"># Đổi dịch vụ sang Disabled</span></div>
<div><span class="pr">PS&gt;</span> sc config UsbGuard start= disabled</div>
<div class="r">[SC] ChangeServiceConfig FAILED 5</div>
<div><span class="c"># Cách duy nhất</span></div>
<div><span class="pr">PS&gt;</span> UsbGuard.exe uninstall <span class="g">[đúng mật khẩu]</span></div>
 </div>
 <div style="flex:1;display:flex;flex-direction:column;gap:22px">
  {thu("x", "var(--red)", "var(--red2)", "CanStop = false", "SCM từ chối mọi lệnh dừng, kể cả Admin")}
  {thu("lock", "var(--blue)", "var(--blue2)", "Phân quyền dịch vụ (DACL)", "Người dùng thường không dừng, đổi, xoá được")}
  {thu("refresh", "var(--amber)", "var(--amber2)", "Tự chạy lại khi bị kill", f"{giay(K22['chay_lai_ms'])} (2022) · {giay(K25['chay_lai_ms'])} (2025)")}
  {thu("key", "var(--green)", "var(--green2)", "Gỡ bằng mật khẩu", "Phần mềm quản lý công khai, không phải rootkit")}
 </div>
</div>'''))

# =============== 7. BẢN 1.3: BẢO VỆ CẤU HÌNH ===============
tc44_22, tc44_25 = ms(K22, "TC44"), ms(K25, "TC44")
def lop(so, icon, ten, noi, mau):
    return f'''<div style="display:flex;gap:24px;align-items:center;padding:24px 28px;border-radius:20px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.1)">
<div style="width:64px;height:64px;border-radius:18px;background:{mau};display:flex;align-items:center;justify-content:center;flex:none">{ic(icon, 34, "#fff")}</div>
<div><div style="font-size:26px;font-weight:700;color:#fff"><span style="color:#7d8ea8;font-weight:600;margin-right:10px">0{so}</span>{ten}</div><div style="font-size:21px;color:#a9b7cc;margin-top:4px">{noi}</div></div></div>'''

S.append(trang(7, 1, "Bản 1.3: Admin <em>không sửa được cấu hình</em> trong Registry", f'''
<div style="display:flex;gap:44px;height:100%">
 <div style="flex:1;display:flex;flex-direction:column;gap:18px">
  {lop(1, "lock", "Mã hoá DPAPI dưới SYSTEM", "Mật khẩu, whitelist, hạn tạm dừng gộp 1 khối Config; chỉ SYSTEM giải mã", "#2563eb")}
  {lop(2, "shield", "Khoá chỉ SYSTEM ghi", "Administrators chỉ đọc: reg add, reg delete, Set-Acl đều bị từ chối", "#7c3aed")}
  {lop(3, "plug", "Lệnh qua named pipe", "Giao diện, dòng lệnh gửi lệnh; dịch vụ tự kiểm mật khẩu rồi mới ghi", "#0891b2")}
  {lop(4, "refresh", "Tự ghi lại khi bị đụng", "Ai chiếm quyền rồi ghi đè hay xoá: dịch vụ ghi lại bản đúng", "#16a34a")}
 </div>
 <div style="width:620px;display:flex;flex-direction:column;gap:22px">
  <div style="border-radius:22px;padding:30px 34px;background:rgba(229,72,77,.12);border:1px solid rgba(229,72,77,.35)">
   <span class="tag" style="background:rgba(229,72,77,.2);color:#ff8a8d">{ic("alert", 22)} Lỗi ở bản 1.2.1</span>
   <div style="font-size:24px;color:#f3d0d1;margin-top:16px;line-height:1.45">Admin mở regedit, sửa mã băm mật khẩu và whitelist: tự đặt mật khẩu mới, tự cho phép USB của mình.</div>
  </div>
  <div style="border-radius:22px;padding:30px 34px;background:rgba(22,163,74,.12);border:1px solid rgba(22,163,74,.35);flex:1">
   <span class="tag" style="background:rgba(22,163,74,.22);color:#6ee7a0">{ic("shieldok", 22)} Kiểm chứng TC41 đến TC47</span>
   <div style="font-size:25px;color:#cfeedd;margin-top:22px;line-height:1.75">{ca(K22, "TC42")["chi_tiet"].split(" (")[0]} sửa, xoá bằng regedit<br>Ghi đè khối giả: dọn sau {giay(tc44_22)} (2022)<br>Mật khẩu giả không gỡ, không tạm dừng được<br>Đạt trên Server 2022 và 2025</div>
  </div>
 </div>
</div>''', dark=True))

# =============== 8. MẬT KHẨU ===============
khoa = [(5, 30), (6, 60), (7, 120), (8, 240), (9, 480), (10, 960), (11, 1920), (12, 3600)]
bars = ""
for i, (lan, s) in enumerate(khoa):
    h = 40 + int(300 * (s / 3600) ** 0.5)
    x = i * 92
    nhan = f"{s} giây" if s < 60 else (f"{s // 60} phút" if s < 3600 else "1 giờ")
    bars += f'<rect x="{x}" y="{380 - h}" width="64" height="{h}" rx="10" fill="url(#{"gr" if s == 3600 else "gb"})"/>'
    bars += f'<text x="{x + 32}" y="{368 - h}" font-size="19" font-weight="600" text-anchor="middle" fill="#0f1b2d">{nhan}</text>'
    bars += f'<text x="{x + 32}" y="414" font-size="20" text-anchor="middle" fill="#5b6778">{lan}</text>'
def dong_mk(icon, ten, noi):
    return f'''<div style="display:flex;gap:22px;align-items:center;padding:24px 0;border-top:1px solid var(--line)">{chip(icon, "var(--blue)", "var(--blue2)", 64, 32)}
<div><div style="font-size:28px;font-weight:700">{ten}</div><div style="font-size:23px;color:var(--muted)">{noi}</div></div></div>'''

S.append(trang(8, 1, "Mật khẩu: <em>khó dò offline, khó đoán online</em>", f'''
<div style="display:flex;gap:40px;height:100%">
 <div class="card" style="flex:1;padding:40px 44px;display:flex;flex-direction:column;justify-content:space-around">
  <div style="display:flex;align-items:baseline;gap:14px;padding-bottom:14px"><span class="big" style="font-size:72px;color:var(--blue)">{vn(600000)}</span><span style="font-size:24px;color:var(--muted);font-weight:600">vòng PBKDF2-SHA256</span></div>
  {dong_mk("key", "Muối ngẫu nhiên 16 byte", "Cùng mật khẩu, mỗi máy ra mã băm khác nhau")}
  {dong_mk("clock", "So sánh thời gian hằng", "Không lộ mật khẩu qua thời gian phản hồi")}
  {dong_mk("refresh", "Mã băm SHA1 cũ tự nâng cấp", "Ở lần nhập đúng kế tiếp")}
 </div>
 <div class="card" style="flex:1.05;padding:34px 40px">
  <div style="font-size:26px;font-weight:700">Thời gian khoá sau mỗi lần nhập sai</div>
  <svg width="760" height="440" viewBox="-6 0 760 440" font-family="Be Vietnam Pro" style="margin-top:18px">
   <defs><linearGradient id="gb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b82f6"/><stop offset="1" stop-color="#1d4ed8"/></linearGradient>
   <linearGradient id="gr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f87171"/><stop offset="1" stop-color="#dc2626"/></linearGradient></defs>{bars}
   <text x="360" y="438" font-size="19" text-anchor="middle" fill="#5b6778">Lần nhập sai liên tiếp</text></svg>
  <div class="p" style="font-size:21px">Dịch vụ tự đếm, dùng chung cho giao diện, dòng lệnh và trình gỡ.</div>
 </div>
</div>'''))

# =============== 9. GỠ CÀI ĐẶT ===============
buoc = [("user", "Xác thực", "Quyền Admin (UAC), gửi mật khẩu qua named pipe"),
        ("shieldok", "Dịch vụ kiểm", "Đúng mật khẩu: trả quyền khoá cấu hình, tự dừng"),
        ("clock", "Chờ", "Tối đa 20 giây tới khi STOPPED"),
        ("usb", "Trả lại", "USBSTOR Start = 3, xoá Deny_All, bật lại USB bị chặn"),
        ("trash", "Dọn", "Xoá khoá Registry và thư mục cài")]
o = ""
for i, (icn, t, m) in enumerate(buoc):
    mau = "var(--green)" if i == 4 else "var(--blue)"
    o += f'''<div style="flex:1;position:relative;display:flex;flex-direction:column;align-items:center;text-align:center">
<div style="width:150px;height:150px;border-radius:50%;background:#fff;box-shadow:0 12px 30px rgba(15,27,45,.12);display:flex;align-items:center;justify-content:center;color:{mau};position:relative;z-index:2;border:5px solid {mau}">{ic(icn, 64)}</div>
<div style="margin-top:22px;font-size:20px;font-weight:700;color:{mau};letter-spacing:1px">BƯỚC {i + 1}</div>
<div class="t" style="margin-top:6px">{t}</div><div class="p" style="margin-top:12px;font-size:24px;padding:0 18px">{m}</div></div>'''
S.append(trang(9, 1, "Gỡ cài đặt: <em>5 bước</em>, máy trở về như chưa cài", f'''
<div style="position:relative;display:flex">
 <div style="position:absolute;left:10%;right:10%;top:73px;height:6px;border-radius:3px;background:linear-gradient(90deg,var(--blue),var(--green))"></div>{o}
</div>
<div class="card" style="margin-top:80px;display:flex;gap:26px;align-items:center;padding:30px 40px">
 {chip("check", "var(--green)", "var(--green2)", 56, 30)}
 <div class="p" style="color:var(--ink)">Chỉ xoá đúng mục do UsbGuard tạo, không đụng chính sách USB quản trị viên đặt từ trước. Gỡ xong sau <b>{giay(K22['go_ms'])}</b> (Server 2022).</div>
</div>'''))

# =============== 10. GIAO DIỆN ===============
def chu_thich(icon, mau, nen, ten, noi):
    return f'''<div style="display:flex;gap:20px;align-items:flex-start">{chip(icon, mau, nen, 58, 30)}
<div><div style="font-size:25px;font-weight:700">{ten}</div><div style="font-size:22px;color:var(--muted);margin-top:4px;line-height:1.45">{noi}</div></div></div>'''

S.append(trang(10, 2, "Giao diện quản lý: <em>1 cửa sổ, đủ mọi việc</em>", f'''
<div style="display:flex;gap:56px;height:100%;align-items:center">
 <div style="width:1080px;flex:none;position:relative;height:100%">
  <div style="position:absolute;inset:-20px;border-radius:30px;background:linear-gradient(135deg,#dbe7ff,#d9f5fb)"></div>
  <img class="shot" src="{img(_ANH / 'gui.png')}" style="position:absolute;left:60px;top:10px;width:920px">
 </div>
 <div style="flex:1;display:flex;flex-direction:column;gap:34px">
  {chu_thich("monitor", "var(--green)", "var(--green2)", "Thanh màu theo chế độ", "Đỏ chặn tất cả, xanh danh sách cho phép, vàng tạm dừng")}
  {chu_thich("usb", "var(--blue)", "var(--blue2)", "Cho phép 1 USB bằng 1 nút", "Chọn USB đang cắm, không cần rút ra cắm lại")}
  {chu_thich("list", "var(--violet)", "var(--violet2)", "3 tab", "USB đang cắm, danh sách cho phép, nhật ký")}
  {chu_thich("key", "var(--amber)", "var(--amber2)", "Mọi thao tác hỏi mật khẩu", "Dịch vụ kiểm, sai 5 lần thì khoá")}
 </div>
</div>'''))

# =============== 11. CẮM USB LẠ ===============
S.append(trang(11, 2, "Cắm USB lạ: <em>1 thông báo</em>, ổ không hiện", f'''
<div style="display:flex;gap:56px;height:100%;align-items:center">
 <div style="flex:1.5;position:relative;height:100%">
  <div style="position:absolute;inset:-20px;border-radius:30px;background:linear-gradient(135deg,#ffe3e3,#fff1db)"></div>
  <img class="shot" src="{img(HERE / '_anh' / 'e10-cat.png')}" style="position:absolute;left:40px;top:30px;width:980px">
 </div>
 <div style="flex:1;display:flex;flex-direction:column;gap:34px">
  {chu_thich("alert", "var(--red)", "var(--red2)", "Thông báo tiếng Việt", "Ghi đúng tên thiết bị và cách xin cấp quyền")}
  {chu_thich("ban", "var(--red)", "var(--red2)", "Không có ổ trong This PC", "Không đọc, không ghi, không chạy được tệp")}
  {chu_thich("check", "var(--green)", "var(--green2)", "USB được phép vẫn dùng", "Ảnh từ ca E10: máy đã cho phép 1 USB, cắm USB khác thì bị chặn")}
 </div>
</div>'''))

# =============== 12. BỘ CÀI ===============
_bc = [("box", "Chọn thư mục", "Mặc định Program Files"), ("key", "Đặt mật khẩu", "Nhập 2 lần, ít nhất 8 ký tự"),
       ("shieldok", "Cài dịch vụ", "Chạy ngay, chặn USB từ lúc này"), ("check", "Xong", "Lối tắt Start Menu, Desktop")]
bc = "".join(f'''<div style="display:flex;gap:20px;align-items:center">
<div style="width:58px;height:58px;border-radius:50%;background:var(--blue);color:#fff;display:flex;align-items:center;justify-content:center;font-size:24px;font-weight:800;flex:none">{i + 1}</div>
<div><div style="font-size:26px;font-weight:700">{a}</div><div style="font-size:22px;color:var(--muted)">{b}</div></div></div>''' for i, (_, a, b) in enumerate(_bc))
S.append(trang(12, 2, "Bộ cài setup.exe: <em>cài như phần mềm bình thường</em>", f'''
<div style="display:flex;gap:56px;height:100%;align-items:center">
 <div style="flex:1;display:flex;flex-direction:column;gap:32px">{bc}
  <div class="term" style="font-size:21px;padding:22px 28px;margin-top:6px"><div><span class="c"># Cài hàng loạt cho bộ phận IT</span></div><div><span class="pr">&gt;</span> UsbGuard-Setup-1.3.0.exe /VERYSILENT /ADMINPW=...</div></div>
 </div>
 <div style="flex:1.25;position:relative;height:100%">
  <div style="position:absolute;inset:-20px;border-radius:30px;background:linear-gradient(135deg,#dbe7ff,#efe7ff)"></div>
  <img class="shot" src="{img(_ANH / 'setup.png')}" style="position:absolute;left:40px;top:30px;width:860px">
 </div>
</div>'''))

# =============== 13. KIỂM THỬ TỔNG ===============
def cap(so, ten, noi, moi, icon, mau):
    return f'''<div style="border-radius:24px;padding:36px 34px;background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.1);display:flex;flex-direction:column">
<div style="display:flex;justify-content:space-between;align-items:center"><div style="width:62px;height:62px;border-radius:18px;background:{mau};display:flex;align-items:center;justify-content:center">{ic(icon, 32, "#fff")}</div>
<span class="tag" style="background:rgba(22,163,74,.2);color:#6ee7a0">{ic("check", 20)} Đạt</span></div>
<div class="big" style="font-size:108px;color:#fff;margin-top:auto;padding-top:40px;white-space:nowrap">{so}</div>
<div style="font-size:30px;font-weight:700;color:#fff;margin-top:14px">{ten}</div>
<div style="font-size:23px;color:#a9b7cc;margin-top:10px;line-height:1.45;height:100px">{noi}</div>
<div style="font-size:19px;color:#7d8ea8;margin-top:18px;padding-top:16px;border-top:1px solid rgba(255,255,255,.1)">{moi}</div></div>'''

S.append(trang(13, 3, "Kiểm thử 4 cấp, <em>tất cả đều đạt</em>", f'''
<div class="grid" style="grid-template-columns:repeat(4,1fr);gap:28px;min-height:560px">
 {cap(f"{U22['dat']}/{U22['tong']}", "Unit test", "Băm mật khẩu, khoá chống dò, so khớp danh sách", "Server 2022 · 2025", "cpu", "#2563eb")}
 {cap(f"{K22['dat']}/{K22['tong']}", "Tích hợp", "Cài thật, thử tắt, sửa Registry, đo RAM, CPU, gỡ cài", "Server 2022 · 2025", "server", "#7c3aed")}
 {cap(f"{W10['dat']}/{W10['tong']}", "Cắm USB thật", "Cài bằng setup.exe, cắm và rút USB vào máy ảo", "Windows 10 · 11", "usb", "#0891b2")}
 {cap("7/7", "Máy thật", "Thành viên nhóm thử với USB vật lý", "Bản 1.1.0", "monitor", "#16a34a")}
</div>
<div style="margin-top:30px;font-size:22px;color:#7d8ea8;display:flex;align-items:center;gap:14px">{ic("git", 26, "#7d8ea8")} Chạy tự động trên GitHub Actions; số liệu trong slide đọc thẳng từ tệp kết quả của lần chạy cuối.</div>''', dark=True))

# =============== 14. TÍCH HỢP SERVER ===============
def o_so(so, dv, mo, icon, mau, nen):
    return f'''<div class="card" style="padding:32px 34px">{chip(icon, mau, nen, 58, 30)}
<div style="margin-top:22px"><span class="big" style="font-size:66px">{so}</span> <span style="font-size:24px;color:var(--muted);font-weight:600">{dv}</span></div>
<div class="p" style="font-size:21px;margin-top:6px">{mo}</div></div>'''

S.append(trang(14, 3, f"Windows Server 2022, 2025: <em>{K22['dat']}/{K22['tong']} ca đạt</em>", f'''
<div class="grid" style="grid-template-columns:repeat(4,1fr);gap:28px">
 {o_so(f"{K22['dat']}/{K22['tong']}", "ca", "Đạt trên cả 2 bản Windows Server", "check", "var(--green)", "var(--green2)")}
 {o_so("1052", "mã lỗi", "Admin gửi sc stop, dịch vụ vẫn chạy", "shield", "var(--blue)", "var(--blue2)")}
 {o_so(vn(max(K22['ram_max_mb'], K25['ram_max_mb'])), "MB RAM", "Cao nhất (yêu cầu dưới 50 MB)", "db", "var(--violet)", "var(--violet2)")}
 {o_so(vn(max(K22['cpu_pct'], K25['cpu_pct']), 2), "% CPU", "Trung bình (yêu cầu dưới 1%)", "cpu", "var(--cyan)", "var(--cyan2)")}
</div>
<div class="tbl" style="margin-top:30px">
<table>
<tr><th>Đo trong kiểm thử tích hợp</th><th style="width:300px">Server 2022</th><th style="width:300px">Server 2025</th></tr>
<tr><td>Bị taskkill, dịch vụ chạy lại sau</td><td><b>{giay(K22['chay_lai_ms'])}</b></td><td><b>{giay(K25['chay_lai_ms'])}</b></td></tr>
<tr><td>Sửa Registry chặn USB, tự đặt lại sau</td><td><b>{giay(K22['tu_sua_ms'])}</b></td><td><b>{giay(K25['tu_sua_ms'])}</b></td></tr>
<tr><td>Ghi đè cấu hình giả (TC44), dọn sau</td><td><b>{giay(tc44_22)}</b></td><td><b>{giay(tc44_25)}</b></td></tr>
</table></div>'''))

# =============== 15. CẮM USB THẬT ===============
chon = [("E03", "Chặn tất cả: cắm USB không có ổ, không ghi được"),
        ("E05", "Chuột, bàn phím vẫn chạy"),
        ("E06", "Tạm dừng: USB đang cắm dùng được ngay"),
        ("E10", "Danh sách cho phép: USB lạ bị gỡ, USB được phép dùng được"),
        ("E14", "Kill dịch vụ khi đang cắm: chạy lại, USB vẫn bị chặn"),
        ("E16", "Gỡ đúng mật khẩu: USB dùng lại được"),
        ("E19", "USB đã bị Windows tháo: cho phép là tự hiện lại")]
def dau(d, m):
    return f'<span class="yes">{ic("check", 26, sw=3)}</span>' if d["theo_ma"][m]["dat"] else ic("x", 30, "var(--red)")
rows = "".join(f'<tr><td class="num" style="width:110px;padding:13px 22px">{m}</td><td style="padding:13px 22px">{t}</td><td style="text-align:center">{dau(W10, m)}</td><td style="text-align:center">{dau(W11, m)}</td></tr>' for m, t in chon)
S.append(trang(15, 3, f"Cắm USB thật: <em>{W10['dat']}/{W10['tong']} ca</em> trên Windows 10 và 11", f'''
<div class="tbl" style="padding-top:22px">
<table class="gon"><tr><th>Ca</th><th>Kịch bản (7 trong {W10['tong']} ca)</th><th style="width:190px;text-align:center">Windows 10</th><th style="width:190px;text-align:center">Windows 11</th></tr>{rows}</table></div>
<div style="margin-top:22px;font-size:21px;color:var(--muted);display:flex;gap:12px;align-items:center">{ic("monitor", 24)} Máy ảo QEMU, USB cắm nóng bằng lệnh device_add, cài bằng đúng setup.exe gửi người dùng.</div>'''))

# =============== 16. 3 LỖI CHỈ LỘ KHI CẮM THẬT ===============
loi = [("USB đang mở tệp", "Windows từ chối tháo khi bật lại chặn", "Khoá và tháo ổ trước rồi mới eject"),
       ("pnputil trả mã 3010", "Thiết bị tắt vĩnh viễn, cho phép lại không lên", "Ghi nhận 3010, bỏ chặn thì bật lại thiết bị"),
       ("Cắm lần đầu lúc đang chặn", "Windows ghi “cài thất bại”, cho phép xong vẫn không có ổ", "Xoá nút thiết bị rồi quét lại")]
def the_loi(i, a, b, c):
    return f'''<div class="card" style="padding:0;overflow:hidden;display:flex;flex-direction:column">
<div style="padding:36px 34px 30px;display:flex;gap:18px;align-items:center">{chip("bug", "var(--amber)", "var(--amber2)", 64, 34)}<div class="t" style="font-size:31px">{a}</div></div>
<div style="padding:30px 34px;background:var(--red2);display:flex;gap:16px;align-items:flex-start;color:#9b2c2f;flex:1">{ic("x", 30, "var(--red)", 3)}<div style="font-size:25px;line-height:1.45">{b}</div></div>
<div style="padding:30px 34px;background:var(--green2);display:flex;gap:16px;align-items:flex-start;color:#14532d;flex:1">{ic("check", 30, "var(--green)", 3)}<div style="font-size:25px;line-height:1.45">{c}</div></div></div>'''

S.append(trang(16, 3, "3 lỗi <em>chỉ lộ ra khi cắm USB thật</em>, đã sửa", "".join([
    '<div class="grid" style="grid-template-columns:repeat(3,1fr);min-height:520px">',
    *[the_loi(i, *x) for i, x in enumerate(loi)], '</div>',
    f'<div style="margin-top:28px;font-size:22px;color:var(--muted);display:flex;gap:12px;align-items:center">{ic("server", 24)} Windows Server trên CI không có USB nên không thấy 3 lỗi này: đây là lý do thêm cấp kiểm thử cắm USB thật.</div>'])))

# =============== 17. HÀNH TRÌNH PHIÊN BẢN ===============
mocs = [("1.1.0", "Thử trên máy thật", "7/7 kịch bản đạt; phát hiện USB bị Windows tháo không tự hiện lại", "var(--blue)", "monitor"),
        ("1.2", "Tự “rút ra cắm lại” cổng", "Nhớ hub, số cổng; cho phép là USB hiện lại (E19, E20)", "var(--cyan)", "usb"),
        ("1.2.1", "Chặn đổi Disabled", "Admin đổi dịch vụ sang Disabled bị từ chối (TC38 đến TC40)", "var(--violet)", "lock"),
        ("1.3", "Khoá cấu hình", "Ân báo sửa được Registry → mã hoá DPAPI, chỉ dịch vụ ghi (TC41 đến TC47)", "var(--green)", "shieldok")]
mc = ""
for i, (v, t, m, mau, icn) in enumerate(mocs):
    mc += f'''<div style="flex:1;display:flex;flex-direction:column;align-items:flex-start;position:relative">
<div style="width:120px;height:120px;border-radius:34px;background:{mau};color:#fff;display:flex;align-items:center;justify-content:center;position:relative;z-index:2;box-shadow:0 14px 30px rgba(15,27,45,.18)">{ic(icn, 58, "#fff")}</div>
<div class="mono" style="margin-top:30px;font-size:40px;font-weight:800;color:{mau}">v{v}</div>
<div class="t" style="margin-top:10px;font-size:32px">{t}</div>
<div class="p" style="margin-top:12px;font-size:25px;padding-right:40px">{m}</div></div>'''
S.append(trang(17, 3, "Góp ý từ người dùng thật → <em>4 lần nâng cấp</em>", f'''
<div style="position:relative;display:flex">
 <div style="position:absolute;left:60px;right:24%;top:58px;height:5px;border-radius:3px;background:linear-gradient(90deg,var(--blue),var(--cyan),var(--violet),var(--green))"></div>{mc}
</div>
<div class="card" style="margin-top:80px;display:flex;gap:26px;align-items:center;padding:30px 40px">
 {chip("refresh", "var(--blue)", "var(--blue2)", 56, 30)}
 <div class="p" style="color:var(--ink)">Mỗi lỗi được <b>tái hiện bằng ca kiểm thử trước</b> (ca không đạt), sửa xong mới đạt. Bản 1.3: unit {U22['dat']}/{U22['tong']}, tích hợp {K22['dat']}/{K22['tong']}, cắm USB {W10['dat']}/{W10['tong']}.</div>
</div>'''))

# =============== 18. ĐÁP ỨNG YÊU CẦU ===============
yc = [("ban", "Chặn USB trong 2 giây", "E03, E10 đạt trên Windows 10, 11"),
      ("mouse", "Không ảnh hưởng chuột, phím", "E05 đạt"),
      ("list", "3 chế độ hoạt động", f"{K22['dat']}/{K22['tong']} ca tích hợp"),
      ("key", "Mật khẩu quản trị", f"{U22['dat']}/{U22['tong']} unit test, TC35 đến TC37"),
      ("shield", "Không tắt được", "Lỗi 1052, lỗi 5, tự chạy lại khi bị kill"),
      ("cpu", "Nhẹ: CPU < 1%, RAM < 50 MB", f"RAM {vn(min(K22['ram_tb_mb'], K25['ram_tb_mb']))} đến {vn(max(K22['ram_max_mb'], K25['ram_max_mb']))} MB, CPU {vn(max(K22['cpu_pct'], K25['cpu_pct']), 2)}%")]
o = "".join(f'''<div class="card" style="display:flex;gap:30px;align-items:center;padding:36px 44px">{chip(icn, "var(--blue)", "var(--blue2)", 84, 44)}
<div style="flex:1"><div style="font-size:32px;font-weight:700">{a}</div><div style="font-size:24px;color:var(--muted);margin-top:8px">{b}</div></div>
<span class="yes" style="width:64px;height:64px">{ic("check", 36, sw=3)}</span></div>''' for icn, a, b in yc)
S.append(trang(18, 4, "<em>6/6 yêu cầu</em> của đề tài đã đáp ứng", f'<div class="grid" style="grid-template-columns:1fr 1fr;gap:30px;flex:1;grid-auto-rows:1fr">{o}</div>'))

# =============== 19. HẠN CHẾ + HƯỚNG PHÁT TRIỂN ===============
def muc(icon, mau, t):
    return f'<div style="display:flex;gap:20px;align-items:flex-start;padding:20px 0">{ic(icon, 34, mau, 2.4)}<div style="font-size:27px;line-height:1.45">{t}</div></div>'
S.append(trang(19, 4, "Còn thiếu gì, và <em>làm tiếp ra sao</em>", f'''
<div style="display:flex;gap:36px;height:100%">
 <div class="card" style="flex:1;border-top:8px solid var(--amber)">
  <div style="display:flex;gap:16px;align-items:center">{chip("alert", "var(--amber)", "var(--amber2)", 60, 32)}<div class="t">Hạn chế</div></div>
  <div style="margin-top:16px">
   {muc("x", "var(--amber)", "Admin chạy lệnh dưới quyền SYSTEM (PsExec), thay tệp exe, Safe Mode vẫn vượt được")}
   {muc("x", "var(--amber)", "Chưa có chữ ký số: SmartScreen còn cảnh báo khi cài")}
   {muc("x", "var(--amber)", "Chưa chặn điện thoại (MTP), ổ CD/DVD, Bluetooth")}
   {muc("x", "var(--amber)", "Mới thử máy thật với ít loại USB")}
  </div>
 </div>
 <div class="card" style="flex:1;border-top:8px solid var(--blue)">
  <div style="display:flex;gap:16px;align-items:center">{chip("zap", "var(--blue)", "var(--blue2)", 60, 32)}<div class="t">Hướng phát triển</div></div>
  <div style="margin-top:16px">
   {muc("check", "var(--blue)", "Driver lọc chế độ nhân: chống cả Admin có quyền SYSTEM")}
   {muc("check", "var(--blue)", "Mua chứng chỉ ký mã cho bộ cài")}
   {muc("check", "var(--blue)", "Máy chủ quản lý tập trung nhiều máy")}
   {muc("check", "var(--blue)", "Xác thực 2 yếu tố cho quản trị viên")}
  </div>
 </div>
</div>'''))

# =============== 20. CẢM ƠN ===============
S.append(f'''<section class="s dark" style="padding:0;align-items:center;justify-content:center;text-align:center">
<div style="position:relative;display:flex;flex-direction:column;align-items:center">
 <div style="width:150px;height:150px;border-radius:44px;background:linear-gradient(135deg,#2563eb,#06b6d4);display:flex;align-items:center;justify-content:center;box-shadow:0 30px 80px rgba(37,99,235,.45)">{ic("shieldok", 84, "#fff", 1.8)}</div>
 <div style="font-size:84px;font-weight:800;letter-spacing:-2px;color:#fff;margin-top:56px">Cảm ơn thầy cô đã lắng nghe</div>
 <div style="font-size:32px;color:#a9b7cc;margin-top:20px">Rất mong nhận được câu hỏi và góp ý để hoàn thiện sản phẩm</div>
 <div style="display:flex;gap:22px;margin-top:64px">
  <span class="tag" style="background:rgba(255,255,255,.08);color:#e8eef7;font-size:24px;padding:12px 26px">{ic("user", 24)} Phạm Văn Hưng · 3120410225</span>
  <span class="tag" style="background:rgba(255,255,255,.08);color:#e8eef7;font-size:24px;padding:12px 26px">{ic("git", 24)} github.com/hungphamwp/usbguard</span>
 </div>
</div>
</section>''')

assert len(S) == TONG, len(S)


def main():
    out = HERE / "SLIDE-UsbGuard.html"
    out.write_text(f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>UsbGuard 1.3</title><style>{CSS}</style></head><body>{"".join(S)}</body></html>', encoding="utf-8")
    pdf = HERE / "SLIDE-UsbGuard.pdf"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                    f"--print-to-pdf={pdf}", out.as_uri()], check=True, capture_output=True)
    tmp = HERE / "_png"
    shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
    subprocess.run(["pdftoppm", "-scale-to", "1920", "-png", str(pdf), str(tmp / "s")], check=True)
    from pptx import Presentation
    from pptx.util import Inches
    prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
    for f in sorted(tmp.glob("s-*.png")):
        sl = prs.slides.add_slide(prs.slide_layouts[6])
        sl.shapes.add_picture(str(f), 0, 0, prs.slide_width, prs.slide_height)
    prs.save(HERE / "SLIDE-UsbGuard.pptx")
    print("Xong:", pdf, len(list(tmp.glob("s-*.png"))), "trang")


if __name__ == "__main__":
    main()
