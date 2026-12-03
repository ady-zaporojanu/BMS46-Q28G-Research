import struct
import unittest
from decode_usbpcap import decode, packets, strip_ftdi_status, ds2_frames, USB_HEADER


def record(payload, endpoint=2, info=0, device=7, status=0, transfer=3):
    data = USB_HEADER.pack(27,1,status,9,info,1,device,endpoint,transfer,len(payload))+payload
    return struct.pack('<IIII',1,123,len(data),len(data))+data


def pcap(*records):
    return struct.pack('<IHHIIII',0xA1B2C3D4,2,4,0,0,65535,249)+b''.join(records)


class DecodeTests(unittest.TestCase):
    def test_submit_complete_and_other_devices_not_duplicated(self):
        tx = bytes.fromhex('12 04 00 16')
        rx = bytes.fromhex('12 04 A0 B6')
        blob = pcap(record(tx), record(tx,info=1), record(tx,device=8),
                    record(b'',endpoint=0x81), record(b'\x01\x60'+tx+rx,endpoint=0x81,info=1))
        report, streams = decode(blob,1,7,0x81,2)
        self.assertEqual(streams, {'TX':tx,'RX':tx+rx})
        self.assertEqual(len(report['ds2']['RX']['frames']),2)
        self.assertEqual(report['tx_command_counts'], {'00':1})

    def test_each_ftdi_usb_packet_has_status(self):
        raw = bytes(range(62))
        payload = b'\x01\x60'+raw+b'\x01\x60abc'+b''
        data, status = strip_ftdi_status(payload,64)
        self.assertEqual(data,raw+b'abc')
        self.assertEqual(len(status),2)
        self.assertEqual(strip_ftdi_status(b'\x01\x60',64)[0],b'')
        with self.assertRaises(ValueError):
            strip_ftdi_status(payload[:65],64)

    def test_fragmented_ds2_across_usb_records(self):
        frame = bytes.fromhex('12 04 A0 B6')
        blob = pcap(record(b'\x01\x60'+frame[:1],endpoint=0x81,info=1),
                    record(b'\x01\x60'+frame[1:],endpoint=0x81,info=1))
        report, _ = decode(blob,1,7,0x81,2)
        self.assertEqual(report['ds2']['RX']['frames'][0]['hex'],frame.hex(' ').upper())

    def test_corruption_and_incomplete_frame_are_visible(self):
        report = ds2_frames(bytes.fromhex('99 12 04 00 16 12 09 06'))
        self.assertEqual(report['rejected_byte_offsets'],[0])
        self.assertEqual(report['trailing_bytes'],'12 09 06')

    def test_truncated_capture_rejected(self):
        blob = pcap(record(bytes.fromhex('12 04 00 16')))
        with self.assertRaises(ValueError):
            list(packets(blob[:-1]))
        with self.assertRaises(ValueError):
            list(packets(b'\x0a\x0d\x0d\x0a'+blob[4:]))

    def test_failed_usb_transfer_not_reported_as_received_data(self):
        report, streams = decode(pcap(record(b'\x01\x60oops',endpoint=0x81,info=1,status=0xC0000001)),1,7,0x81,2)
        self.assertEqual(streams['RX'],b'')
        self.assertEqual(len(report['usb_errors']),1)


if __name__ == '__main__':
    unittest.main()
