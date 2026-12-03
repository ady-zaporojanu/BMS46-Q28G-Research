"""Build a focused, calibration-neutral Q28G Galletto definition from verified findings."""
from pathlib import Path
import copy
import hashlib
import json
import xml.etree.ElementTree as E

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x8010
FULL = ROOT / 'materials/library/firmware/d3c3abb52362_01119700F000Q28G_CANONICAL.bin'
PARTIAL = ROOT / 'materials/library/firmware/709a4c3e15ea_PARTIAL_01119700F000Q28G.bin'
SOURCE = ROOT / 'materials/library/tunerpro/378d3cc7c94e_BMS46_Q28G_v1.09_STABLE_GALLETTO_32KB.xdf'
OUTPUT = ROOT / 'materials/library/tunerpro/BMS46_Q28G_GALLETTO32_Thermostat_VMAX_v1.0.xdf'
# title, full address, bytes, expected stock, scaling kind, category, explanation
ITEMS = [
 ('Thermostat - vehicle speed request threshold',0x81F2,1,186,'speed',1,'Request sets at speed >= threshold. This is a request, not unconditional heater duty.'),
 ('Thermostat - vehicle speed request hysteresis',0x81F3,1,3,'speed',1,'Speed request clears below threshold minus this margin: below 183 km/h stock.'),
 ('Thermostat - high intake air temperature request',0x81F4,1,144,'temp',1,'Request sets when filtered/substituted IAT >= threshold; stock 60 C.'),
 ('Thermostat - intake air request hysteresis',0x81F5,1,7,'delta',1,'Clears below threshold minus margin. Temperature DIFFERENCE, no -48 offset.'),
 ('Thermostat - high radiator outlet temperature request',0x81F6,1,254,'temp',1,'Request sets when filtered outlet temperature >= threshold; stock 142.5 C. Not a normal operating-temperature recommendation.'),
 ('Thermostat - outlet temperature request hysteresis',0x81F7,1,1,'delta',1,'Clears below threshold minus margin. Temperature DIFFERENCE, no -48 offset.'),
 ('Thermostat - high coolant threshold and target',0x8225,1,216,'temp',2,'Shared calibration: high-coolant state entry threshold AND target selected by that state. Stock 114 C. This does not mean heater OFF.'),
 ('Thermostat - requested target WITH detected A/C equipment',0x8226,1,177,'temp',2,'Selected when retained equipment flag FF9805.bit0 is SET. Stock 84.75 C. Equipment detection, not instantaneous A/C button state. Corrects reversed historical XDF caption.'),
 ('Thermostat - requested target WITHOUT detected A/C equipment',0x8227,1,197,'temp',2,'Selected when FF9805.bit0 is CLEAR. Stock 99.75 C. Target not guaranteed actual measured coolant temperature. Corrects reversed historical XDF caption.'),
 ('Thermostat - initial hot controller phase threshold',0x8257,1,204,'temp',3,'When no controller phase is selected: coolant >= this threshold selects hot response/adaptation phase, below selects PI mode. Not an additional activation request.'),
 ('Thermostat - external request release delay',0x8258,1,60,'calls',3,'Delay after external request clears; unit is controller task calls, not confirmed seconds.'),
 ('Thermostat - speed request release delay',0x825A,2,300,'calls',3,'16-bit BIG-ENDIAN duration. Speed-request release can override the external delay; first release call decrements already. Not seconds.'),
 ('Thermostat - throttle request qualification count',0x825C,1,12,'calls',3,'Qualification count from zero; pending state can persist inside hysteresis band, so not necessarily consecutive above-threshold samples.'),
 ('Thermostat - cold intake air inhibition threshold',0x825D,1,71,'temp',3,'Cold inhibit sets at IAT <= this value. Inhibition affects request evaluation; high-coolant handling has separate precedence.'),
 ('Thermostat - cold intake air release margin',0x825E,1,20,'delta',3,'Cold inhibit clears only ABOVE threshold plus margin. Stock raw >91. Temperature DIFFERENCE, no -48 offset.'),
 ('VMAX - main vehicle speed threshold',0xA3B7,1,205,'speed',4,'Main threshold, not a direct hard cut at equality. Stock hard branch >208 km/h; full clear <202. Soft intervention also depends on load and prior state.'),
 ('VMAX - upper hysteresis margin',0xA3B8,1,3,'speed',4,'Hard intervention sets strictly ABOVE main threshold plus this margin. Stock >208 km/h.'),
 ('VMAX - lower hysteresis margin',0xA3B9,1,3,'speed',4,'Full clearing strictly BELOW main threshold minus margin. Stock <202 km/h.'),
]

