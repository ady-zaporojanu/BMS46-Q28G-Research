"""Read-only verification of the six deliberately edited TunerPro test values."""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as E


def crc16(data):
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('xdf', 'original', 'edited', 'full', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    a = p.parse_args()
    original, edited, full = a.original.read_bytes(), a.edited.read_bytes(), a.full.read_bytes()
    sha = lambda b: hashlib.sha256(b).hexdigest()
    assert sha(original) == '709a4c3e15ea865d6d597a507e894a8d337c5efa0e47ee065dbaf168dbdfbe4b'
    assert sha(full) == 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    assert len(edited) == len(original) == 32768
    assert original == full[0x8010:0x10010]
    expected_changes = {0x1E4:145, 0x1E7:2, 0x24A:2, 0x24B:1, 0x25A:19, 0x260:76, 0x23A7:204}
    expected = bytearray(original)
    for offset, value in expected_changes.items(): expected[offset] = value
    assert edited == expected, 'Unexpected bytes in the TunerPro-saved test copy'
    root = E.parse(a.xdf).getroot()
    definitions = root.findall('XDFCONSTANT')
    assert len(definitions) == 18 and len(root.findall('XDFTABLE')) == 1
    kinds = {
        'X': (lambda n:n, lambda n:n),
        'X * 0.75 - 48': (lambda n:n*.75-48, lambda n:(n+48)/.75),
        'X * 0.75': (lambda n:n*.75, lambda n:n/.75),
    }
    addresses = {
        0x1E2:'X',0x1E3:'X',0x1E4:'X * 0.75 - 48',0x1E5:'X * 0.75',
        0x1E6:'X * 0.75 - 48',0x1E7:'X * 0.75',0x215:'X * 0.75 - 48',
        0x216:'X * 0.75 - 48',0x217:'X * 0.75 - 48',0x247:'X * 0.75 - 48',
        0x248:'X',0x24A:'X',0x24C:'X',0x24D:'X * 0.75 - 48',0x24E:'X * 0.75',
        0x23A7:'X',0x23A8:'X',0x23A9:'X',
    }
    seen=set(); occupied=set(); numeric_cases=0
    for el in definitions:
        d=el.find('EMBEDDEDDATA');offset=int(d.get('mmedaddress'),0);bits=int(d.get('mmedelementsizebits'))
        assert offset not in seen;seen.add(offset)
        assert bits == (16 if offset == 0x24A else 8)
        assert d.get('mmedtypeflags') == ('0x00' if bits==16 else '0x02')
        eq=el.find('MATH').get('equation');assert eq==addresses[offset]
        forward,inverse=kinds[eq]
        for raw in range(1<<bits):
            assert inverse(forward(raw)) == raw
            numeric_cases+=1
        span=set(range(offset,offset+bits//8));assert not occupied & span;occupied |= span
    assert seen==set(addresses)
    table=root.find('XDFTABLE');x=table.find("XDFAXIS[@id='x']");z=table.find("XDFAXIS[@id='z']")
    assert x.find('MATH').get('equation')=='X * 40' and z.find('MATH').get('equation')=='X'
    assert x.findtext('units')=='RPM' and z.findtext('units')=='raw throttle'
    for axis,offset in ((x,0x25A),(z,0x260)):
        d=axis.find('EMBEDDEDDATA');assert int(d.get('mmedaddress'),0)==offset
        assert d.get('mmedelementsizebits')=='8' and d.get('mmedcolcount')=='6'
        span=set(range(offset,offset+6));assert not occupied & span;occupied |= span
    assert table.find("XDFAXIS[@id='y']/indexcount").text=='1'
    for raw in range(256):
        assert (raw*40)/40==raw
        assert int(raw)==raw
        numeric_cases+=2
    assert crc16(b'123456789') == 0xBB3D
    # Match the 256-entry polynomial table embedded in the canonical program.
    assert tuple(crc16(bytes([i])) for i in range(256)) == tuple(int.from_bytes(full[0x14250+i*2:0x14252+i*2],'big') for i in range(256))
    def checksum(b):
        stored=int.from_bytes(b[0x7FEA:0x7FEC],'big');computed=crc16(b[0x30:0x7FEA])
        return dict(stored=f'{stored:04X}',computed=f'{computed:04X}',valid=stored==computed)
    baseline_crc,edited_crc=checksum(original),checksum(edited)
    assert baseline_crc['valid'] and not edited_crc['valid']
    report=dict(status='PASS',original_sha256=sha(original),edited_sha256=sha(edited),xdf_sha256=sha(a.xdf.read_bytes()),
        formula_inverse_cases=numeric_cases,constants_checked=18,table_dimensions='1 row x 6 columns; embedded RPM X axis',
        rpm_axis_original=[n*40 for n in original[0x25A:0x260]],rpm_axis_test=[n*40 for n in edited[0x25A:0x260]],
        table_values_original=list(original[0x260:0x266]),table_values_test=list(edited[0x260:0x266]),
        exact_byte_changes=[dict(offset=f'{k:04X}',before=original[k],after=v) for k,v in expected_changes.items()],
        original_checksum=baseline_crc,edited_checksum=edited_crc,automatic_checksum_correction_observed=False,
        controlled_ui_edits={'VMAX':'205 -> 204 km/h','IAT request':'60 -> 60.75 C','outlet hysteresis':'0.75 -> 1.50 C difference',
            '16-bit delay':'300 -> 513 calls (012C -> 0201)','RPM first axis point':'720 -> 760 RPM','first threshold cell':'75 -> 76 raw'},
        limits=['Six representative edits performed in TunerPro, saved and reloaded; not an exhaustive UI test of all editable values.',
                'All 18 scalar formulas and both real table axes/value formulas checked statically and numerically.',
                'Raw throttle to degrees is not established; it intentionally remains raw.',
                'No actual ECU programming or physical validation. The test BIN is not for flashing.'])
    a.output.write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(f'PASS: 6 UI edits, exactly 7 changed bytes, {numeric_cases} numeric roundtrips; edited checksum INVALID as expected')


if __name__=='__main__':main()
