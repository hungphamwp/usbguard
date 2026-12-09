using System;
using System.Diagnostics;
using System.IO;
using System.Reflection;
using System.Security.Principal;

namespace UsbGuard
{
    /// <summary>
    /// Cài đặt/gỡ cài đặt dịch vụ bằng sc.exe (cơ chế chuẩn của Windows).
    /// Dịch vụ chạy LocalSystem, khởi động tự động (auto). Theo phân quyền mặc định của Windows,
    /// chỉ tài khoản Administrator mới Start/Stop/Delete được service — người dùng thường chỉ xem trạng thái.
    /// Đây là lý do "không tắt được" (với người dùng thường), không phải cơ chế chống gỡ của chương trình.
    /// </summary>
    internal static class Installer
    {
        public static readonly string InstallDir =
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "UsbGuard");
        public static readonly string InstalledExe = Path.Combine(InstallDir, "UsbGuard.exe");

        public static bool IsAdmin()
        {
            using (var id = WindowsIdentity.GetCurrent())
                return new WindowsPrincipal(id).IsInRole(WindowsBuiltInRole.Administrator);
        }

        public static bool ServiceExists()
        {
            string o;
            return Sys.Run("sc.exe", "query " + Hardening.ServiceName, out o) != 1060;
        }

        public static int Install(string password)
        {
            if (!IsAdmin()) { Console.WriteLine("Cần chạy với quyền Administrator (Run as administrator)."); return 5; }
            if (!Whitelist.IsValidEntry(password) || password.Length < 8)
            {
                Console.WriteLine("Mật khẩu quản trị phải có ít nhất 8 ký tự.");
                return 1;
            }
            if (ServiceExists())
            {
                Console.WriteLine("UsbGuard đã được cài đặt. Dùng lệnh 'uninstall' trước nếu muốn cài lại.");
                return 1;
            }

            string self = Assembly.GetExecutingAssembly().Location;
            Directory.CreateDirectory(InstallDir);
            if (!string.Equals(Path.GetFullPath(self), InstalledExe, StringComparison.OrdinalIgnoreCase))
                File.Copy(self, InstalledExe, true);

            try
            {
                if (!EventLog.SourceExists(Log.EventSource))
                    EventLog.CreateEventSource(Log.EventSource, "Application");
            }
            catch (Exception ex) { Console.WriteLine("Cảnh báo: không tạo được nguồn Event Log: " + ex.Message); }

            try
            {
                if (Settings.Exists()) RemoveStaleKey();
                Settings.InitFirstTime(Auth.Hash(password));
                Settings.LockAclForInstall();
            }
            catch (Exception ex)
            {
                Console.WriteLine("Không ghi được cấu hình vào HKLM\\" + Settings.KeyPath + ": " + ex.Message);
                return 2;
            }

            string output;
            int rc = Sys.Run("sc.exe",
                "create " + Hardening.ServiceName + " binPath= \"" + InstalledExe + "\" " +
                "start= auto DisplayName= \"" + Hardening.DisplayName + "\"", out output);
            if (rc != 0)
            {
                Console.WriteLine("Tạo dịch vụ thất bại (mã " + rc + "): " + output);
                return 2;
            }
            Sys.Run("sc.exe", "description " + Hardening.ServiceName + " \"" + Hardening.Description + "\"");
            // Tự khởi động lại nếu service crash — hành vi hợp lệ, chuẩn Windows, không phải chống gỡ.
            Sys.Run("sc.exe", "failure " + Hardening.ServiceName + FailureArgs);
            LockServiceAcl();

            rc = Sys.Run("sc.exe", "start " + Hardening.ServiceName, out output);
            if (rc != 0 && rc != 1056)
            {
                Console.WriteLine("Cảnh báo: khởi động dịch vụ thất bại (mã " + rc + "): " + output);
            }

            for (int i = 0; i < 30 && !ServiceRunningNow(); i++) System.Threading.Thread.Sleep(500);   // chờ tối đa 15 giây cho dịch vụ chạy hẳn
            // Chờ dịch vụ mã hoá cấu hình và mở kênh điều khiển (để lệnh ngay sau khi cài dùng được luôn).
            for (int i = 0; i < 30; i++)
            {
                var st = ControlClient.Call("status", "cài đặt", null, 500);
                if (st.Ok) break;
                System.Threading.Thread.Sleep(500);
            }
            Log.Info("Đã cài đặt UsbGuard.");
            Console.WriteLine("Đã cài đặt và khởi động dịch vụ UsbGuard.");
            Console.WriteLine("Kiểm tra: UsbGuard.exe status");
            return 0;
        }

