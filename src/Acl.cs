using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.AccessControl;
using System.Security.Principal;
using Microsoft.Win32;

namespace UsbGuard
{
    /// <summary>
    /// Quyền trên khoá cấu hình HKLM\SOFTWARE\UsbGuard. Từ 1.3: chủ sở hữu là tài khoản chạy dịch vụ (SYSTEM),
    /// chỉ SYSTEM có quyền ghi; Administrators chỉ ĐỌC (phần bí mật đã mã hoá DPAPI nên đọc cũng vô ích),
    /// người dùng thường không có quyền nào.
    /// Phải đặt chủ sở hữu rõ ràng: tiến trình SYSTEM tạo đối tượng thì mặc định chủ sở hữu là nhóm Administrators,
    /// mà chủ sở hữu luôn đổi được quyền, tức là admin tự cấp lại quyền ghi cho mình được.
    /// </summary>
    internal static class Acl
    {
        public static readonly SecurityIdentifier SystemSid = new SecurityIdentifier(WellKnownSidType.LocalSystemSid, null);
        public static readonly SecurityIdentifier AdminsSid = new SecurityIdentifier(WellKnownSidType.BuiltinAdministratorsSid, null);

        /// <summary>Tài khoản của tiến trình hiện tại: SYSTEM khi chạy dịch vụ, admin đang đăng nhập khi chạy --console.</summary>
        public static SecurityIdentifier Me
        {
            get { using (var id = WindowsIdentity.GetCurrent()) return id.User; }
        }

        // ---------- Đặc quyền: SYSTEM có SeTakeOwnership/SeRestore nhưng mặc định ở trạng thái tắt ----------

        [DllImport("advapi32.dll", SetLastError = true)]
        private static extern bool OpenProcessToken(IntPtr process, uint access, out IntPtr token);

        [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
        private static extern bool LookupPrivilegeValue(string system, string name, out long luid);

        [DllImport("advapi32.dll", SetLastError = true)]
        private static extern bool AdjustTokenPrivileges(IntPtr token, bool disableAll, ref TokenPrivilege newState, int len, IntPtr prev, IntPtr retLen);

        [DllImport("kernel32.dll")]
        private static extern bool CloseHandle(IntPtr h);

        [StructLayout(LayoutKind.Sequential, Pack = 4)]
        private struct TokenPrivilege { public int Count; public long Luid; public int Attributes; }

        /// <summary>
        /// Bật đặc quyền lấy lại quyền sở hữu: admin có chiếm khoá/thư mục rồi xoá quyền của SYSTEM thì dịch vụ vẫn
        /// giành lại được để khôi phục.
        /// </summary>
        public static void EnableRecoveryPrivileges()
        {
            IntPtr tok;
            if (!OpenProcessToken(Process.GetCurrentProcess().Handle, 0x0020 /* ADJUST_PRIVILEGES */ | 0x0008 /* QUERY */, out tok)) return;
            try
            {
                foreach (var name in new[] { "SeTakeOwnershipPrivilege", "SeRestorePrivilege" })
                {
                    long luid;
                    if (!LookupPrivilegeValue(null, name, out luid)) continue;
                    var tp = new TokenPrivilege { Count = 1, Luid = luid, Attributes = 0x2 /* SE_PRIVILEGE_ENABLED */ };
                    AdjustTokenPrivileges(tok, false, ref tp, 0, IntPtr.Zero, IntPtr.Zero);
                }
            }
            finally { CloseHandle(tok); }
        }

        // ---------- Khoá registry HKLM\SOFTWARE\UsbGuard ----------

        /// <summary>
        /// adminsFull = false (bình thường): SYSTEM toàn quyền, Administrators chỉ đọc.
        /// adminsFull = true (đang gỡ cài đặt có mật khẩu): Administrators toàn quyền để trình gỡ xoá được khoá.
        /// </summary>
        public static void LockKey(string keyPath, bool adminsFull)
        {
            var me = Me;
            using (var hk = Reg.Hklm())
            {
                // Bước 1: lấy quyền sở hữu (chỉ cần WRITE_OWNER, có SeTakeOwnership là được kể cả khi DACL đã bị sửa).
                using (var k = hk.OpenSubKey(keyPath, RegistryKeyPermissionCheck.ReadWriteSubTree, RegistryRights.TakeOwnership))
                {
                    if (k == null) return;
                    var o = new RegistrySecurity();
                    o.SetOwner(me);
                    k.SetAccessControl(o);
                }
                // Bước 2: là chủ sở hữu thì luôn được ghi DACL.
                using (var k = hk.OpenSubKey(keyPath, RegistryKeyPermissionCheck.ReadWriteSubTree,
                    RegistryRights.ChangePermissions | RegistryRights.ReadPermissions))
                {
                    if (k == null) return;
                    var rs = new RegistrySecurity();
                    rs.SetAccessRuleProtection(true, false);
                    rs.AddAccessRule(new RegistryAccessRule(me, RegistryRights.FullControl,
                        InheritanceFlags.ContainerInherit, PropagationFlags.None, AccessControlType.Allow));
                    if (!me.Equals(SystemSid))
                        rs.AddAccessRule(new RegistryAccessRule(SystemSid, RegistryRights.FullControl,
                            InheritanceFlags.ContainerInherit, PropagationFlags.None, AccessControlType.Allow));
                    rs.AddAccessRule(new RegistryAccessRule(AdminsSid, adminsFull ? RegistryRights.FullControl : RegistryRights.ReadKey,
                        InheritanceFlags.ContainerInherit, PropagationFlags.None, AccessControlType.Allow));
                    k.SetAccessControl(rs);
                }
            }
        }

        private const RegistryRights WriteRights = RegistryRights.SetValue | RegistryRights.CreateSubKey | RegistryRights.Delete |
            RegistryRights.ChangePermissions | RegistryRights.TakeOwnership | RegistryRights.CreateLink;

        /// <summary>
        /// Khoá còn đúng quyền không: chủ sở hữu là tài khoản dịch vụ, không kế thừa quyền từ khoá cha, ngoài SYSTEM
        /// (và tài khoản dịch vụ) không ai có quyền ghi, ngoài Administrators không ai đọc được.
        /// </summary>
        public static bool IsKeyLocked(string keyPath)
        {
            var me = Me;
            using (var hk = Reg.Hklm())
            using (var k = hk.OpenSubKey(keyPath, RegistryKeyPermissionCheck.ReadSubTree, RegistryRights.ReadPermissions))
            {
                if (k == null) return true;
                var rs = k.GetAccessControl(AccessControlSections.Owner | AccessControlSections.Access);
                var owner = rs.GetOwner(typeof(SecurityIdentifier)) as SecurityIdentifier;
                if (owner == null || !owner.Equals(me)) return false;
                if (!rs.AreAccessRulesProtected) return false;
                foreach (RegistryAccessRule r in rs.GetAccessRules(true, true, typeof(SecurityIdentifier)))
                {
                    if (r.AccessControlType != AccessControlType.Allow) continue;
                    var sid = r.IdentityReference as SecurityIdentifier;
                    if (sid != null && (sid.Equals(me) || sid.Equals(SystemSid))) continue;
                    if (sid == null || !sid.Equals(AdminsSid)) return false;
                    if ((r.RegistryRights & WriteRights) != 0 || ((int)r.RegistryRights & 0x50000000) != 0) return false;   // kể cả GENERIC_ALL/GENERIC_WRITE
                }
                return true;
            }
        }
    }
}
