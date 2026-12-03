"""Extract scoped Q28G producer references and call sites from a Ghidra evidence export."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    def rows(name):return [json.loads(s) for s in (a.snapshot/(name+'.jsonl')).read_text(encoding='utf-8').splitlines()]
    sha=hashlib.sha256((a.snapshot/'rom_readback.bin').read_bytes()).hexdigest()
    assert sha=='d3c3abb5236240906a9d8851b31802e0751c233ebe0bba58d2c51f66e137679d'
    inst={r['address']:r for r in rows('instructions')};func={r['address']:r['current_name'] for r in rows('functions')}
    refs=[]
    for r in rows('all_references'):
        if (r['to'] in ('00ff84e5','00ff85fc','00ff85fe','00ff8619') and 'WRITE' in r['type']) or r['to'] in ('0002ace4','0002ad0a','0002b212','0002b2ae','0001d9ce','000107fa','0001096e'):
            i=inst.get(r['from'],{})
            refs.append(dict(r,instruction=i.get('text'),function=i.get('function'),function_name=func.get(i.get('function'))))
    selected=[]
    for r in inst.values():
        if 0x1CB08<=int(r['address'],16)<=0x1CBAA:selected.append(r)
    result=dict(firmware_sha256=sha,references=refs,trigger_producer_excerpt=selected,
        limits=['References include analyzed absolute/register-relative targets; not proof of all possible indirect writes.',
                'Trigger excerpt is static evidence in existing activate_RPM_limiter name; that historical name does not establish every bit meaning.',
                'Native producer and scheduler tests are separate files; no ECU access.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(len(refs),'references')


if __name__=='__main__':main()
