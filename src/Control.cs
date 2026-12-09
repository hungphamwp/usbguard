using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Pipes;
using System.Management;
using System.Runtime.InteropServices;
using System.Security.AccessControl;
using System.Security.Principal;
using System.Threading;

namespace UsbGuard
{
    /// <summary>
    /// Kênh điều khiển giữa giao diện/dòng lệnh và dịch vụ: named pipe \\.\pipe\UsbGuard.Control.
    /// Chỉ SYSTEM và Administrators (đã nâng quyền) mở được, cấm truy cập qua mạng.
    /// Dịch vụ là bên duy nhất đọc/ghi cấu hình mật: mọi thao tác thay đổi đều gửi kèm mật khẩu cho dịch vụ kiểm tra.
    /// </summary>
    internal sealed class ControlServer
    {
        public const string PipeName = "UsbGuard.Control";
        private readonly Action _changed, _stop;
        private volatile bool _closing;
        private NamedPipeServerStream _current;

        /// <param name="changed">Gọi sau khi cấu hình đổi (để áp dụng ngay, không chờ chu kỳ 2 giây).</param>
        /// <param name="stop">Gọi sau khi trả lời lệnh gỡ cài đặt hợp lệ: dịch vụ tự dừng.</param>
        public ControlServer(Action changed, Action stop) { _changed = changed; _stop = stop; }

        public void Start()
        {
            new Thread(Loop) { IsBackground = true, Name = "UsbGuard.Control" }.Start();
        }

        public void Close()
        {
            _closing = true;
            var p = _current;
            if (p != null) try { p.Dispose(); } catch { }
        }

        private static PipeSecurity Security()
        {
            var ps = new PipeSecurity();
            ps.SetAccessRuleProtection(true, false);
            ps.AddAccessRule(new PipeAccessRule(new SecurityIdentifier(WellKnownSidType.NetworkSid, null), PipeAccessRights.FullControl, AccessControlType.Deny));
            ps.AddAccessRule(new PipeAccessRule(Acl.SystemSid, PipeAccessRights.FullControl, AccessControlType.Allow));
            ps.AddAccessRule(new PipeAccessRule(Acl.AdminsSid, PipeAccessRights.ReadWrite | PipeAccessRights.Synchronize, AccessControlType.Allow));
            return ps;
        }

        private void Loop()
        {
            int failures = 0;
            while (!_closing)
            {
                NamedPipeServerStream p = null;
                try
                {
                    // Tối đa 1 phiên bản: tiến trình khác đã chiếm tên này thì tạo thất bại (không lẫn với kênh giả).
                    p = new NamedPipeServerStream(PipeName, PipeDirection.InOut, 1, PipeTransmissionMode.Byte,
                        PipeOptions.None, 4096, 4096, Security());
                    _current = p;
                    if (failures > 0) { Log.Info("Kênh điều khiển hoạt động lại."); failures = 0; }
                    p.WaitForConnection();
                    try { Serve(p); }
                    catch (Exception ex) when (!_closing && !(ex is OutOfMemoryException)) { /* 1 yêu cầu hỏng/bị cắt: bỏ qua, chờ kết nối sau */ }
                }
                catch (Exception ex)
                {
                    if (_closing) break;
                    if (failures++ == 0)
                        Log.Warn("Kênh điều khiển lỗi (" + ex.GetType().Name + ": " + ex.Message + "). Nếu lặp lại: có tiến trình khác chiếm tên kênh.");
                    Thread.Sleep(Math.Min(5000, 200 * failures));
                }
                finally
                {
                    _current = null;
                    if (p != null) try { p.Dispose(); } catch { }
                }
            }
        }

