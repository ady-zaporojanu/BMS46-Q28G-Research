using System;
using System.Linq;
using System.Collections.Generic;
using System.Threading;

namespace BmwLab {
internal interface IProgrammingD2xx : IDisposable {
    uint Queue(out uint count);
    uint Read(byte[] data,uint requested,out uint returned);
    uint Write(byte[] data,uint requested,out uint written);
    uint Line(out uint status);
    uint Baud(uint rate);
}
internal sealed class NativeProgrammingD2xx : IProgrammingD2xx {
    IntPtr handle;readonly Action<string> log;
    internal NativeProgrammingD2xx(string serial,Action<string> logger) {
        log=logger;FtdiWire.CheckOtherApps();
        var candidates=FtdiWire.List().Where(d=>d.Serial==serial).ToArray();
        if(String.IsNullOrWhiteSpace(serial) || candidates.Length!=1 || candidates[0].Type!=5 || candidates[0].Id!=0x04036001 || (candidates[0].Flags&1)!=0)
            throw new InvalidOperationException("FT232R absent, ocupat sau neidentificat unic.");
        try {
            Check(Native.FT_OpenEx(serial,1,out handle),"Open");
            Check(Native.FT_SetDataCharacteristics(handle,8,0,0),"Initial 8N1");
            Check(Native.FT_SetFlowControl(handle,0,17,19),"Initial flow");
            Check(Native.FT_SetBaudRate(handle,9600),"Initial baud");Thread.Sleep(310);
            Check(Native.FT_SetBaudRate(handle,9600),"Baud");
            Check(Native.FT_SetDataCharacteristics(handle,8,2,2),"8E2");
            Check(Native.FT_SetFlowControl(handle,0,0,0),"Flow");
            // Reads request queued bytes only. Bound unexpected driver blocking.
            Check(Native.FT_SetTimeouts(handle,100,3000),"Timeouts");
            log("NATIVE PROGRAMMING TRANSPORT: 9600 8E2; starts read-only; no reset/purge/modem-line changes.");
        } catch {Dispose();throw;}
    }
    static void Check(uint status,string name) {if(status!=0) throw new InvalidOperationException("FTDI "+name+" status="+status);}
    public uint Queue(out uint count) {return Native.FT_GetQueueStatus(handle,out count);}
    public uint Read(byte[] data,uint requested,out uint returned) {return Native.FT_Read(handle,data,requested,out returned);}
    public uint Write(byte[] data,uint requested,out uint written) {return Native.FT_Write(handle,data,requested,out written);}
    public uint Line(out uint status) {return Native.FT_GetModemStatus(handle,out status);}
    public uint Baud(uint rate) {return Native.FT_SetBaudRate(handle,rate);}
    public void Dispose() {if(handle!=IntPtr.Zero) {var h=handle;handle=IntPtr.Zero;log("FT_Close programming status="+Native.FT_Close(h));}}
}

// First bench qualification is strictly unchanged calibration, not a general flasher.
internal sealed class UnchangedBenchPermit {
    internal readonly Q28gWriteImage Image;
    internal UnchangedBenchPermit(byte[] intended,byte[] current,Dictionary<string,string> id) {
        FullReader.RequireProfile(id);
        if(!id.ContainsKey("VIN") || id["VIN"]!="WBA00000000000001" || !id.ContainsKey("Numar BMW") || id["Numar BMW"]!="1430940")
            throw new InvalidOperationException("Proba este limitata la ECU-ul de banc verificat 0000001 / 1430940.");
        Image=new Q28gWriteImage(intended);
        if(Image.CalibrationHash!=new Q28gWriteImage(current).CalibrationHash)
            throw new InvalidOperationException("Proba initiala permite doar calibrarea deja prezenta in ECU.");
    }
}
internal sealed class BenchProgrammingGate {
    readonly byte[][] data;readonly bool fast;int next;bool erased,fastEntered,restored;
    internal uint PendingBaud {get;private set;}
    internal BenchProgrammingGate(UnchangedBenchPermit permit,bool fastMode=false) {data=permit.Image.Transfers().ToArray();fast=fastMode;}
    internal void BaudApplied(uint rate) {
        if(rate!=PendingBaud || rate==0)throw new InvalidOperationException("Schimbare baud nesolicitata.");
        if(rate==125000)fastEntered=true;else restored=true;
        PendingBaud=0;
    }
    internal void Accept(byte[] frame) {
        Q28gProgramming.Validate(frame);
        if(PendingBaud!=0 || restored)throw new InvalidOperationException("Transport nesincronizat sau sesiune fast incheiata.");
        if(fast && erased && next==0 && !fastEntered && frame.SequenceEqual(Q28gProgramming.Frame(0x91,1,0xE8,0x48,3))) {PendingBaud=125000;return;}
        if(fast && fastEntered && next==data.Length && frame.SequenceEqual(Q28gProgramming.Frame(0x91,0,0x25,0x80,3))) {PendingBaud=9600;return;}
        if(frame[2]==7) {
            if(frame.Length<9) throw new InvalidOperationException("07 incomplet");
            int address=(frame[4]<<16)|(frame[5]<<8)|frame[6];
            if(frame[3]==6 && frame.SequenceEqual(Q28gProgramming.Memory(6,0x8010,new byte[0])) && !erased) {erased=true;return;}
            if(frame[3]==2 && erased && (!fast || fastEntered) && next<data.Length && frame.SequenceEqual(data[next])) {next++;return;}
            if(frame[3]==15 && frame[7]==0 && frame.Length==9 &&
               ((!erased && address==0x8010) || (erased && next==data.Length && (address==0 || address==0x3FD60)))) return;
            throw new InvalidOperationException("Scriere repetata, reordonata sau in afara calibrarii aprobate.");
        }
        if(frame.SequenceEqual(Protocol.Request("IDENT")) || frame.SequenceEqual(Protocol.Request("METADATA")) || frame.SequenceEqual(Protocol.Request("VIN")) ||
           frame.SequenceEqual(Protocol.Hex("12 09 06 00 00 20 01 0C 30")) || frame.SequenceEqual(Q28gProgramming.Frame(0xA2))) return;
        if(frame[2]==0x90 && frame.Length==8 && (!erased || next==data.Length)) return;
        if(frame.SequenceEqual(Q28gProgramming.Frame(0x9F)) && erased && next==0) return;
        if(frame.SequenceEqual(Q28gProgramming.Frame(0x0A)) && erased && next==data.Length) return;
        throw new InvalidOperationException("Comanda nepermisa in proba standard de banc.");
    }
}
internal sealed class FtdiProgrammingWire : IProgrammingByteStream,IWire {
    readonly IProgrammingD2xx api;readonly Action<string> log;
    BenchProgrammingGate gate;bool closed,faulted;
    internal FtdiProgrammingWire(IProgrammingD2xx driver,Action<string> logger) {api=driver;log=logger;}
    internal void Arm(UnchangedBenchPermit permit,bool fast=false) {
        if(closed || faulted || gate!=null) throw new InvalidOperationException("Transport neeligibil pentru armare.");
        CheckLine();if(ReadAvailable(1).Length!=0) throw new InvalidOperationException("Date nesolicitate inainte de armare.");
        gate=new BenchProgrammingGate(permit,fast);log("ARMED: unchanged Q28G bench calibration only; fast="+fast);
    }
    // Called only after the complete 91 echo AND A0 reply at the old rate.
    internal void CompleteBaudSwitch(byte[] request,byte[] response) {
        Ready();
        try {
            uint rate=request.SequenceEqual(Q28gProgramming.Frame(0x91,1,0xE8,0x48,3))?125000u:
                request.SequenceEqual(Q28gProgramming.Frame(0x91,0,0x25,0x80,3))?9600u:0u;
            if(gate==null || rate==0 || gate.PendingBaud!=rate || !response.SequenceEqual(Q28gProgramming.Frame(0xA0)))
                throw new InvalidOperationException("Schimbare baud fara confirmarea exacta ECU.");
            uint queued;uint status=api.Queue(out queued);
            if(status!=0 || queued!=0)throw new InvalidOperationException("Date ramase la schimbarea baud; oprire fara purge.");
            status=api.Baud(rate);log("FT_SetBaudRate rate="+rate+" status="+status);
            if(status!=0)throw new InvalidOperationException("FTDI nu a confirmat schimbarea baud; fara reluare.");
            gate.BaudApplied(rate);
        } catch {faulted=true;throw;}
    }
    void Ready() {if(closed || faulted) throw new InvalidOperationException("Transport inchis sau oprit dupa eroare.");}
    internal void CheckLine() {
        Ready();uint line;uint status=api.Line(out line);
        if(status!=0 || FtdiLineStatus.Errors(line)!=0) {faulted=true;throw new InvalidOperationException("FTDI UART status="+status+" errors="+FtdiLineStatus.Describe(line));}
    }
    public void Write(byte[] frame) {
        Ready();
        try {
            if(gate==null) Protocol.Guard(frame);else gate.Accept(frame);
            CheckLine();log("TX "+Protocol.Dump(frame));uint written;
            uint status=api.Write(frame,(uint)frame.Length,out written);
            log("FT_Write requested="+frame.Length+" written="+written+" status="+status);
            if(status!=0 || written!=frame.Length) throw new InvalidOperationException("Transmitere FTDI incompleta; fara retransmisie.");
        } catch {faulted=true;throw;}
    }
    public byte[] ReadAvailable(int maximum) {
        Ready();
        try {
            if(maximum<1 || maximum>512) throw new ArgumentOutOfRangeException("maximum");
            uint queued;uint status=api.Queue(out queued);
            if(status!=0 || queued>512) throw new InvalidOperationException("Coada FTDI invalida: status="+status+" bytes="+queued);
            if(queued==0) return new byte[0];
            uint amount=Math.Min(queued,(uint)maximum);var bytes=new byte[amount];uint received;
            status=api.Read(bytes,amount,out received);
            if(status!=0 || received>amount) throw new InvalidOperationException("Citire FTDI esuata: status="+status+" bytes="+received);
            var result=bytes.Take((int)received).ToArray();
            if(result.Length>0) log("FT_RX "+Protocol.Dump(result));
            return result;
        } catch {faulted=true;throw;}
    }
    public byte[] Read() {return ReadAvailable(512);}
    public void Dispose() {if(!closed) {closed=true;api.Dispose();}}
}

internal sealed class StandardProgrammingPacer : IProgrammingConversation {
    readonly IProgrammingConversation inner;readonly Action<int> wait;readonly Action<string> log;
    readonly FtdiProgrammingWire fastWire;
    int dataCount,zeroChecks,preChecks,identCount,polls;
    internal StandardProgrammingPacer(IProgrammingConversation conversation,Action<int> delay,Action<string> logger,FtdiProgrammingWire fastTransport=null) {inner=conversation;wait=delay;log=logger;fastWire=fastTransport;}
    public byte[] Exchange(byte[] request) {
        int gap=200;
        switch(request[2]) {
            case 0:gap=identCount++==0?0:550;break;
            case 6:gap=220;break;
            case 0xA2:gap=150;break;
            case 0x90:gap=180;break;
            case 0x9F:gap=300;break;
            case 0x0A:gap=polls++==0?250:100;break;
            case 0x91:
                if(fastWire==null)throw new InvalidOperationException("Fast mode requires synchronized transport.");
                gap=request.SequenceEqual(Q28gProgramming.Frame(0x91,1,0xE8,0x48,3))?2050:150;break;
            case 7:
                if(request[3]==2) gap=fastWire==null?(dataCount++==0?2000:100):(dataCount++==0?20:60);
                else if(request[3]==6) gap=500;
                else {
                    int address=(request[4]<<16)|(request[5]<<8)|request[6];
                    gap=address==0x8010?(preChecks++==0?800:500):address==0?(zeroChecks++==0?1100:250):150;
                }
                break;
        }
        log((fastWire==null?"STANDARD":"FAST")+" GAP "+gap+" ms");wait(gap);
        var response=inner.Exchange(request);
        if(request[2]==0x91)fastWire.CompleteBaudSwitch(request,response);
        return response;
    }
    public void RequireEnd() {inner.RequireEnd();}
}
}
