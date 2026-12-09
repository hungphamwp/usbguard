using System;
using System.Security.Cryptography;
using System.Text;

namespace UsbGuard
{
    /// <summary>
    /// Giữ cấu hình mật trong bộ nhớ dịch vụ và lưu xuống registry thành 1 khối mã hoá (giá trị "Config", REG_BINARY).
    ///
    /// Vì sao admin không sửa được nữa (lỗi báo ngày 07/12/2026: sửa AuthHash/Whitelist trong regedit là vượt qua):
    ///  1. Quyền: khoá chỉ SYSTEM ghi được, Administrators chỉ đọc (Acl.LockKey); dịch vụ kiểm tra lại quyền định kỳ.
    ///  2. Mã hoá DPAPI phạm vi tài khoản SYSTEM: admin đọc được khối nhưng không giải mã được, cũng không tự tạo
    ///     được khối hợp lệ (DPAPI có mã kiểm tra toàn vẹn). Mã băm mật khẩu không lộ ra để dò offline.
    ///  3. Bộ nhớ là bản gốc: khối trong registry bị đổi/xoá thì mỗi chu kỳ dịch vụ ghi lại từ bộ nhớ và ghi cảnh báo.
    ///  4. Không còn cờ "Uninstalling": gỡ cài đặt phải gửi mật khẩu cho chính dịch vụ kiểm tra (ControlServer).
    /// Mất hẳn cấu hình (không giải mã được, bị xoá khi dịch vụ không chạy): dịch vụ KHOÁ AN TOÀN, chặn tất cả USB.
    /// </summary>
    internal static class ConfigStore
    {
        public const string ValueName = "Config";
        private static readonly byte[] Entropy = Encoding.UTF8.GetBytes("UsbGuard-config-v1");
        private static readonly object Gate = new object();
        private static ConfigData _cfg;
        private static byte[] _blob;

        /// <summary>Lý do không nạp được cấu hình (null = đã nạp được).</summary>
        public static string Problem { get; private set; }

        public static bool Loaded { get { lock (Gate) return _cfg != null; } }

        public static ConfigData Snapshot() { lock (Gate) return _cfg == null ? null : _cfg.Clone(); }

        public static byte[] Protect(byte[] plain) { return ProtectedData.Protect(plain, Entropy, DataProtectionScope.CurrentUser); }
        public static byte[] Unprotect(byte[] blob) { return ProtectedData.Unprotect(blob, Entropy, DataProtectionScope.CurrentUser); }

        /// <summary>
        /// Nạp cấu hình khi dịch vụ khởi động. Thứ tự: khối mã hoá; nếu chưa có thì nhận mã băm bộ cài vừa ghi
        /// (hoặc cấu hình dạng chữ của bản 1.2.x), mã hoá lại rồi xoá dạng chữ. Trả về true nếu nạp được.
        /// </summary>
        public static bool Load()
        {
            lock (Gate)
            {
                byte[] blob = Settings.GetBinary(ValueName);
                if (blob != null)
                {
                    try
                    {
                        _cfg = ConfigData.Parse(Unprotect(blob));
                        _blob = blob;
                        Problem = null;
                        if (Settings.HasAnyLegacy())
                        {
                            Settings.DeleteLegacy();
                            Log.Warn("Có giá trị cấu hình dạng chữ lạ trong registry (AuthHash/Whitelist/Uninstalling...): đã xoá, UsbGuard không dùng chúng.");
                        }
                        return true;
                    }
                    catch (Exception ex)
                    {
                        _cfg = null;
                        Problem = "khối cấu hình mã hoá không giải mã được (" + ex.GetType().Name + ")";
                        return false;
                    }
                }

                string legacyHash = Settings.GetRaw("AuthHash") as string;
                if (!string.IsNullOrEmpty(legacyHash))
                {
                    var c = new ConfigData { AuthHash = legacyHash };
                    c.Whitelist = Settings.GetLegacyMulti("Whitelist");
                    c.PauseUntil = AsLong(Settings.GetRaw("PauseUntil"));
                    c.AuthFails = (int)Math.Max(0, Math.Min(1000, AsLong(Settings.GetRaw("AuthFails"))));
                    c.AuthLockUntil = AsLong(Settings.GetRaw("AuthLockUntil"));
                    Save(c);
                    _cfg = c;
                    Settings.DeleteLegacy();
                    Problem = null;
                    Log.Info("Đã chuyển cấu hình sang khối mã hoá DPAPI (chỉ dịch vụ đọc/ghi được), xoá bản dạng chữ trong registry.");
                    return true;
                }

                _cfg = null;
                Problem = "không có cấu hình (khối mã hoá đã bị xoá hoặc chưa cài đặt)";
                return false;
            }
        }

        /// <summary>Đổi cấu hình: sửa trên bản sao, ghi xuống registry thành công thì mới thay bản trong bộ nhớ.</summary>
        public static void Update(Action<ConfigData> change)
        {
            lock (Gate)
            {
                if (_cfg == null) throw new InvalidOperationException("Cấu hình chưa được nạp.");
                var c = _cfg.Clone();
                change(c);
                Save(c);
                _cfg = c;
            }
        }

        private static void Save(ConfigData c)
        {
            var blob = Protect(c.Serialize());
            Settings.SetBinary(ValueName, blob);
            _blob = blob;
        }

        /// <summary>
        /// Gọi mỗi chu kỳ: khối trong registry phải đúng bằng khối dịch vụ ghi lần cuối. Khác (bị chép đè bản cũ, bị xoá,
        /// bị thêm giá trị dạng chữ) thì ghi lại từ bộ nhớ. Trả về mô tả việc đã sửa, rỗng nếu không có gì.
        /// </summary>
        public static string Verify()
        {
            lock (Gate)
            {
                if (_cfg == null || Settings.Frozen) return "";
                string what = "";
                var cur = Settings.GetBinary(ValueName);
                if (cur == null || !Same(cur, _blob))
                {
                    Save(_cfg);
                    what = cur == null ? "khối cấu hình bị xoá" : "khối cấu hình bị thay";
                }
                if (Settings.HasAnyLegacy())
                {
                    Settings.DeleteLegacy();
                    what += (what.Length > 0 ? ", " : "") + "có giá trị dạng chữ (AuthHash/Whitelist/Uninstalling...) bị thêm vào";
                }
                return what;
            }
        }

        private static bool Same(byte[] a, byte[] b)
        {
            if (a == null || b == null || a.Length != b.Length) return false;
            for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
            return true;
        }

        private static long AsLong(object v) { return v is long ? (long)v : v is int ? (int)v : 0L; }
    }
}