        private void Serve(NamedPipeServerStream p)
        {
            // Bên kia kết nối rồi im lặng: cắt sau 20 giây để kênh không bị giữ mãi.
            using (new Timer(_ => { try { p.Dispose(); } catch { } }, null, 20000, Timeout.Infinite))
            {
                var req = Wire.Decode(Wire.ReadMessage(p));
                bool stopAfter;
                var reply = Handle(req, out stopAfter);
                Wire.WriteMessage(p, Wire.Encode(reply));
                try { p.WaitForPipeDrain(); } catch { }
                if (stopAfter) ThreadPool.QueueUserWorkItem(_ => { Thread.Sleep(300); _stop(); });
                else if (reply["ok"] == "1" && Wire.Get(req, "op") != "status" && Wire.Get(req, "op") != "auth")
                    ThreadPool.QueueUserWorkItem(_ => _changed());
            }
        }

        private static Dictionary<string, string> Fail(string code, string error)
        {
            return new Dictionary<string, string> { { "ok", "0" }, { "code", code }, { "err", error } };
        }

        private static Dictionary<string, string> Ok(string message)
        {
            return new Dictionary<string, string> { { "ok", "1" }, { "msg", message ?? "OK." } };
        }

        private static string Clean(string s)
        {
            if (string.IsNullOrEmpty(s)) return "kênh điều khiển";
            var chars = new List<char>();
            foreach (char ch in s) if (!char.IsControl(ch)) chars.Add(ch);
            var r = new string(chars.ToArray());
            return r.Length > 60 ? r.Substring(0, 60) : r;
        }

        public static Dictionary<string, string> Status()
        {
            var c = ConfigStore.Snapshot();
            var d = new Dictionary<string, string> { { "ok", "1" }, { "version", Program.Version } };
            if (c == null)
            {
                d["state"] = "broken";
                d["problem"] = ConfigStore.Problem ?? "";
                d["wl"] = ""; d["pause"] = "0"; d["fails"] = "0"; d["lock"] = "0"; d["hash"] = "";
                return d;
            }
            d["state"] = Settings.Frozen ? "uninstalling" : "ok";
            d["wl"] = string.Join("\n", c.Whitelist);
            d["pause"] = Wire.Num(c.PauseUntil);
            d["fails"] = Wire.Num(c.AuthFails);
            d["lock"] = Wire.Num(c.AuthLockUntil);
            d["hash"] = ConfigData.DescribeHash(c.AuthHash);
            return d;
        }

