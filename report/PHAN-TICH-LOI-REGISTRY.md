# UsbGuard 1.3: phân tích và khắc phục lỗi sửa cấu hình qua Registry

## 1. Lỗi được báo

Nhóm kiểm thử phát hiện trên bản 1.2.1: tài khoản Administrator mở `regedit` tới
`HKLM\SOFTWARE\UsbGuard` là sửa được trực tiếp:

- `AuthHash` (mã băm mật khẩu): thay bằng mã băm của 1 mật khẩu tự chọn rồi dùng mật khẩu đó để gỡ cài đặt hoặc tạm dừng.
- `Whitelist`: tự thêm ID USB của mình để được phép dùng.
- `Uninstalling`, `PauseUntil`: tự bật cờ gỡ để dịch vụ dừng, hoặc tự đặt thời gian tạm dừng.

Nguyên nhân: bản 1.2.1 đặt ACL của khoá cho SYSTEM và Administrators toàn quyền, cấu hình lưu dạng chữ,
và GUI/CLI tự ghi Registry nên chỉ cần quyền Administrator là đủ để sửa.

## 2. Cách sửa trong bản 1.3

| Lớp | Cách làm | Mã nguồn |
|---|---|---|
| Mã hoá | Toàn bộ cấu hình (mã băm, whitelist, hạn tạm dừng, bộ đếm sai mật khẩu) gộp thành 1 giá trị nhị phân `Config`, mã hoá DPAPI dưới tài khoản SYSTEM với entropy riêng. Chỉ tiến trình chạy dưới SYSTEM giải mã được. | `src/ConfigStore.cs`, `src/ConfigData.cs` |
| Quyền khoá | Chủ sở hữu khoá là SYSTEM. SYSTEM toàn quyền, Administrators chỉ đọc, Users không đọc. Administrator chạy `reg add`, `reg delete`, `Set-Acl` đều bị từ chối. | `src/Acl.cs` |
| Kênh lệnh | GUI, CLI và trình gỡ không ghi Registry nữa. Chúng gửi lệnh và mật khẩu qua named pipe `UsbGuard.Control`. Pipe chặn truy cập qua mạng, chỉ SYSTEM và Administrators kết nối được; client kiểm PID đầu pipe phải đúng PID dịch vụ UsbGuard. Dịch vụ tự kiểm mật khẩu và bộ đếm sai. | `src/Control.cs`, `src/AdminAuth.cs` |
| Tự sửa | Dịch vụ giữ cấu hình trong bộ nhớ. Mỗi chu kỳ 2 giây, `ConfigStore.Verify()` so khối trong Registry với khối đã ghi; bị sửa, bị phát lại khối cũ hay bị xoá đều ghi lại ngay; giá trị dạng chữ kiểu cũ bị thêm vào thì xoá; bị chiếm quyền sở hữu thì dùng đặc quyền SeTakeOwnership, SeRestore lấy lại và khoá quyền ghi. | `src/ConfigStore.cs`, `src/Acl.cs`, `src/Worker.cs` |
| An toàn khi lỗi | Không đọc được cấu hình lúc khởi động thì chặn toàn bộ USB. | `src/Worker.cs` |
| Bỏ cờ gỡ | Bỏ cờ `Uninstalling` trong Registry. Trình gỡ gửi lệnh `uninstall` qua pipe; dịch vụ kiểm mật khẩu, khoá ghi cấu hình trong bộ nhớ, mở ACL rồi tự dừng. | `src/Installer.cs`, `src/Control.cs` |

Bản cài 1.2.1 nâng lên 1.3: dịch vụ đọc các giá trị dạng chữ cũ, gói thành khối `Config` rồi xoá các giá trị cũ.

## 3. Kiểm thử

Các ca TC41 đến TC47 trong bộ kiểm thử tích hợp chạy tự động trên Windows Server 2022 và 2025 (GitHub Actions).
Kết quả chi tiết: `tests/ket-qua/integration-*.md`.

| Ca | Nội dung | Server 2022 | Server 2025 |
|---|---|---|---|
| TC41 | Registry không còn mật khẩu/whitelist dạng chữ | Đạt: giá trị trong khoá: Config, SeenUsb; Config 390 byte, không thấy 'pbkdf2' | Đạt: giá trị trong khoá: Config, SeenUsb; Config 390 byte, không thấy 'pbkdf2' |
| TC42 | Admin sửa/xoá khoá bằng reg.exe | Đạt: 7/7 lệnh bị từ chối (Access is denied), Deny_All = 1 | Đạt: 7/7 lệnh bị từ chối (Access is denied), Deny_All = 1 |
| TC43 | Admin tự cấp quyền ghi (Set-Acl) | Đạt: Set-Acl bị từ chối, ghi sau đó mã 1 | Đạt: Set-Acl bị từ chối, ghi sau đó mã 1 |
| TC44 | Chiếm quyền sở hữu rồi ghi đè (phát lại khối cũ, mã băm giả, cờ gỡ, whitelist) | Đạt: dọn giá trị giả sau 1198 ms; mật khẩu kẻ tấn công: gỡ mã 3, tạm dừng mã 3; Deny_All = 1 | Đạt: dọn giá trị giả sau 1874 ms; mật khẩu kẻ tấn công: gỡ mã 3, tạm dừng mã 3; Deny_All = 1 |
| TC45 | Sau tấn công, mật khẩu thật vẫn dùng được | Đạt: resume mã 0 | Đạt: resume mã 0 |
| TC46 | Dịch vụ tự lấy lại quyền sở hữu | Đạt: chủ sở hữu SYSTEM sau 0 ms, admin ghi lại mã 1 | Đạt: chủ sở hữu SYSTEM sau 1 ms, admin ghi lại mã 1 |
| TC47 | Xoá khối cấu hình khi dịch vụ chạy | Đạt: ghi lại sau 2085 ms | Đạt: ghi lại sau 228 ms |

Tổng: kiểm thử tích hợp 47/47 ca đạt trên mỗi bản Windows Server, kiểm thử đơn vị 43/43 ca đạt trên cả 2 bản,
kiểm thử cắm USB thật trong máy ảo Windows 10 và 11: 21/21 ca đạt trên Windows 10 và 21/21 ca đạt trên Windows 11.

## 4. Giới hạn còn lại

UsbGuard là ứng dụng chạy ở chế độ người dùng, không phải driver kernel. Trên máy của mình,
Administrator vẫn có những cách vượt qua mà không ứng dụng nào ở mức này chặn được hoàn toàn:

- Chạy lệnh dưới quyền SYSTEM (ví dụ công cụ PsExec với `-s`), khi đó giải mã và ghi được cấu hình.
- Thay tệp chương trình, khởi động vào Safe Mode hoặc hệ điều hành khác.

Khuyến nghị: người dùng hằng ngày dùng tài khoản Standard User; chỉ người quản trị giữ mật khẩu Administrator
và mật khẩu UsbGuard.
