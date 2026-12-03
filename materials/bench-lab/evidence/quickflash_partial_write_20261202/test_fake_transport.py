"""Exercise only a copied offline DLL. Never loads the installed FTDI driver."""
from pathlib import Path
import ctypes as C
from ctypes import wintypes as W
import functools
import json
import re
import shutil
import subprocess
import sys
import threading
import tempfile

ROOT = Path(__file__).resolve().parent

def child(folder, locked):
    dll_path = (folder / 'FTD2XX.dll').resolve()
    lock_handle = None
    if locked:
        kernel = C.WinDLL('kernel32', use_last_error=True)
        kernel.CreateFileW.argtypes = [W.LPCWSTR,W.DWORD,W.DWORD,C.c_void_p,W.DWORD,W.DWORD,C.c_void_p]
        kernel.CreateFileW.restype = W.HANDLE
        lock_handle = kernel.CreateFileW(str(folder/'quickflash_d2xx_capture.log'),0x40000000,0,None,2,0,None)
        assert lock_handle not in (0,-1,C.c_void_p(-1).value)
    dll = C.WinDLL(str(dll_path))
    dll.FT_Open.argtypes = [C.c_int,C.POINTER(C.c_void_p)]
    dll.FT_Open.restype = W.ULONG
    dll.FT_Write.argtypes = [C.c_void_p,C.c_void_p,W.DWORD,C.POINTER(W.DWORD)]
    dll.FT_Read.argtypes = [C.c_void_p,C.c_void_p,W.DWORD,C.POINTER(W.DWORD)]
    dll.FT_Close.argtypes = [C.c_void_p]
    handle = C.c_void_p()
    status = dll.FT_Open(0,C.byref(handle))
    if locked:
        assert status == 17 and not handle.value
        kernel.CloseHandle.argtypes=[W.HANDLE]
        kernel.CloseHandle(lock_handle)
        return
    assert status == 0
    stop = threading.Event()
    reader_count = [0]
    def reader():
        while not stop.is_set():
            try:
                (folder/'quickflash_d2xx_capture.log').read_bytes()
                reader_count[0] += 1
            except OSError:
                pass
    t = threading.Thread(target=reader)
    t.start()
    result = bytearray()
    try:
        for address in range(0x8000,0x10000,96):
            count=min(96,0x10000-address)
            frame=bytes([0x12,9,6])+address.to_bytes(4,'big')+bytes([count])
            frame += bytes([functools.reduce(int.__xor__,frame,0)])
            sent=W.DWORD()
            assert dll.FT_Write(handle,C.c_char_p(frame),len(frame),C.byref(sent)) == 0 and sent.value == 9
            buf=C.create_string_buffer(9+count+4)
            got=W.DWORD()
            assert dll.FT_Read(handle,buf,len(buf),C.byref(got)) == 0
            rx=buf.raw[:got.value]
            assert rx[:9] == frame and len(rx) == 9+count+4
            reply=rx[9:]
            assert reply[:3] == bytes([0x12,count+4,0xa0])
            assert functools.reduce(int.__xor__,reply,0) == 0
            result.extend(reply[3:-1])
    finally:
        stop.set();t.join()
        dll.FT_Close(handle)
    assert result == (folder/'quickflash_fake_rom.bin').read_bytes()[0x8000:0x10000]
    assert reader_count[0] > 0
    (folder/'test-result.json').write_text(json.dumps({'bytes':len(result),'blocks':342,'concurrent_reads':reader_count[0]}))

def main():
    if len(sys.argv)>1:
        child(Path(sys.argv[1]),sys.argv[2]=='locked');return
    results={}
    for mode in ('concurrent','locked'):
        folder=Path(tempfile.mkdtemp(prefix='test_'+mode+'_',dir=ROOT))
        shutil.copy2(ROOT/'run05/FTD2XX.dll',folder/'FTD2XX.dll')
        shutil.copy2(ROOT/'run05/quickflash_fake_rom.bin',folder/'quickflash_fake_rom.bin')
        subprocess.run([sys.executable,__file__,str(folder),mode],check=True)
        if mode=='concurrent':
            log=(folder/'quickflash_d2xx_capture.log').read_text()
            seq=[int(x) for x in re.findall(r' seq=(\d+) ',log)]
            assert seq==list(range(1,len(seq)+1))
            assert len(re.findall(r' TX ',log))==342
            results[mode]=json.loads((folder/'test-result.json').read_text())
            results[mode]['sequential_log_lines']=len(seq)
        else: results[mode]={'open_failed_closed':True}
    (ROOT/'logger-tests.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=2))

if __name__=='__main__':main()
