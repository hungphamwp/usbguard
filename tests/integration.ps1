<#
  Kiểm thử tích hợp UsbGuard trên Windows thật (chạy với quyền Administrator).
  Cài dịch vụ thật, đo phản ứng thật trên registry/SCM, thử tắt bằng admin và bằng user thường, rồi gỡ sạch.
  Không cần USB vật lý: các ca cắm USB thật nằm trong KICH-BAN-KIEM-THU.md (chạy trên máy có cổng USB).

  Dùng:  powershell -ExecutionPolicy Bypass -File tests\integration.ps1 -Exe bin\Release\net48\UsbGuard.exe
  Kết quả: tests\ket-qua\integration-<máy>.md và .json
#>
param(
    [Parameter(Mandatory = $true)][string]$Exe,
    [string]$OutDir = (Join-Path $PSScriptRoot 'ket-qua')
)

$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Exe = (Resolve-Path $Exe).Path
$Pw = 'MatKhauTest@2026'
$Svc = 'UsbGuard'
$UsbStor = 'HKLM:\SYSTEM\CurrentControlSet\Services\USBSTOR'
$Policy = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\RemovableStorageDevices'
$results = New-Object System.Collections.ArrayList
$transcript = New-Object System.Text.StringBuilder
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Say($s) { Write-Host $s; [void]$transcript.AppendLine($s) }

function Run-Exe([string[]]$a) {
    $out = & $Exe @a 2>&1 | Out-String
    $rc = $LASTEXITCODE
    Say ("> UsbGuard.exe " + ($a -join ' ').Replace($Pw, '********') + "   (mã thoát $rc)")
    foreach ($l in ($out.TrimEnd() -split "`r?`n")) { if ($l) { Say ("  " + $l) } }
    return @{ rc = $rc; out = $out }
}

function Run-Cmd([string]$file, [string]$argline) {
    $out = cmd.exe /c "$file $argline 2>&1" | Out-String
    $rc = $LASTEXITCODE
    Say ("> $file $argline   (mã thoát $rc)")
    foreach ($l in ($out.TrimEnd() -split "`r?`n")) { if ($l.Trim()) { Say ("  " + $l.Trim()) } }
    return @{ rc = $rc; out = $out }
}

function Check([string]$id, [string]$name, [bool]$ok, [string]$detail) {
    $r = [pscustomobject]@{ id = $id; ten = $name; dat = $ok; chi_tiet = $detail }
    [void]$results.Add($r)
    $mark = if ($ok) { "[ĐẠT] " } else { "[LỖI] " }
    Say ($mark + "$id $name — $detail")
}

function Get-Start { (Get-ItemProperty $UsbStor -Name Start -ErrorAction SilentlyContinue).Start }
function Get-DenyAll { (Get-ItemProperty $Policy -Name Deny_All -ErrorAction SilentlyContinue).Deny_All }
function Svc-State { $s = Get-Service $Svc -ErrorAction SilentlyContinue; if ($s) { [string]$s.Status } else { 'KHÔNG CÓ' } }
function Svc-Pid { (Get-CimInstance Win32_Service -Filter "Name='$Svc'" -ErrorAction SilentlyContinue).ProcessId }

# Chờ tới khi điều kiện đúng, trả về số mili giây đã chờ (hoặc -1 nếu hết giờ)
function Wait-Until([scriptblock]$cond, [int]$timeoutMs) {
    $sw = [Diagnostics.Stopwatch]::StartNew()
    while ($sw.ElapsedMilliseconds -lt $timeoutMs) {
        if (& $cond) { return [int]$sw.ElapsedMilliseconds }
        Start-Sleep -Milliseconds 100
    }
    return -1
}

