import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import inspect_offline as guard
import kline, flasher, read_tuning, ecu_profiles
import json, types
from functools import reduce
from operator import xor

IMAGE = (guard.ROOT.parent / 'quickflash106/live/QuickFlash106_20261115_partial.bin').read_bytes()
class Clock:
    def __init__(self): self.now = 0.0
    def time(self): self.now += .00001; return self.now
    monotonic = perf_counter = time
    def sleep(self, delay): self.now += delay
class Serial:
    def __init__(self, clock, fault='none', **kwargs):
        self.clock=clock; self.fault=fault; self.kwargs=kwargs; self.is_open=True; self.pending=[]; self.events=[]; self.writes=0
    def add(self, delay, data): self.pending.append((self.clock.now+delay, bytearray(data))); self.pending.sort(key=lambda x:x[0])
    @property
    def in_waiting(self): return sum(len(b) for t,b in self.pending if t<=self.clock.now)
    def read(self, count=1):
        out=bytearray()
        while self.pending and self.pending[0][0]<=self.clock.now and len(out)<count:
            t,b=self.pending[0]; n=min(count-len(out),len(b));out.extend(b[:n]);del b[:n]
            if not b:self.pending.pop(0)
        self.events.append(['read',round(self.clock.now,5),count,len(out)])
        return bytes(out)
    def write(self, packet):
        packet=bytes(packet);self.writes+=1;self.events.append(['write',round(self.clock.now,5),packet.hex(' ')])
        assert packet[:4]==bytes.fromhex('12 09 06 00') and reduce(xor,packet,0)==0
        address=int.from_bytes(packet[4:7],'big'); count=packet[7]
        assert 0x8000<=address<0x10000 and address+count<=0x10000
        payload=IMAGE[address-0x8000:address-0x8000+count]
        frame=bytearray([0x12,len(payload)+4,0xA0])+payload
        frame.append(reduce(xor,frame,0))
        fault=self.fault if self.writes==1 or self.fault=='always_timeout' else 'none'
        if fault=='checksum':frame[-1]^=1
        if fault=='negative':frame=bytearray.fromhex('12 04 A2 B4')
        if fault=='short_payload':
            frame=bytearray([0x12,5,0xA0,0xFF]);frame.append(reduce(xor,frame,0))
        if fault!='no_echo':self.add(.001,packet)
        if fault in ['timeout','always_timeout']:return len(packet)
        if fault=='truncated':self.add(.010,frame[:15]);return len(packet)
        if fault=='late_tail':self.add(.010,frame[:15]);self.add(3.15,frame[15:]);return len(packet)
        if fault=='tail_during_drain':self.add(.010,frame[:15]);self.add(2.2,frame[15:]);return len(packet)
        if fault=='extra':frame.extend(b'\x99')
        self.add(.010,frame)
        return len(packet)
    def flush(self):self.events.append(['flush',round(self.clock.now,5)])
    def reset_input_buffer(self):self.events.append(['reset_input_buffer',round(self.clock.now,5),self.in_waiting]);self.pending=[(t,b) for t,b in self.pending if t>self.clock.now]
    def reset_output_buffer(self):self.events.append(['reset_output_buffer',round(self.clock.now,5)])
    def close(self):self.is_open=False

def run(fault, mode='chunk'):
    clock=Clock(); kline.time=flasher.time=clock
    ser=Serial(clock,fault)
    guard.serial.Serial=lambda *a,**kw: (ser.kwargs.update(kw) or ser)
    wire=kline.KLineInterface('OFFLINE_FAKE')
    wire.connect()
    log=[];reader=flasher.BMS46Flasher(wire,log_fn=lambda *a:log.append(a),profile=ecu_profiles.BMS46_PROFILE)
    result={'fault':fault,'mode':mode,'serial_configuration':ser.kwargs}
    try:
        if mode=='exchange':value=wire.send_packet(18,6,bytes.fromhex('00 00 80 00 40'))
        elif mode=='range':value=reader._read_memory_range(0x8000,32768,ecu_id='BMS46')
        elif mode=='calibration':value=reader.read_calibration()
        else:value=reader._read_chunk(0x8000,64,read_tuning.KNOWN_GOOD)
        result['result']=repr(value)[:350]
        if isinstance(value,(bytes,bytearray)):result['matches_reference']=value==IMAGE
    except Exception as e:
        import traceback
        result['error']=type(e).__name__+': '+str(e);result['traceback']=traceback.format_exc()
    result.update(writes=ser.writes,elapsed=clock.now,log=log,events=ser.events,stats=wire.stats.summary())
    wire.disconnect()
    return result

if __name__=='__main__':
    results=[run(fault) for fault in ['none','checksum','timeout','always_timeout','negative','short_payload','truncated','late_tail','tail_during_drain','no_echo','extra']]
    results.extend(run(fault,'range') for fault in ['none','checksum','negative','short_payload'])
    results.append(run('none','calibration'))
    by_case={(r['fault'],r['mode']):r for r in results}
    assert by_case['none','range']['matches_reference'] and by_case['none','range']['writes']==512
    assert by_case['none','calibration']['matches_reference'] and by_case['none','calibration']['writes']==512
    assert by_case['checksum','range']['matches_reference'] and by_case['checksum','range']['writes']==513
    assert by_case['always_timeout','chunk']['writes']==3 and 'TimeoutError' in by_case['always_timeout','chunk']['error']
    assert by_case['negative','range']['writes']==1 and 'REJECTED' in by_case['negative','range']['error']
    assert by_case['short_payload','range']['writes']==1 and 'size mismatch' in by_case['short_payload','range']['error']
    for name in ['checksum','timeout','truncated','tail_during_drain']:
        assert by_case[name,'chunk']['writes']==2 and 'error' not in by_case[name,'chunk']
    (guard.ROOT/'read_probes.json').write_text(json.dumps(results,indent=2,default=str),encoding='utf-8')
    for r in results:print(json.dumps({k:v for k,v in r.items() if k not in ['events','stats','log']},default=str))
