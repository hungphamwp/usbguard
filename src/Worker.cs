using System;
using System.Collections.Generic;
using System.Management;
using System.ServiceProcess;
using System.Timers;

namespace UsbGuard
{
    /// <summary>
    /// Thân dịch vụ. Mỗi chu kỳ (2 giây, và ngay lập tức khi Windows báo có ổ đĩa mới qua WMI):
    ///  - Đang tạm dừng: trả USB về mặc định Windows, bật lại thiết bị đã bị vô hiệu hoá.
    ///  - Whitelist rỗng (chế độ CHẶN TẤT CẢ): tắt driver USBSTOR/UASPStor + chính sách Deny_All, gỡ mọi ổ USB.
    ///  - Whitelist có mục (chế độ DANH SÁCH CHO PHÉP): để driver chạy (USB được phép mới dùng được),
    ///    gỡ ngay ổ USB nào không khớp whitelist.
    ///
    /// "Không tắt được": dịch vụ khai báo CanStop = false nên Windows từ chối lệnh Stop
    /// (sc stop / services.msc báo lỗi 1052), kể cả với Administrator. Người dùng thường thì ngay cả
    /// quyền gửi lệnh tới dịch vụ cũng không có (lỗi 5 Access denied). Nếu tiến trình bị kill,
    /// cấu hình phục hồi (sc failure) cho Windows tự khởi động lại sau 5 giây.
    /// Cách duy nhất để dừng là "UsbGuard.exe uninstall" với đúng mật khẩu quản trị: lệnh đó gửi mật khẩu qua
    /// kênh điều khiển (ControlServer), chính dịch vụ kiểm tra rồi tự dừng. Từ 1.3 không còn cờ "Uninstalling"
    /// trong registry (bản 1.2.x: admin đặt cờ đó bằng regedit là dừng được dịch vụ mà không cần mật khẩu).
    ///
    /// Cấu hình mật (mật khẩu, whitelist, tạm dừng) chỉ dịch vụ đọc/ghi (ConfigStore). Mất cấu hình = khoá an toàn.
    /// </summary>
    public sealed class Worker : ServiceBase
    {
        private readonly Timer _timer = new Timer(2000);
        private readonly object _gate = new object();
        /// <summary>Thiết bị đã được báo trong lần cắm hiện tại; rút ra thì xoá khỏi đây để lần cắm sau báo lại.</summary>
        private readonly HashSet<string> _notified = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        private bool _wasBlocking = true;
        private readonly HashSet<string> _kicked = new HashSet<string>(StringComparer.OrdinalIgnoreCase);   // lần đầu không chặn thì thử nạp lại thiết bị đã lỗi từ trước
        /// <summary>USB được phép nhưng Windows đã tháo an toàn: số lần đã "rút ra cắm lại" bằng phần mềm và lần gần nhất.</summary>
        private readonly Dictionary<string, KeyValuePair<DateTime, int>> _revive = new Dictionary<string, KeyValuePair<DateTime, int>>(StringComparer.OrdinalIgnoreCase);
        private string _seenSig;
        private ManagementEventWatcher _watcher;
        private bool _busy;
        private bool _interactive;
        private string _mode = "";
        private ControlServer _control;
        private int _tickNo;

        public Worker()
        {
            ServiceName = Hardening.ServiceName;
            CanStop = false;               // từ chối lệnh Stop từ SCM
            CanPauseAndContinue = false;
            CanShutdown = false;
            AutoLog = false;
        }

        protected override void OnStart(string[] args)
        {
            Log.Info("Dịch vụ khởi động (phiên bản " + Program.Version + ").");
            if (!_interactive)
            {
                try { Acl.EnableRecoveryPrivileges(); } catch (Exception ex) { Log.Warn("Không bật được quyền lấy lại khoá cấu hình: " + ex.Message); }
                LockConfigKey(false);
            }
            bool loaded;
            try { loaded = ConfigStore.Load(); } catch (Exception ex) { loaded = false; Log.Warn("Lỗi đọc cấu hình: " + ex.Message); }
            if (!loaded && !_interactive)
                Log.Warn("KHÔNG đọc được cấu hình UsbGuard: " + ConfigStore.Problem + ". Dịch vụ khoá an toàn: chặn tất cả USB lưu trữ, " +
                         "từ chối lệnh quản trị. Cần cài lại UsbGuard (gỡ thủ công bằng tài khoản quản trị máy).");
            if (!_interactive)
            {
                _control = new ControlServer(() => Tick(null, null), () => { _timer.Stop(); Stop(); });
                _control.Start();
            }
            if (!_interactive)
                System.Threading.ThreadPool.QueueUserWorkItem(_ =>
                {
                    // Chạy nền để OnStart trả về nhanh (SCM báo RUNNING ngay). Máy cài từ bản cũ cũng được khoá quyền đổi Startup type.
                    int rc = Installer.LockServiceAcl();
                    if (rc != 0) Log.Warn("Không khoá được quyền đổi cấu hình dịch vụ (sc sdset mã " + rc + ").");
                });
            Tick(null, null);
            _timer.Elapsed += Tick;
            _timer.AutoReset = true;
            _timer.Start();
            StartWatcher();
        }