def main():
    full, partial = FULL.read_bytes(), PARTIAL.read_bytes()
    assert hashlib.sha256(full).hexdigest() == 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    assert hashlib.sha256(partial).hexdigest() == '709a4c3e15ea865d6d597a507e894a8d337c5efa0e47ee065dbaf168dbdfbe4b'
    assert len(partial) == 32768 and partial == full[BASE:BASE+32768]
    source = E.parse(SOURCE).getroot()
    root = E.Element('XDFFORMAT', version='1.80')
    header = copy.deepcopy(source.find('XDFHEADER')); root.append(header)
    header.find('fileversion').text = 'Q28G-GALLETTO32-THERMOSTAT-VMAX-1.0'
    header.find('deftitle').text = 'BMS46 Q28G ONLY - Galletto 32KB - Thermostat and VMAX'
    header.find('description').text = ('Exact Q28G 01119700F000Q28G, 32768-byte partial with full offset base 0x8010. '
      'NOT validated for revision 7510883 or generic Galletto reads. No firmware patch or checksum correction included. '
      'Code-backed research definitions; no recommended modified values. See companion README and address report. '
      'TunerPro does not enforce firmware identity merely by loading this XDF.')
    for c in list(header.findall('CATEGORY')): header.remove(c)
    for i,n in enumerate(('Thermostat requests','Thermostat targets','Advanced thermostat state','VMAX')):
        E.SubElement(header,'CATEGORY',index=hex(i),name=n)
    template = source.find('XDFCONSTANT')
    report = []
    for i,(title,address,size,stock,kind,cat,note) in enumerate(ITEMS):
        offset=address-BASE
        assert int.from_bytes(partial[offset:offset+size],'big') == stock
        el=copy.deepcopy(template);el.set('uniqueid',hex(0x7000+i))
        el.find('title').text=title
        el.find('description').text=f'{note}\nQ28G full offset 0x{address:X}; Galletto partial offset 0x{offset:X}; stock raw {stock}. Other firmware unverified.'
        el.find('CATEGORYMEM').set('category',str(cat))
        d=el.find('EMBEDDEDDATA');d.set('mmedaddress',hex(offset));d.set('mmedelementsizebits',str(size*8));d.set('mmedtypeflags','0x00' if size==2 else '0x02')
        equation={'temp':'X * 0.75 - 48','delta':'X * 0.75'}.get(kind,'X')
        units={'temp':'deg C','delta':'deg C difference','speed':'km/h','calls':'task calls'}[kind]
        el.find('units').text=units;el.find('decimalpl').text='2' if kind in ('temp','delta') else '0'
        el.find('rangelow').text='-48' if kind=='temp' else '0'
        el.find('rangehigh').text=str(143.25 if kind=='temp' else 191.25 if kind=='delta' else (1<<(size*8))-1)
        el.find('MATH').set('equation',equation);root.append(el)
        displayed=stock*.75-48 if kind=='temp' else stock*.75 if kind=='delta' else stock
        report.append(dict(title=title,full_offset=hex(address),partial_offset=hex(offset),bytes=size,stock_raw=stock,displayed=displayed,units=units,equation=equation))
    table=next(e for e in source.findall('XDFTABLE') if e.find("XDFAXIS[@id='z']/EMBEDDEDDATA").get('mmedaddress')=='0x260')
    table=copy.deepcopy(table);table.set('uniqueid','0x7100');table.find('title').text='Thermostat - throttle request threshold vs RPM (RAW throttle)'
    table.find('description').text=('Descriptor full0x8260; RPM axis full0x826A / partial0x25A; values full0x8270 / partial0x260. '
      'Code-backed request threshold compared to FF848E. Output kept RAW because degree scaling is not independently verified. '
      'Release below floor(threshold*115/128); qualification uses partial0x24C. This is not a requested throttle angle. '
      'Stock axis raw18,50,90,117,122,128; values75,103,109,118,51,39. Do not change blindly.')
    table.find('CATEGORYMEM').set('category','3')
    z=table.find("XDFAXIS[@id='z']");z.find('units').text='raw throttle';z.find('decimalpl').text='0';z.find('MATH').set('equation','X')
    assert list(partial[0x25a:0x260])==[18,50,90,117,122,128]
    assert list(partial[0x260:0x266])==[75,103,109,118,51,39]
    root.append(table)
    E.indent(root,space='  ');OUTPUT.write_bytes(E.tostring(root,encoding='utf-8',xml_declaration=True)+b'\n')
    parsed=E.parse(OUTPUT).getroot()
    assert len(parsed.findall('XDFCONSTANT'))==18 and len(parsed.findall('XDFTABLE'))==1
    for d in parsed.iter('EMBEDDEDDATA'):
        if d.get('mmedaddress'):
            offset=int(d.get('mmedaddress'),0);count=int(d.get('mmedcolcount','1'))*int(d.get('mmedrowcount','1'))
            assert 0<=offset and offset+count*int(d.get('mmedelementsizebits'))//8<=len(partial)
    out={'status':'PASS','firmware':'01119700F000Q28G','partial_sha256':hashlib.sha256(partial).hexdigest(),
         'full_sha256':hashlib.sha256(full).hexdigest(),'base_full_offset':'0x8010','partial_bytes':len(partial),
         'xdf_sha256':hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),'constants':report,
         'table':{'axis_partial':'0x25A','values_partial':'0x260','rpm':[720,2000,3600,4680,4880,5120],'threshold_raw':[75,103,109,118,51,39]},
         'limits':['XML/address/stock-byte checks passed. Separate TunerPro UI results are recorded in tunerpro-roundtrip-verification.json; this generator does not run the UI test.',
                   'Not validated against revision7510883. No BIN modification, checksum correction or flashing performed.']}
    (ROOT/'research/thermostat-vmax/galletto-xdf-verification.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print('PASS: 18 constants, one 6-point table, exact 32KB slice identity, stock values and address bounds')

if __name__=='__main__': main()
