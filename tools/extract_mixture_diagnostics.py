"""Audit local BMS46DS1 BEST/2 evidence and existing captures; never connects to an ECU."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('best2','instructions','captures','output'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    meta=json.loads(a.best2.read_text(encoding='utf-8'))
    assert meta['source_sha256']=='fc3db2ecfe45566ebc5013a8dd732b3b1aa6e35e92a91d3a329eb2fa81681990'
    definitions=[('INTEGRATOR',0xFF8502,[0x11],False,'0.0078152','[1]',128),
                 ('MUL',0xFF97F0,[0x1D,0x1E],False,'0.00003052','[1]',32768),
                 ('ADD',0xFF8514,[0x1F,0x20],True,'0.012755','mgASZylinder',0)]
    jobs={x['job']:x for x in (json.loads(l) for l in a.instructions.read_text(encoding='utf-8').splitlines())}
    channels=[]
    for suffix,ram,indices,signed,factor,unit,unity in definitions:
        name='STATUS_LAMBDA_'+suffix+'_1'; job=jobs[name]
        ins=job['instructions']
        def present(mn,ops): return any(i['mnemonic']==mn and i['operands']==ops for i in ins)
        assert present('move',['S1','{$12.B,$05.B,$0B.B,$03.B}'])
        for ix in indices: assert present('move',['L0',f'#${ix:X}.L'])
        assert present('a2flt',['F0','"'+factor+'"']) and present('fmul',['F1','F0'])
        assert present('a2flt',['F0','"0"']) and present('move',['S1','"'+unit+'"'])
        if signed: assert present('move',['I1','#$-1.I']) and any(i['mnemonic']=='jpl' for i in ins)
        captures=[]
        for f in sorted(a.captures.glob('*_'+name+'.json')):
            c=json.loads(f.read_text(encoding='utf-8')); key='STAT_LAMBDA_'+suffix+'_1'
            values=next(s for s in c['sets'] if key+'_WERT' in s)
            val=values[key+'_WERT']['value']; label=values[key+'_EINH']['value']
            assert label==unit and values['JOB_STATUS']['value']=='OKAY'
            assert abs(val-unity*float(factor)) < 1e-9
            captures.append(dict(file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                timestamp=c['time'],value=val,unit=label,simulation=c['config']['Simulation'],
                inferred_raw=unity,raw_status='Inferred from scaled result, not a raw telegram capture'))
        assert captures, name
        channels.append(dict(job=name,ram_address=f'{ram:08X}',response_offsets=indices,
            encoding=('signed' if signed else 'unsigned')+str(8*len(indices))+'_big_endian',
            multiplier_literal=factor,offset=0,unit_literal=unit,
            unity_or_zero_raw=unity,captures=captures,
            relevant_vm_instructions=[i for i in ins if
                (i['mnemonic']=='a2flt' and i['operands'][1]=='"'+factor+'"') or
                i['mnemonic'] in ('fmul','jpl') or
                (i['mnemonic']=='move' and (i['operands']==['I1','#$-1.I'] or
                    i['operands'][0]=='L0' and i['operands'][1] in [f'#${ix:X}.L' for ix in indices]))]))
    result=dict(status='PASS',source_prg_sha256=meta['source_sha256'],
        extracted_instructions_sha256=hashlib.sha256(a.instructions.read_bytes()).hexdigest(),
        request_hex='12050B03',channels=channels,
        limitations=['BEST/2 conversion is inspected, not executed by this tool.',
                    'Recorded scaled values corroborate neutral points only, not the complete running engine algorithm.',
                    'Extra malformed result names in the old capture are ignored; only named STAT fields are used.'])
    a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print('PASS: 3 diagnostic channels, original coefficients, signs and recorded neutral values')


if __name__=='__main__': main()
