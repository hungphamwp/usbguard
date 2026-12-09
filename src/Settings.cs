using System;
using System.Collections.Generic;
using System.Linq;
using Microsoft.Win32;

namespace UsbGuard
{
    /// <summary>
    /// Khoá HKLM\SOFTWARE\UsbGuard. Từ 1.3 khoá này chỉ chứa:
    ///  - "Config": khối cấu hình mật (mật khẩu, whitelist, tạm dừng, bộ đếm sai) đã mã hoá DPAPI, do ConfigStore quản lý;
    ///  - "DisabledDevices", "SeenUsb": danh sách kỹ thuật dịch vụ ghi, giao diện đọc (không phải bí mật).
    /// Quyền: SYSTEM toàn quyền và là chủ sở hữu, Administrators CHỈ ĐỌC, người dùng thường không có quyền gì (Acl.LockKey).
    /// Bản 1.2.x để Administrators toàn quyền và lưu mật khẩu/whitelist dạng chữ, nên admin sửa thẳng registry là vượt qua được.
    /// </summary>
    internal static class Settings
    {
        public const string KeyPath = @"SOFTWARE\UsbGuard";

        /// <summary>Các giá trị của bản 1.2.x (và giá trị bộ cài ghi lúc cài lần đầu). Dịch vụ đọc 1 lần rồi xoá.</summary>
        public static readonly string[] LegacyNames = { "AuthHash", "Whitelist", "PauseUntil", "AuthFails", "AuthLockUntil", "Uninstalling" };

        /// <summary>Đang gỡ cài đặt (đã đúng mật khẩu): dịch vụ ngừng mọi thao tác ghi để trình gỡ xoá khoá cho sạch.</summary>
        public static volatile bool Frozen;

        public static bool Exists()
        {
            using (var hk = Reg.Hklm())
            using (var k = hk.OpenSubKey(KeyPath)) return k != null;
        }

        /// <summary>Bộ cài (chạy bằng admin) ghi mã băm mật khẩu lần đầu. Dịch vụ khởi động sẽ đưa vào khối mã hoá và xoá giá trị này.</summary>
        public static void InitFirstTime(string authHash)
        {
            using (var hk = Reg.Hklm())
            {
                hk.DeleteSubKeyTree(KeyPath, false);
                using (var k = hk.CreateSubKey(KeyPath))
                    k.SetValue("AuthHash", authHash, RegistryValueKind.String);
            }
        }

        /// <summary>Khi cài: SYSTEM + Administrators toàn quyền, người dùng thường không đọc được. Dịch vụ khởi động sẽ siết lại (Acl.LockKey).</summary>
        public static void LockAclForInstall()
        {
            using (var hk = Reg.Hklm())
            using (var k = hk.OpenSubKey(KeyPath, RegistryKeyPermissionCheck.ReadWriteSubTree,
                System.Security.AccessControl.RegistryRights.ChangePermissions |
                System.Security.AccessControl.RegistryRights.ReadKey))
            {
                if (k != null) k.SetAccessControl(Reg.SystemAndAdminsOnly());
            }
        }

        public static byte[] GetBinary(string name)
        {
            using (var hk = Reg.Hklm())
            using (var k = hk.OpenSubKey(KeyPath)) return k == null ? null : k.GetValue(name) as byte[];
        }

        public static void SetBinary(string name, byte[] value)
        {
            if (Frozen) return;
            using (var hk = Reg.Hklm())
            using (var k = hk.CreateSubKey(KeyPath)) k.SetValue(name, value, RegistryValueKind.Binary);
        }

        /// <summary>Đọc các giá trị kiểu cũ (để chuyển sang khối mã hoá). Không có thì trả null.</summary>
        public static object GetRaw(string name)
        {
            using (var hk = Reg.Hklm())
            using (var k = hk.OpenSubKey(KeyPath)) return k == null ? null : k.GetValue(name);
        }

        public static bool HasAnyLegacy()
        {
            using (var hk = Reg.Hklm())
            using (var k = hk.OpenSubKey(KeyPath))
                return k != null && k.GetValueNames().Any(n => LegacyNames.Contains(n, StringComparer.OrdinalIgnoreCase));
        }

        public static void DeleteLegacy()
        {
            using (var hk = Reg.Hklm())
            using (var k = hk.OpenSubKey(KeyPath, true))
            {
                if (k == null) return;
                foreach (var n in LegacyNames) k.DeleteValue(n, false);
            }
        }

        private static List<string> GetMulti(string name)
        {
            using (var hk = Reg.Hklm())
            using (var k = hk.OpenSubKey(KeyPath))
            {
                var v = k == null ? null : k.GetValue(name) as string[];
                return v == null ? new List<string>() : v.Where(s => !string.IsNullOrWhiteSpace(s)).ToList();
            }
        }

        private static void SetMulti(string name, List<string> list)
        {
            if (Frozen) return;
            using (var hk = Reg.Hklm())
            using (var k = hk.CreateSubKey(KeyPath))
                k.SetValue(name, list.ToArray(), RegistryValueKind.MultiString);
        }

        public static List<string> GetLegacyMulti(string name) { return GetMulti(name); }

        public static List<string> GetDisabledDevices() { return GetMulti("DisabledDevices"); }
        public static List<string> GetDisabledDevicesSafe() { try { return GetDisabledDevices(); } catch { return new List<string>(); } }
        public static void SetDisabledDevices(List<string> list) { SetMulti("DisabledDevices", list); }
        public static void AddDisabledDevice(string id)
        {
            var l = GetDisabledDevices();
            if (!l.Exists(x => x.Equals(id, StringComparison.OrdinalIgnoreCase))) { l.Add(id); SetDisabledDevices(l); }
        }

        /// <summary>Vị trí cổng của các USB lưu trữ đang/vừa cắm (dịch vụ ghi, giao diện đọc), để nhận ra USB đã bị tháo nhưng vẫn cắm.</summary>
        public static List<UsbPortRef> GetSeenUsb()
        {
            var l = new List<UsbPortRef>();
            foreach (var s in GetMulti("SeenUsb")) { var r = UsbPortRef.Parse(s); if (r != null) l.Add(r); }
            return l;
        }
        public static List<UsbPortRef> GetSeenUsbSafe() { try { return GetSeenUsb(); } catch { return new List<UsbPortRef>(); } }
        public static void SetSeenUsb(List<UsbPortRef> list) { SetMulti("SeenUsb", list.ConvertAll(r => r.Serialize())); }

        public static void Delete()
        {
            using (var hk = Reg.Hklm()) hk.DeleteSubKeyTree(KeyPath, false);
        }
    }
}
