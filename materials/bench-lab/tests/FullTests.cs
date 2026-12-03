using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Threading;

namespace BmwLab {
public sealed class FullFakeWire : IExactWire {
    public byte[] Image;public int Writes,CorruptAt=-1,TruncateAt=-1,MismatchAt=-1;
    public bool AlwaysCorrupt;readonly Queue<byte> pending=new Queue<byte>();
    public readonly List<byte[]> Requests=new List<byte[]>();
    public bool LastReadEndedQuiet {get{return false;}}
    public FullFakeWire(byte[] data){Image=data;}
    public void Write(byte[] tx) {
        Protocol.Guard(tx,true);Requests.Add(tx.ToArray());int address=(tx[4]<<16)|(tx[5]<<8)|tx[6];
        var data=Image.Skip(address).Take(tx[7]).ToArray();if(Writes==MismatchAt)data[0]^=1;
        var frame=Protocol.Frame(0xA0,data);if(AlwaysCorrupt || Writes==CorruptAt)frame[frame.Length-1]^=1;
        if(Writes==TruncateAt)frame=frame.Take(frame.Length-2).ToArray();Writes++;
        foreach(byte b in tx.Concat(frame))pending.Enqueue(b);
    }
    public byte[] Read(){var data=pending.ToArray();pending.Clear();return data;}
    public byte[] ReadExact(int count,CancellationToken cancel){var result=new List<byte>();while(result.Count<count && pending.Count>0)result.Add(pending.Dequeue());return result.ToArray();}
    public void Dispose(){}
}
public static class FullTests {
    public static List<string> Run() {
        var results=new List<string>();Action<bool,string> check=(ok,name)=>{if(!ok)throw new Exception("FAIL FULL: "+name);results.Add("PASS: "+name);};
        Action<Action,string> rejects=(action,name)=>{bool failed=false;try{action();}catch(InvalidOperationException){failed=true;}check(failed,name);};
        var id=new Dictionary<string,string>{{"ECU","BMS46"},{"Firmware","01119700F000Q28G"},{"VIN","WBA00000000000001"},{"Source","OFFLINE_TEST"}};
        var image=File.ReadAllBytes(Path.Combine(Program.Root,"tests","fixtures","q28g_full_logical.bin"));
        check(PartialReader.Hash(image)=="5e6e97e70e0baf92a7caae86f45363d1ec0f21881dbe0db07caa1bd42cb8f144","fixture is exact QuickFlash 1.06 simulated Save output");
        var captured=File.ReadAllLines(Path.Combine(Program.Root,"tests","fixtures","q28g_full_plan.txt"));
        check(captured.Length==2202 && FullPlan.BlockCount==captured.Length,"Full plan has captured 2202 blocks");
        int bytes=0;bool matches=true;var coverage=new HashSet<int>();
        for(int i=0;i<captured.Length;i++) {
            var p=FullPlan.Request(i);var parts=captured[i].Split(' ');int a=FullPlan.Address(i),n=p[7];
            matches&=a==Convert.ToInt32(parts[0],16) && n==Int32.Parse(parts[1]);Protocol.Guard(p,true);
            for(int j=0;j<n;j++)if(!coverage.Add(a+j))matches=false;bytes+=n;
        }
        check(matches && bytes==211136,"every request matches independent QF capture with no overlaps");
        check(coverage.Count==211136 && !coverage.Contains(0x4000) && !coverage.Contains(0x1335E) && !coverage.Contains(0x37562),"all deliberate unread gaps excluded");
        rejects(()=>Protocol.Guard(FullPlan.Request(0)),"normal Partial/Identify wire cannot send Full boot request");
        rejects(()=>new Exchange(new FullFakeWire(image),s=>{},CancellationToken.None).ReadFullBlock(0),"Full access requires explicit exchange scope");
        foreach(string s in new[]{"00 00 40 00 60","00 04 00 00 60","00 00 00 01 60","00 00 00 00 61","01 00 00 00 60","00 01 33 5E 60","00 03 75 62 60"}) {
            string payload=s;rejects(()=>Protocol.Guard(Protocol.Frame(6,Protocol.Hex(payload)),true),"Full guard denies "+s);
        }
        foreach(byte op in new byte[]{5,7,0x0B,0x43,0x90,0x9E,0x9F}) {
            byte command=op;rejects(()=>Protocol.Guard(Protocol.Frame(command,new byte[0]),true),"Full guard denies command "+command.ToString("X2"));
        }
        var checks=FullReader.Validate(image,id);
        check(checks.All(c=>c.Valid) && checks.Select(c=>c.Stored).SequenceEqual(new[]{"3B15","54BC","E868"}),"three independently established Q28G CRCs validate");
        foreach(int offset in new[]{0x100,0x11000,0x20000,0x8500,0x14200,0x14450,0x3755C,0x3FD60,0x4000}) {
            var mutation=image.ToArray();mutation[offset]^=1;rejects(()=>FullReader.Validate(mutation,id),"corruption rejected at "+offset.ToString("X6"));
        }
        rejects(()=>FullReader.Validate(new byte[32768],id),"short Full rejected");
        var wire=new FullFakeWire(image);var progress=new List<FullProgress>();
        var read=FullReader.Acquire(wire,id,s=>{},progress.Add,CancellationToken.None);
        check(read.SequenceEqual(image) && wire.Writes==2202,"single Full reproduces actual QF simulated saved BIN");
        check(progress.Count==2202 && progress.Last().Percent==100 && progress.Last().Bytes==211136,"Full progress counts transferred bytes, excludes padding");
        wire=new FullFakeWire(image);progress.Clear();
        read=FullReader.Acquire(wire,id,s=>{},progress.Add,CancellationToken.None,null,2);
        check(read.SequenceEqual(image) && wire.Writes==4404 && progress.Last().Percent==100,"optional double Full compares every acquired byte");
        wire=new FullFakeWire(image){MismatchAt=2203};var mismatch=wire;
        rejects(()=>FullReader.Acquire(mismatch,id,s=>{},p=>{},CancellationToken.None,null,2),"second-pass difference stops immediately");
        check(wire.Writes==2204,"no reads after double-pass mismatch");
        var truncated=new FullFakeWire(image){TruncateAt=3};bool timeout=false;
        try{FullReader.Acquire(truncated,id,s=>{},p=>{},CancellationToken.None);}catch(TimeoutException){timeout=true;}
        check(timeout && truncated.Writes==4,"incomplete Full response stops with no retry");
        int retries=0;var corrupt=new FullFakeWire(image){CorruptAt=3};
        read=FullReader.Acquire(corrupt,id,s=>{},p=>{},CancellationToken.None,n=>retries=n);
        check(retries==1 && corrupt.Writes==2203 && read.SequenceEqual(image) && corrupt.Requests[3].SequenceEqual(corrupt.Requests[4]),"only complete bad-XOR response permits exact Full request retry");
        var always=new FullFakeWire(image){AlwaysCorrupt=true};rejects(()=>FullReader.Acquire(always,id,s=>{},p=>{},CancellationToken.None),"per-request integrity retry cap enforced");
        check(always.Writes==3,"three failed XOR attempts terminate session");
        var unknown=new Dictionary<string,string>(id);unknown["Firmware"]="OTHER";wire=new FullFakeWire(image);var profileWire=wire;
        rejects(()=>FullReader.Acquire(profileWire,unknown,s=>{},p=>{},CancellationToken.None),"unknown firmware cannot start Full");check(wire.Writes==0,"unknown profile sends no Full request");
        var cancel=new CancellationTokenSource();wire=new FullFakeWire(image);bool cancelled=false;
        try{FullReader.Acquire(wire,id,s=>{},p=>cancel.Cancel(),cancel.Token);}catch(OperationCanceledException){cancelled=true;}
        check(cancelled && wire.Writes==1,"cancel ends Full before next block");
        wire=new FullFakeWire(image);var pacingWire=wire;var pacingCancel=new CancellationTokenSource();
        rejects(()=>FullReader.Acquire(pacingWire,id,s=>{},p=>{},CancellationToken.None,null,1,5),"unreviewed Full pacing value rejected before TX");
        check(wire.Writes==0,"invalid pacing sends no traffic");
        cancelled=false;
        try{FullReader.Acquire(wire,id,s=>{},p=>pacingCancel.Cancel(),pacingCancel.Token,null,1,40);}catch(OperationCanceledException){cancelled=true;}
        check(cancelled && wire.Writes==1,"paced Full remains cancellable between requests");
        string directory=Path.Combine(Program.Root,"tests","full_output_"+Guid.NewGuid().ToString("N"));
        var saved=FullReader.Save(image,id,directory,"OFFLINE",CancellationToken.None,0,1,0);
        check(File.ReadAllBytes(saved.BinPath).SequenceEqual(image) && saved.FilledBytes==51008 && saved.Checksums.All(c=>c.Valid),"Full saved atomically with coverage and all CRCs");
        var changed=image.ToArray();changed[0x100]^=1;
        rejects(()=>FullReader.Save(changed,id,directory,"OFFLINE",CancellationToken.None,0,1,0),"save independently rejects invalid CRC");
        check(Directory.GetFiles(directory,"*.bin").Length==1,"invalid Full creates no final BIN");
        check(PartialReader.Compare(saved.BinPath,saved.BinPath).Contains("IDENTICE: 262144 / 262144"),"compare supports Full without format conversion");
        // Only the uniquely generated offline output directory is removed.
        Directory.Delete(directory,true);return results;
    }
}
}
