import unittest
from compare_direct_iso import request_frame,assess,split_echo


class Tests(unittest.TestCase):
    def test_baseline_packet_and_response(self):
        self.assertEqual(request_frame('0100'),bytes.fromhex('68 6A F1 01 00 C4'))
        self.assertTrue(assess('0100',bytes.fromhex('48 6B 12 41 00 BE 1F F8 10 EB'))['valid'])

    def test_bad_elm_frames_remain_invalid(self):
        for cmd,frame in [('0111','48 6B 12 41 11 16'),('0115','48 6B 12 41 15 5D 77'),
                          ('0600','48 6B 12 46 00 E4 00 00 00 EE')]:
            with self.subTest(cmd=cmd): self.assertFalse(assess(cmd,bytes.fromhex(frame))['valid'])

    def test_ff_byte_is_preserved(self):
        # Synthetic valid frame, not a claim about live hardware.
        frame=bytes.fromhex('48 6B 12 41 11 FF 16')
        self.assertTrue(assess('0111',frame)['valid'])
        self.assertEqual(split_echo('0111',request_frame('0111')+frame),frame)

    def test_bad_echo_and_write_requests_rejected(self):
        with self.assertRaises(ValueError): split_echo('0111',b'\0'*12)
        for cmd in ('04','08','12040016','2701',''):
            with self.assertRaises(ValueError): request_frame(cmd)

    def test_captured_direct_mode06(self):
        row=assess('0600',bytes.fromhex('48 6B 12 46 00 FF E4 00 00 00 EE'))
        self.assertTrue(row['valid'])
        self.assertEqual(row['support_bitmap_hex'],'e4000000')


if __name__=='__main__': unittest.main()
