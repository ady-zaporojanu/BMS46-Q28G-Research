import io
import unittest
from investigate import Link, parse_pid00


class Wire:
    def __init__(self, response):
        self.response = response
        self.active = b''
        self.sent = []

    @property
    def in_waiting(self):
        return len(self.active)

    def write(self, packet):
        self.sent.append(packet)
        self.active = self.response
        return len(packet)

    def read(self, count):
        # Emulate fragmented Bluetooth delivery.
        chunk, self.active = self.active[:1], self.active[1:]
        return chunk


class Tests(unittest.TestCase):
    def test_fragmented_valid_frame(self):
        raw = b'0100\rBUS INIT: OK\r48\r6B\r12\r41\r00\rBE\r1F\rF8\r10\rEB\r>'
        wire = Wire(raw)
        log = io.StringIO()
        link = Link(wire, log)
        self.assertEqual(parse_pid00(link.query('0100'))['pid_bitmap'], 'BE1FF810')
        self.assertEqual(wire.sent, [b'0100\r'])
        self.assertIn('rx_chunk', log.getvalue())

    def test_reject_corrupt_incomplete_and_wrong_source(self):
        for raw in (b'48 6B 12 41 00 BE 1F F8 10 EA>',
                    b'48 6B 12 41 00 BE 1F F8 10>',
                    b'48 6B 13 41 00 BE 1F F8 10 EC>',
                    b'00 00 00 00>', b'NO DATA>',
                    b'48 6B 12 41 00 BE 1F F8 10 EB',
                    b'48 6B 12 41 00 BE 1F F8 10 EB>>'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_pid00(raw)

    def test_timeout_prevents_any_further_tx(self):
        wire = Wire(b'partial')
        link = Link(wire, io.StringIO())
        with self.assertRaises(TimeoutError):
            link.query('ATI', timeout=.002)
        with self.assertRaises(RuntimeError):
            link.query('ATPC')
        self.assertEqual(wire.sent, [b'ATI\r'])

    def test_unknown_and_repeat_commands_never_sent(self):
        wire = Wire(b'OK>')
        link = Link(wire, io.StringIO())
        for command in ('', '04', '12040016', 'ATPP00SV00'):
            with self.assertRaises(ValueError):
                link.query(command)
        self.assertEqual(wire.sent, [])


if __name__ == '__main__':
    unittest.main()
