"""Build reviewable cumulative Q28G retention annotations and verification script."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARK = '[BMWLAB_THROTTLE_RETENTION_20261119_V1]'
RENAMES = {
    0x2f820: ('UNKNOWN_FUN_02F820', 'RetainedState_InitializeBlockLayout'),
    0x2e116: ('get_checksums', 'RetainedState_RestoreValidatedBlocks'),
    0x2eee8: ('UNKNOWN_FUN_02EEE8', 'RetainedState_WriteRecord'),
}
NOTES = {
    0x2f820: 'Initializes four retained RAM block descriptors: FF95F0/1A, FF960C/196, FF97A4/A8, FF984C/18. Sizes are hexadecimal bytes. FF8A60/FF8A64 select the adaptation block. All 39 canonical reachable instructions execute; four odd-length alignment increments are excluded by even fixed sizes.',
    0xff9802: 'Retention follow-up supersedes the earlier open storage question: this WORD is offset5E in retained RAM block FF97A4 lengthA8. Both bytes survive original writer/CRC/restore, including low byte omitted by diagnosis. 26 boundary/single-bit values and complete block patterns roundtrip without clamping; this is retention behavior, not a permitted calibration range.',
    0xff8a60: 'RAM payload pointer for retained adaptation block, initialized to FF97A4; length word FF8A64=A8. Writer computes CRC over all168 bytes, including FF9802. Restore validates each candidate block before copying it.',
    0x4f9a: 'Canonical dump retained reference bytes at4F9A:1B14 (6932), restored toFF9802 from primary record4D5C, block payload4F3C plus5E. This is a learned snapshot value, NOT factory reset value. Selected adaptation reset restores3200 (12800). Address belongs to this record in this dump; it is not a fixed calibration address.',
    0x2e116: 'Restores retained state after real record discovery and CRC validation. Targeted tests exercise original block-copy and default paths; not full routine state-space coverage. For adaptation block: primary valid -> copy; primary corrupt -> secondary valid -> copy; both invalid ->2DE96 defaults. A wholly erased scratch store also defaults FF9802 to12800. Historical get_checksums name retained as alias.',
    0x2e32e: 'Two-candidate adaptation restore: record+10 points to block header; header+4 points to payload; header+2 holds CRC. Primary FF8A76 is validated with1478A, then A8 bytes copied to FF97A4. On failure branch2E392 validates secondary FF8A7A; on second failure2E3F0 calls defaults2DE96. Native single-bit corruption of each of16 reference bits restores entire previous block.',
    0x2de96: 'Calls2DD0C with both reset masksFF. Invalid retained adaptation blocks reach this default path. Native erased-store and both-block-corrupt checks restore FF9802 to3200; this observation does not independently characterize every other default field.',
    0x2eee8: 'Retained-state writer; real layout/discovery/CRC/header and copy logic executed with ONLY relocated flash entryFF8000 substituted. Model supports program op2 using old AND payload and success status. No erase/error/electrical timing claims. Native second record has17 programming calls; boundary tests retain old adaptation block through call16 and new block after17.',
    0x2f352: 'Adaptation block writer: computes1478A CRC over RAM FF97A4..FF984B; builds8-byte header with payload pointer; programs header, allA8 payload bytes, then2-byte block marker. Subsequent whole-record finalization is required for tested discovery to select the new record; the block marker alone is insufficient.',
    0x2f40e: 'Relocated programming call for complete adaptation payload. New scratch records have payload atrecord+1E0 and reference atrecord+23E, derived and checked from header pointers. These are retained-record offsets, not XDF map offsets or fixed physical storage addresses.',
    0x2dd86: 'Persistence follow-up: selected reset first-mask bit5 (20), secondmask0, then original record writer and restore retains12800. Reset invocation and write are explicitly sequenced by the test; automatic on-vehicle save scheduling is not established.',
    0xff8a76: 'Primary retained-record pointer; FF8A7A is secondary. In two-record tests,4000 is predecessor and42AC successor. Corrupt payload leaves discovery pointers intact while adaptation CRC selects fallback independently. Boundary16 can expose primaryFFFFFFFF/secondary4000 while old adaptation remains recoverable. Not a physical power-loss guarantee.',
}


def main():
    src = (ROOT / 'ghidra_scripts/ApplyThrottleLearningFindings.java').read_text()
    src = src.replace('ApplyThrottleLearningFindings', 'ApplyThrottleRetentionFindings')
    src = src.replace('[BMWLAB_THROTTLE_LEARNING_20261119_V1]', MARK)
    s, e = src.index('        long[] entries='), src.index('        for(int i=0;i<entries.length')
    src = src[:s] + '        long[] entries={' + ','.join(hex(x) for x in RENAMES) + '};\n' + \
        '        String[] oldNames={' + ','.join(json.dumps(v[0]) for v in RENAMES.values()) + '};\n' + \
        '        String[] names={' + ','.join(json.dumps(v[1]) for v in RENAMES.values()) + '};\n' + src[e:]
    s, e = src.index('        long[] addresses='), src.index('        for(int i=0;i<addresses.length')
    src = src[:s] + '        long[] addresses={' + ','.join(hex(x) for x in NOTES) + '};\n' + \
        '        String[] notes={\n' + ',\n'.join('            ' + json.dumps(v) for v in NOTES.values()) + '\n        };\n' + src[e:]
    src = src.replace('throttle-reference-learning.md; native-throttle-adaptation.json; throttle-adaptation-evidence.json.',
                      'throttle-retention.md; native-throttle-retention.json; throttle-retention-evidence.json.')
    src = src.replace('BMS46_THROTTLE_LEARNING_', 'BMS46_THROTTLE_RETENTION_')
    (ROOT / 'ghidra_scripts/ApplyThrottleRetentionFindings.java').write_bytes(src.encode())

    src = (ROOT / 'tools/verify_throttle_learning_project.py').read_text()
    src = src.replace('throttle learning notes', 'throttle retention notes').replace('[BMWLAB_THROTTLE_LEARNING_20261119_V1]', MARK)
    s, e = src.index('    expected={'), src.index('    assert set(renames)')
    src = src[:s] + '    expected=' + repr({f'{ad:08x}': v for ad, v in RENAMES.items()}) + '\n' + src[e:]
    src = src.replace('len(notes)==16', 'len(notes)==12').replace('new_notes=16', 'new_notes=12')
    src = src.replace('==216484', '==64').replace('throttle-adaptation-evidence.json', 'throttle-retention-evidence.json')
    src = '\n'.join(line for line in src.split('\n') if "assert native['previous_evidence_sha256']" not in line)
    s, e = src.index('    for entry,total,wanted,excluded in '), src.index('        coverage.append(')
    src = src[:s] + '''    for entry,total in ((0x2f820,43),(0x2e116,475),(0x2eee8,566),(0x2e8c0,331),(0x2de96,5)):
        subset=[r for r in instructions if int(r['function'],16)==entry]
        reached=sum(int(r['address'],16) in seen for r in subset)
        assert len(subset)==total and reached>0
        if entry==0x2f820:
            assert reached==39
            assert [r['address'] for r in subset if int(r['address'],16) not in seen]==['0002f8a2','0002f8b2','0002f8c2','0002f8d2']
''' + src[e:]
    src = src.replace('throttle-learning-instruction-coverage.json', 'throttle-retention-instruction-coverage.json')
    (ROOT / 'tools/verify_throttle_retention_project.py').write_bytes(src.encode())
    print('Generated', len(NOTES), 'notes and', len(RENAMES), 'alias-preserving renames')


if __name__ == '__main__':
    main()
