"""Rebase the reviewed thermal/VMAX XDF; preserve formulas, widths and byte order."""
import argparse
import copy
import json
import shutil
import xml.etree.ElementTree as E
import zipfile
from pathlib import Path

from build_thermal_galletto_xdf import ROOT, FULL, PARTIAL, OUTPUT, ITEMS
from check_thermal_bin import sha, normalized, inspect, checksums

VERSION = '1.1'
SOURCE_HASH = '30521f8210d15751477c203e5aed3ae51022d14cc12fe158a29888987151d4fe'


def build(output, workspace):
    output.mkdir(parents=True, exist_ok=True)
    original = OUTPUT.read_bytes()
    assert sha(original) == SOURCE_HASH, 'Reviewed source XDF changed; re-audit before rebasing'
    source = E.fromstring(original)
    full = FULL.read_bytes()
    galletto = PARTIAL.read_bytes()
    quick_path = workspace/'evidence/quickflash106/live/QuickFlash106_20261115_partial.bin'
    quick = quick_path.read_bytes()
    logical_path = next((workspace/'reads').glob('*_134500_*_full_logical.bin'))
    logical = logical_path.read_bytes()
    assert sha(full) == 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    assert sha(galletto) == '709a4c3e15ea865d6d597a507e894a8d337c5efa0e47ee065dbaf168dbdfbe4b'
    assert sha(quick) == '9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a'
    assert sha(logical) == '79aee1f7e6bd1f132c09ff39700ecf0c8754e0d77dd604d68c8adc8ea932b0b5'
    assert quick == logical[0x8000:0x10000]
    assert galletto == full[0x8010:0x10010]
    configs = [
        ('GALLETTO32', 0x8010, 32768, [('canonical Galletto slice', galletto)]),
        ('QUICKFLASH_PARTIAL32', 0x8000, 32768, [('actual QuickFlash 1.06 partial', quick), ('canonical calibration slice', full[0x8000:0x10000])]),
        ('QUICKFLASH_FULL256', 0, 262144, [('canonical full', full), ('BMW Lab logical full (same address layout; not a physical full dump)', logical)])]
    manifest = dict(version=VERSION, firmware='01119700F000Q28G', layouts=[])
    report = dict(status='PASS', source_xdf_sha256=SOURCE_HASH, layouts=[],
                  ui_test='No new UI save test in this generator. Source v1.0 had a separate TunerPro roundtrip.',
                  flash_validated=False)
    for name, base, size, baselines in configs:
        root = copy.deepcopy(source)
        header = root.find('XDFHEADER')
        header.find('fileversion').text = f'Q28G-{name}-THERMOSTAT-VMAX-{VERSION}'
        header.find('deftitle').text = f'BMS46 Q28G ONLY - {name} - Thermostat and VMAX'
        header.find('description').text = (f'Q28G 01119700F000Q28G ONLY; {size} bytes; full-image base 0x{base:X}. '
            'File offset = full address minus base. Use matching layout; see README and check_thermal_bin.py. '
            'No checksum correction; not a flash approval. Revision 7510883 unverified. '
            'TunerPro does not enforce BIN identity. RAW throttle is not degrees; durations are task calls.')
        region = header.find('REGION')
        region.set('size', hex(size)); region.set('name', name)
        region.set('desc', f'Full address minus 0x{base:X}. No header or byte swapping.')
        assert header.find('BASEOFFSET').attrib == {'offset': '0', 'subtract': '0'}
        for embedded in root.iter('EMBEDDEDDATA'):
            if embedded.get('mmedaddress') is not None:
                address = int(embedded.get('mmedaddress'), 0) + 0x8010 - base
                embedded.set('mmedaddress', hex(address))
        ranges, address_rows = [], []
        for el, item in zip(root.findall('XDFCONSTANT'), ITEMS):
            title, address, width, stock, kind, category, note = item
            offset = address-base
            el.find('description').text = (f'{note}\nQ28G full address 0x{address:X}; '
                f'{name} file offset 0x{offset:X}; stock raw {stock}. Other firmware unverified.')
            ranges.append([offset, width])
            address_rows.append(dict(title=title, full_address=hex(address), file_offset=hex(offset), bytes=width))
        table = root.find('XDFTABLE')
        table.find('description').text = (f'Descriptor full 0x8260. RPM axis full 0x826A / file 0x{0x826A-base:X}; '
            f'values full 0x8270 / file 0x{0x8270-base:X}; qualification full 0x825C / file 0x{0x825C-base:X}. '
            'RPM = raw * 40; output RAW throttle, not degrees. Compared to FF848E. '
            'Release below floor(threshold*115/128). This is not requested throttle angle. '
            'Stock RPM 720,2000,3600,4680,4880,5120; raw values75,103,109,118,51,39.')
        ranges += [[0x826A-base, 6], [0x8270-base, 6]]
        checksum_ranges = [[0xFFFA-base, 2]]
        if base == 0:
            checksum_ranges += [[0x3F46, 2], [0x37560, 2]]
        filename = f'BMS46_Q28G_{name}_Thermostat_VMAX_v{VERSION}.xdf'
        E.indent(root, space='  ')
        (output/filename).write_bytes(E.tostring(root, encoding='utf-8', xml_declaration=True)+b'\n')
        layout = dict(name=name, base=base, size=size, xdf=filename,
                      xdf_sha256=sha((output/filename).read_bytes()), editable_ranges=ranges,
                      checksum_ranges=checksum_ranges, baselines=[])
        for baseline_name, data in baselines:
            assert len(data) == size
            assert all(c['matches'] for c in checksums(data, base))
            layout['baselines'].append(dict(name=baseline_name, sha256=sha(data),
                                           outside_editable_sha256=normalized(data, layout)))
        manifest['layouts'].append(layout)
        report['layouts'].append(dict(name=name, addresses=address_rows,
            rpm_axis_file_offset=hex(0x826A-base), table_file_offset=hex(0x8270-base)))
        # Exact attribute parity except address relocation: includes signedness,
        # stride, element width, byte order and fixed-axis handling.
        occupied = set()
        for old, new in zip(source.iter('EMBEDDEDDATA'), root.iter('EMBEDDEDDATA')):
            old_attrs, new_attrs = dict(old.attrib), dict(new.attrib)
            old_address = old_attrs.pop('mmedaddress', None)
            new_address = new_attrs.pop('mmedaddress', None)
            assert old_attrs == new_attrs
            if old_address is None:
                assert new_address is None
                continue
            a = int(new_address, 0)
            count = int(new.get('mmedcolcount', '1')) * int(new.get('mmedrowcount', '1'))
            width = count*int(new.get('mmedelementsizebits'))//8
            assert a == int(old_address, 0)+0x8010-base and 0 <= a < a+width <= size
            span = set(range(a, a+width)); assert not occupied & span; occupied |= span
            for _, data in baselines:
                assert data[a:a+width] == full[a+base:a+base+width]
        assert [m.attrib for m in root.iter('MATH')] == [m.attrib for m in source.iter('MATH')]
        assert len(root.findall('XDFCONSTANT')) == 18 and len(root.findall('XDFTABLE')) == 1
        # Model a small edit on memory copies only: mapped axis, cell, u8 and u16.
        changes = {0x81F4: b'\x91', 0x81F7: b'\x02', 0x825A: b'\x02\x01',
                   0x826A: b'\x13', 0x8270: b'\x4c', 0xA3B7: b'\xcc'}
        expected = set()
        for a, value in changes.items(): expected.update(range(a-base, a-base+len(value)))
        for _, data in baselines:
            modified = bytearray(data)
            for a, value in changes.items(): modified[a-base:a-base+len(value)] = value
            assert {i for i, (a,b) in enumerate(zip(data,modified)) if a != b} == expected
            assert normalized(modified, layout) == normalized(data, layout)
            assert inspect(bytes(modified), manifest)['status'] == 'CHECKSUM_MISMATCH'
    # Full-size QuickFlash capture with a known missing frame must fail even
    # though the thermostat/VMAX bytes and calibration checksum are plausible.
    bad = (workspace/'evidence/full_read/quickflash106_live/QuickFlash_full_READ_ERROR_DO_NOT_FLASH.bin').read_bytes()
    result = inspect(bad, manifest)
    assert result['status'] == 'UNVERIFIED_CONTENT' and result['xdf'] is None
    assert not next(c for c in result['checksums'] if c['region']=='program')['matches']
    report['known_bad_quickflash_full'] = result
    report['actual_quickflash_partial'] = inspect(quick, manifest)
    report['logical_full'] = inspect(logical, manifest)
    assert inspect(bytes(32768), manifest)['status'] == 'UNRECOGNIZED'
    assert inspect(galletto, manifest)['layout'] == 'GALLETTO32'
    assert inspect(quick, manifest)['layout'] == 'QUICKFLASH_PARTIAL32'
    assert inspect(full, manifest)['layout'] == 'QUICKFLASH_FULL256'
    # Exhaust all scalar representable values and inverse formulas.
    cases = 0
    for _, _, width, _, kind, _, _ in ITEMS:
        for raw in range(1 << (width*8)):
            displayed = raw*.75-48 if kind=='temp' else raw*.75 if kind=='delta' else raw
            inverse = (displayed+48)/.75 if kind=='temp' else displayed/.75 if kind=='delta' else displayed
            assert inverse == raw; cases += 1
    for raw in range(256):
        assert raw*40/40 == raw; cases += 1
    report['numeric_roundtrips'] = cases
    report['input_binaries_modified'] = False
    (output/'layouts.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    (output/'verification.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    shutil.copy2(ROOT/'tools/check_thermal_bin.py', output/'check_thermal_bin.py')
    shutil.copy2(ROOT/'research/thermostat-vmax/multiformat-xdf.md', output/'README.md')
    checksum_manifest = {p.name: sha(p.read_bytes()) for p in sorted(output.iterdir()) if p.is_file() and p.name!='SHA256.json'}
    (output/'SHA256.json').write_text(json.dumps(checksum_manifest, indent=2)+'\n')
    archive = Path(str(output)+'.zip')
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for name in list(checksum_manifest)+['SHA256.json']: z.write(output/name, output.name+'/'+name)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
    print(json.dumps(dict(status='PASS', folder=str(output), archive=str(archive), numeric_roundtrips=cases), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=ROOT.parents[1])
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    build(args.output or args.workspace/'exports/Q28G_Thermostat_VMAX_Multiformat_v1.1', args.workspace)
