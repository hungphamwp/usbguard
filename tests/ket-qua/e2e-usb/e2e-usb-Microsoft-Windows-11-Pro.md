# Kiểm thử cắm USB thật: Microsoft Windows 11 Pro

Phiên bản Windows: 10.0.26200 · Thời điểm: 2026-12-09 00:38:33 · Kết quả: **21/21 ca đạt**

USB: ổ QEMU usb-storage cắm nóng vào cổng xHCI (Windows nhận là USB flash disk thật: bus USB, driver USBSTOR).

| Mã | Ca kiểm thử | Kết quả | Chi tiết |
|---|---|---|---|
| E01 | Trước khi cài: cắm USB thì Windows nhận ổ và ghi được file | Đạt | bus=USB, có ký tự ổ sau 3 ms, ghi file sau 3 ms |
| E02 | Cài bằng setup.exe: dịch vụ chạy, bật đủ 3 tầng chặn, có lối tắt Start Menu | Đạt | mã thoát 0, dịch vụ Running, USBSTOR Start=4, DenyDeviceIDs=1, lối tắt=True |
| E03 | Chặn tất cả: cắm USB không dùng được (không có ổ, không ghi được) | Đạt | thấy ký tự ổ: không lần nào, ghi được: False, thiết bị USB: Error / CM_PROB_DISABLED_SERVICE |
| E04 | Chặn tất cả: dịch vụ ghi nhật ký và báo người dùng | Đạt | 2026-12-09 00:32:42 [WARN] Đã chặn thiết bị USB lưu trữ (Windows không nạp driver, mã lỗi thiết bị 32): USB Mass Storage Device / ID: USB\VID_46F4&PID_0001\UGBLOCK0001 |
| E05 | Chuột, bàn phím vẫn hoạt động; cắm bàn phím USB mới vẫn nhận | Đạt | trước 3 thiết bị (lỗi 0), sau khi cắm bàn phím USB 4 (lỗi 0): Standard PS/2 Keyboard=OK; HID-compliant mouse=OK; HID Keyboard Device=OK; PS/2 Compatible Mouse=OK |
| E06 | Tạm dừng: USB đang cắm (đang bị chặn) tự dùng được, không cần rút ra | Đạt | ghi được sau 0 ms kể từ lệnh tạm dừng |
| E07 | Bật lại chặn khi USB đang mở file: USB vẫn bị chặn | Đạt | còn ổ sau 25 giây: False; thiết bị bị vô hiệu hoá:  |
| E08 | Lệnh devices thấy USB đang bị chặn và gợi ý đúng số serial | Đạt |  |
| E09 | Thêm serial vào whitelist: USB đó dùng được (không cần rút ra) | Đạt | ghi được sau 162 ms |
| E10 | Danh sách cho phép: USB lạ bị gỡ, ổ tồn tại tối đa 2 giây | Đạt | ổ xuất hiện không lần nào, ghi được: False |
| E11 | Danh sách cho phép: USB được phép vẫn dùng bình thường | Đạt |  |
| E12 | Rút USB được phép ra cắm lại vẫn dùng được | Đạt | ghi được sau 0 ms |
| E13 | Xoá khỏi whitelist: USB đang cắm bị chặn lại ngay | Đạt | còn ổ: False |
| E18 | USB bị chặn khi đang cắm (Windows đã tháo) vẫn hiện trong danh sách thiết bị | Đạt |  |
| E19 | Cho phép lại USB đang bị tháo: tự hiện lại trong This PC, không cần rút ra cắm lại | Đạt | ghi được sau 0 ms; nhật ký: 2026-12-09 00:35:56 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device / USB\VID_46F4&PID_0001\UGALLOW0002 / cổng 3 |
| E20 | Tạm dừng khi USB đang bị tháo: tự dùng được, không cần rút ra cắm lại | Đạt | ghi được sau 126 ms |
| E14 | Kill dịch vụ khi USB đang cắm: Windows tự chạy lại, USB vẫn không dùng được | Đạt | dịch vụ: Running |
| E15 | Trình gỡ của bộ cài, sai mật khẩu: không gỡ được | Đạt |  |
| E16 | Gỡ đúng mật khẩu: xoá dịch vụ, file, mục Apps & features, trả lại cấu hình USB | Đạt | USBSTOR Start=3, còn DenyDeviceIDs: False, còn mục gỡ cài đặt: 0, còn file: False |
| E21 | Gỡ cài đặt khi USB đang cắm và bị chặn: USB tự dùng được, không cần rút ra cắm lại | Đạt | ghi được sau 0 ms |
| E17 | Sau khi gỡ: cắm USB dùng lại bình thường | Đạt | ghi được sau 0 ms |

