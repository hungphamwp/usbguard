# Kiểm thử cắm USB thật: Microsoft Windows 10 Pro

Phiên bản Windows: 10.0.19045 · Thời điểm: 2026-12-09 00:31:28 · Kết quả: **21/21 ca đạt**

USB: ổ QEMU usb-storage cắm nóng vào cổng xHCI (Windows nhận là USB flash disk thật: bus USB, driver USBSTOR).

| Mã | Ca kiểm thử | Kết quả | Chi tiết |
|---|---|---|---|
| E01 | Trước khi cài: cắm USB thì Windows nhận ổ và ghi được file | Đạt | bus=USB, có ký tự ổ sau 3 ms, ghi file sau 3 ms |
| E02 | Cài bằng setup.exe: dịch vụ chạy, bật đủ 3 tầng chặn, có lối tắt Start Menu | Đạt | mã thoát 0, dịch vụ Running, USBSTOR Start=4, DenyDeviceIDs=1, lối tắt=True |
| E03 | Chặn tất cả: cắm USB không dùng được (không có ổ, không ghi được) | Đạt | thấy ký tự ổ: không lần nào, ghi được: False, thiết bị USB: Error / CM_PROB_DISABLED_SERVICE |
| E04 | Chặn tất cả: dịch vụ ghi nhật ký và báo người dùng | Đạt | 2026-12-09 00:25:23 [WARN] Đã chặn thiết bị USB lưu trữ (Windows không nạp driver, mã lỗi thiết bị 32): USB Mass Storage Device / ID: USB\VID_46F4&PID_0001\UGBLOCK0001 |
| E05 | Chuột, bàn phím vẫn hoạt động; cắm bàn phím USB mới vẫn nhận | Đạt | trước 3 thiết bị (lỗi 0), sau khi cắm bàn phím USB 4 (lỗi 0): Standard PS/2 Keyboard=OK; HID-compliant mouse=OK; HID Keyboard Device=OK; PS/2 Compatible Mouse=OK |
| E06 | Tạm dừng: USB đang cắm (đang bị chặn) tự dùng được, không cần rút ra | Đạt | ghi được sau 145 ms kể từ lệnh tạm dừng |
| E07 | Bật lại chặn khi USB đang mở file: USB vẫn bị chặn | Đạt | còn ổ sau 25 giây: False; thiết bị bị vô hiệu hoá:  |
| E08 | Lệnh devices thấy USB đang bị chặn và gợi ý đúng số serial | Đạt |  |
| E09 | Thêm serial vào whitelist: USB đó dùng được (không cần rút ra) | Đạt | ghi được sau 122 ms |
| E10 | Danh sách cho phép: USB lạ bị gỡ, ổ tồn tại tối đa 2 giây | Đạt | ổ xuất hiện không lần nào, ghi được: False |
| E11 | Danh sách cho phép: USB được phép vẫn dùng bình thường | Đạt |  |
| E12 | Rút USB được phép ra cắm lại vẫn dùng được | Đạt | ghi được sau 0 ms |
| E13 | Xoá khỏi whitelist: USB đang cắm bị chặn lại ngay | Đạt | còn ổ: False |
| E18 | USB bị chặn khi đang cắm (Windows đã tháo) vẫn hiện trong danh sách thiết bị | Đạt |  |
| E19 | Cho phép lại USB đang bị tháo: tự hiện lại trong This PC, không cần rút ra cắm lại | Đạt | ghi được sau 0 ms; nhật ký: 2026-12-09 00:28:44 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device / USB\VID_46F4&PID_0001\UGALLOW0002 / cổng 3 |
| E20 | Tạm dừng khi USB đang bị tháo: tự dùng được, không cần rút ra cắm lại | Đạt | ghi được sau 135 ms |
| E14 | Kill dịch vụ khi USB đang cắm: Windows tự chạy lại, USB vẫn không dùng được | Đạt | dịch vụ: Running |
| E15 | Trình gỡ của bộ cài, sai mật khẩu: không gỡ được | Đạt |  |
| E16 | Gỡ đúng mật khẩu: xoá dịch vụ, file, mục Apps & features, trả lại cấu hình USB | Đạt | USBSTOR Start=3, còn DenyDeviceIDs: False, còn mục gỡ cài đặt: 0, còn file: False |
| E21 | Gỡ cài đặt khi USB đang cắm và bị chặn: USB tự dùng được, không cần rút ra cắm lại | Đạt | ghi được sau 0 ms |
| E17 | Sau khi gỡ: cắm USB dùng lại bình thường | Đạt | ghi được sau 0 ms |

