# Kết quả kiểm thử tích hợp UsbGuard — Microsoft Windows Server 2022 Datacenter (10.0.20348)

Thời điểm: 2026-12-09 08:20:03 · Kết quả: **47/47 ca đạt**

| Mã | Ca kiểm thử | Kết quả | Chi tiết |
|---|---|---|---|
| TC01 | Cài đặt, dịch vụ chạy | Đạt | mã thoát 0, trạng thái Running |
| TC02 | Khởi động tự động cùng Windows | Đạt | StartType = Automatic |
| TC03 | Cấu hình tự khởi động lại khi bị kill | Đạt | sc qfailure có RESTART |
| TC04 | Chạy dưới tài khoản LocalSystem | Đạt | SERVICE_START_NAME = LocalSystem |
| TC05 | USBSTOR bị tắt (Start = 4) | Đạt | Start = 4, sau 2 ms |
| TC06 | Chính sách Removable Storage Deny_All = 1 | Đạt | Deny_All = 1 |
| TC07 | Tự sửa khi registry bị đổi tay | Đạt | khôi phục Start = 4 sau 878 ms |
| TC31 | Tầng 3: cấm cài thiết bị lớp USB Mass Storage, giữ nguyên mục của công ty | Đạt | DenyDeviceIDs = 1, mục UsbGuard: USB\Class_08&SubClass_06&Prot_50, USB\Class_08&SubClass_06&Prot_62, USB\Class_08; mục công ty còn: USB\VID_DEAD&PID_BEEF |
| TC32 | Tầng 3 tự sửa khi bị xoá tay | Đạt | khôi phục sau 1980 ms |
| TC08 | Admin "sc stop" bị từ chối | Đạt | mã 1052 (1052 = dịch vụ không nhận lệnh Stop), trạng thái Running |
| TC09 | Admin Stop-Service (PowerShell) bị từ chối | Đạt | trạng thái Running |
| TC10 | Bị kill tiến trình thì Windows tự chạy lại | Đạt | PID 6124 -> 1256, chạy lại sau 5310 ms |
| TC11 | User thường "sc stop" bị từ chối quyền | Đạt | mã 5 (5 = Access is denied) |
| TC12 | User thường không đổi được kiểu khởi động | Đạt | mã 5 |
| TC13 | User thường không xoá được dịch vụ | Đạt | mã 5 |
| TC14 | User thường không đọc được cấu hình/mã băm mật khẩu | Đạt | mã 1 |
| TC15 | User thường gỡ cài đặt bị từ chối (kể cả biết mật khẩu) | Đạt | mã 5 |
| TC16 | User thường không mở lại được driver USB | Đạt | mã 1 |
| TC17 | Tạm dừng với sai mật khẩu bị từ chối | Đạt | mã 3 |
| TC18 | Tạm dừng đúng mật khẩu: mở lại USB | Đạt | USBSTOR Start = 3, sau 3 ms |
| TC19 | Bật lại chặn | Đạt | USBSTOR Start = 4, sau 1 ms |
| TC20 | Có whitelist: chuyển sang chế độ danh sách cho phép | Đạt | driver mở để USB được phép chạy, sau 1 ms |
| TC21 | Xem whitelist | Đạt | có VID_0951&PID_1666 |
| TC22 | Xoá whitelist: quay lại chặn tất cả | Đạt | sau 1 ms |
| TC23 | Đổi mật khẩu quản trị | Đạt | đổi sang mật khẩu mới rồi đổi lại |
| TC24 | Liệt kê ổ đĩa qua SetupAPI + IOCTL (gọi API Windows thật) | Đạt | đọc được loại bus của từng ổ |
| TC25 | Không nhận nhầm ổ cứng trong máy là USB | Đạt | máy không cắm USB, kết quả 0 ổ USB |
| TC26 | Xem trạng thái | Đạt | RUNNING, chế độ CHẶN TẤT CẢ |
| TC33 | Trạng thái hiện đủ 3 tầng chặn | Đạt | Tầng 1 driver USBSTOR: TẮT (chặn) | Tầng 2 Deny_All: BẬT | Tầng 3 cấm cài USB lưu trữ: BẬT |
| TC27 | Ghi nhật ký hoạt động | Đạt | C:\ProgramData\UsbGuard\usbguard.log |
| TC35 | Mật khẩu lưu bằng PBKDF2-SHA256 600.000 vòng, có muối | Đạt | Mật khẩu quản trị: PBKDF2-SHA256, 600000 vòng, có muối |
| TC36 | Sai 5 lần liên tiếp: bị khoá, nhập đúng mật khẩu cũng bị từ chối tới khi hết khoá | Đạt | lần sai thứ 5: Sai mật khẩu quản trị. Đã sai 5 lần liên tiếp, thử lại sau 30 giây. | nhập đúng khi đang khoá: mã 3 |
| TC37 | Hết 30 giây khoá: đúng mật khẩu dùng lại được, bộ đếm sai về 0 | Đạt | mã 0, số lần sai còn lại 0 |
| TC41 | Cấu hình là khối mã hoá DPAPI: không còn mật khẩu/whitelist dạng chữ trong registry | Đạt | giá trị trong khoá: Config, SeenUsb; Config 390 byte, không thấy 'pbkdf2' |
| TC42 | Admin sửa/xoá khoá cấu hình bằng regedit/reg.exe: bị từ chối, vẫn chặn | Đạt | 7/7 lệnh bị từ chối (Access is denied), Deny_All = 1 |
| TC43 | Admin tự cấp quyền ghi cho mình (Set-Acl) bị từ chối | Đạt | Set-Acl bị từ chối, ghi sau đó mã 1 |
| TC44 | Chiếm quyền sở hữu khoá rồi ghi đè (phát lại khối cũ, mã băm giả, cờ gỡ, whitelist): không có tác dụng | Đạt | dọn giá trị giả sau 1198 ms; mật khẩu kẻ tấn công: gỡ mã 3, tạm dừng mã 3; Deny_All = 1 |
| TC45 | Sau tấn công, mật khẩu thật vẫn dùng được, cấu hình nguyên vẹn | Đạt | resume mã 0 |
| TC46 | Dịch vụ tự lấy lại quyền sở hữu và khoá lại quyền ghi | Đạt | chủ sở hữu SYSTEM sau 0 ms, admin ghi lại mã 1 |
| TC47 | Xoá khối cấu hình khi dịch vụ đang chạy: tự ghi lại ngay, có cảnh báo trong nhật ký | Đạt | ghi lại sau 2085 ms |
| TC38 | Admin đổi Startup type (services.msc, sc config): bị từ chối | Đạt | sc config mã 5, StartMode = Auto |
| TC39 | Admin sửa thẳng Registry đặt dịch vụ Disabled: dịch vụ tự trả lại Automatic | Đạt | trả lại sau 1856 ms |
| TC40 | Admin xoá cấu hình tự chạy lại khi bị kill: dịch vụ tự đặt lại | Đạt | đặt lại sau 2008 ms |
| TC28 | Gỡ với sai mật khẩu bị từ chối | Đạt | mã 3, trạng thái Running |
| TC29 | Gỡ đúng mật khẩu: dịch vụ tự dừng và bị xoá | Đạt | mất 4694 ms, sc query trả 1060 (không còn dịch vụ) |
| TC30 | Trả lại mặc định Windows sau khi gỡ | Đạt | USBSTOR Start = 3, Deny_All = , khoá cấu hình còn: False, thư mục cài còn: False |
| TC34 | Gỡ cài đặt chỉ xoá mục của UsbGuard, giữ chính sách có sẵn của công ty | Đạt | còn mục UsbGuard: 0, DenyDeviceIDs = 1, mục công ty: USB\VID_DEAD&PID_BEEF |