        /// <summary>
        /// Khoá cấu hình còn sót (dịch vụ đã bị xoá mà khoá vẫn còn, đang ở quyền "SYSTEM sở hữu, admin chỉ đọc"):
        /// admin lấy lại quyền sở hữu rồi xoá. Chỉ làm khi KHÔNG có dịch vụ UsbGuard (Install đã kiểm tra).
        /// </summary>
        private static void RemoveStaleKey()
        {
            try { Settings.Delete(); return; } catch (UnauthorizedAccessException) { } catch (System.Security.SecurityException) { }
            Acl.EnableRecoveryPrivileges();
            Acl.LockKey(Settings.KeyPath, true);
            Settings.Delete();
        }

        /// <summary>
        /// Quyền trên dịch vụ: giống mặc định của Windows nhưng nhóm Administrators KHÔNG có quyền đổi cấu hình (DC),
        /// nên services.msc / sc config đổi Startup type thành Disabled bị từ chối (lỗi 5). Chỉ SYSTEM (chính dịch vụ) có DC.
        /// Administrators vẫn khởi động (RP), xoá (SD) và đổi quyền (WD) được: trình gỡ cài đặt trả lại quyền mặc định trước khi gỡ.
        /// SYSTEM thuộc nhóm Administrators nên không dùng ACE từ chối (sẽ chặn luôn SYSTEM), chỉ bỏ DC khỏi ACE cho phép.
        /// </summary>
        public const string LockedSddl = "D:(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;SY)(A;;CCLCSWRPWPDTLOCRSDRCWDWO;;;BA)(A;;CCLCSWLOCRRC;;;IU)(A;;CCLCSWLOCRRC;;;SU)";
        public const string DefaultSddl = "D:(A;;CCLCSWRPWPDTLOCRRC;;;SY)(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;BA)(A;;CCLCSWLOCRRC;;;IU)(A;;CCLCSWLOCRRC;;;SU)";

        public static int LockServiceAcl() { return Sys.Run("sc.exe", "sdset " + Hardening.ServiceName + " " + LockedSddl); }

        private const string FailureArgs = " reset= 86400 actions= restart/5000/restart/30000/\"\"/0";

