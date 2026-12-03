import unittest
from read_extended import parse,ExtendedLink


def reply(data):
    frame=bytes.fromhex('48 6B 12 '+data)
    return (frame+bytes([sum(frame)&255])).hex(' ').encode()+b'>'


class Tests(unittest.TestCase):
    def test_freeze_index_checked(self):
        good=reply('42 02 00 01 70')
        self.assertEqual(parse('020200',good)['payloads_hex'],['0170'])
        self.assertEqual(parse('020200',reply('42 02 01 01 70'))['status'],'unvalidated')

    def test_negative_no_data_and_zero_dtc_distinct(self):
        self.assertEqual(parse('0A',b'NO DATA>')['status'],'NO DATA')
        self.assertEqual(parse('0A',reply('7F 0A 11'))['status'],'negative_response')
        self.assertEqual(parse('0A',reply('4A 00 00 00 00 00 00'))['status'],'valid')

    def test_mode09_fragments(self):
        self.assertEqual(parse('0902',reply('49 02 01 00 00 00 57'))['payloads_hex'],['0100000057'])
        self.assertEqual(parse('0902',reply('49 04 01 00 00 00 57'))['status'],'unvalidated')

    def test_corrupt_and_missing_byte(self):
        self.assertEqual(parse('020200',b'48 6B 12 42 02 00 01 70 00>')['status'],'unvalidated')
        self.assertEqual(parse('020200',reply('42 02 00 70'))['status'],'unvalidated')

    def test_no_destructive_commands(self):
        for cmd in ('04','08','1101','2701','2E','ATZ','ATPP00SV00','12040016',''):
            self.assertNotIn(cmd,ExtendedLink.allowed)

    def test_actual_mode06_bad_checksum_is_not_accepted(self):
        self.assertEqual(parse('0600',b'48 6B 12 46 00 E4 00 00 00 EE>')['status'],'unvalidated')

    def test_actual_direct_mode06_keeps_non_can_marker(self):
        from read_diagnostics import bitmap
        row=parse('0600',b'48 6B 12 46 00 FF E4 00 00 00 EE>')
        self.assertEqual(row['status'],'valid')
        payload=bytes.fromhex(row['payloads_hex'][0])
        self.assertEqual(payload[0],255)
        self.assertEqual(bitmap(payload[1:]),[1,2,3,6])

    def test_actual_freeze_data(self):
        self.assertEqual(parse('020000',b'48 6B 12 42 00 00 7E 18 00 00 9D>')['payloads_hex'],['7e180000'])
        self.assertEqual(parse('020C00',b'48 6B 12 42 0C 00 1C EB 1A>')['payloads_hex'],['1ceb'])


if __name__=='__main__': unittest.main()
