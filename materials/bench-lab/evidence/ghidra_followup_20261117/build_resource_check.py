import csv, hashlib, json
from pathlib import Path

OUT = Path(__file__).parent
MASTER = Path(r'D:\BMS46_LAB\13_BMS46_Q28G_REVERSE_ENGINEERING_MASTER')
CAPTURE = Path(r'D:\BMW Lab\evidence\vehicle_capture_20261117')
FIRMWARE = MASTER/'firmware/01119700F000Q28G_CANONICAL.bin'
EXPECTED = 'd3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

assert sha(FIRMWARE) == EXPECTED
rom = FIRMWARE.read_bytes()
# Documented bottom-boot sector boundaries, byte offsets, end exclusive.
bounds = [0,0x4000,0x6000,0x8000,0x10000,0x20000,0x30000,0x40000]
# Existing validated logical-reader plan. Not a new hardware measurement.
reads = [(0,0x4000),(0x8000,0x1335e),(0x14000,0x37562),(0x3f000,0x40000)]
sectors=[]
for i,(start,end) in enumerate(zip(bounds,bounds[1:])):
    read=sum(max(0,min(end,b)-max(start,a)) for a,b in reads)
    sectors.append(dict(sector='SA'+str(i),start=f'{start:06X}',end_exclusive=f'{end:06X}',size=end-start,read_bytes=read,synthetic_bytes=end-start-read))
assert sum(x['synthetic_bytes'] for x in sectors)==51008
assert sum(x['read_bytes'] for x in sectors)==211136
with (OUT/'flash_sector_coverage.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=sectors[0].keys());w.writeheader();w.writerows(sectors)

hardware=Path(r'D:\BMS46\work\re_acceleration\exports\hardware\HARDWARE_INITIALIZATION.csv')
validated=[]
for row in csv.DictReader(hardware.open(encoding='utf-8-sig')):
    if row['ROM_source']:
        addr=int(row['ROM_source'],16);width=int(row['width_bytes'])
        assert int.from_bytes(rom[addr:addr+width],'big')==int(row['value'],16)
        validated.append(row)
assert len(validated)==17
refs=json.loads((CAPTURE/'offline/references.json').read_text(encoding='utf-8'))
for row in refs:
    assert sha(CAPTURE/row['copy']) == row['sha256']
result=dict(canonical_sha256=EXPECTED,baseline_functions=756,baseline_language='68000:BE:32:CPU32_STATUS_V2',
    tpu_initializer_existing_rows_reverified=len(validated),
    captured_reference_files_hash_verified=len(refs),
    flash_mapping_status='CONDITIONAL: chip byte offsets compared to logical reader; photo-to-captured-ECU identity and bus mapping not independently established',
    sector_coverage=sectors,
    modifications='Only this offline report directory. No Ghidra database, firmware, XDF or ECU modified.',
    priorities=[
      'Correlate BMS46DS1 PRG request/response fields to Q28G handler 0x024830 and its RAM producers; preserve variant-specific uncertainty.',
      'Resolve fan STATUS formula marked UNRESOLVED_BYTECODE using complete BEST2 control flow.',
      'Trace TPU timing configuration and channel function semantics before assigning physical dwell/injection units.',
      'Relate native flash erase addressing to documented bottom-boot sectors; do not infer complete backup or safe partial write.',
      'Add evidence-backed comments/types on a separate Ghidra working copy, then compare export and unchanged ROM hash.'
    ])
(OUT/'resource_check.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({k:result[k] for k in ['tpu_initializer_existing_rows_reverified','captured_reference_files_hash_verified','modifications']}))