        protected override void OnStop()
        {
            _timer.Stop();
            StopWatcher();
            if (_control != null) _control.Close();
            Log.Info("Dịch vụ dừng (theo lệnh uninstall có mật khẩu).");
        }

        /// <summary>Đặt lại quyền khoá cấu hình: chỉ SYSTEM ghi, Administrators chỉ đọc. Kiểm tra định kỳ để phát hiện admin tự cấp quyền.</summary>
        private static void LockConfigKey(bool onlyIfChanged)
        {
            try
            {
                bool exists = true, locked = false;
                try { exists = Settings.Exists(); } catch { }   // không đọc nổi khoá = quyền đã bị đổi
                if (!exists) return;
                try { locked = Acl.IsKeyLocked(Settings.KeyPath); } catch { }
                if (onlyIfChanged && locked) return;
                Acl.LockKey(Settings.KeyPath, false);
                if (onlyIfChanged) Log.Warn("Quyền trên khoá cấu hình HKLM\\" + Settings.KeyPath + " bị đổi (có người tự cấp quyền ghi/chiếm quyền sở hữu). Đã khoá lại.");
            }
            catch (Exception ex) { Log.Warn("Không khoá được quyền khoá cấu hình: " + ex.Message); }
        }

        /// <summary>Nghe sự kiện "có ổ đĩa mới" của WMI để phản ứng gần như tức thì thay vì chờ chu kỳ 2 giây.</summary>
        private void StartWatcher()
        {
            try
            {
                var q = new WqlEventQuery("SELECT * FROM __InstanceCreationEvent WITHIN 1 WHERE TargetInstance ISA 'Win32_DiskDrive'");
                _watcher = new ManagementEventWatcher(q);
                _watcher.EventArrived += (s, e) => Tick(null, null);
                _watcher.Start();
            }
            catch (Exception ex)
            {
                _watcher = null;
                Log.Warn("Không bật được theo dõi WMI, chỉ dùng chu kỳ 2 giây: " + ex.Message);
            }
        }

        private void StopWatcher()
        {
            try { if (_watcher != null) { _watcher.Stop(); _watcher.Dispose(); } } catch { }
            _watcher = null;
        }

