"""Read only the captured diagnostic caller code in the isolated QuickFlash process."""
import ctypes, pathlib, sys, re
from ctypes import wintypes as W
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'analysis-deps'))
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
run=ROOT/sys.argv[1]; pid=int(sys.argv[2])
k=ctypes.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD]; k.OpenProcess.restype=W.HANDLE
k.ReadProcessMemory.argtypes=[W.HANDLE,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]
k.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,ctypes.POINTER(W.DWORD)]
k.CloseHandle.argtypes=[W.HANDLE]
h=k.OpenProcess(0x1010,False,pid)
if not h: raise ctypes.WinError(ctypes.get_last_error())
try:
    path=ctypes.create_unicode_buffer(32768); size=W.DWORD(len(path))
    assert k.QueryFullProcessImageNameW(h,0,path,ctypes.byref(size))
    assert pathlib.Path(path.value).resolve()==(run/'BMS46 Quickflash.exe').resolve(),path.value
    def read(address,count):
        b=ctypes.create_string_buffer(count); n=ctypes.c_size_t()
        if not k.ReadProcessMemory(h,address,b,count,ctypes.byref(n)): raise ctypes.WinError(ctypes.get_last_error())
        assert n.value==count
        return b.raw
    md=Cs(CS_ARCH_X86,CS_MODE_64)
    if len(sys.argv)>3 and sys.argv[3]=='strings':
        import json,struct
        results=[]
        for value in sys.argv[4:]:
            address=int(value,16); header=read(address,12)
            length=struct.unpack_from('<I',header,8)[0]
            assert length<=64, ('Not a bounded parser string',hex(address),length)
            text=read(address+12,length*2).decode('utf-16-le')
            results.append({'address':hex(address),'length':length,'text':text})
        (run/'parser-string-operands.json').write_text(json.dumps(results,indent=2))
        print(json.dumps(results,indent=2));sys.exit(0)
    if len(sys.argv)>3:
        address=int(sys.argv[3],16); data=read(address,2048)
        (run/'identified-parser-code.bin').write_bytes(data)
        (run/'identified-parser-code.asm').write_text('\n'.join(f'{i.address:016X} +{i.address-address:04X} {i.mnemonic} {i.op_str}' for i in md.disasm(data,address)))
        print('Observed target',hex(address))
        sys.exit(0)
    for meta in run.glob('exception-method-*.txt'):
        match=re.search(r'NATIVE ([0-9A-F]+) OFFSET (\d+)',meta.read_text())
        if not match: continue
        address=int(match[1],16); offset=int(match[2])
        entry=list(md.disasm(read(address,16),address))[0]
        if entry.mnemonic=='jmp' and entry.op_str.startswith('0x'): address=int(entry.op_str,16)
        data=read(address,max(1024,offset+256))
        meta.with_suffix('.jit.bin').write_bytes(data)
        lines=[f'BASE {address:X} CALLER_NATIVE_OFFSET {offset}']
        lines += [f'{i.address:016X} +{i.address-address:04X} {i.mnemonic} {i.op_str}' for i in md.disasm(data,address)]
        meta.with_suffix('.asm').write_text('\n'.join(lines))
        print(meta.name,hex(address),'offset',offset)
finally: k.CloseHandle(h)
