from pathlib import Path
import shutil,hashlib
root=Path(__file__).resolve().parent
source=root.parent/'quickflash_partial_write_20261202/run07'
for name in ['BMS46 Quickflash.exe','Quickflash.Runtime.dll','ExceptionObserver.dll','BMS46 Quickflash.exe.config']:
    shutil.copy2(source/name,root/name)
native=Path('C:/Windows/System32/ftd2xx.dll')
shutil.copy2(native,root/'physical_d2xx.dll')
exports=(root.parent/'quickflash106/proxy.def').read_text().split('EXPORTS')[1].split()
assert len(exports)==len(set(exports))
lines=['LIBRARY FTD2XX','EXPORTS']
for name in exports:
    lines.append('    '+name+('' if name in ['FT_Read','FT_Write'] else '=physical_d2xx.'+name))
(root/'capture.def').write_text('\n'.join(lines)+'\n')
partial=root.parent.parent/'reads/WBA00000000000001_BMS46_20261202_191756_844_ee61c5a8_partial.bin'
assert len(partial.read_bytes())==32768
assert hashlib.sha256(partial.read_bytes()).hexdigest()=='9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a'
shutil.copy2(partial,root/'UNCHANGED_0000001_partial.bin')
assert hashlib.sha256((root/'BMS46 Quickflash.exe').read_bytes()).hexdigest()=='c08337d979d225430a9353c1f7b8b09f36375861771d2a31d69489c6121b7eeb'
print('Prepared unmodified QuickFlash and partial. No device I/O.')