## Nhật ký chạy
```
=== KIỂM THỬ TÍCH HỢP USBGUARD ===
Máy: runnervmoglh7 | Microsoft Windows Server 2022 Datacenter 10.0.20348 | 2026-12-09 08:17:05
Chạy bằng: runnervmoglh7\runneradmin
USBSTOR trước khi cài: Start = 3
Chính sách có sẵn của 'công ty': DenyDeviceIDs\1 = USB\VID_DEAD&PID_BEEF

--- TC01 Cài đặt dịch vụ ---
> UsbGuard.exe install ********   (mã thoát 0)
  Đã cài đặt và khởi động dịch vụ UsbGuard.
  Kiểm tra: UsbGuard.exe status
[ĐẠT] TC01 Cài đặt, dịch vụ chạy — mã thoát 0, trạng thái Running
[ĐẠT] TC02 Khởi động tự động cùng Windows — StartType = Automatic
> sc.exe qfailure UsbGuard   (mã thoát 0)
  [SC] QueryServiceConfig2 SUCCESS
  SERVICE_NAME: UsbGuard
  RESET_PERIOD (in seconds)    : 86400
  REBOOT_MESSAGE               :
  COMMAND_LINE                 :
  FAILURE_ACTIONS              : RESTART -- Delay = 5000 milliseconds.
  RESTART -- Delay = 30000 milliseconds.
[ĐẠT] TC03 Cấu hình tự khởi động lại khi bị kill — sc qfailure có RESTART
> sc.exe qc UsbGuard   (mã thoát 0)
  [SC] QueryServiceConfig SUCCESS
  SERVICE_NAME: UsbGuard
  TYPE               : 10  WIN32_OWN_PROCESS
  START_TYPE         : 2   AUTO_START
  ERROR_CONTROL      : 1   NORMAL
  BINARY_PATH_NAME   : C:\Program Files\UsbGuard\UsbGuard.exe
  LOAD_ORDER_GROUP   :
  TAG                : 0
  DISPLAY_NAME       : UsbGuard - Chan USB Flash Disk
  DEPENDENCIES       :
  SERVICE_START_NAME : LocalSystem
[ĐẠT] TC04 Chạy dưới tài khoản LocalSystem — SERVICE_START_NAME = LocalSystem

--- TC05 Chặn driver lưu trữ USB ---
[ĐẠT] TC05 USBSTOR bị tắt (Start = 4) — Start = 4, sau 2 ms
[ĐẠT] TC06 Chính sách Removable Storage Deny_All = 1 — Deny_All = 1
--- TC07 Sửa tay registry, dịch vụ phải tự khoá lại ---
  Đã đặt tay USBSTOR Start = 3
[ĐẠT] TC07 Tự sửa khi registry bị đổi tay — khôi phục Start = 4 sau 878 ms

--- TC31 Tầng 3: Device Installation Restrictions ---
[ĐẠT] TC31 Tầng 3: cấm cài thiết bị lớp USB Mass Storage, giữ nguyên mục của công ty — DenyDeviceIDs = 1, mục UsbGuard: USB\Class_08&SubClass_06&Prot_50, USB\Class_08&SubClass_06&Prot_62, USB\Class_08; mục công ty còn: USB\VID_DEAD&PID_BEEF
  Đã xoá tay mục UsbGuard3 (USB\Class_08)
[ĐẠT] TC32 Tầng 3 tự sửa khi bị xoá tay — khôi phục sau 1980 ms

--- TC08 Administrator thử dừng dịch vụ ---
> sc.exe stop UsbGuard   (mã thoát 1052)
  [SC] ControlService FAILED 1052:
  The requested control is not valid for this service.
[ĐẠT] TC08 Admin "sc stop" bị từ chối — mã 1052 (1052 = dịch vụ không nhận lệnh Stop), trạng thái Running
> Stop-Service UsbGuard  =>  Service 'UsbGuard - Chan USB Flash Disk (UsbGuard)' cannot be stopped due to the following error: Cannot stop 'UsbGuard' service on computer '.'.
[ĐẠT] TC09 Admin Stop-Service (PowerShell) bị từ chối — trạng thái Running
> taskkill.exe /F /PID 6124   (mã thoát 0)
  SUCCESS: The process with PID 6124 has been terminated.
[ĐẠT] TC10 Bị kill tiến trình thì Windows tự chạy lại — PID 6124 -> 1256, chạy lại sau 5310 ms

--- TC11 Người dùng thường (không phải Administrator) ---
  Đã tạo tài khoản thường 'ugthuong' (nhóm Users).
  (tiến trình user thường kết thúc, mã 0)
> [ugthuong] sc.exe stop UsbGuard   (mã thoát 5)
  runnervmoglh7\ugthuong
  [SC] OpenService FAILED 5:
  Access is denied.
[ĐẠT] TC11 User thường "sc stop" bị từ chối quyền — mã 5 (5 = Access is denied)
  (tiến trình user thường kết thúc, mã 0)
> [ugthuong] sc.exe config UsbGuard start= disabled   (mã thoát 5)
  runnervmoglh7\ugthuong
  [SC] OpenService FAILED 5:
  Access is denied.
[ĐẠT] TC12 User thường không đổi được kiểu khởi động — mã 5
  (tiến trình user thường kết thúc, mã 0)
> [ugthuong] sc.exe delete UsbGuard   (mã thoát 5)
  runnervmoglh7\ugthuong
  [SC] OpenService FAILED 5:
  Access is denied.
[ĐẠT] TC13 User thường không xoá được dịch vụ — mã 5
  (tiến trình user thường kết thúc, mã 0)
> [ugthuong] reg.exe query HKLM\SOFTWARE\UsbGuard   (mã thoát 1)
  runnervmoglh7\ugthuong
  ERROR: Access is denied.
[ĐẠT] TC14 User thường không đọc được cấu hình/mã băm mật khẩu — mã 1
  (tiến trình user thường kết thúc, mã 0)
> [ugthuong] UsbGuard.exe uninstall ********   (mã thoát 5)
  runnervmoglh7\ugthuong
  Cần chạy với quyền Administrator.
[ĐẠT] TC15 User thường gỡ cài đặt bị từ chối (kể cả biết mật khẩu) — mã 5
  (tiến trình user thường kết thúc, mã 0)
> [ugthuong] reg.exe add HKLM\SYSTEM\CurrentControlSet\Services\USBSTOR /v Start /t REG_DWORD /d 3 /f   (mã thoát 1)
  runnervmoglh7\ugthuong
  ERROR: Access is denied.
[ĐẠT] TC16 User thường không mở lại được driver USB — mã 1

--- TC17 Chức năng quản trị (Administrator) ---
> UsbGuard.exe pause 1 sai-mat-khau-123   (mã thoát 3)
  Sai mật khẩu quản trị.
[ĐẠT] TC17 Tạm dừng với sai mật khẩu bị từ chối — mã 3
> UsbGuard.exe pause 1 ********   (mã thoát 0)
  Đã tạm dừng chặn USB trong 1 phút.
[ĐẠT] TC18 Tạm dừng đúng mật khẩu: mở lại USB — USBSTOR Start = 3, sau 3 ms
> UsbGuard.exe resume ********   (mã thoát 0)
  Đã bật lại chặn USB.
[ĐẠT] TC19 Bật lại chặn — USBSTOR Start = 4, sau 1 ms
> UsbGuard.exe whitelist add VID_0951&PID_1666 ********   (mã thoát 0)
  Đã thêm vào danh sách cho phép.
[ĐẠT] TC20 Có whitelist: chuyển sang chế độ danh sách cho phép — driver mở để USB được phép chạy, sau 1 ms
> UsbGuard.exe whitelist list   (mã thoát 0)
  1 thiết bị trong whitelist:
    - VID_0951&PID_1666
[ĐẠT] TC21 Xem whitelist — có VID_0951&PID_1666
> UsbGuard.exe whitelist remove VID_0951&PID_1666 ********   (mã thoát 0)
  Đã xoá khỏi danh sách cho phép.
[ĐẠT] TC22 Xoá whitelist: quay lại chặn tất cả — sau 1 ms
> UsbGuard.exe passwd ******** MatKhauMoi@2026   (mã thoát 0)
  Đã đổi mật khẩu.
> UsbGuard.exe passwd MatKhauMoi@2026 ********   (mã thoát 0)
  Đã đổi mật khẩu.
[ĐẠT] TC23 Đổi mật khẩu quản trị — đổi sang mật khẩu mới rồi đổi lại
> UsbGuard.exe devices --all   (mã thoát 0)
  Ổ đĩa đang có mặt: 2
  - Virtual_Disk NVME Premium  [bus NVMe]
      SCSI\DISK&VEN_NVME&PROD_MSFT_NVME_ACCELE\6&CA10229&0&000000
      PCI\VEN_1414&DEV_00A9&SUBSYS_00001414&REV_00\5&2B9FD912&0&0
      0459_F39D_E9F2_46EF_9A9A_5C6E_1F1A_8101.
  - Microsoft NVMe Direct Disk v2  [bus NVMe]
      SCSI\DISK&VEN_NVME&PROD_MICROSOFT_NVME_D\6&51E94CA&0&000000
      PCI\VEN_1414&DEV_B111&SUBSYS_FFFF1414&REV_01\5&6D14154&0&0
      90C4_EF89_7C15_F250_9913_77C6_D917_52A1.
[ĐẠT] TC24 Liệt kê ổ đĩa qua SetupAPI + IOCTL (gọi API Windows thật) — đọc được loại bus của từng ổ
> UsbGuard.exe devices   (mã thoát 0)
  Ổ USB đang cắm: 0
  Thiết bị USB lưu trữ đang cắm (kể cả đang bị chặn): 0
[ĐẠT] TC25 Không nhận nhầm ổ cứng trong máy là USB — máy không cắm USB, kết quả 0 ổ USB
> UsbGuard.exe status   (mã thoát 0)
  SERVICE_NAME: UsbGuard 
          TYPE               : 10  WIN32_OWN_PROCESS  
          STATE              : 4  RUNNING 
                                  (NOT_STOPPABLE, NOT_PAUSABLE, IGNORES_SHUTDOWN)
          WIN32_EXIT_CODE    : 0  (0x0)
          SERVICE_EXIT_CODE  : 0  (0x0)
          CHECKPOINT         : 0x0
          WAIT_HINT          : 0x0
  Trạng thái chặn: ĐANG BẬT, chế độ CHẶN TẤT CẢ
  Whitelist (0 mục):
  Mật khẩu quản trị: PBKDF2-SHA256, 600000 vòng, có muối
  Cấu hình: mã hoá DPAPI, chỉ dịch vụ (SYSTEM) đọc/ghi được.
  Số lần nhập sai liên tiếp: 0
  Tầng 1 driver USBSTOR: TẮT (chặn) | Tầng 2 Deny_All: BẬT | Tầng 3 cấm cài USB lưu trữ: BẬT
[ĐẠT] TC26 Xem trạng thái — RUNNING, chế độ CHẶN TẤT CẢ
[ĐẠT] TC33 Trạng thái hiện đủ 3 tầng chặn — Tầng 1 driver USBSTOR: TẮT (chặn) | Tầng 2 Deny_All: BẬT | Tầng 3 cấm cài USB lưu trữ: BẬT
[ĐẠT] TC27 Ghi nhật ký hoạt động — C:\ProgramData\UsbGuard\usbguard.log

--- TC35 Chống dò mật khẩu ---
> UsbGuard.exe status   (mã thoát 0)
  SERVICE_NAME: UsbGuard 
          TYPE               : 10  WIN32_OWN_PROCESS  
          STATE              : 4  RUNNING 
                                  (NOT_STOPPABLE, NOT_PAUSABLE, IGNORES_SHUTDOWN)
          WIN32_EXIT_CODE    : 0  (0x0)
          SERVICE_EXIT_CODE  : 0  (0x0)
          CHECKPOINT         : 0x0
          WAIT_HINT          : 0x0
  Trạng thái chặn: ĐANG BẬT, chế độ CHẶN TẤT CẢ
  Whitelist (0 mục):
  Mật khẩu quản trị: PBKDF2-SHA256, 600000 vòng, có muối
  Cấu hình: mã hoá DPAPI, chỉ dịch vụ (SYSTEM) đọc/ghi được.
  Số lần nhập sai liên tiếp: 0
  Tầng 1 driver USBSTOR: TẮT (chặn) | Tầng 2 Deny_All: BẬT | Tầng 3 cấm cài USB lưu trữ: BẬT
[ĐẠT] TC35 Mật khẩu lưu bằng PBKDF2-SHA256 600.000 vòng, có muối — Mật khẩu quản trị: PBKDF2-SHA256, 600000 vòng, có muối
> UsbGuard.exe pause 1 sai-mat-khau-1   (mã thoát 3)
  Sai mật khẩu quản trị.
> UsbGuard.exe pause 1 sai-mat-khau-2   (mã thoát 3)
  Sai mật khẩu quản trị.
> UsbGuard.exe pause 1 sai-mat-khau-3   (mã thoát 3)
  Sai mật khẩu quản trị.
> UsbGuard.exe pause 1 sai-mat-khau-4   (mã thoát 3)
  Sai mật khẩu quản trị.
> UsbGuard.exe pause 1 sai-mat-khau-5   (mã thoát 3)
  Sai mật khẩu quản trị. Đã sai 5 lần liên tiếp, thử lại sau 30 giây.
> UsbGuard.exe pause 1 ********   (mã thoát 3)
  Nhập sai mật khẩu quá nhiều lần. Thử lại sau 30 giây.
[ĐẠT] TC36 Sai 5 lần liên tiếp: bị khoá, nhập đúng mật khẩu cũng bị từ chối tới khi hết khoá — lần sai thứ 5: Sai mật khẩu quản trị. Đã sai 5 lần liên tiếp, thử lại sau 30 giây. | nhập đúng khi đang khoá: mã 3
> UsbGuard.exe resume ********   (mã thoát 0)
  Đã bật lại chặn USB.
[ĐẠT] TC37 Hết 30 giây khoá: đúng mật khẩu dùng lại được, bộ đếm sai về 0 — mã 0, số lần sai còn lại 0

--- TC41 Admin can thiệp khoá cấu hình HKLM\SOFTWARE\UsbGuard ---
[ĐẠT] TC41 Cấu hình là khối mã hoá DPAPI: không còn mật khẩu/whitelist dạng chữ trong registry — giá trị trong khoá: Config, SeenUsb; Config 390 byte, không thấy 'pbkdf2'
> reg.exe add HKLM\SOFTWARE\UsbGuard /v AuthHash /t REG_SZ /d pbkdf2-sha256$600000$SqnWwYfwNGikA5dEgXJOUg==$2dUU+OiTMwkFhKuQkXUjfpzbkO+E3i64iGfU6Lr4tuU= /f   (mã thoát 1)
  ERROR: Access is denied.
> reg.exe add HKLM\SOFTWARE\UsbGuard /v Whitelist /t REG_MULTI_SZ /d USBSTOR /f   (mã thoát 1)
  ERROR: Access is denied.
> reg.exe add HKLM\SOFTWARE\UsbGuard /v PauseUntil /t REG_QWORD /d 0x7fffffffffffffff /f   (mã thoát 1)
  ERROR: Access is denied.
> reg.exe add HKLM\SOFTWARE\UsbGuard /v Uninstalling /t REG_DWORD /d 1 /f   (mã thoát 1)
  ERROR: Access is denied.
> reg.exe add HKLM\SOFTWARE\UsbGuard /v Config /t REG_BINARY /d 00 /f   (mã thoát 1)
  ERROR: Access is denied.
> reg.exe delete HKLM\SOFTWARE\UsbGuard /v Config /f   (mã thoát 1)
  ERROR: Access is denied.
> reg.exe delete HKLM\SOFTWARE\UsbGuard /f   (mã thoát 1)
  ERROR: Access is denied.
[ĐẠT] TC42 Admin sửa/xoá khoá cấu hình bằng regedit/reg.exe: bị từ chối, vẫn chặn — 7/7 lệnh bị từ chối (Access is denied), Deny_All = 1
> Set-Acl bị từ chối: Requested registry access is not allowed.
> reg.exe add HKLM\SOFTWARE\UsbGuard /v Whitelist /t REG_MULTI_SZ /d USBSTOR /f   (mã thoát 1)
  ERROR: Access is denied.
[ĐẠT] TC43 Admin tự cấp quyền ghi cho mình (Set-Acl) bị từ chối — Set-Acl bị từ chối, ghi sau đó mã 1
> UsbGuard.exe pause 1440 ********   (mã thoát 0)
  Đã tạm dừng chặn USB trong 1440 phút.
> UsbGuard.exe resume ********   (mã thoát 0)
  Đã bật lại chặn USB.
> Kẻ tấn công chiếm quyền sở hữu khoá: ok, chủ sở hữu = BUILTIN\Administrators
> UsbGuard.exe uninstall KeTanCong@2026   (mã thoát 3)
  Sai mật khẩu quản trị.
> UsbGuard.exe pause 5 KeTanCong@2026   (mã thoát 3)
  Sai mật khẩu quản trị.
[ĐẠT] TC44 Chiếm quyền sở hữu khoá rồi ghi đè (phát lại khối cũ, mã băm giả, cờ gỡ, whitelist): không có tác dụng — dọn giá trị giả sau 1198 ms; mật khẩu kẻ tấn công: gỡ mã 3, tạm dừng mã 3; Deny_All = 1
> UsbGuard.exe resume ********   (mã thoát 0)
  Đã bật lại chặn USB.
[ĐẠT] TC45 Sau tấn công, mật khẩu thật vẫn dùng được, cấu hình nguyên vẹn — resume mã 0
> reg.exe add HKLM\SOFTWARE\UsbGuard /v Whitelist /t REG_MULTI_SZ /d USBSTOR /f   (mã thoát 1)
  ERROR: Access is denied.
[ĐẠT] TC46 Dịch vụ tự lấy lại quyền sở hữu và khoá lại quyền ghi — chủ sở hữu SYSTEM sau 0 ms, admin ghi lại mã 1
[ĐẠT] TC47 Xoá khối cấu hình khi dịch vụ đang chạy: tự ghi lại ngay, có cảnh báo trong nhật ký — ghi lại sau 2085 ms

--- TC38 Đổi Startup type thành Disabled ---
> sc.exe config UsbGuard start= disabled   (mã thoát 5)
  [SC] OpenService FAILED 5:
  Access is denied.
[ĐẠT] TC38 Admin đổi Startup type (services.msc, sc config): bị từ chối — sc config mã 5, StartMode = Auto
[ĐẠT] TC39 Admin sửa thẳng Registry đặt dịch vụ Disabled: dịch vụ tự trả lại Automatic — trả lại sau 1856 ms
[ĐẠT] TC40 Admin xoá cấu hình tự chạy lại khi bị kill: dịch vụ tự đặt lại — đặt lại sau 2008 ms

--- Đo tài nguyên dịch vụ trong 60 giây ---
  RAM (working set): trung bình 32 MB, cao nhất 32.1 MB; CPU trung bình 0 % (trên 4 lõi)

--- TC28 Gỡ cài đặt ---
> UsbGuard.exe uninstall sai-mat-khau-123   (mã thoát 3)
  Sai mật khẩu quản trị.
[ĐẠT] TC28 Gỡ với sai mật khẩu bị từ chối — mã 3, trạng thái Running
> UsbGuard.exe uninstall ********   (mã thoát 0)
  Đã gỡ cài đặt UsbGuard và khôi phục cấu hình USB mặc định của Windows.
> sc.exe query UsbGuard   (mã thoát 1060)
  [SC] EnumQueryServicesStatus:OpenService FAILED 1060:
  The specified service does not exist as an installed service.
[ĐẠT] TC29 Gỡ đúng mật khẩu: dịch vụ tự dừng và bị xoá — mất 4694 ms, sc query trả 1060 (không còn dịch vụ)
[ĐẠT] TC30 Trả lại mặc định Windows sau khi gỡ — USBSTOR Start = 3, Deny_All = , khoá cấu hình còn: False, thư mục cài còn: False
[ĐẠT] TC34 Gỡ cài đặt chỉ xoá mục của UsbGuard, giữ chính sách có sẵn của công ty — còn mục UsbGuard: 0, DenyDeviceIDs = 1, mục công ty: USB\VID_DEAD&PID_BEEF

=== KẾT QUẢ: 47/47 ca ĐẠT ===
```