        private Dictionary<string, string> Handle(Dictionary<string, string> req, out bool stopAfter)
        {
            stopAfter = false;
            string op = Wire.Get(req, "op") ?? "";
            string src = Clean(Wire.Get(req, "src"));
            if (op == "status") return Status();
            if (Settings.Frozen) return Fail("busy", "UsbGuard đang gỡ cài đặt.");
            if (!ConfigStore.Loaded)
                return Fail("broken", "Cấu hình UsbGuard bị xoá hoặc bị can thiệp (" + ConfigStore.Problem + "). " +
                                      "Dịch vụ đang khoá an toàn: chặn tất cả USB lưu trữ và từ chối mọi lệnh quản trị.");

            // Kiểm tra tham số TRƯỚC mật khẩu để gõ sai tham số không bị tính là nhập sai mật khẩu.
            int minutes = 0;
            string entry = (Wire.Get(req, "entry") ?? "").Trim();
            string newPw = Wire.Get(req, "new") ?? "";
            switch (op)
            {
                case "auth": case "resume": case "wl-remove": case "uninstall": break;
                case "pause":
                    if (!int.TryParse(Wire.Get(req, "min"), out minutes) || minutes < 1 || minutes > ConfigData.MaxPauseMinutes)
                        return Fail("invalid", "Số phút không hợp lệ (1 - " + ConfigData.MaxPauseMinutes + ").");
                    break;
                case "wl-add":
                    string bad = ConfigData.ValidateEntry(entry);
                    if (bad != null) return Fail("invalid", bad);
                    break;
                case "passwd":
                    if (newPw.Length < 8) return Fail("invalid", "Mật khẩu mới phải có ít nhất 8 ký tự.");
                    if (newPw.Length > 256) return Fail("invalid", "Mật khẩu mới quá dài (tối đa 256 ký tự).");
                    break;
                default:
                    return Fail("invalid", "Lệnh không hợp lệ: " + Clean(op));
            }

            string err;
            if (!AdminAuth.Check(Wire.Get(req, "pw") ?? "", src, out err))
                return Fail(err.StartsWith("Nhập sai mật khẩu quá nhiều lần", StringComparison.Ordinal) ? "locked" : "auth", err);

            try
            {
                switch (op)
                {
                    case "auth":
                        return Ok("Mật khẩu đúng.");
                    case "pause":
                        ConfigStore.Update(c => c.PauseUntil = DateTime.UtcNow.AddMinutes(minutes).Ticks);
                        Log.Info("Tạm dừng chặn USB trong " + minutes + " phút (qua " + src + ").");
                        return Ok("Đã tạm dừng chặn USB trong " + minutes + " phút.");
                    case "resume":
                        ConfigStore.Update(c => c.PauseUntil = 0);
                        Log.Info("Bật lại chặn USB (qua " + src + ").");
                        return Ok("Đã bật lại chặn USB.");
                    case "wl-add":
                    {
                        bool added = false, full = false;
                        ConfigStore.Update(c =>
                        {
                            if (c.Whitelist.Exists(x => x.Equals(entry, StringComparison.OrdinalIgnoreCase))) return;
                            if (c.Whitelist.Count >= ConfigData.MaxWhitelist) { full = true; return; }
                            c.Whitelist.Add(entry); added = true;
                        });
                        if (full) return Fail("invalid", "Danh sách cho phép đã đủ " + ConfigData.MaxWhitelist + " mục.");
                        if (added) Log.Info("Thêm whitelist: " + entry + " (qua " + src + ").");
                        return Ok(added ? "Đã thêm vào danh sách cho phép." : "Mục này đã có trong danh sách cho phép.");
                    }
                    case "wl-remove":
                    {
                        int removed = 0;
                        ConfigStore.Update(c => removed = c.Whitelist.RemoveAll(x => x.Equals(entry, StringComparison.OrdinalIgnoreCase)));
                        if (removed > 0) Log.Info("Xoá whitelist: " + entry + " (qua " + src + ").");
                        return Ok(removed > 0 ? "Đã xoá khỏi danh sách cho phép." : "Không có mục này trong danh sách cho phép.");
                    }
                    case "passwd":
                        ConfigStore.Update(c => c.AuthHash = Auth.Hash(newPw));
                        Log.Info("Đổi mật khẩu quản trị (qua " + src + ").");
                        return Ok("Đã đổi mật khẩu.");
                    case "uninstall":
                        Settings.Frozen = true;   // từ đây dịch vụ không ghi gì vào khoá cấu hình nữa
                        Log.Info("Nhận lệnh gỡ cài đặt (đúng mật khẩu, qua " + src + "): mở quyền khoá cấu hình cho trình gỡ, dịch vụ tự dừng.");
                        try { Acl.LockKey(Settings.KeyPath, true); }
                        catch (Exception ex) { Log.Warn("Không mở được quyền khoá cấu hình cho trình gỡ: " + ex.Message); }
                        stopAfter = true;
                        return Ok("Dịch vụ đang dừng.");
                }
            }
            catch (Exception ex)
            {
                Log.Warn("Không lưu được cấu hình (" + op + "): " + ex.Message);
                return Fail("error", "Dịch vụ không lưu được cấu hình: " + ex.Message);
            }
            return Fail("invalid", "Lệnh không hợp lệ.");
        }
    }

    /// <summary>Phía giao diện/dòng lệnh: gửi 1 yêu cầu cho dịch vụ, nhận trả lời.</summary>
    internal static class ControlClient
    {
        public sealed class Reply
        {
            public bool Ok;
            public string Code = "";
            public string Message = "";
            public Dictionary<string, string> Data = new Dictionary<string, string>();

