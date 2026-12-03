"""Read-only inventory and static interface inspection of the local ISTA/P install.

Does not load BMW assemblies into a runtime or access the diagnostic interface.
"""
import collections
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(r'C:\ProgramData\BMW\ISPI\data\TRIC\ISTA-P')
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent / 'ista_p_emulator_20261117' / 'deps'))
import dnfile
import pefile


def pe_kind(path):
    try:
        with path.open('rb') as f:
            if f.read(2) != b'MZ':
                return 'not_pe'
            f.seek(0x3c)
            off = struct.unpack('<I', f.read(4))[0]
            f.seek(off)
            h = f.read(264)
        if h[:4] != b'PE\0\0':
            return 'not_pe'
        magic = struct.unpack_from('<H', h, 24)[0]
        dd = 24 + (112 if magic == 0x20b else 96)
        clr = struct.unpack_from('<II', h, dd + 14 * 8)
        return 'managed_or_mixed_dotnet' if clr[0] else 'native_pe'
    except (OSError, struct.error):
        return 'unreadable'


def inspect_assembly(path):
    p = dnfile.dnPE(str(path), clr_lazy_load=True)
    result = {'path': str(path.relative_to(ROOT)), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    if p.net:
        result['references'] = [str(r.Name) for r in p.net.mdtables.AssemblyRef.rows] if p.net.mdtables.AssemblyRef else []
        result['types'] = []
        for t in p.net.mdtables.TypeDef.rows:
            name = str(t.TypeNamespace) + '.' + str(t.TypeName)
            if str(t.TypeName) == '<Module>':
                continue
            result['types'].append({'name': name, 'methods': [str(m.row.Name) for m in t.MethodList]})
    else:
        p.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
        result['exports'] = [s.name.decode(errors='replace') for s in getattr(p, 'DIRECTORY_ENTRY_EXPORT', type('Empty', (), {'symbols': []})).symbols if s.name]
    p.close()
    return result


def main():
    counts = collections.Counter()
    sizes = collections.Counter()
    binary_counts = collections.Counter()
    errors = []
    binaries = []
    source_files = []
    total_bytes = 0
    total_files = 0
    for directory, _, files in os.walk(ROOT, onerror=lambda e: errors.append(str(e))):
        for name in files:
            path = Path(directory) / name
            ext = path.suffix.lower() or '(none)'
            try:
                size = path.stat().st_size
            except OSError as e:
                errors.append(str(e))
                continue
            total_files += 1
            total_bytes += size
            counts[ext] += 1
            sizes[ext] += size
            if ext in ('.dll', '.exe'):
                kind = pe_kind(path)
                binary_counts[kind] += 1
                binaries.append({'path': str(path.relative_to(ROOT)), 'bytes': size, 'kind': kind})
            if ext in ('.cs', '.cpp', '.c', '.rs', '.py', '.java', '.sln', '.csproj'):
                source_files.append(str(path.relative_to(ROOT)))
    configs = []
    for rel in ['BMW/Client/cfg/ApplicationConfig.xml', 'BMW/Server/cfg/ApplicationConfig.xml', 'BMW/Services/cfg/ApplicationConfig.xml', 'BMW/DataProcurement/cfg/ApplicationConfig.xml']:
        path = ROOT / rel
        if path.exists():
            tree = ET.parse(path)
            configs.append({'path': rel, 'plugins': [e.attrib for e in tree.findall('.//plugin')], 'channels': [e.attrib for e in tree.findall('.//channel')], 'partners': [e.attrib for e in tree.findall('.//partner')]})
    selected = [
        'Taurus/Client/TaurusClient.exe',
        'Taurus/Server/fb/SessionControllerInterfaces.dll',
        'Taurus/ISOM/bin/IsomServicesInterface.dll',
        'Taurus/ISOM/bin/IFS.Taurus.VehicleAccess.Interface.dll',
        'BMW/Environment/EDIABAS/BIN/api32.dll',
    ]
    interfaces = []
    for rel in selected:
        path = ROOT / rel
        if path.exists():
            try:
                interfaces.append(inspect_assembly(path))
            except Exception as e:
                errors.append(f'{rel}: {e}')
    jar = ROOT / 'BMW/Environment/PSdZ/psdz/psdz-api.jar'
    java_api = []
    if jar.exists():
        with zipfile.ZipFile(jar) as z:
            java_api = [n for n in z.namelist() if n.endswith('.class')]
    report = {'root': str(ROOT), 'scope': 'Static inventory; selected metadata only; no decompilation of method bodies, runtime calls, ECU access or installation changes.', 'files': total_files, 'bytes': total_bytes, 'extension_counts': dict(counts.most_common()), 'bytes_by_extension': dict(sizes.most_common()), 'binary_counts': dict(binary_counts), 'binaries': binaries, 'source_file_paths': source_files, 'configured_interfaces': configs, 'selected_assembly_metadata': interfaces, 'psdz_api_classes': java_api, 'errors': errors}
    (OUT / 'inventory.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'files': total_files, 'GiB': round(total_bytes / 2**30, 2), 'binary_counts': dict(binary_counts), 'top_extensions': counts.most_common(12), 'source_files': len(source_files), 'selected_assemblies': len(interfaces), 'psdz_api_classes': len(java_api), 'errors': errors[:10]}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
