using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using System.Threading;

namespace BmwLab {
public sealed class BlockingReceiveFake : IReceiveWire {
    byte[] pending; public int Writes,Polls,Receives;
    public void Write(byte[] data){Protocol.Guard(data);Writes++;pending=data.Concat(Protocol.Frame(0xA0,Encoding.ASCII.GetBytes("01119700F000Q28G"))).ToArray();}
    public byte[] Read(){Polls++;return new byte[0];}
    public byte[] Receive(){Receives++;var data=pending;pending=new byte[0];return data??new byte[0];}
    public void Dispose(){}
}
public sealed class DelayedComFake : IQuietWire {
    readonly byte[] response=Protocol.Frame(0xA0,Encoding.ASCII.GetBytes("01119700F000Q28G"));
    readonly int delayMs; byte[] echo; bool prefix,tail;
    readonly System.Diagnostics.Stopwatch timer=new System.Diagnostics.Stopwatch(),quiet=new System.Diagnostics.Stopwatch();
    public int Writes;
    public long ReceiveQuietMilliseconds {get {return quiet.ElapsedMilliseconds;}}
    public DelayedComFake(int delay){delayMs=delay;}
    public void Write(byte[] data){Protocol.Guard(data);Writes++;echo=data;timer.Restart();quiet.Restart();}
    public byte[] Read(){
        if(echo==null)return new byte[0];
        if(!prefix){prefix=true;quiet.Restart();return echo.Concat(response.Take(7)).ToArray();}
        if(!tail && timer.ElapsedMilliseconds>=delayMs){tail=true;quiet.Restart();return response.Skip(7).ToArray();}
        return new byte[0];
    }
    public void Dispose(){}
}
public sealed class QuietFakeWire : IQuietWire {
    public readonly PartialFakeWire Inner;
    public long ReceiveQuietMilliseconds {get {return 3000;}}
    public QuietFakeWire(PartialFakeWire inner){Inner=inner;}
    public void Write(byte[] data){Inner.Write(data);}
    public byte[] Read(){return Inner.Read();}
    public void Dispose(){Inner.Dispose();}
}
public sealed class PartialExactWire : IExactWire {
    public readonly PartialFakeWire Inner; readonly Queue<byte> buffered=new Queue<byte>();
    public bool InjectUnexpectedOnQuiet;
    public bool LastReadEndedQuiet {get;set;}
    public readonly List<int> Sizes=new List<int>();
    public PartialExactWire(PartialFakeWire inner){Inner=inner;}
    public void Write(byte[] data){Inner.Write(data);}
    public byte[] Read(){if(InjectUnexpectedOnQuiet && Inner.Reads>0)return new byte[]{0x99};var bytes=buffered.ToArray();buffered.Clear();return bytes.Concat(Inner.Read()).ToArray();}
    public byte[] ReadExact(int count,CancellationToken cancel){
        Sizes.Add(count);var result=new List<byte>();
        while(result.Count<count){
            if(buffered.Count==0){var chunk=Inner.Read();if(chunk.Length==0)break;foreach(byte b in chunk)buffered.Enqueue(b);}
            result.Add(buffered.Dequeue());
        }return result.ToArray();
    }
    public void Dispose(){Inner.Dispose();}
}
public sealed class PartialFakeWire : IWire {
    public byte[] Image; public int Reads,ChunkSize=13,CorruptAt=-1,MismatchAt=-1,TruncateAt=-1,CorruptModulo=0; public bool Echo=true,CorruptAlways=false;
    readonly Queue<byte> pending=new Queue<byte>(); public readonly List<byte[]> Writes=new List<byte[]>();
    public PartialFakeWire(byte[] image) {Image=image;}
    public void Write(byte[] tx) {
        Protocol.Guard(tx); Writes.Add(tx.ToArray()); byte[] response;
            int address=(tx[4]<<16)|(tx[5]<<8)|tx[6],n=tx[7];
            var data=Image.Skip(address-0x8000).Take(n).ToArray();
            if(Reads==MismatchAt) data[0]^=1;
            response=Protocol.Frame(0xA0,data); if(Reads==CorruptAt || CorruptAlways || (CorruptModulo>0 && Reads%CorruptModulo==0)) response[3]^=1; if(Reads==TruncateAt) response=response.Take(26).ToArray(); Reads++;
        if(Echo) foreach(var b in tx) pending.Enqueue(b); foreach(var b in response) pending.Enqueue(b);
    }
    public byte[] Read() {var result=new List<byte>(); while(pending.Count>0 && result.Count<ChunkSize) result.Add(pending.Dequeue()); return result.ToArray();}
    public void Dispose() {}
}
public static class PartialTests {
    public static List<string> Run() {
        var r=new List<string>();
        Action<bool,string> check=(ok,name)=>{if(!ok) throw new Exception("FAIL PARTIAL: "+name); r.Add("PASS: "+name);};
        Action<Action,string> rejects=(action,name)=>{bool failed=false; try{action();}catch(InvalidOperationException){failed=true;} check(failed,name);};
        var nativeSizes=new List<int>();int nativeCalls=0;
        var accumulated=ExactReadBuffer.Collect(98,n=>{nativeSizes.Add(n);nativeCalls++;return Enumerable.Repeat((byte)0x55,nativeCalls==1?7:91).ToArray();},CancellationToken.None,s=>{});
        check(accumulated.Length==98 && nativeSizes.SequenceEqual(new[]{98,91}),"late 7+91 byte response is assembled without losing its first fragment");
        nativeCalls=0;
        var exhausted=ExactReadBuffer.Collect(98,n=>{nativeCalls++;return nativeCalls==1?new byte[7]:new byte[0];},CancellationToken.None,s=>{});
        check(exhausted.Length==7 && nativeCalls==3,"native accumulation has a finite three-call budget");
        rejects(()=>ExactReadBuffer.Collect(2,n=>new byte[3],CancellationToken.None,s=>{}),"oversized native result rejected");
        var nativeCancel=new CancellationTokenSource();nativeCalls=0;bool nativeCancelled=false;
        try{ExactReadBuffer.Collect(98,n=>{nativeCalls++;nativeCancel.Cancel();return new byte[7];},nativeCancel.Token,s=>{});}catch(OperationCanceledException){nativeCancelled=true;}
        check(nativeCancelled && nativeCalls==1,"cancel stops native accumulation before another driver call");
        var image=File.ReadAllBytes(Path.Combine(Program.Root,"tests","fixtures","q28g_calibration_8000.bin"));
        var id=new Dictionary<string,string>{{"ECU","BMS46"},{"Firmware","01119700F000Q28G"},{"VIN","WBA00000000000001"},{"Source","OFFLINE_TEST"}};
        check(PartialReader.Crc16(Encoding.ASCII.GetBytes("123456789"),0,9)==0xBB3D,"CRC16/ARC standard vector");
        check(PartialReader.Crc16(image,0x40,0x7FFA-0x40)==0xE868,"canonical Q28G calibration CRC at base 8000");
        var mutation=image.ToArray(); mutation[0x100]^=1;
        check(PartialReader.Crc16(mutation,0x40,0x7FFA-0x40)!=0xE868,"in-range mutation invalidates CRC");
        check(Protocol.Dump(Protocol.PartialRequest(0))=="12 09 06 00 00 80 00 60 FD","first bounded 96-byte memory request");
        check(Protocol.Dump(Protocol.PartialRequest(341))=="12 09 06 00 00 FF E0 20 22","last bounded memory request");
        int total=0;
        for(int i=0;i<342;i++) {var p=Protocol.PartialRequest(i); Protocol.Guard(p); check(((p[4]<<16)|(p[5]<<8)|p[6])==0x8000+total,"exact block coverage "+i); total+=p[7];}
        check(total==32768,"full 32768 byte coverage without overlap");
        foreach(int fragment in new[]{1,13,512}) {
            var fast=new PartialFakeWire(image){ChunkSize=fragment};var updates=new List<PartialProgress>();
            var fastData=PartialReader.Acquire(fast,id,s=>{},updates.Add,CancellationToken.None);
            check(fastData.SequenceEqual(image) && fast.Reads==342,"default single pass returns complete image; fragment "+fragment);
            check(updates.Count==342 && updates.All(p=>p.Pass==1 && p.TotalPasses==1) && updates.Last().Percent==100,"single-pass progress completes without a second pass");
        }
        var invalidCrc=new PartialFakeWire(mutation);
        rejects(()=>PartialReader.Acquire(invalidCrc,id,s=>{},p=>{},CancellationToken.None),"single read with valid packet XOR but invalid image CRC is rejected");
        check(invalidCrc.Reads==342,"CRC failure never causes an automatic second read");
        foreach(int passes in new[]{0,3}) {
            var invalidPlan=new PartialFakeWire(image);int selectedPasses=passes;
            rejects(()=>PartialReader.Acquire(invalidPlan,id,s=>{},p=>{},CancellationToken.None,0,null,selectedPasses),"invalid pass count rejected");
            check(invalidPlan.Reads==0,"invalid pass count sends no traffic");
        }
        rejects(()=>Protocol.PartialRequest(-1),"negative block rejected"); rejects(()=>Protocol.PartialRequest(342),"out-of-range block rejected");
        foreach(string payload in new[]{"00 00 7F A0 60","00 01 00 00 60","00 00 FF E0 60","00 00 80 01 60","04 00 80 00 60","00 00 80 00 61","00 00 80 00 00"}) {
            string capture=payload; rejects(()=>Protocol.Guard(Protocol.Frame(6,Protocol.Hex(capture))),"disallowed memory request "+payload);
        }
        foreach(int fragment in new[]{1,13,512}) {
            var wire=new PartialFakeWire(image){ChunkSize=fragment,Echo=fragment!=13}; var progress=new List<PartialProgress>();
            var data=PartialReader.Acquire(wire,id,s=>{},progress.Add,CancellationToken.None,0,null,2);
            check(data.SequenceEqual(image) && wire.Reads==684,"two complete reads reproduce image; fragment "+fragment);
            check(progress.Count==684 && progress.Last().Percent==100 && progress.Last().Bytes==32768,"progress finishes after both passes");
            check(wire.Writes.Count==684 && wire.Writes.All(p=>p[2]==6),"only memory requests throughout both passes");
        }
        var exact=new PartialExactWire(new PartialFakeWire(image){ChunkSize=7});
        var exactData=PartialReader.Acquire(exact,id,s=>{},p=>{},CancellationToken.None,0,null,2);
        check(exactData.SequenceEqual(image) && exact.Inner.Reads==684,"native exact-read path completes two passes with fragmented transport");
        check(exact.Sizes.Take(3).SequenceEqual(new[]{9,2,98}),"native read sizes for 96-byte plan: echo, header, remainder");
        var shortExact=new PartialExactWire(new PartialFakeWire(image){TruncateAt=0});bool shortExactStopped=false;
        try{new Exchange(shortExact,s=>{},CancellationToken.None).ReadPartialBlock(0);}catch(TimeoutException){shortExactStopped=true;}
        check(shortExactStopped && shortExact.Inner.Reads==1,"short native read stops with no retry");
        var badExact=new PartialExactWire(new PartialFakeWire(image){CorruptAt=0});
        rejects(()=>new Exchange(badExact,s=>{},CancellationToken.None).ReadPartialBlock(0),"exact-read path rejects corrupt XOR");
        var noEcho=new PartialExactWire(new PartialFakeWire(image){Echo=false});
        rejects(()=>PartialReader.Acquire(noEcho,id,s=>{},p=>{},CancellationToken.None,0,null,2),"real FTDI transport requires matching cable echo");
        var bad=new PartialFakeWire(image){CorruptAt=0}; rejects(()=>new Exchange(bad,s=>{},CancellationToken.None).ReadPartialBlock(0),"bad partial XOR rejects transaction");
        check(bad.Reads==1,"no retry or later reads after bad partial response");
        var shortRead=new PartialFakeWire(image){TruncateAt=0}; bool timedOut=false;
        try{new Exchange(shortRead,s=>{},CancellationToken.None).ReadPartialBlock(0);}catch(TimeoutException ex){timedOut=ex.Message.Contains("26/100");}
        check(timedOut && shortRead.Reads==1,"truncated-frame failure times out without retry");
        int recovered=0;
        var once=new PartialExactWire(new PartialFakeWire(image){CorruptAt=4});
        var recoveredImage=PartialReader.Acquire(once,id,s=>{},p=>{},CancellationToken.None,0,n=>recovered=n,2);
        check(recovered==1 && once.Inner.Reads==685 && recoveredImage.SequenceEqual(image),"one corrupt memory response repeats same read then verifies both passes");
        check(once.Inner.Writes[4].SequenceEqual(once.Inner.Writes[5]),"recovery retransmits exact same memory request");
        var timeoutOnce=new PartialExactWire(new PartialFakeWire(image){TruncateAt=0}); recovered=0;bool timeoutStopped=false;
        try{PartialReader.Acquire(timeoutOnce,id,s=>{},p=>{},CancellationToken.None,0,n=>recovered=n,2);}catch(TimeoutException){timeoutStopped=true;}
        check(timeoutStopped && recovered==0 && timeoutOnce.Inner.Reads==1,"incomplete response never causes a new TX");
        var quietTimeout=new PartialExactWire(new PartialFakeWire(image){TruncateAt=0}){LastReadEndedQuiet=true};recovered=0;
        bool quietStopped=false;
        try{PartialReader.Acquire(quietTimeout,id,s=>{},p=>{},CancellationToken.None,0,n=>recovered=n,2);}catch(ReadTimeoutException){quietStopped=true;}
        check(quietStopped && recovered==0 && quietTimeout.Inner.Reads==1,"even a quiet native timeout stops without another TX");
        var delayedCom=new DelayedComFake(70);
        var blocking=new BlockingReceiveFake();
        var blockingData=new Exchange(blocking,s=>{},CancellationToken.None).Query("FIRMWARE",16);
        check(Encoding.ASCII.GetString(blockingData)=="01119700F000Q28G" && blocking.Writes==1 && blocking.Polls==1 && blocking.Receives==1,"blocking receive used after TX while preflight remains nonblocking");
        var delayedData=new Exchange(delayedCom,s=>{},CancellationToken.None).Query("FIRMWARE",16,40);
        check(Encoding.ASCII.GetString(delayedData)=="01119700F000Q28G" && delayedCom.Writes==1,"late COM frame tail retained beyond initial timeout without another TX");
        var missingCom=new DelayedComFake(Int32.MaxValue);bool comStopped=false;
        try{new Exchange(missingCom,s=>{},CancellationToken.None).Query("FIRMWARE",16,20);}catch(ReadTimeoutException ex){comStopped=!ex.QuietWindowObserved;}
        check(comStopped && missingCom.Writes==1,"incomplete COM frame at final deadline cannot authorize a retry even after silence");
        var persistent=new PartialExactWire(new PartialFakeWire(image){CorruptAlways=true});
        rejects(()=>PartialReader.Acquire(persistent,id,s=>{},p=>{},CancellationToken.None,0,null,2),"persistent corruption aborts after three attempts");
        check(persistent.Inner.Reads==3,"per-request retry limit is enforced");
        var intermittent=new PartialExactWire(new PartialFakeWire(image){CorruptModulo=2});
        rejects(()=>PartialReader.Acquire(intermittent,id,s=>{},p=>{},CancellationToken.None,0,null,2),"session retry budget prevents endless recovery");
        check(intermittent.Inner.Reads==17,"eight session retries maximum");
        var late=new PartialExactWire(new PartialFakeWire(image){CorruptAt=0}){InjectUnexpectedOnQuiet=true};
        rejects(()=>PartialReader.Acquire(late,id,s=>{},p=>{},CancellationToken.None,0,null,2),"unexpected bytes prevent a retry");
        check(late.Inner.Reads==1,"quiet check never discards late bytes and continues");
        var cancelRetry=new CancellationTokenSource();var cancelledWire=new PartialExactWire(new PartialFakeWire(image){CorruptAt=0});bool retryCancelled=false;
        try{PartialReader.Acquire(cancelledWire,id,s=>{if(cancelledWire.Inner.Reads==1 && s.StartsWith("RX "))cancelRetry.Cancel();},p=>{},cancelRetry.Token,0);}catch(OperationCanceledException){retryCancelled=true;}
        check(retryCancelled && cancelledWire.Inner.Reads==1,"cancellation prevents all retries");
        var changed=new PartialFakeWire(image){MismatchAt=342+3}; rejects(()=>PartialReader.Acquire(changed,id,s=>{},p=>{},CancellationToken.None,0,null,2),"different verification pass rejected");
        check(changed.Reads==346,"mismatch stops at first changed block");
        var wrong=new Dictionary<string,string>(id); wrong["Firmware"]="OTHER"; var untrusted=new PartialFakeWire(image);
        rejects(()=>PartialReader.Acquire(untrusted,wrong,s=>{},p=>{},CancellationToken.None,0,null,2),"unsupported profile blocked before partial read"); check(untrusted.Writes.Count==0,"no traffic with unsupported firmware");
        var cts=new CancellationTokenSource(); var stop=new PartialFakeWire(image); bool cancelled=false;
        try {PartialReader.Acquire(stop,id,s=>{},p=>cts.Cancel(),cts.Token,0);} catch(OperationCanceledException) {cancelled=true;}
        check(cancelled && stop.Reads==1,"cancel after first chunk stops without retry");
        rejects(()=>PartialReader.ValidateImage(new byte[1],id["Firmware"]),"incomplete image rejected");
        var wrongId=image.ToArray(); wrongId[16]^=1; rejects(()=>PartialReader.ValidateImage(wrongId,id["Firmware"]),"partial Flash ID must match ECU");
        var wrongPointer=image.ToArray(); wrongPointer[0x7FF9]^=1; rejects(()=>PartialReader.ValidateImage(wrongPointer,id["Firmware"]),"unknown CRC pointer rejected");
        string folder=Path.Combine(Program.Root,"tests","partial_io_"+Guid.NewGuid().ToString("N")); Directory.CreateDirectory(folder);
        try {
            var saved=PartialReader.Save(image,id,folder,"offline fixture",CancellationToken.None);
            check(File.ReadAllBytes(saved.BinPath).SequenceEqual(image) && saved.CrcValid,"saved BIN exact bytes and CRC valid");
            check(File.Exists(saved.ReportPath) && !File.Exists(saved.BinPath+".incomplete"),"completed file published with report");
            check(saved.ReadPasses==1 && !saved.TwoReadsIdentical,"single-pass report never claims double verification");
            var doubleSaved=PartialReader.Save(image,id,folder,"offline double fixture",CancellationToken.None,0,2,12.5);
            check(doubleSaved.ReadPasses==2 && doubleSaved.TwoReadsIdentical && doubleSaved.ReadSeconds==12.5,"optional double-pass report records verification and timing");
            var second=PartialReader.Save(mutation,id,folder,"offline fixture",CancellationToken.None);
            check(!second.CrcValid && File.ReadAllBytes(second.BinPath).SequenceEqual(mutation),"bad CRC reported without correcting bytes");
            check(second.BinPath!=saved.BinPath,"unique file names never overwrite previous reads");
            check(PartialReader.Compare(saved.BinPath,saved.BinPath).Contains("IDENTICE:"),"identical reference comparison");
            check(PartialReader.Compare(saved.BinPath,second.BinPath).Contains("DIFERITE: 1 bytes"),"one-byte reference difference reported");
            var cancelledToken=new CancellationTokenSource(); cancelledToken.Cancel(); int before=Directory.GetFiles(folder).Length; bool cancelSave=false;
            try{PartialReader.Save(image,id,folder,"fixture",cancelledToken.Token);}catch(OperationCanceledException){cancelSave=true;}
            check(cancelSave && before==Directory.GetFiles(folder).Length,"cancelled save creates no final BIN");
        } finally { foreach(string file in Directory.GetFiles(folder)) File.Delete(file); Directory.Delete(folder); }
        return r;
    }
}
}
