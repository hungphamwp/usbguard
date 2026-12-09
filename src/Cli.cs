using System;
using System.Collections.Generic;
using System.Linq;

namespace UsbGuard
{
    /// <summary>
    /// Các lệnh quản trị. Từ 1.3 không tự đọc/ghi registry nữa: gửi yêu cầu kèm mật khẩu cho dịch vụ qua kênh điều khiển
    /// (ControlClient), dịch vụ kiểm tra mật khẩu và ghi cấu hình mã hoá. Mã thoát: 0 thành công, 1 tham số sai,
    /// 2 không liên lạc được dịch vụ / cấu hình hỏng, 3 sai mật khẩu hoặc đang khoá, 5 thiếu quyền Administrator.
    /// </summary>
    internal static class Cli
    {
        private static bool Ready(out int code)
        {
            code = 0;
            if (!Installer.IsAdmin()) { Console.WriteLine("Cần chạy với quyền Administrator (Run as administrator)."); code = 5; return false; }
            if (!Installer.ServiceExists()) { Console.WriteLine("UsbGuard chưa được cài đặt."); code = 1; return false; }
            return true;
        }

        private static int Send(string op, string password, params string[] args)
        {
            var a = ControlClient.Args(args);
            a["pw"] = password ?? "";
            var r = ControlClient.Call(op, "dòng lệnh", a);
            Console.WriteLine(r.Message);
            return r.ExitCode;
        }

        public static int Pause(string[] args)
        {
            if (args.Length < 2) { Console.WriteLine("Dùng: UsbGuard.exe pause <phut> [mat_khau]"); return 1; }
            int minutes;
            if (!int.TryParse(args[1], out minutes) || minutes <= 0 || minutes > ConfigData.MaxPauseMinutes)
            {
                Console.WriteLine("Số phút không hợp lệ (1 - " + ConfigData.MaxPauseMinutes + ").");
                return 1;
            }
            int code;
            if (!Ready(out code)) return code;
            return Send("pause", Password.FromArgs(args, 2, "Mật khẩu quản trị: "), "min", minutes.ToString(System.Globalization.CultureInfo.InvariantCulture));
        }

        public static int Resume(string[] args)
        {
            int code;
            if (!Ready(out code)) return code;
            return Send("resume", Password.FromArgs(args, 1, "Mật khẩu quản trị: "));
        }

        public static int Whitelist(string[] args)
        {
            if (args.Length < 2) { PrintWhitelistUsage(); return 1; }
            string sub = args[1].ToLowerInvariant();
            int code;

            if (sub == "list")
            {
                if (!Ready(out code)) return code;
                var st = ControlClient.Call("status", "dòng lệnh");
                if (!st.Ok) { Console.WriteLine(st.Message); return st.ExitCode; }
                var list = ConfigData.SplitList(st["wl"]);
                Console.WriteLine(list.Count + " thiết bị trong whitelist:");
                foreach (var w in list) Console.WriteLine("  - " + w);
                return 0;
            }

            if (sub == "add" || sub == "remove")
            {
                if (args.Length < 3) { PrintWhitelistUsage(); return 1; }
                string entry = args[2].Trim();
                if (sub == "add")
                {
                    string bad = ConfigData.ValidateEntry(entry);
                    if (bad != null)
                    {
                        Console.WriteLine(bad + " Ví dụ: VID_0951&PID_1666 hoặc số serial lấy từ 'UsbGuard.exe devices' sau khi cắm thử.");
                        return 1;
                    }
                }
                if (!Ready(out code)) return code;
                return Send(sub == "add" ? "wl-add" : "wl-remove", Password.FromArgs(args, 3, "Mật khẩu quản trị: "), "entry", entry);
            }

            PrintWhitelistUsage();
            return 1;
        }

        public static int ChangePassword(string[] args)
        {
            int code;
            if (!Ready(out code)) return code;
            string oldPw = Password.FromArgs(args, 1, "Mật khẩu hiện tại: ");
            string newPw = Password.FromArgs(args, 2, "Mật khẩu mới (ít nhất 8 ký tự): ");
            if (newPw.Length < 8) { Console.WriteLine("Mật khẩu mới phải có ít nhất 8 ký tự."); return 1; }
            return Send("passwd", oldPw, "new", newPw);
        }

        /// <summary>Liệt kê ổ USB đang cắm (hoặc mọi ổ đĩa với --all) để quản trị viên lấy ID thêm vào whitelist.</summary>
        public static int Devices(string[] args)
        {
            bool all = args.Length > 1 && args[1].Equals("--all", StringComparison.OrdinalIgnoreCase);
            var disks = all ? UsbDisks.ScanAll() : UsbDisks.Scan();
            Console.WriteLine((all ? "Ổ đĩa đang có mặt: " : "Ổ USB đang cắm: ") + disks.Count);
            foreach (var d in disks)
            {
                Console.WriteLine("- " + (d.Name.Length > 0 ? d.Name : "(không tên)") + "  [bus " + UsbDisks.BusName(d.BusType) + "]");
                foreach (var id in d.Ids) Console.WriteLine("    " + id);
            }
            if (!all)
            {
                // Thiết bị đang bị chặn từ driver thì không thành ổ đĩa: liệt kê thêm từ phía USB để lấy ID mà không cần tạm dừng.
                var devs = UsbDisks.ListForDisplay();
                Console.WriteLine("Thiết bị USB lưu trữ đang cắm (kể cả đang bị chặn): " + devs.Count);
                List<string> wl = null;
                if (Installer.IsAdmin())
                {
                    var st = ControlClient.Call("status", "dòng lệnh", null, 1500);
                    if (st.Ok && st["state"] == "ok") wl = ConfigData.SplitList(st["wl"]);
                }
                foreach (var d in devs)
                {
                    string st = wl != null && UsbGuard.Whitelist.Matches(d.Ids, wl) ? "được phép"
                              : d.Problem == 0 ? "đang hoạt động"
                              : d.Ejected ? "bị chặn, đã tháo khỏi Windows (vẫn đang cắm ở cổng " + d.Port.Port + ")"
                              : "bị chặn (mã " + d.Problem + ")";
                    Console.WriteLine("- " + d.Name + "  [" + st + "]");
                    Console.WriteLine("    ID: " + d.InstanceId);
                    Console.WriteLine("    Gợi ý thêm whitelist: " + d.SuggestedEntry);
                    if (d.Port != null) Console.WriteLine("    Cổng: " + d.Port.Port + " trên hub " + d.Port.HubId);
                }
            }
            return 0;
        }

        private static void PrintWhitelistUsage()
        {
            Console.WriteLine("Dùng:");
            Console.WriteLine("  UsbGuard.exe whitelist list");
            Console.WriteLine("  UsbGuard.exe whitelist add <id_thiet_bi> [mat_khau]");
            Console.WriteLine("  UsbGuard.exe whitelist remove <id_thiet_bi> [mat_khau]");
            Console.WriteLine("Lấy ID bằng: UsbGuard.exe devices (cắm USB cần cho phép vào máy, không cần tạm dừng).");
        }
    }
}
