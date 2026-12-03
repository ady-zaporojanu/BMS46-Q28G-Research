import unittest
from read_diagnostics import DiagnosticLink, frames, dtcs, decode


class Tests(unittest.TestCase):
    def test_live_temperature_frame(self):
        parts=frames('0105',b'0105\r48\r6B 12 41 05 00 0B\r>',7)
        self.assertEqual(decode(5,parts[0])['value'],-40)

    def test_dtc_prefixes_and_padding(self):
        self.assertEqual(dtcs([bytes.fromhex('0133 0000 C123')]),['P0133','U0123'])
        self.assertEqual(dtcs([bytes.fromhex('4100 8123 0000')]),['C0100','B0123'])
        self.assertEqual(dtcs([bytes(6)]),[])

    def test_no_data_is_distinct_from_zero_codes(self):
        self.assertEqual(frames('03',b'03\rNO DATA\r>',11),[])
        self.assertEqual(frames('03',b'48 6B 12 43 00 00 00 00 00 00 08>',11),[bytes(6)])

    def test_invalid_checksum_and_truncation(self):
        for cmd,raw,size in (
                ('0105',b'48 6B 12 41 05 00 0C>',7),
                ('0105',b'48 6B 12 41 05 00>',7),
                ('0111',b'48 6B 12 41 11 16>',7),
                ('0115',b'48 6B 12 41 15 5D 77>',8)):
            with self.assertRaises(ValueError): frames(cmd,raw,size)

    def test_write_reset_and_raw_commands_not_allowed(self):
        for command in ('04','ATZ','ATPP00SV00','12040016','08','22F190',''):
            self.assertNotIn(command,DiagnosticLink.allowed)

    def test_numeric_scales(self):
        self.assertEqual(decode(12,bytes.fromhex('1AF8'))['value'],1726)
        self.assertEqual(decode(16,bytes.fromhex('03E8'))['value'],10)
        self.assertEqual(decode(6,bytes([128]))['value'],0)
        self.assertEqual(decode(0x14,bytes([100,255]))['short_term_trim_pct'],None)


if __name__=='__main__': unittest.main()