        private void Tick(object sender, ElapsedEventArgs e)
        {
            lock (_gate) { if (_busy) return; _busy = true; }
            var sw = System.Diagnostics.Stopwatch.StartNew();
            try
            {
                if (Settings.Frozen) return;    // đang gỡ cài đặt (đã đúng mật khẩu): không ghi gì nữa
                _tickNo++;

                ConfigData cfg;
                if (!_interactive)
                {
                    if (_tickNo % 15 == 0) LockConfigKey(true);
                    bool reloaded = false;
                    if (!ConfigStore.Loaded && _tickNo % 15 == 0) try { reloaded = ConfigStore.Load(); } catch { }
                    if (reloaded)
                        Log.Info("Đã đọc lại được cấu hình UsbGuard, hết khoá an toàn.");
                    string fixedCfg = null;
                    try { fixedCfg = ConfigStore.Verify(); }
                    catch
                    {
                        // Không đọc/ghi được khoá: có người chiếm quyền sở hữu và gạch quyền của SYSTEM. Lấy lại quyền rồi thử lại.
                        LockConfigKey(true);
                    }
                    try
                    {
                        if (fixedCfg == null) fixedCfg = ConfigStore.Verify();
                        if (fixedCfg.Length > 0)
                        {
                            Log.Warn("Có người sửa cấu hình UsbGuard trong registry (" + fixedCfg + "). Đã trả lại cấu hình dịch vụ đang dùng.");
                            LockConfigKey(true);
                        }
                    }
                    catch (Exception ex) { Log.Warn("Không kiểm tra được khối cấu hình: " + ex.Message); }
                    cfg = ConfigStore.Snapshot() ?? new ConfigData();   // mất cấu hình: whitelist rỗng, không tạm dừng = CHẶN TẤT CẢ
                }
                else
                {
                    cfg = ConfigStore.Snapshot();
                    if (cfg == null) return;    // chạy thử trong console mà chưa cài: không làm gì
                }

                if (!_interactive)
                {
                    string fx = Installer.RepairServiceConfig();
                    if (fx.Length > 0) Installer.LockServiceAcl();
                    if (fx.Length > 0) Log.Warn("Có người đổi cấu hình dịch vụ UsbGuard (services.msc / sc config), đã trả lại: " + fx + ".");
                }

                if (cfg.IsPausedAt(DateTime.UtcNow))
                {
                    UsbDisks.ReleaseLocksExcept(null);
                    bool changed = SetMode("TẠM DỪNG");
                    Enforcer.Unblock();
                    if (changed) UsbDisks.ReenableDisabled();
                    AfterUnblock();
                    _notified.Clear();
                    var presentP = UsbDisks.PresentUsbStorage();
                    ReviveEjected(presentP, d => true);
                    return;
                }

                var whitelist = cfg.Whitelist;
                if (whitelist.Count == 0)
                {
                    SetMode("CHẶN TẤT CẢ");
                    Enforcer.Block();
                    _wasBlocking = true;
                }
                else
                {
                    SetMode("DANH SÁCH CHO PHÉP (" + whitelist.Count + " mục)");
                    Enforcer.Unblock();
                    AfterUnblock();
                    // USB vừa được thêm vào whitelist mà trước đó UsbGuard đã phải vô hiệu hoá: bật lại.
                    if (Settings.GetDisabledDevices().Exists(id => Whitelist.Matches(new[] { id }, whitelist)))
                        UsbDisks.ReenableDisabled(id => Whitelist.Matches(new[] { id }, whitelist));
                }

                // Lớp gỡ: ổ USB nào đã lên được (driver chạy) mà không có trong whitelist thì gỡ ngay.
                var mustBlock = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                var disks = UsbDisks.Scan();
                foreach (var disk in disks)
                    if (!Whitelist.Matches(disk.Ids, whitelist)) mustBlock.Add(disk.Key);
                UsbDisks.ReleaseLocksExcept(mustBlock);
                foreach (var disk in disks)
                {
                    if (Whitelist.Matches(disk.Ids, whitelist)) continue;
                    bool ok = UsbDisks.Eject(disk);
                    string key = disk.UsbDeviceId ?? disk.Key;
                    if (_notified.Add(key))
                    {
                        Log.Warn((ok ? "Đã gỡ thiết bị USB không được phép: " : "Phát hiện USB không được phép nhưng gỡ thất bại: ")
                                 + disk.Name + " | ID: " + string.Join(" ; ", disk.Ids));
                        Notify(disk.Name);
                    }
                }

                // Thiết bị bị chặn ngay từ driver (không bao giờ thành ổ đĩa): vẫn báo người dùng 1 lần mỗi lần cắm.
                var present = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (var dev in UsbDisks.PresentUsbStorage())
                {
                    present.Add(dev.InstanceId);
                    if (Whitelist.Matches(dev.Ids, whitelist))
                    {
                        // Đã bị tháo an toàn (mã 47) hoặc đã thử nạp lại mà Windows đòi khởi động lại (mã 14):
                        // ReviveEjected lo, "rút ra cắm lại" cổng đó bằng phần mềm.
                        if (UsbDisks.NeedsReplug(dev)) continue;
                        // USB được phép nhưng đang lỗi (bị gỡ/bị chặn trước khi được thêm vào danh sách): nạp lại 1 lần.
                        if (dev.Problem != 0 && dev.Problem != 22 && _kicked.Add(dev.InstanceId))
                        {
                            Log.Info("Nạp lại USB được phép: " + dev.Name + " | " + dev.InstanceId);
                            UsbDisks.Kick(dev);
                        }
                        continue;
                    }
                    if (dev.Problem != 0 && _notified.Add(dev.InstanceId))
                    {
                        Log.Warn("Đã chặn thiết bị USB lưu trữ (Windows không nạp driver, mã lỗi thiết bị " + dev.Problem + "): "
                                 + dev.Name + " | ID: " + dev.InstanceId);
                        Notify(dev.Name);
                    }
                }
                _notified.RemoveWhere(k => !present.Contains(k));
                _kicked.RemoveWhere(k => !present.Contains(k));
                ReviveEjected(UsbDisks.PresentUsbStorage(), d => Whitelist.Matches(d.Ids, whitelist));
            }
            catch (Exception ex)
            {
                Log.Warn("Lỗi trong vòng kiểm tra: " + ex.Message);
            }
            finally
            {
                if (sw.ElapsedMilliseconds > 4000) Log.Warn("Vòng kiểm tra chạy chậm: " + sw.ElapsedMilliseconds + " ms.");
                lock (_gate) { _busy = false; }
            }
        }

