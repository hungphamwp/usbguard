using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UsbGuard;
using Xunit;

namespace UsbGuard.Tests
{
    /// <summary>Kiểm thử phần thuần của bản 1.3: định dạng khối cấu hình và thông điệp kênh điều khiển.</summary>
    public class ConfigDataTests
    {
        private static ConfigData Mau()
        {
            return new ConfigData
            {
                AuthHash = Auth.Hash("MatKhauManh123"),
                Whitelist = new List<string> { "VID_0951&PID_1666", "AA0123456789" },
                PauseUntil = 638700000000000000,
                AuthFails = 3,
                AuthLockUntil = 638700000000001234,
            };
        }

        [Fact]
        public void Serialize_RoiParse_GiuNguyenMoiTruong()
        {
            var c = Mau();
            var d = ConfigData.Parse(c.Serialize());
            Assert.Equal(c.AuthHash, d.AuthHash);
            Assert.Equal(c.Whitelist, d.Whitelist);
            Assert.Equal(c.PauseUntil, d.PauseUntil);
            Assert.Equal(c.AuthFails, d.AuthFails);
            Assert.Equal(c.AuthLockUntil, d.AuthLockUntil);
            Assert.True(Auth.Verify("MatKhauManh123", d.AuthHash));
        }

        [Fact]
        public void Parse_ThieuMatKhau_NemLoi()
        {
            var c = Mau(); c.AuthHash = "";
            Assert.Throws<FormatException>(() => ConfigData.Parse(c.Serialize()));
        }

        [Fact]
        public void Parse_SaiPhienBan_NemLoi()
        {
            var b = Wire.Encode(new Dictionary<string, string> { { "v", "99" }, { "auth", "x" } });
            Assert.Throws<FormatException>(() => ConfigData.Parse(b));
        }

        [Fact]
        public void Parse_DuLieuRac_NemLoi()
        {
            Assert.ThrowsAny<FormatException>(() => ConfigData.Parse(Encoding.UTF8.GetBytes("khong co dau bang\n")));
            Assert.ThrowsAny<FormatException>(() => ConfigData.Parse(Encoding.UTF8.GetBytes("v=@@@khongphaibase64\n")));
        }

        [Fact]
        public void Clone_SuaBanSao_KhongAnhHuongBanGoc()
        {
            var c = Mau();
            var k = c.Clone();
            k.Whitelist.Add("THEM_MOI_123");
            k.AuthFails = 9;
            Assert.Equal(2, c.Whitelist.Count);
            Assert.Equal(3, c.AuthFails);
        }

        [Fact]
        public void IsPausedAt_SoVoiThoiDiem()
        {
            var c = new ConfigData { AuthHash = "x", PauseUntil = new DateTime(2026, 12, 9, 10, 0, 0, DateTimeKind.Utc).Ticks };
            Assert.True(c.IsPausedAt(new DateTime(2026, 12, 9, 9, 59, 0, DateTimeKind.Utc)));
            Assert.False(c.IsPausedAt(new DateTime(2026, 12, 9, 10, 0, 1, DateTimeKind.Utc)));
            Assert.False(new ConfigData().IsPausedAt(DateTime.UtcNow));
        }

        [Theory]
        [InlineData("VID_0951&PID_1666", true)]
        [InlineData("abc", false)]
        [InlineData("   ", false)]
        [InlineData("VID_0951\nPID_1666", false)]
        [InlineData("VID_0951\u0000PID", false)]
        public void ValidateEntry_KiemTraMucWhitelist(string entry, bool hopLe)
        {
            Assert.Equal(hopLe, ConfigData.ValidateEntry(entry) == null);
        }

        [Fact]
        public void ValidateEntry_QuaDai_BiTuChoi()
        {
            Assert.NotNull(ConfigData.ValidateEntry(new string('A', ConfigData.MaxEntryLength + 1)));
            Assert.Null(ConfigData.ValidateEntry(new string('A', ConfigData.MaxEntryLength)));
        }

