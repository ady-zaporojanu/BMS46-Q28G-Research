"""Validate local E1 evidence and unchanged input files. No device I/O."""
from pathlib import Path
import hashlib,json,re,functools,operator
ROOT=Path(__file__).resolve().parent
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
inputs=json.loads((ROOT/'inputs.json').read_text(encoding='utf-8-sig'))
for path,meta in inputs.items():
    p=ROOT.parent.parent/path
    assert p.stat().st_size==meta['bytes'] and sha(p)==meta['sha256'],path
reference=(ROOT.parent/'quickflash106/live/proxy.log').read_text()
needle='A0 31 34 33 30 39 34 30 36 31 30 30 41 37 36 30 30 37 30 30 30 30 31 30 32 31 33 35 31 30 46 30 30 30 30 30 30 34 32 31 37 34 39 99'
assert 'RX '+needle in reference
runs={}
for n in range(5,12):
    d=ROOT/f'run{n:02d}'; log=(d/'quickflash_d2xx_capture.log').read_text()
    seq=[int(x) for x in re.findall(r'\bseq=(\d+) ',log)]
    assert seq==list(range(1,len(seq)+1)),d
    assert 'EMU_RESPONSE 12 2E '+needle in log,d
    assert sha(d/'BMS46 Quickflash.exe')=='c08337d979d225430a9353c1f7b8b09f36375861771d2a31d69489c6121b7eeb'
    assert sha(d/'quickflash_fake_rom.bin')=='79aee1f7e6bd1f132c09ff39700ecf0c8754e0d77dd604d68c8adc8ea932b0b5'
    assert sha(d/'SIMULATION_INPUT_partial.bin')=='9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a'
    loaded=json.loads((d/'loaded-transport.json').read_text(encoding='utf-8-sig'))
    assert Path(loaded['FileName']).resolve()==(d/'FTD2XX.dll').resolve()
    frames=[bytes.fromhex(x) for x in re.findall(r'\bTX ([0-9A-F ]+)',log)]
    for f in frames:
        assert f[0]==0x12 and f[1]==len(f) and functools.reduce(operator.xor,f)==0
        assert f[2] in (0,0x0d,6,7)
        if f[2]==7: assert f==bytes.fromhex('12 09 07 0F 00 00 00 00 13')
    runs[d.name]={'log_lines':len(seq),'tx_frames':len(frames),'log_sha256':sha(d/'quickflash_d2xx_capture.log'),'no_programming_commands':True}
operands=json.loads((ROOT/'run11/parser-string-operands.json').read_text())
assert [x['text'] for x in operands]==['X','0','6D5']
native=(ROOT/'run11/identified-parser-code.asm').read_text()
assert '+0232 mov edx, 1' in native and '+0237 mov r8d, 3' in native
assert '+023F call ' in native and '+0244 mov rdx, rax' in native
log=(ROOT/'run11/quickflash_d2xx_capture.log').read_text()
assert re.search(r'CLR_UNWIND index=4 .*rdi=6D5\b',log)
formatted=format(1749,'X'); assert formatted=='6D5' and 1+3>len(formatted)
result={'status':'PASS_E1_DIAGNOSIS_ONLY','identity_matches_prior_real_capture':True,'decimal_operand':1749,'format':'X','formatted':'6D5','substring_start':1,'substring_length':3,'range_invalid':True,'input_files_unchanged':True,'simulated_write_completed':False,'real_write_performed':False,'runs':runs}
(ROOT/'e1-audit.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
