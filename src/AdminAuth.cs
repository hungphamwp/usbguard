using System;

namespace UsbGuard
{
    /// <summary>
    /// Kiểm tra mật khẩu quản trị. Từ 1.3 chỉ chạy BÊN TRONG dịch vụ (SYSTEM), trên cấu hình trong bộ nhớ (ConfigStore):
    /// giao diện, dòng lệnh, trình gỡ cài đặt gửi mật khẩu qua kênh điều khiển (ControlServer) chứ không tự đọc mã băm.
    /// Bộ đếm sai và hạn khoá nằm trong khối mã hoá nên admin không đặt lại về 0 được để dò tiếp.
    /// </summary>
    internal static class AdminAuth
    {
        private static readonly object Gate = new object();

        public static bool Check(string password, string source, out string error)
        {
            lock (Gate)
            {
                error = null;
                var cfg = ConfigStore.Snapshot();
                if (cfg == null) { error = "Cấu hình UsbGuard không đọc được, không kiểm tra được mật khẩu."; return false; }
                var now = DateTime.UtcNow;
                if (cfg.AuthLockUntil > now.Ticks)
                {
                    error = "Nhập sai mật khẩu quá nhiều lần. Thử lại sau " + Auth.Describe(new DateTime(cfg.AuthLockUntil, DateTimeKind.Utc) - now) + ".";
                    return false;
                }
                if (Auth.Verify(password, cfg.AuthHash))
                {
                    bool rehash = Auth.NeedsRehash(cfg.AuthHash);
                    if (cfg.AuthFails != 0 || cfg.AuthLockUntil != 0 || rehash)
                    {
                        try
                        {
                            ConfigStore.Update(c =>
                            {
                                c.AuthFails = 0;
                                c.AuthLockUntil = 0;
                                if (rehash) c.AuthHash = Auth.Hash(password);
                            });
                            if (rehash) Log.Info("Đã nâng cấp cách lưu mật khẩu quản trị lên PBKDF2-SHA256.");
                        }
                        catch (Exception ex) { Log.Warn("Không ghi được bộ đếm mật khẩu: " + ex.Message); }
                    }
                    return true;
                }
                int fails = Math.Min(1000, cfg.AuthFails + 1);
                int lockSec = Auth.LockSeconds(fails);
                try
                {
                    ConfigStore.Update(c =>
                    {
                        c.AuthFails = fails;
                        c.AuthLockUntil = lockSec > 0 ? DateTime.UtcNow.AddSeconds(lockSec).Ticks : 0;
                    });
                }
                catch (Exception ex) { Log.Warn("Không ghi được bộ đếm mật khẩu: " + ex.Message); }
                Log.Warn("Nhập sai mật khẩu quản trị (" + source + "), lần sai liên tiếp thứ " + fails +
                         (lockSec > 0 ? ", khoá " + Auth.Describe(TimeSpan.FromSeconds(lockSec)) : "") + ".");
                error = "Sai mật khẩu quản trị." + (lockSec > 0 ? " Đã sai " + fails + " lần liên tiếp, thử lại sau " + Auth.Describe(TimeSpan.FromSeconds(lockSec)) + "." : "");
                return false;
            }
        }
    }
}
