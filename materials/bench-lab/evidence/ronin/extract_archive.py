"""Extract the supplied PyInstaller archive as data; never launch its executable."""
from pathlib import Path
import hashlib
import json
import marshal
import struct
import zipfile
import zlib

root = Path(__file__).resolve().parent
with zipfile.ZipFile(r'C:\Users\REDACTED\Downloads\Ronin_Suite.zip') as archive:
    data = archive.read('Ronin_Suite.exe')
assert hashlib.sha256(data).hexdigest() == 'c740fe205ab94fa947c2ce91088e36aed9bd406af1a708a7105929f7d561cf03'
def store(path, blob):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == blob, f'Existing file differs: {path}'
    else:
        path.write_bytes(blob)
store(root / 'Ronin_Suite.exe', data)
cookie = data.rfind(b'MEI\x0c\x0b\x0a\x0b\x0e')
magic, length, toc_offset, toc_length, version, library = struct.unpack_from('!8sIIII64s', data, cookie)
assert version == 311
base = cookie + 88 - length
offset = base + toc_offset
out = (root / 'extracted').resolve()
index = []
while offset < base + toc_offset + toc_length:
    size, position, packed, unpacked, compressed, kind = struct.unpack_from('!IIIIBc', data, offset)
    assert size >= 18
    name = data[offset+18:offset+size].rstrip(b'\0').decode()
    offset += size
    target = (out / name).resolve()
    assert target.is_relative_to(out)
    blob = data[base+position:base+position+packed]
    if compressed:
        blob = zlib.decompress(blob)
    assert len(blob) == unpacked
    store(target, blob)
    index.append(dict(name=name, kind=kind.decode(), packed=packed, unpacked=unpacked))
(root / 'archive_index.json').write_text(json.dumps(index, indent=2))
pyz = (out / 'PYZ.pyz').read_bytes()
toc = marshal.loads(pyz[struct.unpack_from('!i', pyz, 8)[0]:])
names = [entry[0] for entry in toc] if isinstance(toc, list) else list(toc)
(root / 'pyz_index.json').write_text(json.dumps(names, indent=2))
print(f'Extracted and verified {len(index)} files; {len(names)} PYZ modules. No execution.')
