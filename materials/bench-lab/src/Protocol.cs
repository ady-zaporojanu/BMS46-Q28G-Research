using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading;
using System.Diagnostics;

namespace BmwLab {
public interface IWire : IDisposable {
    void Write(byte[] data);
    byte[] Read();
}
public interface IExactWire : IWire {
    byte[] ReadExact(int count,CancellationToken cancel);
    bool LastReadEndedQuiet {get;}
}
public interface IQuietWire : IWire {
    long ReceiveQuietMilliseconds {get;}
}
public interface IReceiveWire : IWire {
    byte[] Receive();
}
public sealed class ReadTimeoutException : TimeoutException {
    public readonly bool QuietWindowObserved;
    public ReadTimeoutException(string message,bool quiet):base(message){QuietWindowObserved=quiet;}
}
public static class ExactReadBuffer {
    // Three bounded native reads at most. Preserve partial input without any TX.
    public static byte[] Collect(int count,Func<int,byte[]> receive,CancellationToken cancel,Action<string> log) {
        if(count<1 || count>128) throw new ArgumentOutOfRangeException("count");
        var bytes=new List<byte>();
        for(int part=0;part<3 && bytes.Count<count;part++) {
            cancel.ThrowIfCancellationRequested();var chunk=receive(count-bytes.Count);
            if(chunk.Length>count-bytes.Count) throw new InvalidOperationException("Driver a returnat prea multi bytes.");
            bytes.AddRange(chunk);cancel.ThrowIfCancellationRequested();
            if(bytes.Count<count) log("RX WAIT: "+bytes.Count+"/"+count+" bytes; pastrez cadrul, fara retransmisie.");
        }
        return bytes.ToArray();
    }
}
public sealed class ReadIntegrityException : InvalidOperationException {
    public ReadIntegrityException(string message):base(message){}
}
public static class Protocol {
    public const int PartialBlockSize=96;
    public const int PartialBlockCount=(32768+PartialBlockSize-1)/PartialBlockSize;
    // Exact request allowlist. No caller-supplied address, payload or command.
    public static byte[] Request(string name) {
        switch(name) {
        case "IDENT": return Hex("12 04 00 16");
        case "METADATA": return Hex("12 04 0D 1B");
        case "VIN": return Hex("12 09 06 00 03 FD 60 0D 8E");
        case "FIRMWARE": return Frame(6, Hex("00 00 80 10 10"));
        default: throw new InvalidOperationException("Operatie nepermisa: " + name);
        }
    }
    public static void Guard(byte[] packet,bool allowFull=false) {
        if(allowFull && FullPlan.Allows(packet)) return;
        if(packet!=null && packet.Length==9 && packet[0]==0x12 && packet[1]==9 && packet[2]==6 && packet[3]==0 && Xor(packet)==0) {
            int address=(packet[4]<<16)|(packet[5]<<8)|packet[6];
            if(address>=0x8000 && address<0x10000 && (address-0x8000)%PartialBlockSize==0 && packet[7]==Math.Min(PartialBlockSize,0x10000-address)) return;
        }
        if (!new[]{"IDENT","METADATA","VIN","FIRMWARE"}.Any(n=>Request(n).SequenceEqual(packet)))
            throw new InvalidOperationException("Pachet blocat: in afara listei de citire read-only.");
    }
    public static byte[] PartialRequest(int block) {
        if(block<0 || block>=PartialBlockCount) throw new InvalidOperationException("Bloc partial in afara intervalului permis.");
        int a=0x8000+block*PartialBlockSize;
        return Frame(6,new byte[]{0,(byte)(a>>16),(byte)(a>>8),(byte)a,(byte)Math.Min(PartialBlockSize,0x10000-a)});
    }
    public static byte Xor(IEnumerable<byte> a) { byte n=0; foreach(byte b in a) n^=b; return n; }
    public static byte[] Hex(string s) { return s.Split(new[]{' ','\r','\n','\t'},StringSplitOptions.RemoveEmptyEntries).Select(x=>Convert.ToByte(x,16)).ToArray(); }
    public static string Dump(byte[] b) { return BitConverter.ToString(b).Replace('-',' '); }
    public static byte[] Frame(byte command, byte[] data) {
        var b=new List<byte>{0x12,(byte)(data.Length+4),command}; b.AddRange(data); b.Add(Xor(b)); return b.ToArray();
    }
    public static byte[] Payload(byte[] frame,int size) {
        if(frame.Length<4 || frame[0]!=0x12 || frame[1]!=frame.Length)
            throw new InvalidOperationException("Raspuns invalid: adresa sau lungime.");
        if(Xor(frame)!=0) throw new ReadIntegrityException("Checksum XOR invalid in raspunsul de citire.");
        if(frame[2]!=0xA0) throw new InvalidOperationException("ECU a respins cererea: status 0x"+frame[2].ToString("X2"));
        if(frame.Length!=size+4) throw new InvalidOperationException("Lungime de raspuns neasteptata.");
        return frame.Skip(3).Take(size).ToArray();
    }
    public static string DecodeVin(byte[] b) {
        if(b.Length!=13 || (b[0]&0xC0)!=0) throw new InvalidOperationException("VIN compact invalid.");
        const string alphabet="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
        var result=new StringBuilder(); int accumulator=0,bits=0;
        // 104 bits: two zero padding bits followed by seventeen six-bit symbols.
        for(int i=0;i<b.Length;i++) {
            accumulator=(accumulator<<8)|b[i]; bits+=i==0?6:8;
            while(bits>=6) {
                bits-=6; int digit=(accumulator>>bits)&63;
                if(digit>=alphabet.Length) throw new InvalidOperationException("VIN compact: caractere nevalide.");
                result.Append(alphabet[digit]);
            }
            accumulator &= (1<<bits)-1;
        }
        string vin=result.ToString();
        if(vin.Length!=17 || vin.Any(c=>"IOQ".Contains(c)) || vin.All(c=>c=='0'))
            throw new InvalidOperationException("VIN neprogramat sau invalid.");
        return vin;
    }
    public static void ValidateMetadata(byte[] b) {
        // The captured layout has 72 data bytes. Only the two proven ROM fields
        // are used; never follow arbitrary pointers returned by an unknown ECU.
        if(b.Length!=72 || !b.Skip(45).Take(3).SequenceEqual(Hex("00 80 10")) ||
           !b.Skip(60).Take(3).SequenceEqual(Hex("03 FD 60")))
            throw new InvalidOperationException("Layout ECU necunoscut; citirea VIN/firmware a fost oprita.");
    }
}
public sealed class Exchange {
    readonly IWire wire; readonly Action<string> log; readonly CancellationToken cancel;
    readonly bool allowFull;
    public Exchange(IWire w,Action<string> logger,CancellationToken c,bool full=false) { wire=w; log=logger; cancel=c; allowFull=full; }
    public void RequireQuiet(int milliseconds) {
        var timer=Stopwatch.StartNew();
        do {
            cancel.ThrowIfCancellationRequested();var bytes=wire.Read();
            if(bytes.Length>0) {log("UNEXPECTED RX "+Protocol.Dump(bytes));throw new InvalidOperationException("Date intarziate/nesolicitate inainte de reluare; sesiune oprita.");}
            if(cancel.WaitHandle.WaitOne(5)) cancel.ThrowIfCancellationRequested();
        }while(timer.ElapsedMilliseconds<milliseconds);
    }
    public byte[] Query(string name,int size,int timeout=3000) {
        return QueryPacket(name,Protocol.Request(name),size,timeout);
    }
    public byte[] ReadPartialBlock(int block) {
        byte[] tx=Protocol.PartialRequest(block);
        return QueryPacket("PARTIAL_"+(0x8000+block*Protocol.PartialBlockSize).ToString("X8"),tx,tx[7],3000);
    }
    public byte[] ReadFullBlock(int block) {
        if(!allowFull) throw new InvalidOperationException("Sesiunea nu permite Read Full.");
        var tx=FullPlan.Request(block);
        return QueryPacket("FULL_"+FullPlan.Address(block).ToString("X8"),tx,tx[7],3000);
    }
    byte[] QueryPacket(string name,byte[] tx,int size,int timeout) {
        cancel.ThrowIfCancellationRequested(); Protocol.Guard(tx,allowFull);
        // Do not discard unexpected input, or reinterpret a stale response as a new result.
        if(wire.Read().Length!=0) throw new InvalidOperationException("Date nesolicitate pe cablu; sesiune oprita.");
        log("TX "+name+" "+Protocol.Dump(tx)); wire.Write(tx);
        var exact=wire as IExactWire;
        if(exact!=null) {
            // Actual QuickFlash 1.06 capture: echo, two-byte header, remaining frame.
            // Retain partial native reads without another transmission.
            // Any timeout aborts: a quiet interval cannot exclude a delayed tail.
            Func<int,byte[]> receive=count=>{
                cancel.ThrowIfCancellationRequested(); var bytes=exact.ReadExact(count,cancel);
                if(bytes.Length>0) log("RX "+Protocol.Dump(bytes));
                cancel.ThrowIfCancellationRequested();
                if(bytes.Length!=count) throw new ReadTimeoutException("Raspuns incomplet din driver: "+bytes.Length+"/"+count+" bytes; interval fara date confirmat="+exact.LastReadEndedQuiet+".",exact.LastReadEndedQuiet);
                return bytes;
            };
            if(!receive(tx.Length).SequenceEqual(tx)) throw new InvalidOperationException("Ecou diferit de cererea trimisa; sesiune oprita.");
            var header=receive(2);
            if(header[0]!=0x12 || header[1]!=size+4) throw new InvalidOperationException("Antet raspuns invalid; sesiune oprita.");
            return Protocol.Payload(header.Concat(receive(header[1]-2)).ToArray(),size);
        }
        var pending=new List<byte>(); bool echo=false; var timer=Stopwatch.StartNew();
        var observed=wire as IQuietWire;
        var receiver=wire as IReceiveWire;
        // The real COM capture contains a frame tail delayed by 5 seconds.
        // Preserve incomplete frames for at most three response windows.
        // Silence alone cannot establish that a response will never arrive.
        bool extended=false;
        while(timer.ElapsedMilliseconds<timeout || (observed!=null && pending.Count>0 && timer.ElapsedMilliseconds<timeout*3L)) {
            if(!extended && timer.ElapsedMilliseconds>=timeout) {
                extended=true;
                log("RX WAIT: "+pending.Count+"/"+(pending.Count>=2?pending[1].ToString():"?")+" bytes; astept continuarea pana la "+(timeout*3L)+" ms; fara retransmisie.");
            }
            cancel.ThrowIfCancellationRequested(); byte[] chunk=receiver==null?wire.Read():receiver.Receive();
            if(chunk.Length==0) { Thread.Sleep(5); continue; }
            log("RX "+Protocol.Dump(chunk)); pending.AddRange(chunk);
            if(pending.Count>512) throw new InvalidOperationException("Prea multe date primite.");
            while(pending.Count>=2) {
                if(pending[0]!=0x12 || pending[1]<4 || pending[1]>128) throw new InvalidOperationException("Cadru invalid / zgomot pe linie.");
                int n=pending[1]; if(pending.Count<n) break;
                byte[] frame=pending.Take(n).ToArray(); pending.RemoveRange(0,n);
                if(frame.SequenceEqual(tx)) {
                    if(echo) throw new InvalidOperationException("Ecou duplicat; sesiune oprita.");
                    echo=true; continue;
                }
                if(pending.Count!=0) throw new InvalidOperationException("Date suplimentare dupa raspuns.");
                return Protocol.Payload(frame,size);
            }
        }
        string message="Raspuns incomplet dupa "+timer.ElapsedMilliseconds+" ms: "+pending.Count+"/"+(pending.Count>=2?pending[1].ToString():"?")+" bytes de cadru.";
        if(observed!=null) {
            long quietMs=observed.ReceiveQuietMilliseconds;
            bool confirmed=quietMs>=timeout;
            log("RX QUIET confirmed_ms="+quietMs+" confirmed="+confirmed);
            // A late complete response can also be delayed beyond this deadline.
            // Stop instead of creating a second outstanding COM transaction.
            throw new ReadTimeoutException(message+" Limita receptiei atinsa; fara retransmisie COM.",false);
        }
        throw new TimeoutException(message+" Tranzactia oprita.");
    }
}
public static class Identifier {
    public static Dictionary<string,string> Run(IWire wire,Action<string> log,CancellationToken cancel) {
        var query=new Exchange(wire,log,cancel); log("Identifying ECU...");
        byte[] ident=query.Query("IDENT",42);
        if(ident.Any(b=>b<32 || b>126) || !ident.Take(7).All(b=>b>=48 && b<=57))
            throw new InvalidOperationException("IDENT nu corespunde structurii BMS46 cunoscute.");
        Thread.Sleep(100);
        Protocol.ValidateMetadata(query.Query("METADATA",72));
        Thread.Sleep(100);
        string vin=Protocol.DecodeVin(query.Query("VIN",13));
        Thread.Sleep(100);
        byte[] firmware=query.Query("FIRMWARE",16);
        string sw=Encoding.ASCII.GetString(firmware).TrimEnd('\0',' ','\xFF');
        if(firmware.Any(b=>b!=0 && (b<32 || b>126)) || sw.Length<4)
            throw new InvalidOperationException("Identificator firmware invalid; vezi logul brut.");
        var result=new Dictionary<string,string> {
            {"ECU","BMS46"}, {"VIN",vin}, {"Firmware",sw},
            {"Numar BMW",Encoding.ASCII.GetString(ident,0,7)},
            {"IDENT brut ASCII",Encoding.ASCII.GetString(ident)},
            {"Verificare","Raspuns compatibil cu profilul BMS46; fara verificare fizica a etichetei"},
            {"Citit UTC",DateTime.UtcNow.ToString("o")}
        };
        IdentityView.AddFields(result);
        log("BMS46\r\nVIN: "+vin+"\r\nFirmware: "+sw+"\r\nNumar BMW: "+result["Numar BMW"]);
        return result;
    }
}
public static class IdentityView {
    public static readonly string[] Fields={"ECU Family","Vehicle VIN","BMW DME No.","Flash ID","Firmware Variant"};
    public static void AddFields(Dictionary<string,string> r) {
        string number=r.ContainsKey("Numar BMW")?r["Numar BMW"]:"";
        string flash=r.ContainsKey("Firmware")?r["Firmware"]:"";
        r["ECU Family"]=r.ContainsKey("ECU")?r["ECU"]:"—";
        r["Vehicle VIN"]=r.ContainsKey("VIN")?r["VIN"]:"—";
        r["BMW DME No."]=System.Text.RegularExpressions.Regex.IsMatch(number,@"^\d{7}$") ? number.Substring(0,1)+" "+number.Substring(1,3)+" "+number.Substring(4,3):"—";
        // Strip the old cross-reference fields when opening a saved 0.2 result too.
        r.Remove("BMW Full No."); r.Remove("Bosch HW No."); r.Remove("Part number source");
        r["Flash ID"]=flash;
        var match=System.Text.RegularExpressions.Regex.Match(flash,@"^\d{8}F\d{3}([A-Z0-9]{4})$");
        r["Firmware Variant"]=match.Success?match.Groups[1].Value:"Necunoscuta";
    }
}
}