## Nhật ký chạy
```
00:31:40.990 === KIỂM THỬ CẮM USB THẬT (QEMU usb-storage) ===
00:31:41.186 Máy: WIN-GGMU2FO6F1K | Microsoft Windows 11 Pro 10.0.26200 | quyền Administrator: True
00:32:07.103   [host] plug A
00:32:07.799   theo dõi USB A {"disk_dau":3,"disk_cuoi":3,"vol_dau":3,"vol_cuoi":3,"ghi_duoc":true,"ghi_ms":3,"con_disk":true,"con_vol":true}
00:32:14.289 [ĐẠT] E01 Trước khi cài: cắm USB thì Windows nhận ổ và ghi được file — bus=USB, có ký tự ổ sau 3 ms, ghi file sau 3 ms
00:32:20.338   [host] shot e01-truoc-khi-cai
00:32:25.546   [host] unplug A
00:32:40.799 [ĐẠT] E02 Cài bằng setup.exe: dịch vụ chạy, bật đủ 3 tầng chặn, có lối tắt Start Menu — mã thoát 0, dịch vụ Running, USBSTOR Start=4, DenyDeviceIDs=1, lối tắt=True
00:32:47.084   [host] plug A
00:33:02.206   theo dõi USB A {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:33:08.272   [host] shot e03-thong-bao-chan-usb
00:33:08.374 [ĐẠT] E03 Chặn tất cả: cắm USB không dùng được (không có ổ, không ghi được) — thấy ký tự ổ: không lần nào, ghi được: False, thiết bị USB: Error / CM_PROB_DISABLED_SERVICE
00:33:08.442 [ĐẠT] E04 Chặn tất cả: dịch vụ ghi nhật ký và báo người dùng — 2026-12-09 00:32:42 [WARN] Đã chặn thiết bị USB lưu trữ (Windows không nạp driver, mã lỗi thiết bị 32): USB Mass Storage Device | ID: USB\VID_46F4&PID_0001\UGBLOCK0001
00:33:13.649   [host] plug K
00:33:25.949 [ĐẠT] E05 Chuột, bàn phím vẫn hoạt động; cắm bàn phím USB mới vẫn nhận — trước 3 thiết bị (lỗi 0), sau khi cắm bàn phím USB 4 (lỗi 0): Standard PS/2 Keyboard=OK; HID-compliant mouse=OK; HID Keyboard Device=OK; PS/2 Compatible Mouse=OK
00:33:31.159   [host] unplug K
00:33:35.434   > UsbGuard.exe pause 10 MatKhauE2E@2026 (mã 0)
00:33:35.611   theo dõi USB A {"disk_dau":0,"disk_cuoi":0,"vol_dau":0,"vol_cuoi":0,"ghi_duoc":true,"ghi_ms":0,"con_disk":true,"con_vol":true}
00:33:35.651 [ĐẠT] E06 Tạm dừng: USB đang cắm (đang bị chặn) tự dùng được, không cần rút ra — ghi được sau 0 ms kể từ lệnh tạm dừng
00:33:38.291   > UsbGuard.exe resume MatKhauE2E@2026 (mã 0)
00:33:38.845   theo dõi USB A {"disk_dau":0,"disk_cuoi":341,"vol_dau":0,"vol_cuoi":341,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:33:38.892   nhật ký UsbGuard: 2026-12-09 00:32:34 [WARN] Đã gỡ thiết bị USB không được phép: QEMU QEMU HARDDISK | ID: USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\1-0000:00:02.0-2&0 ; USB\VID_46F4&PID_0001\1-0000:00:02.0-2 ; 1-0000:00:02.0-2 2026-12-09 00:33:38 [WARN] Đã gỡ thiết bị USB không được phép: QEMU QEMU HARDDISK | ID: USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\1-0000:00:02.0-2&0 ; USB\VID_46F4&PID_0001\1-0000:00:02.0-2 ; 1-0000:00:02.0-2
00:33:38.938 [ĐẠT] E07 Bật lại chặn khi USB đang mở file: USB vẫn bị chặn — còn ổ sau 25 giây: False; thiết bị bị vô hiệu hoá: 
00:33:44.159   [host] unplug A
00:33:51.386   [host] plug B
00:33:57.870   > UsbGuard.exe devices (mã 0)
00:33:57.902 ß╗ö USB ─æang cß║»m: 0
Thiß║┐t bß╗ï USB l╞░u trß╗» ─æang cß║»m (kß╗â cß║ú ─æang bß╗ï chß║╖n): 2
- QEMU USB HARDDRIVE  [bß╗ï chß║╖n (m├ú 1)]
    ID: USB\VID_46F4&PID_0001\UGALLOW0002
    Gß╗úi ├╜ th├¬m whitelist: UGALLOW0002
    Cß╗òng: 4 tr├¬n hub USB\ROOT_HUB30\4&1D3628F5&0&0
- USB Mass Storage Device  [bß╗ï chß║╖n (m├ú 47)]
    ID: USB\VID_46F4&PID_0001\1-0000:00:02.0-2
    Gß╗úi ├╜ th├¬m whitelist: 1-0000:00:02.0-2
    Cß╗òng: 2 tr├¬n hub USB\ROOT_HUB30\4&10DC1CB6&0&0
00:33:57.942 [ĐẠT] E08 Lệnh devices thấy USB đang bị chặn và gợi ý đúng số serial — 
00:34:00.145   > UsbGuard.exe whitelist add UGALLOW0002 MatKhauE2E@2026 (mã 0)
00:34:00.449   theo dõi USB B {"disk_dau":162,"disk_cuoi":162,"vol_dau":162,"vol_cuoi":162,"ghi_duoc":true,"ghi_ms":162,"con_disk":true,"con_vol":true}
00:34:00.483 [ĐẠT] E09 Thêm serial vào whitelist: USB đó dùng được (không cần rút ra) — ghi được sau 162 ms
00:34:06.499   [host] plug A
00:34:46.577   theo dõi USB A {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:34:46.659   nhật ký UsbGuard: 2026-12-09 00:34:02 [WARN] Đã gỡ thiết bị USB không được phép: QEMU QEMU HARDDISK | ID: USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\UGBLOCK0001&0 ; USB\VID_46F4&PID_0001\UGBLOCK0001 ; UGBLOCK0001
00:34:52.710   [host] shot e10-whitelist-chan-usb-la
00:34:52.732 [ĐẠT] E10 Danh sách cho phép: USB lạ bị gỡ, ổ tồn tại tối đa 2 giây — ổ xuất hiện không lần nào, ghi được: False
00:34:52.770 [ĐẠT] E11 Danh sách cho phép: USB được phép vẫn dùng bình thường — 
00:35:07.943   [host] shot gui-quan-ly
00:35:13.168   [host] unplug A
00:35:20.356   [host] unplug B
00:35:27.562   [host] plug B
00:35:27.641   theo dõi USB B {"disk_dau":0,"disk_cuoi":0,"vol_dau":0,"vol_cuoi":0,"ghi_duoc":true,"ghi_ms":0,"con_disk":true,"con_vol":true}
00:35:27.667 [ĐẠT] E12 Rút USB được phép ra cắm lại vẫn dùng được — ghi được sau 0 ms
00:35:29.833   > UsbGuard.exe whitelist remove UGALLOW0002 MatKhauE2E@2026 (mã 0)
00:35:49.926   theo dõi USB B {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:35:49.970 [ĐẠT] E13 Xoá khỏi whitelist: USB đang cắm bị chặn lại ngay — còn ổ: False
00:35:54.422   > UsbGuard.exe devices (mã 0)
00:35:54.448 ß╗ö USB ─æang cß║»m: 0
Thiß║┐t bß╗ï USB l╞░u trß╗» ─æang cß║»m (kß╗â cß║ú ─æang bß╗ï chß║╖n): 2
- USB Mass Storage Device  [bß╗ï chß║╖n (m├ú 47)]
    ID: USB\VID_46F4&PID_0001\UGALLOW0002
    Gß╗úi ├╜ th├¬m whitelist: UGALLOW0002
    Cß╗òng: 3 tr├¬n hub USB\ROOT_HUB30\4&1D3628F5&0&0
- USB Mass Storage Device  [bß╗ï chß║╖n (m├ú 47)]
    ID: USB\VID_46F4&PID_0001\1-0000:00:02.0-2
    Gß╗úi ├╜ th├¬m whitelist: 1-0000:00:02.0-2
    Cß╗òng: 2 tr├¬n hub USB\ROOT_HUB30\4&10DC1CB6&0&0
00:35:54.480 [ĐẠT] E18 USB bị chặn khi đang cắm (Windows đã tháo) vẫn hiện trong danh sách thiết bị — 
00:35:56.384   > UsbGuard.exe whitelist add UGALLOW0002 MatKhauE2E@2026 (mã 0)
00:35:56.523   theo dõi USB B {"disk_dau":0,"disk_cuoi":0,"vol_dau":0,"vol_cuoi":0,"ghi_duoc":true,"ghi_ms":0,"con_disk":true,"con_vol":true}
00:35:56.559   nhật ký dịch vụ: 2026-12-09 00:33:46 [WARN] Đã chặn thiết bị USB lưu trữ (Windows không nạp driver, mã lỗi thiết bị 1): QEMU USB HARDDRIVE | ID: USB\VID_46F4&PID_0001\UGALLOW0002 || 2026-12-09 00:34:00 [INFO] Thêm whitelist: UGALLOW0002 (qua dòng lệnh). || 2026-12-09 00:34:00 [INFO] Chế độ: DANH SÁCH CHO PHÉP (1 mục) || 2026-12-09 00:34:00 [INFO] Cho Windows cài lại USB từng bị cấm cài (đang cắm): USB\VID_46F4&PID_0001\UGALLOW0002 (mã 0) || 2026-12-09 00:34:02 [WARN] Đã gỡ thiết bị USB không được phép: QEMU QEMU HARDDISK | ID: USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\UGBLOCK0001&0 ; USB\VID_46F4&PID_0001\UGBLOCK0001 ; UGBLOCK0001 || 2026-12-09 00:35:29 [INFO] Xoá whitelist: UGALLOW0002 (qua dòng lệnh). || 2026-12-09 00:35:29 [INFO] Chế độ: CHẶN TẤT CẢ || 2026-12-09 00:35:29 [WARN] Đã gỡ thiết bị USB không được phép: QEMU QEMU HARDDISK | ID: USBSTOR\DISK&VEN_QEMU&PROD_QEMU_HARDDISK&REV_2.5+\UGALLOW0002&0 ; USB\VID_46F4&PID_0001\UGALLOW0002 ; UGALLOW0002 || 2026-12-09 00:35:56 [INFO] Thêm whitelist: UGALLOW0002 (qua dòng lệnh). || 2026-12-09 00:35:56 [INFO] Chế độ: DANH SÁCH CHO PHÉP (1 mục) || 2026-12-09 00:35:56 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device | USB\VID_46F4&PID_0001\UGALLOW0002 | cổng 3 || 
00:35:57.076   > UsbGuard.exe devices (mã 0)
00:35:57.102 ß╗ö USB ─æang cß║»m: 1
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
00:35:57.136 [ĐẠT] E19 Cho phép lại USB đang bị tháo: tự hiện lại trong This PC, không cần rút ra cắm lại — ghi được sau 0 ms; nhật ký: 2026-12-09 00:35:56 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device | USB\VID_46F4&PID_0001\UGALLOW0002 | cổng 3
00:35:59.034   > UsbGuard.exe whitelist remove UGALLOW0002 MatKhauE2E@2026 (mã 0)
00:36:19.239   theo dõi USB B {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:36:21.143   > UsbGuard.exe pause 5 MatKhauE2E@2026 (mã 0)
00:36:21.718   theo dõi USB B {"disk_dau":126,"disk_cuoi":126,"vol_dau":126,"vol_cuoi":126,"ghi_duoc":true,"ghi_ms":126,"con_disk":true,"con_vol":true}
00:36:21.748   nhật ký dịch vụ: 2026-12-09 00:35:56 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device | USB\VID_46F4&PID_0001\UGALLOW0002 | cổng 3 || 2026-12-09 00:35:59 [INFO] Xoá whitelist: UGALLOW0002 (qua dòng lệnh). || 2026-12-09 00:35:59 [INFO] Chế độ: CHẶN TẤT CẢ || 2026-12-09 00:36:21 [INFO] Tạm dừng chặn USB trong 5 phút (qua dòng lệnh). || 2026-12-09 00:36:21 [INFO] Chế độ: TẠM DỪNG || 2026-12-09 00:36:21 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device | USB\VID_46F4&PID_0001\UGALLOW0002 | cổng 3 || 2026-12-09 00:36:21 [INFO] USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): USB Mass Storage Device | USB\VID_46F4&PID_0001\1-0000:00:02.0-2 | cổng 2 || 
00:36:21.767 [ĐẠT] E20 Tạm dừng khi USB đang bị tháo: tự dùng được, không cần rút ra cắm lại — ghi được sau 126 ms
00:36:23.719   > UsbGuard.exe resume MatKhauE2E@2026 (mã 0)
00:36:24.049   theo dõi USB B {"disk_dau":0,"disk_cuoi":0,"vol_dau":0,"vol_cuoi":0,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:36:29.205   [host] unplug B
00:36:36.438   [host] plug A
00:36:49.501 [ĐẠT] E14 Kill dịch vụ khi USB đang cắm: Windows tự chạy lại, USB vẫn không dùng được — dịch vụ: Running
00:36:54.683   [host] unplug A
00:37:22.625 [ĐẠT] E15 Trình gỡ của bộ cài, sai mật khẩu: không gỡ được — 
00:37:27.823   [host] plug A
00:37:33.873   theo dõi USB A {"disk_dau":null,"disk_cuoi":null,"vol_dau":null,"vol_cuoi":null,"ghi_duoc":false,"ghi_ms":null,"con_disk":false,"con_vol":false}
00:37:33.911   trước khi gỡ, USB A dùng được: False
00:37:46.025 [ĐẠT] E16 Gỡ đúng mật khẩu: xoá dịch vụ, file, mục Apps & features, trả lại cấu hình USB — USBSTOR Start=3, còn DenyDeviceIDs: False, còn mục gỡ cài đặt: 0, còn file: False
00:37:46.101   theo dõi USB A {"disk_dau":0,"disk_cuoi":0,"vol_dau":0,"vol_cuoi":0,"ghi_duoc":true,"ghi_ms":0,"con_disk":true,"con_vol":true}
00:37:46.121 [ĐẠT] E21 Gỡ cài đặt khi USB đang cắm và bị chặn: USB tự dùng được, không cần rút ra cắm lại — ghi được sau 0 ms
00:37:51.319   [host] unplug A
00:37:58.499   [host] plug A
00:38:14.677   theo dõi USB A {"disk_dau":0,"disk_cuoi":0,"vol_dau":0,"vol_cuoi":0,"ghi_duoc":true,"ghi_ms":0,"con_disk":true,"con_vol":true}
00:38:14.715 [ĐẠT] E17 Sau khi gỡ: cắm USB dùng lại bình thường — ghi được sau 0 ms
00:38:19.907   [host] unplug A
00:38:32.936   [host] shot setup-1-dieu-khoan
00:38:33.091   đã chụp giao diện bộ cài
00:38:33.234 === KẾT QUẢ: 21/21 ca ĐẠT ===
```