            public string this[string key] { get { return Wire.Get(Data, key); } }
            public long Long(string key) { return Wire.GetLong(Data, key); }

            /// <summary>Mã thoát cho dòng lệnh: 0 thành công, 3 sai mật khẩu/đang khoá, 1 tham số sai, 2 lỗi dịch vụ.</summary>
            public int ExitCode
            {
                get { return Ok ? 0 : Code == "auth" || Code == "locked" ? 3 : Code == "invalid" ? 1 : Code == "denied" ? 5 : 2; }
            }
        }

        [DllImport("kernel32.dll", SetLastError = true)]
        private static extern bool GetNamedPipeServerProcessId(Microsoft.Win32.SafeHandles.SafePipeHandle pipe, out uint serverPid);

        /// <summary>PID tiến trình dịch vụ UsbGuard theo Service Control Manager (0 nếu không chạy).</summary>
        public static uint ServicePid()
        {
            try
            {
                using (var s = new ManagementObjectSearcher("SELECT ProcessId FROM Win32_Service WHERE Name='" + Hardening.ServiceName + "'"))
                    foreach (ManagementObject o in s.Get())
                        using (o) return Convert.ToUInt32(o["ProcessId"]);
            }
            catch { }
            return 0;
        }

        public static Reply Call(string op, string source, IDictionary<string, string> args = null, int connectMs = 5000)
        {
            var req = new Dictionary<string, string> { { "op", op }, { "src", source ?? "" } };
            if (args != null) foreach (var kv in args) req[kv.Key] = kv.Value;
            try
            {
                using (var c = new NamedPipeClientStream(".", ControlServer.PipeName,
                    PipeAccessRights.ReadData | PipeAccessRights.WriteData | PipeAccessRights.ReadAttributes,
                    PipeOptions.None, TokenImpersonationLevel.Identification, HandleInheritability.None))
                {
                    c.Connect(connectMs);
                    // Chống kênh giả: chỉ gửi mật khẩu cho đúng tiến trình dịch vụ UsbGuard.
                    uint pid;
                    uint svc = ServicePid();
                    if (!GetNamedPipeServerProcessId(c.SafePipeHandle, out pid) || svc == 0 || pid != svc)
                        return new Reply { Code = "spoof", Message = "Kênh điều khiển không thuộc dịch vụ UsbGuard (PID " + pid + ", dịch vụ PID " + svc + "): từ chối gửi mật khẩu." };
                    using (new Timer(_ => { try { c.Dispose(); } catch { } }, null, 60000, Timeout.Infinite))
                    {
                        Wire.WriteMessage(c, Wire.Encode(req));
                        var d = Wire.Decode(Wire.ReadMessage(c));
                        return new Reply
                        {
                            Ok = Wire.Get(d, "ok") == "1",
                            Code = Wire.Get(d, "code") ?? "",
                            Message = Wire.Get(d, "ok") == "1" ? (Wire.Get(d, "msg") ?? "") : (Wire.Get(d, "err") ?? "Lỗi không rõ."),
                            Data = d,
                        };
                    }
                }
            }
            catch (UnauthorizedAccessException)
            {
                return new Reply { Code = "denied", Message = "Cần chạy với quyền Administrator (Run as administrator)." };
            }
            catch (Exception ex) when (ex is TimeoutException || ex is IOException || ex is ObjectDisposedException || ex is FormatException)
            {
                return new Reply { Code = "unavailable", Message = "Không kết nối được dịch vụ UsbGuard (" + ex.Message + "). Dịch vụ chưa chạy hoặc đang khởi động lại." };
            }
        }

        public static Dictionary<string, string> Args(params string[] kv)
        {
            var d = new Dictionary<string, string>();
            for (int i = 0; i + 1 < kv.Length; i += 2) d[kv[i]] = kv[i + 1];
            return d;
        }
    }
}
