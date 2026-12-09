#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bản báo cáo ĐẦY ĐỦ (khoảng 100 trang) của UsbGuard.
Giữ nguyên 6 chương của bản nộp 50 trang (tao_bao_cao.py), thêm:
  - Chương 6 mới: Hướng dẫn cài đặt, vận hành và xử lý sự cố (lấy từ release/HUONG-DAN-SU-DUNG.html)
    và ảnh chụp bộ cài thật; chương Kết luận chuyển thành Chương 7.
  - Phụ lục D-K: danh sách đầy đủ ca kiểm thử (tích hợp, cắm USB, unit), kịch bản kiểm thử thủ công,
    ảnh chụp kiểm thử, nhật ký phiên bản (git), toàn bộ mã nguồn src/*.cs.
Mọi số liệu đọc từ tests/ket-qua và git, không gõ tay.
Chạy: python3 report/tao_bao_cao_day_du.py  ->  report/BAO-CAO-UsbGuard-DAY-DU.docx/.pdf
"""
import html
import re
import subprocess
from html.parser import HTMLParser

import tao_bao_cao as T
from tao_bao_cao import para, PROJECT_ROOT, lay_du_lieu

HUONG_DAN = PROJECT_ROOT / "release" / "HUONG-DAN-SU-DUNG.html"
E2E = PROJECT_ROOT / "tests" / "ket-qua" / "e2e-usb"


# ------------------------------------------------------------------------------
# Đọc hướng dẫn HTML thành các khối (h2, p, ul, ol, table, img, note)
# ------------------------------------------------------------------------------
class _DocHuongDan(HTMLParser):
    INLINE = {"b": "**", "strong": "**", "code": "`", "kbd": "`"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self.buf = None          # chữ đang gom
        self.list = None         # ("ul"/"ol", [items])
        self.table = None        # [rows]
        self.row = None
        self.note = None
        self.in_body = False

    def _flush_text(self):
        t = re.sub(r"\s+", " ", "".join(self.buf or [])).strip()
        self.buf = None
        return t

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "body":
            self.in_body = True
        if not self.in_body:
            return
        if tag in ("h1", "h2", "h3", "p", "li", "td", "th"):
            self.buf = []
        elif tag == "div" and a.get("class") in ("canh-bao", "ghi-chu"):
            self.note = a["class"]
            self.buf = []
        elif tag in ("ul", "ol"):
            self.list = (tag, [])
        elif tag == "table":
            self.table = []
        elif tag == "tr":
            self.row = []
        elif tag == "img" and "logo" not in a.get("src", ""):
            self.blocks.append(("img", a.get("src"), a.get("alt", "")))
        elif tag in self.INLINE and self.buf is not None:
            self.buf.append(self.INLINE[tag])
        elif tag == "br" and self.buf is not None:
            self.buf.append(" ")

    def handle_endtag(self, tag):
        if not self.in_body:
            return
        if tag in self.INLINE and self.buf is not None:
            self.buf.append(self.INLINE[tag])
        elif tag in ("h1", "h2", "h3") and self.buf is not None:
            self.blocks.append((tag, self._flush_text()))
        elif tag == "p" and self.buf is not None and self.note is None:
            t = self._flush_text()
            if t:
                self.blocks.append(("p", t))
        elif tag == "li" and self.buf is not None and self.list:
            self.list[1].append(self._flush_text())
        elif tag in ("ul", "ol") and self.list:
            self.blocks.append(self.list)
            self.list = None
        elif tag in ("td", "th") and self.row is not None:
            self.row.append(self._flush_text())
        elif tag == "tr" and self.row is not None:
            self.table.append(self.row)
            self.row = None
        elif tag == "table" and self.table is not None:
            self.blocks.append(("table", self.table))
            self.table = None
        elif tag == "div" and self.note:
            t = self._flush_text()
            self.blocks.append(("note", t))
            self.note = None

    def handle_data(self, data):
        if self.buf is not None:
            self.buf.append(data)


def doc_huong_dan():
    if not HUONG_DAN.exists():
        raise SystemExit(f"[LỖI] Thiếu {HUONG_DAN}")
    p = _DocHuongDan()
    p.feed(HUONG_DAN.read_text(encoding="utf-8"))
    if not any(b[0] == "h2" for b in p.blocks):
        raise SystemExit("[LỖI] Không đọc được mục nào trong hướng dẫn sử dụng")
    return p.blocks


def _sach(t):
    """Bỏ dấu ** / ` lẻ cặp để không vỡ định dạng; "mục 7" của tài liệu hướng dẫn thành "mục 6.7" của báo cáo."""
    t = re.sub(r"\bmục (\d+)\b", r"mục 6.\1", t)
    t = t.replace("** **", " ").replace("****", "")
    if t.count("**") % 2:
        t = t.replace("**", "")
    if t.count("`") % 2:
        t = t.replace("`", "")
    return t


def khoi_ma(code_str, sz=15, font="Courier New"):
    """Khối mã nguồn dài: phông chữ đều Courier New (có sẵn trên Windows, macOS, LibreOffice), nền xám, cho phép ngắt trang."""
    out = []
    lines = code_str.split("\n")
    for i, l in enumerate(lines):
        ppr = (f'<w:spacing w:after="{0 if i < len(lines) - 1 else 160}" w:before="0" w:line="228" w:lineRule="auto"/>'
               '<w:ind w:left="0"/><w:shd w:val="clear" w:fill="F2F4F7"/>')
        r = f'<w:r>{T.rpr(False, False, sz, font)}<w:t xml:space="preserve">{html.escape(l, quote=False) or " "}</w:t></w:r>'
        out.append(T.parse_xml(f'<w:p {T.NS}><w:pPr>{ppr}</w:pPr>{r}</w:p>'))
    return out


# ------------------------------------------------------------------------------
# Lớp dựng bản đầy đủ
# ------------------------------------------------------------------------------
class BaoCaoDayDu(T.BaoCaoUsbGuard):
    def __init__(self, page_map=None):
        super().__init__(page_map)
        self._doi_so_chuong = False
        self._so_bang = 0
        self._so_hinh = 0

    # Kết luận (chương 6 cũ) đổi số thành 7
    def h1(self, text, page_break_before=True):
        if self._doi_so_chuong:
            text = text.replace("CHƯƠNG 6:", "CHƯƠNG 7:")
        super().h1(text, page_break_before)

    def h2(self, text):
        if self._doi_so_chuong:
            text = re.sub(r"^6\.", "7.", text)
        super().h2(text)

    def h3(self, text):
        if self._doi_so_chuong:
            text = re.sub(r"^6\.", "7.", text)
        super().h3(text)

    def b(self, text):
        if text.startswith("**Chương 6:**"):
            super().b("**Chương 6:** Hướng dẫn cài đặt, vận hành và xử lý sự cố cho người dùng và bộ phận IT.")
            text = text.replace("**Chương 6:**", "**Chương 7:**")
        super().b(text)

    def p(self, text):
        super().p(text.replace("cấu trúc thành 6 chương", "cấu trúc thành 7 chương"))

    def tao_chuong_6(self):
        self.tao_chuong_huong_dan()
        self._doi_so_chuong = True
        try:
            super().tao_chuong_6()
        finally:
            self._doi_so_chuong = False

    # ---------------------------- Chương 6 mới ----------------------------
    def _bang(self, tieu_de, rows, chuong="6"):
        self._so_bang += 1
        rows = [[_sach(c) for c in r] for r in rows if any(c.strip() for c in r)]
        head, body = rows[0], rows[1:]
        ten = {"File": "Các tệp trong bản phát hành 1.3", "Màu thanh trên cùng": "Ý nghĩa màu thanh trạng thái trong cửa sổ quản lý",
               "Nút": "Các nút trong cửa sổ quản lý", "Hiện tượng": "Sự cố thường gặp và cách xử lý"}
        tieu_de = next((v for k, v in ten.items() if head[0].startswith(k)), None) or \
            ("Các lệnh dòng lệnh cho bộ phận IT" if head[0].startswith("Lệnh") else tieu_de)
        n = len(head)
        widths = [3000, 6071] if n == 2 else [9071 // n] * n
        self.tbl(f"b{chuong}_{self._so_bang}", f"Bảng {chuong}.{self._so_bang}: {tieu_de}", head, body, widths, sz=22)

    def _hinh(self, path, tieu_de, rong=13.0, chuong="6"):
        self._so_hinh += 1
        self.fig(path, f"Hình {chuong}.{self._so_hinh}: {tieu_de}", width_cm=rong)

    def tao_chuong_huong_dan(self):
        self._so_bang = self._so_hinh = 0
        self.h1("CHƯƠNG 6: HƯỚNG DẪN CÀI ĐẶT, VẬN HÀNH VÀ XỬ LÝ SỰ CỐ")
        self.p("Chương này là tài liệu hướng dẫn đi kèm bản phát hành UsbGuard 1.3, viết cho 2 nhóm người đọc: "
               "người dùng cuối (cài bằng bộ cài `UsbGuard-Setup-1.3.0.exe`, thao tác trên cửa sổ quản lý) và bộ phận IT "
               "(cài hàng loạt bằng dòng lệnh, đọc nhật ký, xử lý sự cố). Nội dung trùng với tệp `HUONG-DAN-SU-DUNG.pdf` "
               "phát hành kèm phần mềm, bổ sung ảnh chụp thật của bộ cài trên Windows 11 Pro.")
        blocks = doc_huong_dan()
        muc = 0
        tieu_de_muc = ""
        for b in blocks:
            loai = b[0]
            if loai == "h1":
                continue
            if loai == "h2":
                muc += 1
                tieu_de_muc = re.sub(r"^\d+\.\s*", "", b[1])
                self.h2(f"6.{muc}. {tieu_de_muc}")
                if "Cài đặt" in tieu_de_muc and "Gỡ" not in tieu_de_muc:
                    self._chen_anh_bo_cai_sau = True
                continue
            if loai == "p":
                self.p(_sach(b[1]))
            elif loai in ("ul", "ol"):
                for i, it in enumerate(b[1], 1):
                    it = _sach(it)
                    if loai == "ol":
                        self.add(para(f"Bước {i}. {it}", first_line=0, ind_left=567, after=80, line=288))
                    else:
                        self.b(it)
                if getattr(self, "_chen_anh_bo_cai_sau", False) and loai == "ol":
                    self._anh_bo_cai()
                    self._chen_anh_bo_cai_sau = False
            elif loai == "table":
                self._bang(tieu_de_muc, b[1])
            elif loai == "note":
                self.add(para(_sach(b[1]), first_line=0, ind_left=567, i=True, after=120))
            elif loai == "img":
                src = PROJECT_ROOT / "release" / b[1]
                if "gui-quan-ly" in b[1]:   # ảnh trong hướng dẫn là bản cũ: dùng ảnh chụp từ lượt kiểm thử cắm USB mới nhất
                    src = T.kq.anh_gui()
                self._hinh(src, b[2] or tieu_de_muc, rong=14.5 if "quan-ly" in b[1] else 10.0)

        muc += 1
        self.h2(f"6.{muc}. Quy trình đề xuất khi triển khai cho một phòng máy")
        for i, t in enumerate([
            "Bộ phận IT chọn 1 mật khẩu quản trị chung, lưu trong kho mật khẩu của đơn vị (không gửi qua tin nhắn).",
            "Cài thử trên 1 máy, cắm thử 1 USB lạ để thấy thông báo chặn, rồi cho phép USB của đơn vị vào danh sách.",
            "Cài hàng loạt bằng lệnh im lặng `UsbGuard-Setup-1.3.0.exe /VERYSILENT /ADMINPW=<mật khẩu>` qua công cụ phân phối phần mềm của đơn vị.",
            "Sau khi cài, kiểm tra từ xa bằng `UsbGuard.exe status` trên từng máy: dịch vụ Running, 3 tầng chặn bật.",
            "Khi cần chép dữ liệu bằng USB, quản trị viên mở cửa sổ quản lý, bấm Tạm dừng có thời hạn hoặc thêm USB đó vào danh sách cho phép.",
            "Khi thu hồi máy hoặc đổi phần mềm, gỡ bằng mật khẩu: USB đang cắm dùng được ngay, không phải khởi động lại.",
        ], 1):
            self.add(para(f"Bước {i}. {t}", first_line=0, ind_left=567, after=80, line=288))

    def _anh_bo_cai(self):
        anh = E2E / "anh-windows-11"
        # Tên tệp ảnh do kịch bản e2e đặt theo thời điểm chụp, không phải theo nội dung: chú thích dưới đây ghi theo nội dung đã xem.
        cap = [("setup-1-dieu-khoan.png", "Bộ cài UsbGuard trên Windows 11 Pro: trang thoả thuận sử dụng"),
               ("e03-thong-bao-chan-usb.png", "Sau khi cài: lối tắt \"UsbGuard - Quản lý chặn USB\" trong Start menu Windows 11"),
               ("tien-trinh-04.png", "Windows 11 Pro: cắm ổ USB lạ, UsbGuard hiện thông báo chặn; ổ USB được phép vẫn nhận bình thường")]
        for f, t in cap:
            if (anh / f).exists():
                self._hinh(anh / f, t, rong=15.0)

    # ------------------------------ Phụ lục ------------------------------
    def tao_phu_luc(self):
        super().tao_phu_luc()
        D = lay_du_lieu()
        t22, t25, w10, w11 = D["t22"], D["t25"], D["w10"], D["w11"]
        self._so_bang = self._so_hinh = 0

        def kq(c):
            return ("Đạt" if c["dat"] else "KHÔNG ĐẠT") + (f": {c['chi_tiet']}" if c.get("chi_tiet") else "")

        self.h2("Phụ lục D: Danh sách đầy đủ ca kiểm thử tích hợp trên Windows Server")
        self.p(f"Kịch bản `tests/integration.ps1` cài dịch vụ thật lên máy ảo GitHub Actions rồi kiểm từng hành vi. "
               f"Kết quả lần chạy cuối: Windows Server 2022 đạt {t22['dat']}/{t22['tong']}, Windows Server 2025 đạt "
               f"{t25['dat']}/{t25['tong']}. Cột kết quả ghi nguyên văn số đo do kịch bản in ra.")
        rows = [[c["id"], c["ten"], kq(c), kq(t25["theo_ma"][c["id"]])] for c in t22["ca"]]
        self.tbl("pl_d", f"Bảng PL.1: {t22['tong']} ca kiểm thử tích hợp và kết quả trên 2 bản Windows Server",
                 ["Mã", "Nội dung kiểm thử", "Server 2022", "Server 2025"], rows, [800, 2900, 2685, 2686], sz=18)

        self.h2("Phụ lục E: Danh sách đầy đủ ca kiểm thử cắm USB trên Windows 10 và Windows 11")
        self.p(f"Kịch bản `tests/e2e/e2e-usb.ps1` chạy trong máy ảo QEMU, cắm nóng ổ USB vào cổng xHCI, cài bằng bộ cài thật. "
               f"Windows 10 Pro đạt {w10['dat']}/{w10['tong']}, Windows 11 Pro đạt {w11['dat']}/{w11['tong']}.")
        rows = [[c["id"], c["ten"], kq(c), kq(w11["theo_ma"][c["id"]])] for c in w10["ca"]]
        self.tbl("pl_e", f"Bảng PL.2: {w10['tong']} ca kiểm thử cắm USB và kết quả trên Windows 10, Windows 11",
                 ["Mã", "Nội dung kiểm thử", "Windows 10 Pro", "Windows 11 Pro"], rows, [700, 3000, 2685, 2686], sz=18)

        self.h2("Phụ lục F: Danh sách ca unit test")
        u22, u25 = D["u22"], D["u25"]
        kq25 = dict(u25["ca"])
        rows = [[str(i), ten, "Đạt" if ok else "KHÔNG ĐẠT", "Đạt" if kq25.get(ten) else "KHÔNG ĐẠT"]
                for i, (ten, ok) in enumerate(sorted(u22["ca"]), 1)]
        self.tbl("pl_f", f"Bảng PL.3: {u22['tong']} ca unit test (xUnit) trên Windows Server 2022 và 2025",
                 ["STT", "Tên ca kiểm thử", "Server 2022", "Server 2025"], rows, [700, 5371, 1500, 1500], sz=20)

        self.h2("Phụ lục G: Kịch bản kiểm thử thủ công trên máy thật")
        md = (PROJECT_ROOT / "tests" / "KICH-BAN-KIEM-THU.md").read_text(encoding="utf-8")
        self.p("Kịch bản dưới đây (tệp `tests/KICH-BAN-KIEM-THU.md`) dùng cho các thành viên nhóm kiểm trên máy Windows "
               "có cổng USB vật lý, bổ sung cho kiểm thử tự động; kết quả thực nghiệm đã trình bày ở Chương 5.")
        for dong in re.findall(r"^- (.+)$", md.split("## Bảng kịch bản")[0], re.M):
            self.b(dong)
        bang = md.split("## Bảng kịch bản kiểm thử chi tiết")[1].split("## ")[0]
        rows = []
        for dong in bang.strip().splitlines():
            if not dong.startswith("|") or set(dong) <= set("|-"):
                continue
            o = [c.strip().replace("<br>", "\n") for c in dong.strip("|").split("|")]
            rows.append(o[:4])
        self.tbl("pl_g", "Bảng PL.4: 7 kịch bản kiểm thử thủ công với USB vật lý",
                 rows[0], rows[1:], [600, 2000, 3800, 2671], sz=18)

        self.h2("Phụ lục H: Ảnh chụp từ kiểm thử tự động")
        self.p("Ảnh do kịch bản kiểm thử tự chụp màn hình máy ảo trong lúc chạy (không dàn dựng), lưu ở `tests/ket-qua/e2e-usb/`.")
        so = 0
        for ver, f, t in (("10", "setup-1-dieu-khoan.png", "Windows 10 Pro, bộ cài UsbGuard: trang thoả thuận sử dụng"),
                          ("10", "gui-quan-ly.png", "Windows 10 Pro, cửa sổ quản lý ở chế độ danh sách cho phép: 1 USB được phép (xanh), 2 USB bị chặn (đỏ)"),
                          ("11", "gui-quan-ly.png", "Windows 11 Pro, cửa sổ quản lý ở chế độ danh sách cho phép: 1 USB được phép (xanh), 2 USB bị chặn (đỏ)")):
            if True:
                p = E2E / f"anh-windows-{ver}" / f
                if p.exists():
                    so += 1
                    self.fig(p, f"Hình PL.{so}: {t}", width_cm=15.0)

        self.h2("Phụ lục I: Nhật ký phát triển và các phiên bản")
        self.p("Toàn bộ lịch sử thay đổi trích từ kho mã git (github.com/hungphamwp/usbguard), xếp theo thời gian. "
               "Mỗi dòng là 1 lần ghi (commit); các mốc phát hành được gắn thẻ v1.0, v1.1, v1.2, v1.2.1, v1.3.")
        rows = self._nhat_ky_git()
        self.tbl("pl_i", f"Bảng PL.5: {len(rows)} lần ghi mã nguồn từ bản đầu tiên tới bản 1.3",
                 ["Ngày", "Mã", "Phiên bản", "Nội dung thay đổi"], rows, [1100, 1000, 1000, 5971], sz=18)

        self.h2("Phụ lục K: Mã nguồn đầy đủ của UsbGuard")
        ds = sorted((PROJECT_ROOT / "src").glob("*.cs"))
        tong = sum(len(p.read_text(encoding="utf-8-sig").splitlines()) for p in ds)
        self.p(f"Toàn bộ {len(ds)} tệp mã nguồn C# trong thư mục `src/` của bản 1.3, tổng {tong} dòng, in nguyên văn.")
        for p in ds:
            code = p.read_text(encoding="utf-8-sig").expandtabs(4).rstrip()
            n = len(code.splitlines())
            self.add(para(f"**src/{p.name}** ({n} dòng)", first_line=0, after=60, keep=True))
            self.add(khoi_ma(code, sz=15))

    def _nhat_ky_git(self):
        out = subprocess.run(["git", "-C", str(PROJECT_ROOT), "log", "--reverse", "--date=format:%d/%m/%Y",
                              "--format=%h\t%ad\t%s"], capture_output=True, text=True, check=True).stdout
        tags = {}
        for t in subprocess.run(["git", "-C", str(PROJECT_ROOT), "tag"], capture_output=True, text=True).stdout.split():
            h = subprocess.run(["git", "-C", str(PROJECT_ROOT), "rev-list", "-n1", "--abbrev-commit", t],
                               capture_output=True, text=True).stdout.strip()
            tags[h] = t
        rows, ban = [], "1.0"
        for dong in out.strip().splitlines():
            h, d, s = dong.split("\t", 2)
            s = s.replace("*", "").replace("`", "")
            nhan = tags.get(h, "")
            rows.append([d, h, nhan or "", s])
        return rows


def main():
    T.LOP_BAO_CAO = BaoCaoDayDu
    T.TEN_TEP = "BAO-CAO-UsbGuard-DAY-DU"
    T.GIOI_HAN_TRANG = "khoảng 100 (bản đầy đủ)"
    T.main()


if __name__ == "__main__":
    main()
