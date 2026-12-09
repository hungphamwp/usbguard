# Báo cáo tự kiểm tra chất lượng sản phẩm (KIEM-TRA.md)

Dự án: **UsbGuard 1.3 — Ứng dụng ngăn chặn cắm USB Flash Disk trên Windows (chạy như dịch vụ không tắt được)**
Sinh viên thực hiện: **Phạm Văn Hưng — MSSV: 3120410225**
Thời điểm kiểm tra: **Ngày 9 tháng 12 năm 2026** (thẻ `v1.3`)

## 1. Thông số tài liệu

| Tài liệu | Số trang / slide | Hình | Bảng | Ghi chú |
|---|---|---|---|---|
| Báo cáo `BAO-CAO-UsbGuard` (DOCX/PDF) | 52 trang | 15 | 16 | Phần thân từ Chương 1 (trang 9) tới hết Chương 6 (trang 48) là 40 trang, trong khung 35–50. Tổng 52 trang vì có thêm bìa, mục lục, danh mục, tài liệu tham khảo và phụ lục. |
| Báo cáo đầy đủ `BAO-CAO-UsbGuard-DAY-DU` | 120 trang | 23 | 26 | Có bảng lịch sử commit tới thẻ v1.3. |
| Slide `SLIDE-UsbGuard` (PPTX/PDF) | 20 slide | | | Đúng giới hạn tối đa 20 slide. |
| Giải thích mã nguồn `GIAI-THICH-CODE-UsbGuard.pdf` | 12 trang | 2 | | Thêm mục 07 "Bảo vệ cấu hình (bản 1.3)". |
| Phân tích lỗi `PHAN-TICH-LOI-REGISTRY.md` | | | | Lỗi, cách sửa, kết quả TC41–TC47, giới hạn còn lại. |

Mục lục, danh mục hình và bảng của báo cáo được điền số trang bằng 2 lượt dựng; lượt kiểm báo 100% mục (64 tiêu đề, 15 hình, 16 bảng) khớp số trang.

## 2. Số liệu kiểm thử (đọc từ `tests/ket-qua/`, CI ngày 09/12/2026)

| Cấp | Môi trường | Kết quả |
|---|---|---|
| Unit test (xUnit) | Windows Server 2022, 2025 | 43/43 và 43/43 |
| Tích hợp (`integration.ps1`) | Windows Server 2022, 2025 | 47/47 và 47/47 (gồm TC41–TC47 chống sửa cấu hình) |
| Cắm USB thật trong QEMU | Windows 10 Pro, Windows 11 Pro | 21/21 và 21/21 |

Mọi con số trong báo cáo, báo cáo đầy đủ và slide do script đọc trực tiếp từ các tệp kết quả trên, không nhập tay.

## 3. Đã xem bằng ảnh

- Báo cáo: các trang 33–52 (chương 5, chương 6, tài liệu tham khảo, phụ lục): bảng và ảnh không tràn lề.
- Slide: cả 20 slide; slide 7 (bảo mật cấu hình) và slide 17 (phản hồi lần 2, bảng TC42–TC47) đúng nội dung 1.3.
- Giải thích mã nguồn: cả 12 trang; hình 1 vẽ luồng qua named pipe, trang 8 có trích đoạn `ConfigStore.Verify()`.
- Ảnh bộ cài trong E2E (`setup-1-dieu-khoan.png`): thoả thuận sử dụng ghi PBKDF2-SHA256 600000 vòng, không còn số phiên bản cũ.

## 4. Rà chữ

- Không có chữ nội bộ hay ghi chú dở trong các tệp giao (đã tìm bằng `pdftotext` + `grep`).
- "1.2.1" và "1.1.0" chỉ còn ở chỗ nói về lịch sử phiên bản và lượt thử máy thật bản 1.1.0.
- Số lượng viết bằng chữ số.
