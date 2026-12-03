"""Verify SAP annotations preserve the original Ghidra analysis and packed roundtrip."""
import argparse
import hashlib
import json
from pathlib import Path
from inventory_secondary_air import CORE, SHA


def rows(directory, name):
    return [json.loads(line) for line in (directory/name).read_text(encoding='utf-8').splitlines()]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('before', 'after', 'reimport', 'gzf', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--integration-notes', type=int, default=0)
    p.add_argument('--lifecycle-notes', type=int, default=0)
    p.add_argument('--links-notes', type=int, default=0)
    p.add_argument('--thermostat-transition-notes', type=int, default=0)
    p.add_argument('--thermal-system-notes', type=int, default=0)
    p.add_argument('--previous', type=Path, help='Optional immediate predecessor export; preserve all its comments and instruction bodies too')
    p.add_argument('--include-snapshot-candidate', action='store_true')
    a = p.parse_args()
    report = {'status': 'PASS', 'canonical_rom_sha256': SHA}
    before = rows(a.before, 'functions.jsonl')
    after = rows(a.after, 'functions.jsonl')
    fresh = rows(a.reimport, 'functions.jsonl')
    expected_count = 758 if a.include_snapshot_candidate else 757
    assert len(before) == 757 and len(after) == len(fresh) == expected_count
    maps = [{f['address']: f for f in collection} for collection in (before, after, fresh)]
    assert maps[1].keys() == maps[2].keys()
    added = maps[1].keys() - maps[0].keys()
    assert added == ({'0002abcc'} if a.include_snapshot_candidate else set())
    assert not maps[0].keys() - maps[1].keys()
    if added:
        for mapping in maps[1:]:
            f = mapping['0002abcc']
            assert f['end'] == '0002abe7'
            assert f['current_name'] == 'SAP_SharedMonitorSnapshot_UnreferencedCandidate'
            assert f['instruction_bytes'] == '423900ff891a13f900ff85eb00ff85ec13f900ff85ef00ff85f04e75'
            assert not f['callers']
    renamed = []
    for address, old in maps[0].items():
        new, imported = maps[1][address], maps[2][address]
        for key in ('body_ranges', 'instruction_bytes', 'instruction_count', 'is_thunk', 'no_return'):
            assert old[key] == new[key] == imported[key], (address, key)
        expected = CORE.get(int(address, 16), old['current_name'])
        assert new['current_name'] == imported['current_name'] == expected
        if new['current_name'] != old['current_name']:
            renamed.append({'address': address, 'old': old['current_name'], 'new': new['current_name']})
    assert len(renamed) == 11
    for directory in (a.before, a.after, a.reimport):
        program = rows(directory, 'program.jsonl')[0]
        assert program['sha256'] == SHA and program['language'] == '68000:BE:32:CPU32_STATUS_V2'
        assert hashlib.sha256((directory/'rom_readback.bin').read_bytes()).hexdigest() == SHA
    instructions = [[(i['address'], i['bytes'], i['length']) for i in rows(d, 'all_instructions.jsonl')]
                    for d in (a.before, a.after, a.reimport)]
    assert instructions[1] == instructions[2]
    old_ins = {i[0]: i for i in instructions[0]}
    new_ins = {i[0]: i for i in instructions[1]}
    assert all(new_ins.get(k) == v for k, v in old_ins.items())
    extra_ins = set(new_ins) - set(old_ins)
    assert extra_ins == ({'0002abcc', '0002abd2', '0002abdc', '0002abe6'} if added else set())
    for file in ('datatypes.jsonl', 'memory.jsonl'):
        assert rows(a.before, file) == rows(a.after, file) == rows(a.reimport, file), file
    old_comments = rows(a.before, 'comments.jsonl')
    new_comments = rows(a.after, 'comments.jsonl')
    imported_comments = rows(a.reimport, 'comments.jsonl')
    assert new_comments == imported_comments
    by_key = {(c['address'], c['type']): c['text'] for c in new_comments}
    for comment in old_comments:
        assert comment['text'] in by_key[(comment['address'], comment['type'])], comment['address']
    notes = [c for c in new_comments if '[BMWLAB_SAP_RESEARCH_20261119_V1]' in c['text']]
    assert len(notes) == 48
    integration = [c for c in new_comments if '[BMWLAB_SAP_INTEGRATION_20261119_V1]' in c['text']]
    assert len(integration) == a.integration_notes
    lifecycle = [c for c in new_comments if '[BMWLAB_SAP_Q28G_LIFECYCLE_20261119_V1]' in c['text']]
    assert len(lifecycle) == a.lifecycle_notes
    links = [c for c in new_comments if '[BMWLAB_SAP_Q28G_LINKS_20261119_V1]' in c['text']]
    assert len(links) == a.links_notes
    transition = [c for c in new_comments if '[BMWLAB_THERMOSTAT_TRANSITIONS_20261119_V1]' in c['text']]
    assert len(transition) == a.thermostat_transition_notes
    thermal = [c for c in new_comments if '[BMWLAB_THERMAL_SYSTEM_20261119_V1]' in c['text']]
    assert len(thermal) == a.thermal_system_notes
    if a.previous:
        predecessor_comments = rows(a.previous, 'comments.jsonl')
        for c in predecessor_comments:
            assert c['text'] in by_key[(c['address'],c['type'])], c['address']
        predecessor = rows(a.previous,'functions.jsonl')
        assert len(predecessor) == len(after)
        for f in predecessor:
            for key in ('body_ranges','instruction_bytes','instruction_count','current_name'):
                assert f[key] == maps[1][f['address']][key], (f['address'],key)
        report['immediate_predecessor_comments_preserved'] = len(predecessor_comments)
        report['immediate_predecessor_functions_preserved'] = len(predecessor)
    report.update({'functions_preserved': len(before), 'functions_in_result': len(after), 'instructions_preserved': len(instructions[0]),
                   'prior_comments_preserved': len(old_comments), 'sap_note_count': len(notes),
                   'sap_integration_note_count': len(integration),
                   'sap_lifecycle_note_count': len(lifecycle),
                   'sap_links_note_count': len(links),
                   'thermostat_transition_note_count': len(transition),
                   'thermal_system_note_count': len(thermal),
                   'previous_functions_preserved': len(before),
                   'added_function_candidates': sorted(added),
                   'new_disassembly_instruction_addresses': sorted(extra_ins),
                   'renamed_functions': renamed, 'memory_layout_preserved': True,
                   'data_types_preserved': True, 'fresh_packed_import_verified': True,
                   'packed_file': a.gzf.name, 'packed_bytes': a.gzf.stat().st_size,
                   'packed_sha256': hashlib.sha256(a.gzf.read_bytes()).hexdigest(),
                   'firmware_modified': False, 'off_prototype_applied': False,
                   'note': 'Canonical annotated original program, not a modified firmware or hardware validation.'})
    a.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: {len(after)} functions, 757 prior bodies preserved, 11 renamed, 48 SAP + {len(integration)} integration + {len(lifecycle)} lifecycle + {len(links)} link notes; fresh GZF import verified')


if __name__ == '__main__':
    main()
