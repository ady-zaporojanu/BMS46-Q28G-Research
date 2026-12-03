using System;
using System.IO;
using System.Linq;
using System.Threading;
using System.Collections.Generic;
using System.Web.Script.Serialization;

namespace BmwLab {
public static class FtdiProgrammingTests {
    sealed class Driver : IProgrammingD2xx {
        internal Queue<byte> Pending=new Queue<byte>();
        internal ProgrammingFixture Fixture;
        internal int Calls,Closes,Chunk=7;
        internal uint QueueStatus,ReadStatus,WriteStatus,LineStatus,LineBits=0x6010;
        internal bool ShortWrite,ExcessRead,ExcessQueue;
        internal uint Rate=9600;
        internal int BaudFailCall;
        internal List<uint> Rates=new List<uint>();
        public uint Queue(out uint count) {count=ExcessQueue?513:(uint)Pending.Count;return QueueStatus;}
        public uint Read(byte[] data,uint requested,out uint returned) {
            int n=Math.Min(Math.Min((int)requested,Chunk),Pending.Count);
            for(int i=0;i<n;i++) data[i]=Pending.Dequeue();
            returned=ExcessRead?requested+1:(uint)n;return ReadStatus;
        }
        public uint Write(byte[] data,uint requested,out uint written) {
            if(Fixture!=null) {
                if(Fixture.Fast) {
                    int up=Fixture.Exchanges.FindIndex(x=>x.Tx.StartsWith("12 08 91 01"));
                    if(Rate!=(Calls>up?125000u:9600u))throw new InvalidOperationException("Wrong host baud before TX "+Calls);
                }
                var row=Fixture.Exchanges[Calls];
                if(!Protocol.Hex(row.Tx).SequenceEqual(data)) throw new InvalidOperationException("Independent capture TX mismatch at "+Calls);
                foreach(var b in Protocol.Hex(row.Echo).Concat(Protocol.Hex(row.Response))) Pending.Enqueue(b);
            }
            Calls++;written=ShortWrite?requested-1:requested;return WriteStatus;
        }
        public uint Line(out uint status) {status=LineBits;return LineStatus;}
        public uint Baud(uint rate) {
            if(Pending.Count!=0)throw new InvalidOperationException("Baud changed before complete reply drained");
            Rates.Add(rate);if(Rates.Count==BaudFailCall)return 4;
            Rate=rate;return 0;
        }
        public void Dispose() {Closes++;}
    }
    public static IEnumerable<string> Run() {
        var report=new List<string>();
        Action<bool,string> check=(ok,name)=>{if(!ok) throw new Exception("FAIL: "+name);report.Add("PASS: FTDI PROGRAMMING "+name);};
        Action<Action,string> rejects=(call,name)=>{bool rejected=false;try{call();}catch(InvalidOperationException){rejected=true;}check(rejected,name);};
        string folder=Path.Combine(Program.Root,"tests","fixtures","partial_write");
        var source=File.ReadAllBytes(Path.Combine(folder,"reference_partial.bin"));
        var id=new Dictionary<string,string>{{"ECU","BMS46"},{"Firmware",Q28gWriteImage.FlashId},{"VIN","WBA00000000000001"},{"Numar BMW","1430940"}};
        var permit=new UnchangedBenchPermit(source,source,id);
        var wrong=new Dictionary<string,string>(id);wrong["VIN"]="WBA00000000000003";
        rejects(()=>new UnchangedBenchPermit(source,source,wrong),"another VIN cannot arm unchanged bench trial");
        var altered=source.ToArray();altered[0x100]^=1;ushort crc=PartialReader.Crc16(altered,0x40,0x7FFA-0x40);
        altered[0x7FFA]=(byte)(crc>>8);altered[0x7FFB]=(byte)crc;
        rejects(()=>new UnchangedBenchPermit(altered,source,id),"even a valid modified calibration cannot arm first bench trial");
        var erase=Q28gProgramming.Memory(6,0x8010,new byte[0]);
        var prefill=permit.Image.Transfers().First();
        using(var wire=new FtdiProgrammingWire(new Driver(),s=>{})) {
            rejects(()=>wire.Write(erase),"native channel starts read-only");
            rejects(()=>wire.Arm(permit),"faulted channel cannot be armed");
        }
        var gate=new BenchProgrammingGate(permit);
        rejects(()=>gate.Accept(prefill),"payload before erase rejected");gate.Accept(erase);
        rejects(()=>gate.Accept(erase),"second erase rejected");
        gate.Accept(prefill);rejects(()=>gate.Accept(prefill),"duplicate prefill rejected");
        rejects(()=>gate.Accept(permit.Image.Transfers().Skip(2).First()),"skipped data block rejected");
        rejects(()=>gate.Accept(Q28gProgramming.Frame(0x91,1,0xE8,0x48,3)),"fast baud command blocked on native path");
        foreach(int chunk in new[]{1,7,64,255}) {
            var fixture=new JavaScriptSerializer {MaxJsonLength=4*1024*1024}.Deserialize<ProgrammingFixture>(File.ReadAllText(Path.Combine(folder,"standard.json")));
            var driver=new Driver {Fixture=fixture,Chunk=chunk};long clock=0;
            using(var wire=new FtdiProgrammingWire(driver,s=>{})) {
                wire.Arm(permit);
                var stream=new ProgrammingStreamConversation(wire,()=>clock,ms=>clock+=ms,CancellationToken.None);
                var pacer=new StandardProgrammingPacer(stream,ms=>clock+=ms,s=>{});
                var result=new Q28gPartialWriteSession(pacer,CancellationToken.None).Run(permit.Image,fixture.ExpectedVin,false,fixture.Nonce,fixture.FinishNonce);
                check(result.SequenceCompleted && result.TranscriptMatched && driver.Calls==fixture.Exchanges.Count && driver.Pending.Count==0,
                    "complete capture through native adapter abstraction and pacer; chunk="+chunk);
                check(clock>=19000,"standard pacing applied with chunk="+chunk);
            }
            check(driver.Closes==1,"driver closed exactly once; chunk="+chunk);
        }
        foreach(string error in new[]{"queue","read","write","line-api","uart","short-write","excess-read","excess-queue"}) {
            var driver=new Driver();
            using(var wire=new FtdiProgrammingWire(driver,s=>{})) {
                wire.Arm(permit);
                switch(error) {
                    case "queue":driver.QueueStatus=4;break;
                    case "read":driver.ReadStatus=4;driver.Pending.Enqueue(1);break;
                    case "write":driver.WriteStatus=4;break;
                    case "line-api":driver.LineStatus=4;break;
                    case "uart":driver.LineBits=0x200;break;
                    case "short-write":driver.ShortWrite=true;break;
                    case "excess-read":driver.ExcessRead=true;driver.Pending.Enqueue(1);break;
                    case "excess-queue":driver.ExcessQueue=true;break;
                }
                bool receive=error=="queue" || error=="read" || error=="excess-read" || error=="excess-queue";
                rejects(()=>{if(receive)wire.ReadAvailable(1);else wire.Write(erase);},error+" aborts native operation");
                int calls=driver.Calls;
                rejects(()=>wire.Write(erase),error+" cannot trigger retry");
                check(driver.Calls==calls,error+" produced no second native write");
            }
            check(driver.Closes==1,error+" still closes native handle");
        }
        foreach(int chunk in new[]{1,7,64,255}) {
            var fixture=new JavaScriptSerializer {MaxJsonLength=4*1024*1024}.Deserialize<ProgrammingFixture>(File.ReadAllText(Path.Combine(folder,"fast.json")));
            var driver=new Driver {Fixture=fixture,Chunk=chunk};long clock=0;
            using(var wire=new FtdiProgrammingWire(driver,s=>{})) {
                wire.Arm(permit,true);
                var stream=new ProgrammingStreamConversation(wire,()=>clock,ms=>clock+=ms,CancellationToken.None);
                var pacer=new StandardProgrammingPacer(stream,ms=>clock+=ms,s=>{},wire);
                var result=new Q28gPartialWriteSession(pacer,CancellationToken.None).Run(permit.Image,fixture.ExpectedVin,true,fixture.Nonce,fixture.FinishNonce);
                check(result.SequenceCompleted && result.TranscriptMatched && driver.Calls==fixture.Exchanges.Count,"fast complete capture with synchronized host rate; chunk="+chunk);
                check(driver.Rates.SequenceEqual(new uint[]{125000,9600}) && driver.Rate==9600 && driver.Pending.Count==0,"fast host rate only changes after full ACK; chunk="+chunk);
            }
            check(driver.Closes==1,"fast driver closed once; chunk="+chunk);
        }
        foreach(string error in new[]{"up-driver","down-driver","up-negative","up-echo","up-missing","up-extra","down-negative"}) {
            var fixture=new JavaScriptSerializer {MaxJsonLength=4*1024*1024}.Deserialize<ProgrammingFixture>(File.ReadAllText(Path.Combine(folder,"fast.json")));
            int up=fixture.Exchanges.FindIndex(x=>x.Tx.StartsWith("12 08 91 01")),down=fixture.Exchanges.Count-1;
            if(error=="up-negative")fixture.Exchanges[up].Response="12 04 b0 a6";
            if(error=="down-negative")fixture.Exchanges[down].Response="12 04 b0 a6";
            if(error=="up-echo")fixture.Exchanges[up].Echo="12 08 91 01 e8 48 03 28";
            if(error=="up-missing")fixture.Exchanges[up].Response="";
            if(error=="up-extra")fixture.Exchanges[up].Response+=" ff";
            var driver=new Driver {Fixture=fixture,BaudFailCall=error=="up-driver"?1:error=="down-driver"?2:0};long clock=0;
            using(var wire=new FtdiProgrammingWire(driver,s=>{})) {
                wire.Arm(permit,true);
                var stream=new ProgrammingStreamConversation(wire,()=>clock,ms=>clock+=ms,CancellationToken.None);
                var pacer=new StandardProgrammingPacer(stream,ms=>clock+=ms,s=>{},wire);
                var result=new Q28gPartialWriteSession(pacer,CancellationToken.None).Run(permit.Image,fixture.ExpectedVin,true,fixture.Nonce,fixture.FinishNonce);
                check(!result.SequenceCompleted && result.NeedsRecoveryAssessment,error+" stops fast session without claiming success");
                check(driver.Calls==(error.StartsWith("down")?down:up)+1,error+" no data or repeat after ambiguous switch");
                if(error.StartsWith("up") && error!="up-driver")check(driver.Rates.Count==0,error+" never changes host baud without complete valid ACK");
            }
        }
        var fastGate=new BenchProgrammingGate(permit,true);
        var switchUp=Q28gProgramming.Frame(0x91,1,0xE8,0x48,3);
        rejects(()=>fastGate.Accept(switchUp),"fast switch before erase blocked");fastGate.Accept(erase);
        rejects(()=>fastGate.Accept(prefill),"fast payload before baud handshake blocked");fastGate.Accept(switchUp);
        rejects(()=>fastGate.Accept(prefill),"fast payload before host rate applied blocked");
        rejects(()=>fastGate.BaudApplied(9600),"wrong target baud blocked");fastGate.BaudApplied(125000);
        rejects(()=>fastGate.Accept(switchUp),"duplicate fast switch blocked");
        foreach(var frame in permit.Image.Transfers())fastGate.Accept(frame);
        fastGate.Accept(Q28gProgramming.Frame(0x91,0,0x25,0x80,3));fastGate.BaudApplied(9600);
        rejects(()=>fastGate.Accept(Protocol.Request("IDENT")),"completed fast transport cannot be reused");
        return report;
    }
}
}