        [Fact]
        public void DescribeHash_KhongLoMaBam()
        {
            string h = Auth.Hash("MatKhauManh123");
            string m = ConfigData.DescribeHash(h);
            Assert.Equal("PBKDF2-SHA256, 600000 vòng, có muối", m);
            Assert.DoesNotContain(h.Split('$')[3], m);
            Assert.Equal("chưa đặt", ConfigData.DescribeHash(null));
            Assert.StartsWith("kiểu cũ", ConfigData.DescribeHash("pbkdf2$10000$c2FsdA==$aGFzaA=="));
        }

        [Fact]
        public void SplitList_BoDongTrong()
        {
            Assert.Equal(new[] { "A1", "B2" }, ConfigData.SplitList("A1\n\n  B2 \n"));
            Assert.Empty(ConfigData.SplitList(null));
        }

        [Fact]
        public void Wire_GiaTriCoXuongDongVaDauBang_GiuNguyen()
        {
            var d = new Dictionary<string, string> { { "a", "x=y\nz" }, { "rong", "" }, { "viet", "Tiếng Việt có dấu" } };
            var r = Wire.Decode(Wire.Encode(d));
            Assert.Equal(d, r);
        }

        [Fact]
        public void Wire_KhoaKhongHopLe_NemLoi()
        {
            Assert.Throws<ArgumentException>(() => Wire.Encode(new Dictionary<string, string> { { "a=b", "1" } }));
            Assert.Throws<ArgumentException>(() => Wire.Encode(new Dictionary<string, string> { { "a\nb", "1" } }));
        }

        [Fact]
        public void Wire_GetLong_SoSaiHoacThieu_TraVe0()
        {
            var d = new Dictionary<string, string> { { "n", "123" }, { "x", "abc" } };
            Assert.Equal(123L, Wire.GetLong(d, "n"));
            Assert.Equal(0L, Wire.GetLong(d, "x"));
            Assert.Equal(0L, Wire.GetLong(d, "khong-co"));
        }

        [Fact]
        public void Wire_ThongDiep_GuiNhanQuaLuong()
        {
            var ms = new MemoryStream();
            var payload = Wire.Encode(new Dictionary<string, string> { { "op", "status" } });
            Wire.WriteMessage(ms, payload);
            Wire.WriteMessage(ms, new byte[0]);
            ms.Position = 0;
            Assert.Equal(payload, Wire.ReadMessage(ms));
            Assert.Empty(Wire.ReadMessage(ms));
        }

        [Fact]
        public void Wire_DoDaiGiaMao_BiTuChoi()
        {
            var ms = new MemoryStream(BitConverter.GetBytes(int.MaxValue));
            Assert.Throws<IOException>(() => Wire.ReadMessage(ms));
            var neg = new MemoryStream(BitConverter.GetBytes(-5));
            Assert.Throws<IOException>(() => Wire.ReadMessage(neg));
        }

        [Fact]
        public void Wire_KetNoiDutGiuaChung_NemLoi()
        {
            var ms = new MemoryStream();
            ms.Write(BitConverter.GetBytes(10), 0, 4);
            ms.Write(new byte[3], 0, 3);
            ms.Position = 0;
            Assert.ThrowsAny<IOException>(() => Wire.ReadMessage(ms));
        }

        [Fact]
        public void Whitelist500Muc_DaiToiDa_VanGuiDuoc()
        {
            var c = Mau();
            c.Whitelist.Clear();
            for (int i = 0; i < ConfigData.MaxWhitelist; i++) c.Whitelist.Add(i.ToString("D4") + new string('X', ConfigData.MaxEntryLength - 4));
            var b = c.Serialize();
            var ms = new MemoryStream();
            Wire.WriteMessage(ms, b);
            ms.Position = 0;
            Assert.Equal(ConfigData.MaxWhitelist, ConfigData.Parse(Wire.ReadMessage(ms)).Whitelist.Count);
        }
    }
}
