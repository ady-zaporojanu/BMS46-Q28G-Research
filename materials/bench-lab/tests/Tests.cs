using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using System.Threading;

namespace BmwLab {
public sealed class FakeWire : IWire {
    public List<byte[]> Replies=new List<byte[]>(); public List<byte[]> Writes=new List<byte[]>();
    public Queue<byte> Pending=new Queue<byte>(); public bool Echo=true; public int ChunkSize=1;
    public void Write(byte[] data) {
        Protocol.Guard(data); Writes.Add(data.ToArray());
        if(Echo) foreach(var b in data) Pending.Enqueue(b);
        if(Replies.Count>0) { foreach(var b in Replies[0]) Pending.Enqueue(b); Replies.RemoveAt(0); }
    }
    public byte[] Read() { var b=new List<byte>(); while(Pending.Count>0 && b.Count<ChunkSize) b.Add(Pending.Dequeue()); return b.ToArray(); }
    public void Dispose() {}
}
public static class Tests {
    static List<string> report=new List<string>();
    static void Check(bool ok,string name) { if(!ok) throw new Exception("FAIL: "+name); report.Add("PASS: "+name); }
    static void Reject(Action call,string name) { bool blocked=false; try { call(); } catch(InvalidOperationException) { blocked=true; } Check(blocked,name); }
    static byte[] Ident() { return Protocol.Hex("12 2E A0 31 34 33 30 39 34 30 36 31 30 30 41 37 36 30 33 34 39 39 30 30 31 30 32 31 33 35 31 30 46 30 30 30 30 30 30 33 34 30 37 34 37 97"); }
    static byte[] Metadata() {
        var p=new List<byte>{1,0x45,0x9A}; p.AddRange(Enumerable.Repeat((byte)255,42));
        p.AddRange(Protocol.Hex("00 80 10 01 44 B0 01 45 9C 00 3F E6 03 FC B0 03 FD 60 01 45 9D 03 FD 20 00 3F 20"));
        return Protocol.Frame(0xA0,p.ToArray());
    }
    static FakeWire Success(int chunk,bool echo) {
        return new FakeWire{ChunkSize=chunk,Echo=echo,Replies=new List<byte[]> {
            Ident(),Metadata(),Protocol.Hex("12 11 A0 20 2C A0 00 00 00 00 00 00 00 00 00 03 0C"),
            Protocol.Frame(0xA0,Encoding.ASCII.GetBytes("01119700F000Q28G"))
        }};
    }
    public static void Run() {
        report.Clear(); report.Add("OFFLINE TESTS: fake transport only. No native driver calls.");
        Check(FtdiLineStatus.Describe(0x6010)=="NONE","UART ready/modem bits are not errors");
        Check(FtdiLineStatus.Describe(0x0200)=="OVERRUN","UART overrun decoded from high byte");
        Check(FtdiLineStatus.Describe(0x0400)=="PARITY","UART parity decoded from high byte");
        Check(FtdiLineStatus.Describe(0x0800)=="FRAMING","UART framing decoded from high byte");
        Check(FtdiLineStatus.Describe(0x1000)=="BREAK","UART break decoded from high byte");
        Check(FtdiLineStatus.Describe(0x1EF0)=="OVERRUN|PARITY|FRAMING|BREAK","UART combined errors preserve all flags");
        Check(FtdiLineStatus.Errors(0xF0)==0,"Modem inputs never mistaken for UART errors");
        foreach(string name in new[]{"IDENT","METADATA","VIN","FIRMWARE"}) {
            byte[] p=Protocol.Request(name); Protocol.Guard(p); Check(Protocol.Xor(p)==0,name+" XOR");
            for(int i=0;i<p.Length;i++) { var bad=p.ToArray(); bad[i]^=1; Reject(()=>Protocol.Guard(bad),name+" modified byte "+i); }
        }
        for(int command=0;command<256;command++) {
            if(command==0 || command==13) continue;
            byte c=(byte)command; Reject(()=>Protocol.Guard(Protocol.Frame(c,new byte[0])),"forbidden empty command "+command);
        }
        Reject(()=>Protocol.Guard(Protocol.Hex("12 09 07 0F 00 00 00 00 13")),"even read-mode 07 probe blocked");
        Reject(()=>Protocol.Guard(Protocol.Frame(6,Protocol.Hex("00 00 40 00 0D"))),"arbitrary memory read blocked");
        foreach(int chunk in new[]{1,2,7,512}) foreach(bool echo in new[]{true,false}) {
            var wire=Success(chunk,echo); var r=Identifier.Run(wire,x=>{},CancellationToken.None);
            Check(r["VIN"]=="WBA00000000000003","captured VIN decoded, chunk "+chunk+", echo "+echo);
            Check(r["Firmware"]=="01119700F000Q28G","firmware decoded");
            Check(wire.Writes.Count==4,"exactly four requests");
        }
        var good=Ident(); Check(Protocol.Payload(good,42).Length==42,"captured IDENT accepted");
        var badXor=good.ToArray(); badXor[10]^=1; Reject(()=>Protocol.Payload(badXor,42),"bad XOR");
        Reject(()=>Protocol.Payload(good,41),"wrong response size");
        Reject(()=>Protocol.Payload(Protocol.Frame(0xB0,new byte[0]),0),"ECU rejection");
        Reject(()=>Protocol.Payload(new byte[0],42),"empty response");
        var meta=Protocol.Payload(Metadata(),72); meta[60]=0; Reject(()=>Protocol.ValidateMetadata(meta),"unknown VIN pointer");
        Reject(()=>Protocol.DecodeVin(new byte[13]),"unprogrammed VIN zeros");
        Reject(()=>Protocol.DecodeVin(Enumerable.Repeat((byte)255,13).ToArray()),"unprogrammed VIN FF");
        var malformed=new FakeWire{ChunkSize=512,Replies=new List<byte[]>{badXor}};
        Reject(()=>Identifier.Run(malformed,x=>{},CancellationToken.None),"bad IDENT aborts sequence"); Check(malformed.Writes.Count==1,"no requests after bad IDENT");
        var unknown=Success(512,true); unknown.Replies[1]=Protocol.Frame(0xA0,meta);
        Reject(()=>Identifier.Run(unknown,x=>{},CancellationToken.None),"unknown metadata aborts sequence"); Check(unknown.Writes.Count==2,"no memory reads after unknown metadata");
        var duplicate=new FakeWire{ChunkSize=512,Replies=new List<byte[]>{Protocol.Request("IDENT")}};
        Reject(()=>new Exchange(duplicate,x=>{},CancellationToken.None).Query("IDENT",42),"duplicate echo");
        var unsolicited=Success(512,true); unsolicited.Pending.Enqueue(0x12);
        Reject(()=>Identifier.Run(unsolicited,x=>{},CancellationToken.None),"unsolicited input rejected"); Check(unsolicited.Writes.Count==0,"no TX with stale input");
        var extra=new FakeWire{ChunkSize=512,Replies=new List<byte[]>{Ident().Concat(new byte[]{0x12}).ToArray()}};
        Reject(()=>new Exchange(extra,x=>{},CancellationToken.None).Query("IDENT",42),"extra trailing data rejected");
        var timeout=new FakeWire(); bool timed=false;
        try { new Exchange(timeout,x=>{},CancellationToken.None).Query("IDENT",42,30); } catch(TimeoutException) { timed=true; }
        Check(timed && timeout.Writes.Count==1,"timeout without retry");
        var cancelled=new FakeWire(); var cts=new CancellationTokenSource(); cts.Cancel(); bool stopped=false;
        try { new Exchange(cancelled,x=>{},cts.Token).Query("IDENT",42); } catch(OperationCanceledException) { stopped=true; }
        Check(stopped && cancelled.Writes.Count==0,"cancel before TX");
        var current=new Dictionary<string,string>{{"ECU","BMS46"},{"Firmware","01119700F000Q28G"},{"VIN","WBA00000000000001"},{"Numar BMW","1430940"}};
        IdentityView.AddFields(current);
        Check(current["BMW DME No."]=="1 430 940","BMW number formatted");
        Check(!current.ContainsKey("BMW Full No.") && !current.ContainsKey("Bosch HW No.") && !current.ContainsKey("Part number source"),"reference fields absent");
        Check(current["Flash ID"]=="01119700F000Q28G" && current["Firmware Variant"]=="Q28G","Flash ID and variant distinct");
        var other=new Dictionary<string,string>{{"Numar BMW","1430379"},{"Firmware","UNVERIFIED"},{"BMW Full No.","legacy reference"},{"Bosch HW No.","legacy reference"},{"Part number source","legacy reference"}}; IdentityView.AddFields(other);
        Check(!other.ContainsKey("Bosch HW No.") && !other.ContainsKey("BMW Full No.") && !other.ContainsKey("Part number source") && other["Firmware Variant"]=="Necunoscuta","legacy references removed and unknown firmware not invented");
        Reject(()=>Protocol.Guard(Protocol.Hex("12 05 0B 03 1F")),"voltage request forbidden");
        report.AddRange(PartialTests.Run());
        report.AddRange(FullTests.Run());
        report.AddRange(PartialWriteTests.Run());
        report.AddRange(ProgrammingStreamTests.Run());
        report.AddRange(FtdiProgrammingTests.Run());
        report.AddRange(BenchVerificationTests.Run());
        report.Add("TOTAL PASSED: "+report.Count(x=>x.StartsWith("PASS:")));
        File.WriteAllLines(Path.Combine(Program.Root,"tests","results.txt"),report);
        Console.WriteLine(report.Last());
    }
}
}