$os = Get-CimInstance Win32_OperatingSystem
Say "=== KIỂM THỬ TÍCH HỢP USBGUARD ==="
Say ("Máy: $env:COMPUTERNAME | " + $os.Caption + " " + $os.Version + " | " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
Say ("Chạy bằng: " + [Security.Principal.WindowsIdentity]::GetCurrent().Name)
Say ("USBSTOR trước khi cài: Start = " + (Get-Start))
$hasUsbStor = Test-Path $UsbStor
# Giả lập công ty đã có sẵn 1 mục chính sách cấm cài thiết bị: UsbGuard không được đè hay xoá mục này.
$DevRestr = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\DeviceInstall\Restrictions'
$DenyList = "$DevRestr\DenyDeviceIDs"
New-Item -Path $DenyList -Force | Out-Null
Set-ItemProperty $DevRestr -Name DenyDeviceIDs -Value 1 -Type DWord
Set-ItemProperty $DenyList -Name '1' -Value 'USB\VID_DEAD&PID_BEEF'
Say "Chính sách có sẵn của 'công ty': DenyDeviceIDs\1 = USB\VID_DEAD&PID_BEEF"
function Get-OurDeny { $k = Get-ItemProperty $DenyList -ErrorAction SilentlyContinue; if ($k) { @($k.PSObject.Properties | Where-Object { $_.Name -like 'UsbGuard*' } | ForEach-Object { $_.Value }) } else { @() } }
Say ""

# ---------- TC01: cài đặt ----------
Say "--- TC01 Cài đặt dịch vụ ---"
$r = Run-Exe @('install', $Pw)
$t = Wait-Until { (Svc-State) -eq 'Running' } 15000
$svcObj = Get-Service $Svc -ErrorAction SilentlyContinue
Check 'TC01' 'Cài đặt, dịch vụ chạy' ($r.rc -eq 0 -and $t -ge 0) ("mã thoát $($r.rc), trạng thái " + (Svc-State))
Check 'TC02' 'Khởi động tự động cùng Windows' ($svcObj -and [string]$svcObj.StartType -eq 'Automatic') ("StartType = " + $svcObj.StartType)
$qf = Run-Cmd 'sc.exe' "qfailure $Svc"
Check 'TC03' 'Cấu hình tự khởi động lại khi bị kill' ($qf.out -match 'RESTART') 'sc qfailure có RESTART'
$qc = Run-Cmd 'sc.exe' "qc $Svc"
Check 'TC04' 'Chạy dưới tài khoản LocalSystem' ($qc.out -match 'LocalSystem') 'SERVICE_START_NAME = LocalSystem'

# ---------- TC05-07: chặn ở mức driver/chính sách ----------
Say ""; Say "--- TC05 Chặn driver lưu trữ USB ---"
if ($hasUsbStor) {
    $t = Wait-Until { (Get-Start) -eq 4 } 6000
    Check 'TC05' 'USBSTOR bị tắt (Start = 4)' ($t -ge 0) ("Start = " + (Get-Start) + ", sau $t ms")
} else { Check 'TC05' 'USBSTOR bị tắt (Start = 4)' $true 'máy không có khoá USBSTOR, bỏ qua' }
$t = Wait-Until { (Get-DenyAll) -eq 1 } 6000
Check 'TC06' 'Chính sách Removable Storage Deny_All = 1' ($t -ge 0) ("Deny_All = " + (Get-DenyAll))

if ($hasUsbStor) {
    Say "--- TC07 Sửa tay registry, dịch vụ phải tự khoá lại ---"
    Set-ItemProperty $UsbStor -Name Start -Value 3
    Say "  Đã đặt tay USBSTOR Start = 3"
    $t = Wait-Until { (Get-Start) -eq 4 } 8000
    Check 'TC07' 'Tự sửa khi registry bị đổi tay' ($t -ge 0) ("khôi phục Start = 4 sau $t ms")
    $script:repairMs = $t
}

# ---------- TC31-32: tầng 3 - cấm Windows cài thiết bị lưu trữ USB ----------
Say ""; Say "--- TC31 Tầng 3: Device Installation Restrictions ---"
$t = Wait-Until { (Get-OurDeny) -contains 'USB\Class_08' } 6000
$fl = (Get-ItemProperty $DevRestr -ErrorAction SilentlyContinue).DenyDeviceIDs
$foreign = (Get-ItemProperty $DenyList -ErrorAction SilentlyContinue).'1'
Check 'TC31' 'Tầng 3: cấm cài thiết bị lớp USB Mass Storage, giữ nguyên mục của công ty' ($t -ge 0 -and $fl -eq 1 -and $foreign -eq 'USB\VID_DEAD&PID_BEEF') ("DenyDeviceIDs = $fl, mục UsbGuard: " + ((Get-OurDeny) -join ', ') + "; mục công ty còn: $foreign")
Remove-ItemProperty $DenyList -Name 'UsbGuard3' -ErrorAction SilentlyContinue
Say "  Đã xoá tay mục UsbGuard3 (USB\Class_08)"
$t = Wait-Until { (Get-OurDeny) -contains 'USB\Class_08' } 8000
Check 'TC32' 'Tầng 3 tự sửa khi bị xoá tay' ($t -ge 0) ("khôi phục sau $t ms")

# ---------- TC08-10: "không tắt được" với Administrator ----------
Say ""; Say "--- TC08 Administrator thử dừng dịch vụ ---"
$r = Run-Cmd 'sc.exe' "stop $Svc"
Start-Sleep -Seconds 2
Check 'TC08' 'Admin "sc stop" bị từ chối' ($r.rc -ne 0 -and (Svc-State) -eq 'Running') ("mã $($r.rc) (1052 = dịch vụ không nhận lệnh Stop), trạng thái " + (Svc-State))
$err = $null
try { Stop-Service $Svc -ErrorAction Stop } catch { $err = $_.Exception.Message }
Say ("> Stop-Service UsbGuard  =>  " + $err)
Check 'TC09' 'Admin Stop-Service (PowerShell) bị từ chối' ($err -ne $null -and (Svc-State) -eq 'Running') ("trạng thái " + (Svc-State))

$pid1 = Svc-Pid
$r = Run-Cmd 'taskkill.exe' "/F /PID $pid1"
$t = Wait-Until { (Svc-State) -eq 'Running' -and (Svc-Pid) -ne $pid1 -and (Svc-Pid) -gt 0 } 20000
Check 'TC10' 'Bị kill tiến trình thì Windows tự chạy lại' ($t -ge 0) ("PID $pid1 -> " + (Svc-Pid) + ", chạy lại sau $t ms")
$script:restartMs = $t

# ---------- TC11-15: người dùng thường ----------
Say ""; Say "--- TC11 Người dùng thường (không phải Administrator) ---"
$uName = 'ugthuong'
$uPw = 'Th' + [Guid]::NewGuid().ToString('N').Substring(0, 12) + '!9'
net user $uName $uPw /add /y | Out-Null
Say "  Đã tạo tài khoản thường '$uName' (nhóm Users)."
$work = 'C:\ugtest'
New-Item -ItemType Directory -Force -Path $work | Out-Null
icacls $work /grant "${uName}:(OI)(CI)M" | Out-Null
Copy-Item $Exe "$work\UsbGuard.exe" -Force
Set-Service seclogon -StartupType Manual -ErrorAction SilentlyContinue
Start-Service seclogon -ErrorAction SilentlyContinue

$cred = New-Object Management.Automation.PSCredential($uName, (ConvertTo-SecureString $uPw -AsPlainText -Force))
function Ran($r) { return $r.rc -ge 0 -and $r.out -match 'EXIT=' }
function Run-AsUser([string]$label, [string]$cmdline) {
    $bat = "$work\$label.cmd"; $out = "$work\$label.txt"
    Set-Content $bat "@echo off`r`nchcp 65001 >nul`r`nwhoami`r`n$cmdline`r`necho EXIT=%ERRORLEVEL%" -Encoding ASCII
    try {
        # Đường dẫn không có dấu cách nên không bọc nháy (cmd /c bóc nháy sai khi có nhiều cặp nháy)
        $p = Start-Process cmd.exe -ArgumentList "/c $bat > $out 2>&1" -Credential $cred -WorkingDirectory $work -Wait -PassThru -LoadUserProfile
        Say ("  (tiến trình user thường kết thúc, mã " + $p.ExitCode + ")")
    } catch { Say ("  Không chạy được bằng user thường: " + $_.Exception.Message); return @{ rc = -999; out = '' } }
    $txt = if (Test-Path $out) { Get-Content $out -Raw -Encoding UTF8 } else { '' }
    $rc = if ($txt -match 'EXIT=(-?\d+)') { [int]$Matches[1] } else { -998 }
    Say ("> [$uName] " + $cmdline.Replace($Pw, '********') + "   (mã thoát $rc)")
    foreach ($l in ($txt.TrimEnd() -split "`r?`n")) { if ($l.Trim() -and $l -notmatch '^EXIT=') { Say ("  " + $l.Trim()) } }
    return @{ rc = $rc; out = $txt }
}

$r = Run-AsUser 'u1' "sc.exe stop $Svc"
Check 'TC11' 'User thường "sc stop" bị từ chối quyền' ($r.rc -eq 5 -and (Svc-State) -eq 'Running') ("mã $($r.rc) (5 = Access is denied)")
$r = Run-AsUser 'u2' "sc.exe config $Svc start= disabled"
Check 'TC12' 'User thường không đổi được kiểu khởi động' ($r.rc -eq 5) ("mã $($r.rc)")
$r = Run-AsUser 'u3' "sc.exe delete $Svc"
Check 'TC13' 'User thường không xoá được dịch vụ' ($r.rc -eq 5 -and (Svc-State) -eq 'Running') ("mã $($r.rc)")
$r = Run-AsUser 'u4' "reg.exe query HKLM\SOFTWARE\UsbGuard"
Check 'TC14' 'User thường không đọc được cấu hình/mã băm mật khẩu' ((Ran $r) -and $r.rc -ne 0 -and $r.out -notmatch 'pbkdf2') ("mã $($r.rc)")
$r = Run-AsUser 'u5' "UsbGuard.exe uninstall $Pw"
Check 'TC15' 'User thường gỡ cài đặt bị từ chối (kể cả biết mật khẩu)' ((Ran $r) -and $r.rc -ne 0 -and (Svc-State) -eq 'Running') ("mã $($r.rc)")
$r = Run-AsUser 'u6' "reg.exe add HKLM\SYSTEM\CurrentControlSet\Services\USBSTOR /v Start /t REG_DWORD /d 3 /f"
Check 'TC16' 'User thường không mở lại được driver USB' ((Ran $r) -and $r.rc -ne 0 -and ((-not $hasUsbStor) -or (Get-Start) -eq 4)) ("mã $($r.rc)")

# ---------- TC17-22: chức năng quản trị ----------
Say ""; Say "--- TC17 Chức năng quản trị (Administrator) ---"
$r = Run-Exe @('pause', '1', 'sai-mat-khau-123')
Check 'TC17' 'Tạm dừng với sai mật khẩu bị từ chối' ($r.rc -eq 3 -and (Get-DenyAll) -eq 1) ("mã $($r.rc)")
$r = Run-Exe @('pause', '1', $Pw)
$t = Wait-Until { (Get-DenyAll) -eq $null -and ((-not $hasUsbStor) -or (Get-Start) -eq 3) } 6000
Check 'TC18' 'Tạm dừng đúng mật khẩu: mở lại USB' ($r.rc -eq 0 -and $t -ge 0) ("USBSTOR Start = " + (Get-Start) + ", sau $t ms")
$r = Run-Exe @('resume', $Pw)
$t = Wait-Until { (Get-DenyAll) -eq 1 -and ((-not $hasUsbStor) -or (Get-Start) -eq 4) } 6000
Check 'TC19' 'Bật lại chặn' ($r.rc -eq 0 -and $t -ge 0) ("USBSTOR Start = " + (Get-Start) + ", sau $t ms")
$r = Run-Exe @('whitelist', 'add', 'VID_0951&PID_1666', $Pw)
$t = Wait-Until { (Get-DenyAll) -eq $null -and ((-not $hasUsbStor) -or (Get-Start) -eq 3) } 6000
Check 'TC20' 'Có whitelist: chuyển sang chế độ danh sách cho phép' ($r.rc -eq 0 -and $t -ge 0) ("driver mở để USB được phép chạy, sau $t ms")
$r = Run-Exe @('whitelist', 'list')
Check 'TC21' 'Xem whitelist' ($r.rc -eq 0 -and $r.out -match 'VID_0951') 'có VID_0951&PID_1666'
$r = Run-Exe @('whitelist', 'remove', 'VID_0951&PID_1666', $Pw)
$t = Wait-Until { (Get-DenyAll) -eq 1 -and ((-not $hasUsbStor) -or (Get-Start) -eq 4) } 6000
Check 'TC22' 'Xoá whitelist: quay lại chặn tất cả' ($r.rc -eq 0 -and $t -ge 0) ("sau $t ms")
$r = Run-Exe @('passwd', $Pw, 'MatKhauMoi@2026')
$r2 = Run-Exe @('passwd', 'MatKhauMoi@2026', $Pw)
Check 'TC23' 'Đổi mật khẩu quản trị' ($r.rc -eq 0 -and $r2.rc -eq 0) 'đổi sang mật khẩu mới rồi đổi lại'
$r = Run-Exe @('devices', '--all')
Check 'TC24' 'Liệt kê ổ đĩa qua SetupAPI + IOCTL (gọi API Windows thật)' ($r.rc -eq 0 -and $r.out -match 'bus ') 'đọc được loại bus của từng ổ'
$r = Run-Exe @('devices')
Check 'TC25' 'Không nhận nhầm ổ cứng trong máy là USB' ($r.rc -eq 0 -and $r.out -match ': 0') 'máy không cắm USB, kết quả 0 ổ USB'
$r = Run-Exe @('status')
Check 'TC26' 'Xem trạng thái' ($r.rc -eq 0 -and $r.out -match 'RUNNING') 'RUNNING, chế độ CHẶN TẤT CẢ'
Check 'TC33' 'Trạng thái hiện đủ 3 tầng chặn' ($r.out -match 'Tầng 1 driver USBSTOR: TẮT' -and $r.out -match 'Tầng 2 Deny_All: BẬT' -and $r.out -match 'Tầng 3 cấm cài USB lưu trữ: BẬT') ((($r.out -split "`n") | Where-Object { $_ -match 'Tầng 1' }) -join '')

$logFile = Join-Path $env:ProgramData 'UsbGuard\usbguard.log'
$logTxt = if (Test-Path $logFile) { Get-Content $logFile -Raw -Encoding UTF8 } else { '' }
Check 'TC27' 'Ghi nhật ký hoạt động' ($logTxt -match 'Chế độ' -and $logTxt -match 'khởi động') $logFile

# Số lần nhập sai: từ 1.3 nằm trong khối mã hoá, chỉ đọc được qua "status" (dịch vụ trả lời).
function Get-Fails {
    $o = & $Exe status 2>&1 | Out-String
    if ($o -match 'Số lần nhập sai liên tiếp: (\d+)') { [int]$Matches[1] } else { -1 }
}

# ---------- TC35-37: chống dò mật khẩu ----------
Say ""; Say "--- TC35 Chống dò mật khẩu ---"
$r = Run-Exe @('status')
Check 'TC35' 'Mật khẩu lưu bằng PBKDF2-SHA256 600.000 vòng, có muối' ($r.out -match 'PBKDF2-SHA256, 600000 vòng, có muối') ((($r.out -split "`n") | Where-Object { $_ -match 'Mật khẩu quản trị' }) -join '').Trim()
$r5 = $null
for ($i = 1; $i -le 5; $i++) { $r5 = Run-Exe @('pause', '1', "sai-mat-khau-$i") }
$sw = [Diagnostics.Stopwatch]::StartNew()
$r = Run-Exe @('pause', '1', $Pw)
$fails = Get-Fails
Check 'TC36' 'Sai 5 lần liên tiếp: bị khoá, nhập đúng mật khẩu cũng bị từ chối tới khi hết khoá' ($r5.out -match 'thử lại sau' -and $r.rc -eq 3 -and $r.out -match 'thử lại sau' -and (Get-DenyAll) -eq 1 -and $fails -eq 5) ("lần sai thứ 5: " + (($r5.out -split "`n") | Where-Object { $_ -match 'thử lại' } | Select-Object -First 1).Trim() + " | nhập đúng khi đang khoá: mã $($r.rc)")
Start-Sleep -Milliseconds ([math]::Max(0, 31500 - $sw.ElapsedMilliseconds))
$r = Run-Exe @('resume', $Pw)
$fails = Get-Fails
Check 'TC37' 'Hết 30 giây khoá: đúng mật khẩu dùng lại được, bộ đếm sai về 0' ($r.rc -eq 0 -and $fails -eq 0) ("mã $($r.rc), số lần sai còn lại $fails")

# ---------- TC41-47: Admin sửa thẳng registry cấu hình (lỗi nhóm báo 07/12/2026, sửa ở 1.3) ----------
Say ""; Say "--- TC41 Admin can thiệp khoá cấu hình HKLM\SOFTWARE\UsbGuard ---"
$CfgKey = 'HKLM:\SOFTWARE\UsbGuard'
Add-Type -IgnoreWarnings -TypeDefinition @'
#pragma warning disable
using System;
using System.Runtime.InteropServices;
using System.Security.AccessControl;
using System.Security.Principal;
using System.Security.Cryptography;
using Microsoft.Win32;
public static class Tamper {
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool OpenProcessToken(IntPtr h, uint acc, out IntPtr tok);
    [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool LookupPrivilegeValue(string sys, string name, out long luid);
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool AdjustTokenPrivileges(IntPtr tok, bool all, ref TP st, int len, IntPtr prev, IntPtr ret);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
    [StructLayout(LayoutKind.Sequential, Pack = 4)] struct TP { public int Count; public long Luid; public int Attr; }
    static void Enable(string name) {
        IntPtr tok; long luid;
        OpenProcessToken(GetCurrentProcess(), 0x28, out tok);
        LookupPrivilegeValue(null, name, out luid);
        var tp = new TP { Count = 1, Luid = luid, Attr = 2 };
        AdjustTokenPrivileges(tok, false, ref tp, 0, IntPtr.Zero, IntPtr.Zero);
    }
    // Kẻ tấn công là admin: chiếm quyền sở hữu khoá, xoá hết quyền cũ (kể cả của SYSTEM), tự cấp toàn quyền.
    public static string TakeOver(string path) {
        Enable("SeTakeOwnershipPrivilege");
        var admins = new SecurityIdentifier(WellKnownSidType.BuiltinAdministratorsSid, null);
        using (var hk = RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, RegistryView.Registry64)) {
            using (var k = hk.OpenSubKey(path, RegistryKeyPermissionCheck.ReadWriteSubTree, RegistryRights.TakeOwnership)) {
                var o = new RegistrySecurity(); o.SetOwner(admins); k.SetAccessControl(o);
            }
            using (var k = hk.OpenSubKey(path, RegistryKeyPermissionCheck.ReadWriteSubTree, RegistryRights.ChangePermissions | RegistryRights.ReadPermissions)) {
                var rs = new RegistrySecurity();
                rs.SetAccessRuleProtection(true, false);
                rs.AddAccessRule(new RegistryAccessRule(admins, RegistryRights.FullControl, InheritanceFlags.ContainerInherit, PropagationFlags.None, AccessControlType.Allow));
                k.SetAccessControl(rs);
            }
        }
        return "ok";
    }
    public static string Owner(string path) {
        using (var hk = RegistryKey.OpenBaseKey(RegistryHive.LocalMachine, RegistryView.Registry64))
        using (var k = hk.OpenSubKey(path, RegistryKeyPermissionCheck.ReadSubTree, RegistryRights.ReadPermissions))
            return k.GetAccessControl(AccessControlSections.Owner).GetOwner(typeof(SecurityIdentifier)).Translate(typeof(NTAccount)).Value;
    }
    // Mã băm hợp lệ theo đúng định dạng UsbGuard 1.2.x, cho mật khẩu do kẻ tấn công chọn.
    public static string Hash(string pw) {
        var salt = new byte[16]; using (var rng = RandomNumberGenerator.Create()) rng.GetBytes(salt);
        using (var d = new Rfc2898DeriveBytes(pw, salt, 600000, HashAlgorithmName.SHA256))
            return "pbkdf2-sha256$600000$" + Convert.ToBase64String(salt) + "$" + Convert.ToBase64String(d.GetBytes(32));
    }
}
'@
function Cfg-Names { $k = Get-Item $CfgKey -ErrorAction SilentlyContinue; if ($k) { @($k.GetValueNames()) } else { @() } }
function Cfg-Blob { $v = (Get-ItemProperty $CfgKey -Name Config -ErrorAction SilentlyContinue).Config; if ($v) { return ,([byte[]]$v) } else { return $null } }

$blob = Cfg-Blob
$names = Cfg-Names
$plain = if ($blob) { [Text.Encoding]::ASCII.GetString($blob) + [Text.Encoding]::Unicode.GetString($blob) } else { '' }
Check 'TC41' 'Cấu hình là khối mã hoá DPAPI: không còn mật khẩu/whitelist dạng chữ trong registry' ($blob -is [byte[]] -and $blob.Length -gt 100 -and $plain -notmatch 'pbkdf2' -and -not ($names -contains 'AuthHash') -and -not ($names -contains 'Whitelist')) ("giá trị trong khoá: " + ($names -join ', ') + "; Config " + $blob.Length + " byte, không thấy 'pbkdf2'")

$attackHash = [Tamper]::Hash('KeTanCong@2026')
$tries = @(
    "add HKLM\SOFTWARE\UsbGuard /v AuthHash /t REG_SZ /d $attackHash /f",
    "add HKLM\SOFTWARE\UsbGuard /v Whitelist /t REG_MULTI_SZ /d USBSTOR /f",
    "add HKLM\SOFTWARE\UsbGuard /v PauseUntil /t REG_QWORD /d 0x7fffffffffffffff /f",
    "add HKLM\SOFTWARE\UsbGuard /v Uninstalling /t REG_DWORD /d 1 /f",
    "add HKLM\SOFTWARE\UsbGuard /v Config /t REG_BINARY /d 00 /f",
    "delete HKLM\SOFTWARE\UsbGuard /v Config /f",
    "delete HKLM\SOFTWARE\UsbGuard /f"
)
$denied = 0
foreach ($a in $tries) { $x = Run-Cmd 'reg.exe' $a; if ($x.rc -ne 0) { $denied++ } }
Start-Sleep -Seconds 3
Check 'TC42' 'Admin sửa/xoá khoá cấu hình bằng regedit/reg.exe: bị từ chối, vẫn chặn' ($denied -eq $tries.Count -and (Svc-State) -eq 'Running' -and (Get-DenyAll) -eq 1 -and (Cfg-Blob) -ne $null) ("$denied/" + $tries.Count + " lệnh bị từ chối (Access is denied), Deny_All = " + (Get-DenyAll))

$aclErr = ''
try { $acl = Get-Acl $CfgKey; $acl.SetAccessRule((New-Object Security.AccessControl.RegistryAccessRule('Administrators', 'FullControl', 'Allow'))); Set-Acl $CfgKey $acl -ErrorAction Stop; Say "> Set-Acl: thành công (KHÔNG mong đợi)" }
catch { $aclErr = $_.Exception.Message; Say ("> Set-Acl bị từ chối: " + $aclErr) }
$y = Run-Cmd 'reg.exe' 'add HKLM\SOFTWARE\UsbGuard /v Whitelist /t REG_MULTI_SZ /d USBSTOR /f'
Check 'TC43' 'Admin tự cấp quyền ghi cho mình (Set-Acl) bị từ chối' ($aclErr -ne '' -and $y.rc -ne 0) ("Set-Acl bị từ chối, ghi sau đó mã $($y.rc)")

# Tấn công mạnh nhất: chiếm quyền sở hữu (SeTakeOwnershipPrivilege), gạch quyền SYSTEM, rồi ghi đè:
# phát lại khối cấu hình cũ lúc đang tạm dừng 24 giờ + mật khẩu của kẻ tấn công + cờ gỡ cài đặt + whitelist mở toang.
$r = Run-Exe @('pause', '1440', $Pw)
$oldBlob = Cfg-Blob
$r = Run-Exe @('resume', $Pw)
[void](Wait-Until { (Get-DenyAll) -eq 1 } 6000)
Say ("> Kẻ tấn công chiếm quyền sở hữu khoá: " + [Tamper]::TakeOver('SOFTWARE\UsbGuard') + ", chủ sở hữu = " + [Tamper]::Owner('SOFTWARE\UsbGuard'))
Set-ItemProperty $CfgKey -Name Config -Value $oldBlob -Type Binary
Set-ItemProperty $CfgKey -Name AuthHash -Value $attackHash -Type String
Set-ItemProperty $CfgKey -Name Whitelist -Value @('USBSTOR', 'VID_') -Type MultiString
Set-ItemProperty $CfgKey -Name Uninstalling -Value 1 -Type DWord
$t = Wait-Until { $n = Cfg-Names; -not ($n -contains 'AuthHash') -and -not ($n -contains 'Uninstalling') -and -not ($n -contains 'Whitelist') } 45000
Start-Sleep -Seconds 3
$u = Run-Exe @('uninstall', 'KeTanCong@2026')
$p = Run-Exe @('pause', '5', 'KeTanCong@2026')
Check 'TC44' 'Chiếm quyền sở hữu khoá rồi ghi đè (phát lại khối cũ, mã băm giả, cờ gỡ, whitelist): không có tác dụng' ($t -ge 0 -and (Svc-State) -eq 'Running' -and (Get-DenyAll) -eq 1 -and $u.rc -eq 3 -and $p.rc -eq 3) ("dọn giá trị giả sau $t ms; mật khẩu kẻ tấn công: gỡ mã $($u.rc), tạm dừng mã $($p.rc); Deny_All = " + (Get-DenyAll))
$r = Run-Exe @('resume', $Pw)
Check 'TC45' 'Sau tấn công, mật khẩu thật vẫn dùng được, cấu hình nguyên vẹn' ($r.rc -eq 0 -and (Get-Fails) -eq 0) ("resume mã $($r.rc)")

$t = Wait-Until { try { [Tamper]::Owner('SOFTWARE\UsbGuard') -match 'SYSTEM' } catch { $false } } 45000
$y = Run-Cmd 'reg.exe' 'add HKLM\SOFTWARE\UsbGuard /v Whitelist /t REG_MULTI_SZ /d USBSTOR /f'
Check 'TC46' 'Dịch vụ tự lấy lại quyền sở hữu và khoá lại quyền ghi' ($t -ge 0 -and $y.rc -ne 0) ("chủ sở hữu SYSTEM sau $t ms, admin ghi lại mã $($y.rc)")

[void][Tamper]::TakeOver('SOFTWARE\UsbGuard')
Remove-ItemProperty $CfgKey -Name Config
$t = Wait-Until { (Cfg-Blob) -ne $null } 15000
$logTxt = if (Test-Path $logFile) { Get-Content $logFile -Raw -Encoding UTF8 } else { '' }
Check 'TC47' 'Xoá khối cấu hình khi dịch vụ đang chạy: tự ghi lại ngay, có cảnh báo trong nhật ký' ($t -ge 0 -and $logTxt -match 'Có người sửa cấu hình UsbGuard' -and (Get-DenyAll) -eq 1) ("ghi lại sau $t ms")
[void](Wait-Until { try { [Tamper]::Owner('SOFTWARE\UsbGuard') -match 'SYSTEM' } catch { $false } } 45000)

# ---------- TC38-40: Admin đổi kiểu khởi động (services.msc / sc config / Registry) ----------
Say ""; Say "--- TC38 Đổi Startup type thành Disabled ---"
$SvcKey = "HKLM:\SYSTEM\CurrentControlSet\Services\$Svc"
$r = Run-Cmd 'sc.exe' "config $Svc start= disabled"
$st = (Get-CimInstance Win32_Service -Filter "Name='$Svc'").StartMode
Check 'TC38' 'Admin đổi Startup type (services.msc, sc config): bị từ chối' ($r.rc -eq 5 -and $st -eq 'Auto') ("sc config mã $($r.rc), StartMode = $st")
Set-ItemProperty $SvcKey -Name Start -Value 4
$t = Wait-Until { (Get-ItemProperty $SvcKey -Name Start).Start -eq 2 } 15000
Check 'TC39' 'Admin sửa thẳng Registry đặt dịch vụ Disabled: dịch vụ tự trả lại Automatic' ($t -ge 0 -and (Svc-State) -eq 'Running') ("trả lại sau $t ms")
Remove-ItemProperty $SvcKey -Name FailureActions -ErrorAction SilentlyContinue
$t = Wait-Until { $q = cmd.exe /c "sc.exe qfailure $Svc 2>&1" | Out-String; $q -match 'RESTART' } 15000
Check 'TC40' 'Admin xoá cấu hình tự chạy lại khi bị kill: dịch vụ tự đặt lại' ($t -ge 0) ("đặt lại sau $t ms")

# ---------- Đo tài nguyên (không tính đạt/lỗi, chỉ ghi số đo) ----------
Say ""; Say "--- Đo tài nguyên dịch vụ trong 60 giây ---"
$procId = Svc-Pid
$pr = Get-Process -Id $procId
$cpu0 = $pr.TotalProcessorTime.TotalMilliseconds; $sw = [Diagnostics.Stopwatch]::StartNew()
$ramMax = 0; $ramSum = 0; $nS = 0
for ($k = 0; $k -lt 60; $k++) {
    Start-Sleep -Seconds 1
    $pr.Refresh(); $mb = [math]::Round($pr.WorkingSet64 / 1MB, 1)
    $ramSum += $mb; $nS++; if ($mb -gt $ramMax) { $ramMax = $mb }
}
$pr.Refresh()
$cpuPct = [math]::Round(100 * ($pr.TotalProcessorTime.TotalMilliseconds - $cpu0) / $sw.ElapsedMilliseconds / [Environment]::ProcessorCount, 2)
$script:ramTb = [math]::Round($ramSum / $nS, 1); $script:ramMax = $ramMax; $script:cpuPct = $cpuPct
Say ("  RAM (working set): trung bình $($script:ramTb) MB, cao nhất $ramMax MB; CPU trung bình $cpuPct % (trên " + [Environment]::ProcessorCount + " lõi)")

# ---------- TC28-30: gỡ cài đặt ----------
Say ""; Say "--- TC28 Gỡ cài đặt ---"
$r = Run-Exe @('uninstall', 'sai-mat-khau-123')
Check 'TC28' 'Gỡ với sai mật khẩu bị từ chối' ($r.rc -eq 3 -and (Svc-State) -eq 'Running') ("mã $($r.rc), trạng thái " + (Svc-State))
$sw = [Diagnostics.Stopwatch]::StartNew()
$r = Run-Exe @('uninstall', $Pw)
$ms = $sw.ElapsedMilliseconds
$q = Run-Cmd 'sc.exe' "query $Svc"
Check 'TC29' 'Gỡ đúng mật khẩu: dịch vụ tự dừng và bị xoá' ($r.rc -eq 0 -and $q.rc -eq 1060) ("mất $ms ms, sc query trả 1060 (không còn dịch vụ)")
$clean = ((-not $hasUsbStor) -or (Get-Start) -eq 3) -and (Get-DenyAll) -eq $null -and -not (Test-Path 'HKLM:\SOFTWARE\UsbGuard') -and -not (Test-Path "$env:ProgramFiles\UsbGuard")
Check 'TC30' 'Trả lại mặc định Windows sau khi gỡ' $clean ("USBSTOR Start = " + (Get-Start) + ", Deny_All = " + (Get-DenyAll) + ", khoá cấu hình còn: " + (Test-Path 'HKLM:\SOFTWARE\UsbGuard') + ", thư mục cài còn: " + (Test-Path "$env:ProgramFiles\UsbGuard"))
$fl = (Get-ItemProperty $DevRestr -ErrorAction SilentlyContinue).DenyDeviceIDs
$foreign = (Get-ItemProperty $DenyList -ErrorAction SilentlyContinue).'1'
Check 'TC34' 'Gỡ cài đặt chỉ xoá mục của UsbGuard, giữ chính sách có sẵn của công ty' ((Get-OurDeny).Count -eq 0 -and $fl -eq 1 -and $foreign -eq 'USB\VID_DEAD&PID_BEEF') ("còn mục UsbGuard: " + (Get-OurDeny).Count + ", DenyDeviceIDs = $fl, mục công ty: $foreign")
Remove-Item $DevRestr -Recurse -Force -ErrorAction SilentlyContinue

net user $uName /delete | Out-Null
Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue

# ---------- Ghi kết quả ----------
$pass = @($results | Where-Object { $_.dat }).Count
$total = $results.Count
Say ""; Say "=== KẾT QUẢ: $pass/$total ca ĐẠT ==="
$tag = ($os.Caption -replace '[^A-Za-z0-9]+', '-').Trim('-')
$md = New-Object System.Text.StringBuilder
[void]$md.AppendLine("# Kết quả kiểm thử tích hợp UsbGuard — " + $os.Caption + " (" + $os.Version + ")")
[void]$md.AppendLine("")
[void]$md.AppendLine("Thời điểm: " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss') + " · Kết quả: **$pass/$total ca đạt**")
[void]$md.AppendLine("")
[void]$md.AppendLine("| Mã | Ca kiểm thử | Kết quả | Chi tiết |")
[void]$md.AppendLine("|---|---|---|---|")
foreach ($x in $results) {
    $kq = if ($x.dat) { 'Đạt' } else { 'Không đạt' }
    [void]$md.AppendLine("| $($x.id) | $($x.ten) | $kq | $($x.chi_tiet) |")
}
[void]$md.AppendLine("")
[void]$md.AppendLine("## Nhật ký chạy")
[void]$md.AppendLine('```')
[void]$md.Append($transcript.ToString())
[void]$md.AppendLine('```')
[IO.File]::WriteAllText((Join-Path $OutDir "integration-$tag.md"), $md.ToString(), (New-Object Text.UTF8Encoding($false)))
[pscustomobject]@{ he_dieu_hanh = $os.Caption; phien_ban = $os.Version; dat = $pass; tong = $total; tu_sua_ms = $script:repairMs; chay_lai_ms = $script:restartMs; ram_tb_mb = $script:ramTb; ram_max_mb = $script:ramMax; cpu_pct = $script:cpuPct; ca = $results } |
    ConvertTo-Json -Depth 5 | Set-Content (Join-Path $OutDir "integration-$tag.json") -Encoding UTF8
if ($pass -ne $total) { exit 1 } else { exit 0 }
