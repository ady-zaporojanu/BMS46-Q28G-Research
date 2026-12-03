"""Offline passthrough test. Backend is the known fake DLL, never the device driver."""
import ctypes,os,pathlib,shutil,tempfile,hashlib,json,re
from ctypes import wintypes as W
ROOT=pathlib.Path(__file__).resolve().parent
previous=ROOT.parent/'quickflash_partial_write_20261202/run05'
test=pathlib.Path(tempfile.mkdtemp(prefix='offline_capture_',dir=ROOT))
for source,target in [(ROOT/'FTD2XX.dll','FTD2XX.dll'),(previous/'FTD2XX.dll','physical_d2xx.dll'),(previous/'quickflash_fake_rom.bin','quickflash_fake_rom.bin')]: shutil.copy2(source,test/target)
assert hashlib.sha256((test/'physical_d2xx.dll').read_bytes()).digest()==hashlib.sha256((previous/'FTD2XX.dll').read_bytes()).digest()
with os.add_dll_directory(str(test)):
    d=ctypes.WinDLL(str(test/'FTD2XX.dll'))
    d.FT_Open.argtypes=[ctypes.c_int,ctypes.POINTER(W.HANDLE)];d.FT_Open.restype=W.DWORD
    d.FT_Read.argtypes=[W.HANDLE,ctypes.c_void_p,W.DWORD,ctypes.POINTER(W.DWORD)];d.FT_Read.restype=W.DWORD
    d.FT_Write.argtypes=d.FT_Read.argtypes;d.FT_Write.restype=W.DWORD
    d.FT_Close.argtypes=[W.HANDLE];d.FT_Close.restype=W.DWORD
    h=W.HANDLE();assert d.FT_Open(0,ctypes.byref(h))==0
    data=bytearray();blocks=0
    for address in range(0x8000,0x10000,96):
        count=min(96,0x10000-address);request=bytearray([0x12,9,6])+address.to_bytes(4,'big')+bytes([count]);xor=0
        for b in request:xor^=b
        request.append(xor);sent=W.DWORD()
        assert d.FT_Write(h,bytes(request),len(request),ctypes.byref(sent))==0 and sent.value==len(request)
        size=len(request)+count+4;buf=ctypes.create_string_buffer(size);received=W.DWORD()
        assert d.FT_Read(h,buf,size,ctypes.byref(received))==0 and received.value==size
        raw=buf.raw;assert raw[:9]==request and raw[9:12]==bytes([0x12,count+4,0xA0])
        data.extend(raw[12:-1]);blocks+=1
    buf=ctypes.create_string_buffer(8);n=W.DWORD(99)
    assert d.FT_Read(None,buf,8,ctypes.byref(n))==1 and n.value==0
    assert d.FT_Close(h)==0
assert data==(previous/'quickflash_fake_rom.bin').read_bytes()[0x8000:0x10000]
log=(test/'capture.log').read_text();seq=[int(x) for x in re.findall(r'seq=(\d+)',log)]
assert seq==list(range(1,len(seq)+1))
assert len(re.findall(r' TX_BEGIN ',log))==342 and len(re.findall(r' TX_END status=0 ',log))==342
assert 'RX status=1 requested=8 transferred=0' in log
result={'status':'PASS_OFFLINE_PASSTHROUGH','blocks':blocks,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'status_and_count_preserved':True,'physical_driver_loaded':False,'fixture':test.name}
(ROOT/'offline-test.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
