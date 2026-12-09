using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;

namespace UsbGuard
{
    /// <summary>
    /// Định dạng trao đổi dùng chung cho tệp cấu hình và kênh điều khiển: mỗi dòng "khoá=giá trị base64".
    /// Không phụ thuộc Windows API nên kiểm thử đơn vị được trên mọi hệ điều hành.
    /// </summary>
    public static class Wire
    {
        public const int MaxMessage = 1024 * 1024;   // đủ cho 500 mục whitelist x 200 ký tự sau base64

        public static byte[] Encode(IDictionary<string, string> d)
        {
            var sb = new StringBuilder();
            foreach (var kv in d)
            {
                if (string.IsNullOrEmpty(kv.Key) || kv.Key.IndexOfAny(new[] { '=', '\n', '\r' }) >= 0)
                    throw new ArgumentException("Khoá không hợp lệ: " + kv.Key);
                sb.Append(kv.Key).Append('=')
                  .Append(Convert.ToBase64String(Encoding.UTF8.GetBytes(kv.Value ?? ""))).Append('\n');
            }
            return Encoding.UTF8.GetBytes(sb.ToString());
        }

        public static Dictionary<string, string> Decode(byte[] data)
        {
            var d = new Dictionary<string, string>(StringComparer.Ordinal);
            if (data == null) return d;
            foreach (var line in Encoding.UTF8.GetString(data).Split('\n'))
            {
                if (line.Length == 0) continue;
                int i = line.IndexOf('=');
                if (i <= 0) throw new FormatException("Dòng sai định dạng.");
                d[line.Substring(0, i)] = Encoding.UTF8.GetString(Convert.FromBase64String(line.Substring(i + 1)));
            }
            return d;
        }

        public static string Get(IDictionary<string, string> d, string key)
        {
            string v;
            return d != null && d.TryGetValue(key, out v) ? v : null;
        }

        public static long GetLong(IDictionary<string, string> d, string key)
        {
            long v;
            return long.TryParse(Get(d, key), NumberStyles.Integer, CultureInfo.InvariantCulture, out v) ? v : 0L;
        }

        public static string Num(long v) { return v.ToString(CultureInfo.InvariantCulture); }

        /// <summary>Gửi 1 thông điệp: 4 byte độ dài (little-endian) + nội dung.</summary>
        public static void WriteMessage(Stream s, byte[] payload)
        {
            if (payload.Length > MaxMessage) throw new IOException("Thông điệp quá lớn.");
            var head = BitConverter.GetBytes(payload.Length);
            s.Write(head, 0, 4);
            s.Write(payload, 0, payload.Length);
            s.Flush();
        }

        public static byte[] ReadMessage(Stream s)
        {
            int n = BitConverter.ToInt32(ReadExact(s, 4), 0);
            if (n < 0 || n > MaxMessage) throw new IOException("Độ dài thông điệp không hợp lệ: " + n);
            return ReadExact(s, n);
        }

        private static byte[] ReadExact(Stream s, int n)
        {
            var b = new byte[n];
            int off = 0;
            while (off < n)
            {
                int r = s.Read(b, off, n - off);
                if (r <= 0) throw new EndOfStreamException("Kết nối đóng giữa chừng.");
                off += r;
            }
            return b;
        }
    }

    /// <summary>
    /// Toàn bộ cấu hình cần bảo vệ của UsbGuard: mã băm mật khẩu, whitelist, hạn tạm dừng, bộ đếm nhập sai.
    /// Từ bản 1.3 không còn nằm dạng chữ trong registry: dịch vụ (SYSTEM) là bên DUY NHẤT đọc/ghi, lưu thành 1 khối
    /// mã hoá DPAPI của tài khoản SYSTEM (ConfigStore). Quản trị viên chỉ đọc được khối mã hoá, không sửa, không giải mã được.
    /// </summary>
    public sealed class ConfigData
    {
        public const string FormatVersion = "1";
        public const int MaxWhitelist = 500;
        public const int MaxEntryLength = 200;
        public const int MaxPauseMinutes = 24 * 60;

        public string AuthHash;
        public List<string> Whitelist = new List<string>();
        public long PauseUntil;      // ticks UTC, 0 = không tạm dừng
        public int AuthFails;
        public long AuthLockUntil;   // ticks UTC

        public bool IsPausedAt(DateTime utcNow) { return PauseUntil > utcNow.Ticks; }

        public ConfigData Clone()
        {
            var c = (ConfigData)MemberwiseClone();
            c.Whitelist = new List<string>(Whitelist);
            return c;
        }

        public byte[] Serialize()
        {
            return Wire.Encode(new Dictionary<string, string>
            {
                { "v", FormatVersion },
                { "auth", AuthHash ?? "" },
                { "wl", string.Join("\n", Whitelist) },
                { "pause", Wire.Num(PauseUntil) },
                { "fails", Wire.Num(AuthFails) },
                { "lock", Wire.Num(AuthLockUntil) },
            });
        }

        /// <summary>Đọc lại cấu hình; dữ liệu sai định dạng hoặc thiếu mật khẩu thì ném FormatException.</summary>
        public static ConfigData Parse(byte[] data)
        {
            var d = Wire.Decode(data);
            if (Wire.Get(d, "v") != FormatVersion) throw new FormatException("Sai phiên bản định dạng cấu hình.");
            var c = new ConfigData
            {
                AuthHash = Wire.Get(d, "auth"),
                PauseUntil = Wire.GetLong(d, "pause"),
                AuthFails = (int)Math.Max(0, Math.Min(int.MaxValue, Wire.GetLong(d, "fails"))),
                AuthLockUntil = Wire.GetLong(d, "lock"),
            };
            if (string.IsNullOrEmpty(c.AuthHash)) throw new FormatException("Cấu hình không có mật khẩu quản trị.");
            c.Whitelist = SplitList(Wire.Get(d, "wl"));
            return c;
        }

        public static List<string> SplitList(string joined)
        {
            var l = new List<string>();
            foreach (var s in (joined ?? "").Split('\n')) if (s.Trim().Length > 0) l.Add(s.Trim());
            return l;
        }

        /// <summary>Kiểm tra 1 mục whitelist gửi tới qua kênh điều khiển (độ dài, không có ký tự điều khiển). Hợp lệ: null.</summary>
        public static string ValidateEntry(string entry)
        {
            if (!UsbGuard.Whitelist.IsValidEntry(entry)) return "ID thiết bị quá ngắn (tối thiểu " + UsbGuard.Whitelist.MinEntryLength + " ký tự).";
            if (entry.Trim().Length > MaxEntryLength) return "ID thiết bị quá dài (tối đa " + MaxEntryLength + " ký tự).";
            foreach (char ch in entry) if (char.IsControl(ch)) return "ID thiết bị chứa ký tự không hợp lệ.";
            return null;
        }

        /// <summary>Mô tả cách lưu mật khẩu để hiện ở "status" (không lộ muối hay mã băm).</summary>
        public static string DescribeHash(string stored)
        {
            if (string.IsNullOrEmpty(stored)) return "chưa đặt";
            var p = stored.Split('$');
            int n;
            if (p.Length >= 3 && p[0] == "pbkdf2-sha256" && int.TryParse(p[1], NumberStyles.Integer, CultureInfo.InvariantCulture, out n))
                return "PBKDF2-SHA256, " + n + " vòng, có muối";
            return "kiểu cũ (tự nâng cấp lên PBKDF2-SHA256 ở lần nhập đúng tiếp theo)";
        }
    }
}
