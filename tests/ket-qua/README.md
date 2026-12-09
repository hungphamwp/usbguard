# Kết quả kiểm thử UsbGuard 1.3

| Bộ kiểm thử | Môi trường | Kết quả | Lần chạy |
|---|---|---|---|
| Unit test (xUnit) | Windows Server 2022, 2025 | 43/43 mỗi bản | https://github.com/hungphamwp/usbguard/actions/runs/48255893403 |
| Tích hợp: cài dịch vụ thật, 3 tầng chặn, chống tắt, chống đổi Startup type, người dùng thường, chống dò mật khẩu, chống admin sửa registry cấu hình, gỡ (`tests/integration.ps1`) | Windows Server 2022, 2025 | 47/47 mỗi bản | https://github.com/hungphamwp/usbguard/actions/runs/48255893403 |
| Cắm USB: cài bằng setup.exe, cắm/rút ổ USB, bàn phím USB, whitelist, file đang mở, USB đã bị tháo khỏi Windows, gỡ bằng trình gỡ, gỡ khi USB đang cắm (`tests/e2e/`) | Windows 10 Pro, Windows 11 Pro (QEMU, cổng xHCI) | 21/21 mỗi bản | https://github.com/hungphamwp/usbguard/actions/runs/48254923702 |
| Thủ công trên máy Windows thật, USB vật lý (thành viên nhóm, bản 1.1.0) | Windows, USB thật | 7/7 kịch bản đạt | `may-that/Bao_cao_kiem_thu_UsbGuard_1_1_0.doc` |

Ổ USB trong kiểm thử cắm USB là ổ QEMU usb-storage cắm nóng vào cổng USB 3 (xHCI) của máy ảo. Windows nhận đúng như USB flash disk thật: bus USB, driver USBSTOR, có ký tự ổ, ghi được file (ca E01).

Bản 1.2 sửa 2 lỗi do nhóm phát hiện khi thử trên máy thật, đã tái hiện được trong máy ảo trước khi sửa (run 44881182584: E19, E20 không đạt):
- USB bị chặn khi đang cắm (Windows đã tháo, mã 47) thì khi được cho phép/tạm dừng phải rút ra cắm lại mới dùng được. Nay tự "rút ra cắm lại" cổng đó bằng phần mềm (E19, E20).
- USB đã bị tháo nhưng vẫn cắm có lúc biến khỏi danh sách. Nay đọc trạng thái cổng từ hub nên vẫn hiện (E18).

Bản 1.2.1 sửa 2 lỗi nhóm báo ngày 25/11/2026:
- Admin vào services.msc đổi Startup type thành Disabled rồi khởi động lại máy thì dịch vụ không chạy: USB vẫn bị chặn nhưng không có thông báo, cho phép USB và hết giờ tạm dừng không có tác dụng. Nay nhóm Administrators không còn quyền đổi cấu hình dịch vụ (lỗi 5, TC38); sửa thẳng Registry thì dịch vụ tự trả lại Automatic sau khoảng 2 giây (TC39), xoá cấu hình tự chạy lại cũng tự đặt lại (TC40). Giao diện quản lý thấy dịch vụ không chạy thì tự bật lại.
- Gỡ cài đặt khi USB đang cắm và bị chặn thì USB vẫn không dùng được tới khi rút ra cắm lại. Nay trình gỡ tự "rút ra cắm lại" cổng đó bằng phần mềm (E21).

Bản 1.3 sửa lỗi nghiêm trọng nhóm báo ngày 07/12/2026: Administrator mở regedit vào `HKLM\SOFTWARE\UsbGuard` sửa được mã băm mật khẩu, whitelist, thời hạn tạm dừng, cờ gỡ cài đặt và bộ đếm nhập sai, tức là đổi mật khẩu hoặc mở USB mà không cần biết mật khẩu.
- Toàn bộ cấu hình gộp thành 1 khối `Config` mã hoá DPAPI theo tài khoản SYSTEM. Khoá registry thuộc sở hữu SYSTEM; Administrators chỉ còn quyền đọc, không ghi, không đổi quyền (TC41–TC43).
- Giao diện và dòng lệnh không còn ghi registry: mọi thao tác gửi qua kênh điều khiển `\\.\pipe\UsbGuard.Control` tới dịch vụ, dịch vụ kiểm mật khẩu rồi mới ghi.
- Admin chiếm quyền sở hữu khoá rồi ghi đè (phát lại khối cũ, mã băm của kẻ tấn công, cờ gỡ, whitelist) không có tác dụng: dịch vụ giữ cấu hình trong bộ nhớ, ghi đè lại khối gốc, xoá giá trị lạ, lấy lại quyền sở hữu và ghi cảnh báo vào nhật ký (TC44–TC47).
- Cấu hình bị hỏng hoặc mất mà không khôi phục được: dịch vụ chặn tất cả USB và từ chối mọi lệnh quản trị (khoá an toàn).