## Nhật ký chạy
```
00:24:17.910 === KIỂM THỬ CẮM USB THẬT (QEMU usb-storage) ===
00:24:18.426 Máy: DOCKERW-OMPAH7J | Microsoft Windows 10 Pro 10.0.19045 | quyền Administrator: True
00:24:44.539   [host] plug A
00:24:44.976   theo dõi USB A {"disk_dau":3,"disk_cuoi":3,"vol_dau":3,"vol_cuoi":3,"ghi_duoc":true,"ghi_ms":3,"con_disk":true,"con_vol":true}
00:24:48.804 [ĐẠT] E01 Trước khi cài: cắm USB thì Windows nhận ổ và ghi được file — bus=USB, có ký tự ổ sau 3 ms, ghi file sau 3 ms
00:24:54.710   [host] shot e01-truoc-khi-cai
00:24:59.804   [host] unplug A
00:25:20.773 [ĐẠT] E02 Cài bằng setup.exe: dịch vụ chạy, bật đủ 3 tầng chặn, có lối tắt Start Menu — mã thoát 0, dịch vụ Running, USBSTOR Start=4, DenyDeviceIDs=1, lối tắt=True
00:25:26.914   [host] plug A
00:25:42.148   theo dõi USB A {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:25:48.347   [host] shot e03-thong-bao-chan-usb
00:25:48.394 [ĐẠT] E03 Chặn tất cả: cắm USB không dùng được (không có ổ, không ghi được) — thấy ký tự ổ: không lần nào, ghi được: False, thiết bị USB: Error / CM_PROB_DISABLED_SERVICE
00:25:48.425 [ĐẠT] E04 Chặn tất cả: dịch vụ ghi nhật ký và báo người dùng — 2026-12-09 00:25:23 [WARN] Đã chặn thiết bị USB lưu trữ (Windows không nạp driver, mã lỗi thiết bị 32): USB Mass Storage Device | ID: USB\VID_46F4&PID_0001\UGBLOCK0001
00:25:53.659   [host] plug K
00:26:05.867 [ĐẠT] E05 Chuột, bàn phím vẫn hoạt động; cắm bàn phím USB mới vẫn nhận — trước 3 thiết bị (lỗi 0), sau khi cắm bàn phím USB 4 (lỗi 0): Standard PS/2 Keyboard=OK; HID-compliant mouse=OK; HID Keyboard Device=OK; PS/2 Compatible Mouse=OK
00:26:10.976   [host] unplug K
00:26:17.585   > UsbGuard.exe pause 10 MatKhauE2E@2026 (mã 0)
00:26:17.835   theo dõi USB A {"disk_dau":145,"disk_cuoi":145,"vol_dau":145,"vol_cuoi":145,"ghi_duoc":true,"ghi_ms":145,"con_disk":true,"con_vol":true}
00:26:17.851 [ĐẠT] E06 Tạm dừng: USB đang cắm (đang bị chặn) tự dùng được, không cần rút ra — ghi được sau 145 ms kể từ lệnh tạm dừng
00:26:22.465   > UsbGuard.exe resume MatKhauE2E@2026 (mã 0)
00:26:22.967   theo dõi USB A {"disk_dau":0,"disk_cuoi":311,"vol_dau":0,"vol_cuoi":311,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:26:22.999   nhật ký UsbGuard: 2026-12-09 00:25:09 [WARN] Đã gỡ thiết bị USB không được phép: QEMU QEMU HARDDISK | ID: USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\1-0000:00:02.0-2&0 ; USB\VID_46F4&PID_0001\1-0000:00:02.0-2 ; 1-0000:00:02.0-2 2026-12-09 00:26:22 [WARN] Đã gỡ thiết bị USB không được phép: QEMU QEMU HARDDISK | ID: USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\1-0000:00:02.0-2&0 ; USB\VID_46F4&PID_0001\1-0000:00:02.0-2 ; 1-0000:00:02.0-2
00:26:23.037 [ĐẠT] E07 Bật lại chặn khi USB đang mở file: USB vẫn bị chặn — còn ổ sau 25 giây: False; thiết bị bị vô hiệu hoá: 
00:26:28.167   [host] unplug A
00:26:35.298   [host] plug B
00:26:41.952   > UsbGuard.exe devices (mã 0)
00:26:42.037 ß╗ö USB ─æang cß║»m: 0
Thiß║┐t bß╗ï USB l╞░u trß╗» ─æang cß║»m (kß╗â cß║ú ─æang bß╗ï chß║╖n): 2
- QEMU USB HARDDRIVE  [bß╗ï chß║╖n (m├ú 1)]
    ID: USB\VID_46F4&PID_0001\UGALLOW0002
    Gß╗úi ├╜ th├¬m whitelist: UGALLOW0002
    Cß╗òng: 4 tr├¬n hub USB\ROOT_HUB30\4&1D3628F5&0&0
- USB Mass Storage Device  [bß╗ï chß║╖n (m├ú 47)]
    ID: USB\VID_46F4&PID_0001\1-0000:00:02.0-2
    Gß╗úi ├╜ th├¬m whitelist: 1-0000:00:02.0-2
    Cß╗òng: 2 tr├¬n hub USB\ROOT_HUB30\4&10DC1CB6&0&0
00:26:42.052 [ĐẠT] E08 Lệnh devices thấy USB đang bị chặn và gợi ý đúng số serial — 
00:26:46.111   > UsbGuard.exe whitelist add UGALLOW0002 MatKhauE2E@2026 (mã 0)
00:26:46.428   theo dõi USB B {"disk_dau":null,"disk_cuoi":null,"vol_dau":122,"vol_cuoi":122,"ghi_duoc":true,"ghi_ms":122,"con_disk":false,"con_vol":true}
00:26:46.497 [ĐẠT] E09 Thêm serial vào whitelist: USB đó dùng được (không cần rút ra) — ghi được sau 122 ms
00:26:52.345   [host] plug A
00:27:32.416   theo dõi USB A {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:27:32.432   nhật ký UsbGuard: 2026-12-09 00:26:48 [WARN] Đã gỡ thiết bị USB không được phép: QEMU QEMU HARDDISK | ID: USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\UGBLOCK0001&0 ; USB\VID_46F4&PID_0001\UGBLOCK0001 ; UGBLOCK0001
00:27:38.338   [host] shot e10-whitelist-chan-usb-la
00:27:38.354 [ĐẠT] E10 Danh sách cho phép: USB lạ bị gỡ, ổ tồn tại tối đa 2 giây — ổ xuất hiện không lần nào, ghi được: False
00:27:38.369 [ĐẠT] E11 Danh sách cho phép: USB được phép vẫn dùng bình thường — 
00:27:53.010   [host] shot gui-quan-ly
00:27:58.151   [host] unplug A
00:28:05.244   [host] unplug B
00:28:12.351   [host] plug B
00:28:12.389   theo dõi USB B {"disk_dau":0,"disk_cuoi":0,"vol_dau":0,"vol_cuoi":0,"ghi_duoc":true,"ghi_ms":0,"con_disk":true,"con_vol":true}
00:28:12.404 [ĐẠT] E12 Rút USB được phép ra cắm lại vẫn dùng được — ghi được sau 0 ms
00:28:16.239   > UsbGuard.exe whitelist remove UGALLOW0002 MatKhauE2E@2026 (mã 0)
00:28:36.321   theo dõi USB B {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:28:36.337 [ĐẠT] E13 Xoá khỏi whitelist: USB đang cắm bị chặn lại ngay — còn ổ: False
00:28:40.805   > UsbGuard.exe devices (mã 0)
00:28:40.821 ß╗ö USB ─æang cß║»m: 0
Thiß║┐t bß╗ï USB l╞░u trß╗» ─æang cß║»m (kß╗â cß║ú ─æang bß╗ï chß║╖n): 2
- USB Mass Storage Device  [bß╗ï chß║╖n (m├ú 47)]
    ID: USB\VID_46F4&PID_0001\UGALLOW0002
    Gß╗úi ├╜ th├¬m whitelist: UGALLOW0002
    Cß╗òng: 3 tr├¬n hub USB\ROOT_HUB30\4&1D3628F5&0&0
- USB Mass Storage Device  [bß╗ï chß║╖n (m├ú 47)]
    ID: USB\VID_46F4&PID_0001\1-0000:00:02.0-2
    Gß╗úi ├╜ th├¬m whitelist: 1-0000:00:02.0-2
    Cß╗òng: 2 tr├¬n hub USB\ROOT_HUB30\4&10DC1CB6&0&0
00:28:40.837 [ĐẠT] E18 USB bị chặn khi đang cắm (Windows đã tháo) vẫn hiện trong danh sách thiết bị — 
00:28:44.587   > UsbGuard.exe whitelist add UGALLOW0002 MatKhauE2E@2026 (mã 0)
00:28:44.696   theo dõi USB B {"disk_dau":0,"disk_cuoi":0,"vol_dau":0,"vol_cuoi":0,"ghi_duoc":true,"ghi_ms":0,"con_disk":true,"con_vol":true}
00:28:44.727   nhật ký dịch vụ: 2026-12-09 00:26:32 [WARN] Đã chặn thiết bị USB lưu trữ (Windows không nạp driver, mã lỗi thiết bị 1): QEMU USB HARDDRIVE | ID: USB\VID_46F4&PID_0001\UGALLOW0002 || 2026-12-09 00:26:46 [INFO] Thêm whitelist: UGALLOW0002 (qua dòng lệnh). || 2026-12-09 00:26:46 [INFO] Chế độ: DANH SÁCH CHO PHÉP (1 mục) || 2026-12-09 00:26:46 [INFO] Cho Windows cài lại USB từng bị cấm cài (đang cắm): USB\VID_46F4&PID_0001\UGALLOW0002 (mã 0) || 2026-12-09 00:26:48 [WARN] Đã gỡ thiết bị USB không được phép: QEMU QEMU HARDDISK | ID: USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\UGBLOCK0001&0 ; USB\VID_46F4&PID_0001\UGBLOCK0001 ; UGBLOCK0001 || 2026-12-09 00:28:16 [INFO] Xoá whitelist: UGALLOW0002 (qua dòng lệnh). || 2026-12-09 00:28:16 [INFO] Chế độ: CHẶN TẤT CẢ || 2026-12-09 00:28:16 [WARN] Đã gỡ thiết bị USB không được phép: QEMU QEMU HARDDISK | ID: USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\UGALLOW0002&0 ; USB\VID_46F4&PID_0001\UGALLOW0002 ; UGALLOW0002 || 2026-12-09 00:28:44 [INFO] Thêm whitelist: UGALLOW0002 (qua dòng lệnh). || 2026-12-09 00:28:44 [INFO] Chế độ: DANH SÁCH CHO PHÉP (1 mục) || 2026-12-09 00:28:44 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device | USB\VID_46F4&PID_0001\UGALLOW0002 | cổng 3 || 
00:28:45.246   > UsbGuard.exe devices (mã 0)
00:28:45.262 ß╗ö USB ─æang cß║»m: 1
- QEMU QEMU HARDDISK  [bus USB]
    USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\UGALLOW0002&0
    USB\VID_46F4&PID_0001\UGALLOW0002
    UGALLOW0002
Thiß║┐t bß╗ï USB l╞░u trß╗» ─æang cß║»m (kß╗â cß║ú ─æang bß╗ï chß║╖n): 2
- USB Mass Storage Device  [─æ╞░ß╗úc ph├⌐p]
    ID: USB\VID_46F4&PID_0001\UGALLOW0002
    Gß╗úi ├╜ th├¬m whitelist: UGALLOW0002
    Cß╗òng: 3 tr├¬n hub USB\ROOT_HUB30\4&1D3628F5&0&0
- USB Mass Storage Device  [bß╗ï chß║╖n (m├ú 47)]
    ID: USB\VID_46F4&PID_0001\1-0000:00:02.0-2
    Gß╗úi ├╜ th├¬m whitelist: 1-0000:00:02.0-2
    Cß╗òng: 2 tr├¬n hub USB\ROOT_HUB30\4&10DC1CB6&0&0
00:28:45.293 [ĐẠT] E19 Cho phép lại USB đang bị tháo: tự hiện lại trong This PC, không cần rút ra cắm lại — ghi được sau 0 ms; nhật ký: 2026-12-09 00:28:44 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device | USB\VID_46F4&PID_0001\UGALLOW0002 | cổng 3
00:28:49.155   > UsbGuard.exe whitelist remove UGALLOW0002 MatKhauE2E@2026 (mã 0)
00:29:09.242   theo dõi USB B {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:29:12.992   > UsbGuard.exe pause 5 MatKhauE2E@2026 (mã 0)
00:29:13.322   theo dõi USB B {"disk_dau":135,"disk_cuoi":135,"vol_dau":135,"vol_cuoi":135,"ghi_duoc":true,"ghi_ms":135,"con_disk":true,"con_vol":true}
00:29:13.368   nhật ký dịch vụ: 2026-12-09 00:28:44 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device | USB\VID_46F4&PID_0001\UGALLOW0002 | cổng 3 || 2026-12-09 00:28:49 [INFO] Xoá whitelist: UGALLOW0002 (qua dòng lệnh). || 2026-12-09 00:28:49 [INFO] Chế độ: CHẶN TẤT CẢ || 2026-12-09 00:29:12 [INFO] Tạm dừng chặn USB trong 5 phút (qua dòng lệnh). || 2026-12-09 00:29:12 [INFO] Chế độ: TẠM DỪNG || 2026-12-09 00:29:12 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device | USB\VID_46F4&PID_0001\UGALLOW0002 | cổng 3 || 2026-12-09 00:29:12 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device | USB\VID_46F4&PID_0001\1-0000:00:02.0-2 | cổng 2 || 
00:29:13.400 [ĐẠT] E20 Tạm dừng khi USB đang bị tháo: tự dùng được, không cần rút ra cắm lại — ghi được sau 135 ms
00:29:17.310   > UsbGuard.exe resume MatKhauE2E@2026 (mã 0)
00:29:37.500   theo dõi USB B {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:29:42.594   [host] unplug B
00:29:49.672   [host] plug A
00:30:02.730 [ĐẠT] E14 Kill dịch vụ khi USB đang cắm: Windows tự chạy lại, USB vẫn không dùng được — dịch vụ: Running
00:30:07.824   [host] unplug A
00:30:34.902 [ĐẠT] E15 Trình gỡ của bộ cài, sai mật khẩu: không gỡ được — 
00:30:39.996   [host] plug A
00:30:46.018   theo dõi USB A {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:30:46.033   trước khi gỡ, USB A dùng được: False
00:30:59.139 [ĐẠT] E16 Gỡ đúng mật khẩu: xoá dịch vụ, file, mục Apps & features, trả lại cấu hình USB — USBSTOR Start=3, còn DenyDeviceIDs: False, còn mục gỡ cài đặt: 0, còn file: False
00:30:59.192   theo dõi USB A {"disk_dau":0,"disk_cuoi":0,"vol_dau":0,"vol_cuoi":0,"ghi_duoc":true,"ghi_ms":0,"con_disk":true,"con_vol":true}
00:30:59.208 [ĐẠT] E21 Gỡ cài đặt khi USB đang cắm và bị chặn: USB tự dùng được, không cần rút ra cắm lại — ghi được sau 0 ms
00:31:04.332   [host] unplug A
00:31:11.497   [host] plug A
00:31:11.544   theo dõi USB A {"disk_dau":0,"disk_cuoi":0,"vol_dau":0,"vol_cuoi":0,"ghi_duoc":true,"ghi_ms":0,"con_disk":true,"con_vol":true}
00:31:11.559 [ĐẠT] E17 Sau khi gỡ: cắm USB dùng lại bình thường — ghi được sau 0 ms
00:31:16.582   [host] unplug A
00:31:28.446   [host] shot setup-1-dieu-khoan
00:31:28.509   đã chụp giao diện bộ cài
00:31:28.681 === KẾT QUẢ: 21/21 ca ĐẠT ===
```