        /// <summary>
        /// Ghi nhớ USB đang cắm ở cổng nào, rồi với USB được phép dùng (đang tạm dừng hoặc có trong whitelist) mà Windows
        /// đã tháo an toàn trước đó (mã 47, hoặc biến khỏi Device Manager dù vẫn cắm): "rút ra cắm lại" cổng đó bằng phần mềm
        /// để USB hiện lại trong This PC, người dùng không phải rút tay. Thử tối đa 3 lần, cách nhau 10 giây.
        /// </summary>
        private void ReviveEjected(List<UsbStorageDevice> present, Func<UsbStorageDevice, bool> allowed)
        {
            try
            {
                var seen = Settings.GetSeenUsb();
                var keep = new List<UsbPortRef>();
                foreach (var d in present)
                    if (d.Port != null && !keep.Exists(r => r.InstanceId.Equals(d.Port.InstanceId, StringComparison.OrdinalIgnoreCase))) keep.Add(d.Port);
                var gone = new List<UsbStorageDevice>();
                foreach (var r in seen)
                {
                    if (keep.Exists(k => k.InstanceId.Equals(r.InstanceId, StringComparison.OrdinalIgnoreCase))) continue;
                    if (present.Exists(d => UsbPorts.SameDevice(d, r))) { keep.Add(r); continue; }
                    bool connected = false;
                    try { connected = UsbPorts.IsConnected(r); } catch { connected = true; }
                    if (connected) { keep.Add(r); gone.Add(UsbPorts.AsDevice(r)); }   // không còn cắm thì quên đi
                }
                if (keep.Count > 50) keep.RemoveRange(0, keep.Count - 50);
                string sig = string.Join(";", keep.ConvertAll(r => r.Serialize()));
                if (sig != _seenSig) { Settings.SetSeenUsb(keep); _seenSig = sig; }

                var candidates = new List<UsbStorageDevice>(gone);
                candidates.AddRange(present.FindAll(d => UsbDisks.NeedsReplug(d) && d.Port != null));
                var active = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                foreach (var d in candidates)
                {
                    if (!allowed(d)) continue;
                    active.Add(d.InstanceId);
                    KeyValuePair<DateTime, int> st;
                    _revive.TryGetValue(d.InstanceId, out st);
                    if (st.Value >= 3 || DateTime.UtcNow - st.Key < TimeSpan.FromSeconds(10)) continue;
                    _revive[d.InstanceId] = new KeyValuePair<DateTime, int>(DateTime.UtcNow, st.Value + 1);
                    Log.Info("USB được phép nhưng đã bị tháo khỏi Windows, tự nạp lại (thay cho rút ra cắm lại): " + d.Name +
                             " | " + d.InstanceId + " | cổng " + d.Port.Port + (st.Value > 0 ? " (lần " + (st.Value + 1) + ")" : ""));
                    UsbDisks.Kick(d);
                }
                foreach (var k in new List<string>(_revive.Keys)) if (!active.Contains(k)) _revive.Remove(k);
            }
            catch (Exception ex) { Log.Warn("Không nạp lại được USB đã bị tháo: " + ex.Message); }
        }

        /// <summary>Vừa chuyển từ chặn sang không chặn: cho Windows nạp lại driver các ổ USB đang cắm.</summary>
        private void AfterUnblock()
        {
            if (!_wasBlocking) return;
            _wasBlocking = false;
            try { UsbDisks.RetryBlockedDevices(); } catch (Exception ex) { Log.Warn("Không nạp lại được thiết bị USB: " + ex.Message); }
        }

        private bool SetMode(string mode)
        {
            if (mode == _mode) return false;
            _mode = mode;
            Log.Info("Chế độ: " + mode);
            return true;
        }

        /// <summary>Báo cho người đang ngồi máy biết USB bị chặn (hộp thoại tự đóng sau 15 giây, không chờ trả lời).</summary>
        private void Notify(string deviceName)
        {
            if (_interactive) { Console.WriteLine("[UsbGuard] Chặn: " + deviceName); return; }
            try
            {
                const string title = "UsbGuard";
                string msg = "Thiết bị lưu trữ USB \"" + deviceName + "\" không được phép sử dụng trên máy này nên đã bị chặn.\n" +
                             "Liên hệ quản trị viên nếu bạn cần dùng thiết bị này.";
                uint resp;
                uint session = Native.WTSGetActiveConsoleSessionId();
                if (session != 0xFFFFFFFF)
                    Native.WTSSendMessage(IntPtr.Zero, session, title, title.Length * 2, msg, msg.Length * 2,
                        0x30 /* MB_ICONWARNING */, 15, out resp, false);
            }
            catch { }
        }

        /// <summary>Chạy thử trực tiếp trong console (không cần cài đặt) để debug trên máy dev.</summary>
        public void RunInteractive()
        {
            _interactive = true;
            Console.WriteLine("Chạy chế độ console. Nhấn Enter để dừng.");
            OnStart(null);
            Console.ReadLine();
            OnStop();
        }
    }
}