        /// <summary>
        /// Admin đổi "Startup type" của dịch vụ trong services.msc (Disabled/Manual) hoặc xoá cấu hình tự chạy lại:
        /// trả lại Automatic + restart khi bị kill. Đổi kiểu khởi động không cần dừng dịch vụ nên CanStop = false không chặn được,
        /// phải tự sửa. Trả về mô tả những gì đã sửa (rỗng nếu không phải sửa).
        /// </summary>
        public static string RepairServiceConfig()
        {
            int start = -1; bool hasFailure;
            using (var hk = Reg.Hklm())
            using (var k = hk.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\" + Hardening.ServiceName))
            {
                if (k == null) return "";
                var v = k.GetValue("Start");
                if (v is int) start = (int)v;
                // SERVICE_FAILURE_ACTIONS lưu dạng nhị phân: số hành động ở byte 12, hành động đầu (loại, chờ) từ byte 20; 1 = RESTART.
                var b = k.GetValue("FailureActions") as byte[];
                hasFailure = b != null && b.Length >= 28 && BitConverter.ToInt32(b, 12) > 0 && BitConverter.ToInt32(b, 20) == 1;
            }
            string fixedWhat = "";
            if (start != 2)
            {
                if (Sys.Run("sc.exe", "config " + Hardening.ServiceName + " start= auto") != 0)
                {
                    using (var hk = Reg.Hklm())
                    using (var k = hk.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\" + Hardening.ServiceName, true))
                        if (k != null) k.SetValue("Start", 2, Microsoft.Win32.RegistryValueKind.DWord);
                }
                fixedWhat = "kiểu khởi động " + (start == 4 ? "Disabled" : start == 3 ? "Manual" : "Start=" + start) + " → Automatic";
            }
            if (!hasFailure)
            {
                Sys.Run("sc.exe", "failure " + Hardening.ServiceName + FailureArgs);
                fixedWhat += (fixedWhat.Length > 0 ? ", " : "") + "cấu hình tự chạy lại khi bị kill";
            }
            return fixedWhat;
        }

        private static bool ServiceRunningNow()
        {
            string o;
            Sys.Run("sc.exe", "query " + Hardening.ServiceName, out o);
            return o.IndexOf("RUNNING", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        /// <summary>Dịch vụ đang chạy không (RUNNING hoặc đang khởi động).</summary>
        public static bool ServiceRunning()
        {
            string o;
            Sys.Run("sc.exe", "query " + Hardening.ServiceName, out o);
            return o.IndexOf("RUNNING", StringComparison.OrdinalIgnoreCase) >= 0 || o.IndexOf("START_PENDING", StringComparison.OrdinalIgnoreCase) >= 0;
        }

        public static int Uninstall(string password, bool keepFiles = false)
        {
            if (!IsAdmin()) { Console.WriteLine("Cần chạy với quyền Administrator."); return 5; }
            if (!ServiceExists()) { Console.WriteLine("UsbGuard chưa được cài đặt."); return 0; }
            // Dịch vụ từ chối lệnh Stop (CanStop = false) và là bên duy nhất biết mật khẩu: gửi mật khẩu cho dịch vụ,
            // đúng thì dịch vụ mở quyền khoá cấu hình cho trình gỡ rồi tự dừng.
            if (!ServiceRunningNow())
            {
                Sys.Run("sc.exe", "start " + Hardening.ServiceName);
                for (int i = 0; i < 30 && !ServiceRunningNow(); i++) System.Threading.Thread.Sleep(500);
            }
            ControlClient.Reply r = null;
            for (int i = 0; i < 20; i++)
            {
                r = ControlClient.Call("uninstall", "gỡ cài đặt", ControlClient.Args("pw", password ?? ""));
                if (r.Code != "unavailable") break;
                System.Threading.Thread.Sleep(500);   // dịch vụ vừa khởi động, kênh chưa mở
            }
            if (!r.Ok)
            {
                Console.WriteLine(r.Message);
                return r.ExitCode == 0 ? 2 : r.ExitCode == 1 ? 2 : r.ExitCode;
            }
            Sys.Run("sc.exe", "sdset " + Hardening.ServiceName + " " + DefaultSddl);   // để bước dự phòng (sc failure) chạy được
            if (!WaitStopped(TimeSpan.FromSeconds(20)))
            {
                Console.WriteLine("Dịch vụ chưa tự dừng sau 20 giây, buộc kết thúc tiến trình.");
                Sys.Run("sc.exe", "failure " + Hardening.ServiceName + " reset= 0 actions= \"\"/0");
                Sys.Run("taskkill.exe", "/F /IM UsbGuard.exe /FI \"PID ne " + System.Diagnostics.Process.GetCurrentProcess().Id + "\"");
                WaitStopped(TimeSpan.FromSeconds(10));
            }
            WaitServiceProcessGone(TimeSpan.FromSeconds(10));
            string output;
            int rc = Sys.Run("sc.exe", "delete " + Hardening.ServiceName, out output);
            if (rc != 0) { Console.WriteLine("Xoá dịch vụ thất bại (mã " + rc + "): " + output); return 2; }

            Enforcer.Unblock();
            UsbDisks.ReenableDisabled();
            try { UsbDisks.RetryBlockedDevices(); } catch { }
            ReplugBlockedUsb();
            Settings.Delete();
            // Cài bằng bộ cài (setup.exe) thì để trình gỡ của bộ cài tự xoá file và mục trong "Apps & features".
            if (!keepFiles)
            {
                string self = Path.GetFullPath(Assembly.GetExecutingAssembly().Location);
                foreach (var f in Directory.Exists(InstallDir) ? Directory.GetFiles(InstallDir) : new string[0])
                {
                    if (string.Equals(Path.GetFullPath(f), self, StringComparison.OrdinalIgnoreCase)) continue;
                    try { File.Delete(f); } catch { }
                }
                try { Directory.Delete(InstallDir, true); } catch { /* đang chạy chính file trong thư mục này: Windows tự dọn khi khởi động lại không cần thiết */ }
            }

            Console.WriteLine("Đã gỡ cài đặt UsbGuard và khôi phục cấu hình USB mặc định của Windows.");
            return 0;
        }

        /// <summary>
        /// USB đang cắm mà bị chặn lúc gỡ (Windows đã "tháo an toàn" nó, mã 47/14, hoặc còn lỗi khác): bỏ chặn xong
        /// "rút ra cắm lại" cổng đó bằng phần mềm để USB dùng được ngay. Không có bước này người dùng phải rút tay
        /// (dịch vụ đã dừng nên không còn ai nạp lại). Phải chạy trước Settings.Delete vì cần danh sách cổng đã nhớ.
        /// </summary>
        private static void ReplugBlockedUsb()
        {
            try
            {
                System.Threading.Thread.Sleep(2500);   // cho Windows kịp nạp lại các USB chỉ cần bật driver
                foreach (var d in UsbDisks.ListForDisplay())
                {
                    if (d.Problem == 0) continue;
                    bool cycled = d.Port != null && UsbPorts.Cycle(d.Port);
                    if (!cycled) UsbDisks.Kick(d);
                    Log.Info("Gỡ cài đặt: nạp lại USB đang cắm (mã " + d.Problem + (d.Ejected ? ", đã tháo" : "") + "): " + d.Name +
                             " | " + d.InstanceId + (cycled ? " | rút ra cắm lại cổng " + d.Port.Port : " | nạp lại thiết bị"));
                }
            }
            catch (Exception ex) { Log.Warn("Gỡ cài đặt: không nạp lại được USB đang cắm: " + ex.Message); }
        }

        /// <summary>Chờ tiến trình dịch vụ thoát hẳn (để bộ cài xoá được file UsbGuard.exe ngay, không phải chờ khởi động lại).</summary>
        private static void WaitServiceProcessGone(TimeSpan timeout)
        {
            int me = Process.GetCurrentProcess().Id;
            var until = DateTime.UtcNow + timeout;
            while (DateTime.UtcNow < until)
            {
                bool other = false;
                foreach (var p in Process.GetProcessesByName("UsbGuard"))
                {
                    try { if (p.Id != me && p.SessionId == 0) other = true; } catch { }
                    p.Dispose();
                }
                if (!other) return;
                System.Threading.Thread.Sleep(300);
            }
        }

        /// <summary>Đọc trạng thái dịch vụ qua "sc query", chờ tới khi STOPPED hoặc hết thời gian.</summary>
        private static bool WaitStopped(TimeSpan timeout)
        {
            var until = DateTime.UtcNow + timeout;
            while (DateTime.UtcNow < until)
            {
                string o;
                int rc = Sys.Run("sc.exe", "query " + Hardening.ServiceName, out o);
                if (rc == 1060 || o.IndexOf("STOPPED", StringComparison.OrdinalIgnoreCase) >= 0) return true;
                System.Threading.Thread.Sleep(500);
            }
            return false;
        }

        public static int Status()
        {
            if (!ServiceExists()) { Console.WriteLine("UsbGuard: chưa cài đặt."); return 1; }
            string output;
            Sys.Run("sc.exe", "query " + Hardening.ServiceName, out output);
            Console.WriteLine(output);
            if (!IsAdmin()) { Console.WriteLine("Cần quyền Administrator để xem chi tiết cấu hình (whitelist, chế độ chặn)."); return 0; }
            var st = ControlClient.Call("status", "dòng lệnh", null, 3000);
            if (!st.Ok) { Console.WriteLine(st.Message); Console.WriteLine(Enforcer.Describe()); return 0; }
            if (st["state"] == "broken")
            {
                Console.WriteLine("Trạng thái chặn: KHOÁ AN TOÀN, CHẶN TẤT CẢ (cấu hình bị xoá hoặc bị can thiệp: " + st["problem"] + ").");
                Console.WriteLine("Lệnh quản trị bị từ chối. Cần cài lại UsbGuard.");
                Console.WriteLine(Enforcer.Describe());
                return 0;
            }
            var wl = ConfigData.SplitList(st["wl"]);
            long pause = st.Long("pause"), lockUntil = st.Long("lock");
            var now = DateTime.UtcNow;
            Console.WriteLine(pause > now.Ticks
                ? "Trạng thái chặn: ĐANG TẠM DỪNG đến " + new DateTime(pause, DateTimeKind.Utc).ToLocalTime()
                : wl.Count == 0 ? "Trạng thái chặn: ĐANG BẬT, chế độ CHẶN TẤT CẢ"
                                : "Trạng thái chặn: ĐANG BẬT, chế độ DANH SÁCH CHO PHÉP");
            Console.WriteLine("Whitelist (" + wl.Count + " mục):");
            foreach (var w in wl) Console.WriteLine("  - " + w);
            Console.WriteLine("Mật khẩu quản trị: " + st["hash"]);
            Console.WriteLine("Cấu hình: mã hoá DPAPI, chỉ dịch vụ (SYSTEM) đọc/ghi được.");
            Console.WriteLine("Số lần nhập sai liên tiếp: " + st.Long("fails") +
                (lockUntil > now.Ticks ? " (đang khoá, thử lại sau " + Auth.Describe(new DateTime(lockUntil, DateTimeKind.Utc) - now) + ")" : ""));
            Console.WriteLine(Enforcer.Describe());
            return 0;
        }
    }
}
