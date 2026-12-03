import unittest
from check_ff_behavior import compare,ExperimentLink


class Tests(unittest.TestCase):
    def test_missing_ff_in_both_formats(self):
        reference=bytes.fromhex('48 6B 12 41 11 FF 16')
        for headers,raw in ((True,b'0111\r48 6B 12 41 11 16>'),(False,b'0111\r41 11>')):
            r=compare('0111',raw,headers,reference)
            self.assertEqual(r['status'],'matches_reference_with_ff_missing')
            self.assertEqual(r['checksum_available'],headers)

    def test_complete_h0_not_checksum_verified(self):
        r=compare('0111',b'41 11 FF>',False,bytes.fromhex('48 6B 12 41 11 FF 16'))
        self.assertEqual(r['status'],'matches_reference')
        self.assertFalse(r['checksum_available'])

    def test_zero_output_not_treated_as_valid(self):
        r=compare('0111',b'00 00>',False,bytes.fromhex('48 6B 12 41 11 FF 16'))
        self.assertEqual(r['status'],'other_difference')
        self.assertFalse(r['service_pid_valid'])

    def test_allowlist_excludes_ecu_writes(self):
        for cmd in ('04','08','1101','2701','12040016','ATPP00SV00',''):
            self.assertNotIn(cmd,ExperimentLink.allowed)

    def test_bus_init_error_is_not_a_valid_baseline(self):
        row=compare('0100',b'0100\rBUS INIT: ERROR\r>',True,bytes.fromhex('48 6B 12 41 00 BE 1F F8 10 EB'))
        self.assertEqual(row['status'],'non_hex_response')
        self.assertFalse(row.get('validation',{}).get('valid',False))


if __name__=='__main__': unittest.main()
