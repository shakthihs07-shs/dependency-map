import struct
import unittest

import dns


class Parse(unittest.TestCase):
    def reply(self, kind, data, flags=0x8180, count=1):
        head = dns.question("example.de", kind, 7)
        return struct.pack(">6H", 7, flags, 1, count, 0, 0) + head[12:] + (b"\xc0\x0c" + struct.pack(">2HIH", dns.TYPES[kind], 1, 60, len(data)) + data) * count

    def test_mail_server_with_shortened_name(self):
        self.assertEqual(dns.parse(self.reply("MX", b"\x00\x0a\x04mail\xc0\x0c"), "MX"), [(10, "mail.example.de")])

    def test_long_text_is_joined(self):
        self.assertEqual(dns.parse(self.reply("TXT", b"\x03v=s\x03pf1"), "TXT"), ["v=spf1"])

    def test_missing_name_is_not_an_empty_answer(self):
        self.assertIsNone(dns.parse(self.reply("A", b"", 0x8183, 0), "A"))
        self.assertEqual(dns.parse(self.reply("A", b"", 0x8180, 0), "A"), [])

    def test_server_error_is_not_an_answer(self):
        with self.assertRaises(ValueError):
            dns.parse(self.reply("A", b"", 0x8182, 0), "A")


if __name__ == "__main__":
    unittest.main()
