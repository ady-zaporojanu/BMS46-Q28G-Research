using System;
using System.Linq;
using System.Collections.Generic;
using System.Text;
using System.Runtime.InteropServices;
using System.Diagnostics;
using System.Threading;

[assembly: DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
namespace BmwLab {
public sealed class Device {
    public uint Index,Flags,Type,Id,Location;
    public string Serial,Description;
    public override string ToString() { return Description+" | "+Serial+((Flags&1)!=0?" [ocupat]":""); }
}
internal static class Native {
    [DllImport("ftd2xx.dll")] internal static extern uint FT_CreateDeviceInfoList(out uint count);
    [DllImport("ftd2xx.dll",CharSet=CharSet.Ansi)] internal static extern uint FT_GetDeviceInfoDetail(uint index,out uint flags,out uint type,out uint id,out uint loc,StringBuilder serial,StringBuilder desc,out IntPtr handle);
    [DllImport("ftd2xx.dll",CharSet=CharSet.Ansi)] internal static extern uint FT_OpenEx(string serial,uint flags,out IntPtr handle);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_Close(IntPtr handle);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_SetBaudRate(IntPtr handle,uint rate);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_SetDataCharacteristics(IntPtr handle,byte bits,byte stop,byte parity);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_SetFlowControl(IntPtr handle,ushort flow,byte xon,byte xoff);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_SetTimeouts(IntPtr handle,uint read,uint write);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_GetQueueStatus(IntPtr handle,out uint amount);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_GetModemStatus(IntPtr handle,out uint status);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_GetStatus(IntPtr handle,out uint rx,out uint tx,out uint events);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_GetLatencyTimer(IntPtr handle,out byte milliseconds);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_GetDriverVersion(IntPtr handle,out uint version);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_Read(IntPtr handle,byte[] data,uint requested,out uint returned);
    [DllImport("ftd2xx.dll")] internal static extern uint FT_Write(IntPtr handle,byte[] data,uint requested,out uint written);
}
public static class FtdiLineStatus {
    // Windows D2XX: modem status in byte 0, UART line status in byte 1.
    // These are sampled indications, not a count of lost/corrupted bytes.
    public static uint Errors(uint value) {return (value>>8)&0x1E;}
    public static string Describe(uint value) {
        uint flags=Errors(value); var names=new List<string>();
        if((flags&2)!=0) names.Add("OVERRUN");
        if((flags&4)!=0) names.Add("PARITY");
        if((flags&8)!=0) names.Add("FRAMING");
        if((flags&16)!=0) names.Add("BREAK");
        return names.Count==0?"NONE":String.Join("|",names);
    }
}
public sealed class FtdiWire : IExactWire {
    IntPtr handle; readonly Action<string> log;
    readonly bool allowFull;
    readonly bool continuousDiagnostics;
    uint lineErrorUnion; int diagnosticSamples,lineErrorSamples;
    bool diagnosticAvailable=true;
    public bool LastReadEndedQuiet {get;private set;}
    static void Check(uint status,string op) {
        if(status!=0) throw new InvalidOperationException(op+": FTDI status "+status+". Verifica daca alta aplicatie ocupa interfata.");
    }
    public static void CheckOtherApps() {
        string[] names={"inpa","inpaload","tool32","ncsexpert","winkfp","ista","istagui","istaguihost"};
        foreach(var p in Process.GetProcesses()) {
            using(p) { string n=p.ProcessName.ToLowerInvariant();
                if(n.Contains("quickflash") || n.Contains("ronin") || names.Contains(n)) throw new InvalidOperationException("Inchide mai intai "+p.ProcessName+" dupa terminarea operatiei sale.");
            }
        }
    }
    public static List<Device> List() {
        uint count; Check(Native.FT_CreateDeviceInfoList(out count),"Enumerare FTDI");
        if(count>32) throw new InvalidOperationException("Numar neasteptat de dispozitive FTDI.");
        var result=new List<Device>();
        for(uint i=0;i<count;i++) {
            uint flags,type,id,loc; IntPtr h; var serial=new StringBuilder(16); var desc=new StringBuilder(64);
            Check(Native.FT_GetDeviceInfoDetail(i,out flags,out type,out id,out loc,serial,desc,out h),"Detalii FTDI");
            result.Add(new Device{Index=i,Flags=flags,Type=type,Id=id,Location=loc,Serial=serial.ToString(),Description=desc.ToString()});
        }
        return result;
    }
    public FtdiWire(string serial,Action<string> logger,bool full=false,bool continuousStatus=true) {
        log=logger; allowFull=full; continuousDiagnostics=continuousStatus; CheckOtherApps();
        var candidates=List().Where(d=>d.Serial==serial).ToList();
        if(candidates.Count!=1 || String.IsNullOrWhiteSpace(serial)) throw new InvalidOperationException("Adaptorul selectat nu este identificat unic.");
        Device device=candidates[0];
        if((device.Flags&1)!=0) throw new InvalidOperationException("Adaptor FTDI ocupat. Inchide celelalte aplicatii de diagnoza.");
        if(device.Type!=5 || device.Id!=0x04036001) throw new InvalidOperationException("Aceasta versiune accepta doar FT232R VID 0403 / PID 6001.");
        try {
            Check(Native.FT_OpenEx(serial,1,out handle),"Deschidere FTDI");
            // Startup sequence observed in the complete QuickFlash 1.06 capture.
            Check(Native.FT_SetDataCharacteristics(handle,8,0,0),"Initial 9600 8N1");
            Check(Native.FT_SetFlowControl(handle,0,17,19),"Initial flow control");
            Check(Native.FT_SetBaudRate(handle,9600),"Baud rate");
            Thread.Sleep(310);
            Check(Native.FT_SetBaudRate(handle,9600),"Baud rate");
            // Actual September QuickFlash trace: stop=2, parity=2 => 8E2.
            // No reset, purge, BREAK, bitmode, EEPROM or modem-line calls.
            Check(Native.FT_SetDataCharacteristics(handle,8,2,2),"9600 8E2");
            Check(Native.FT_SetFlowControl(handle,0,0,0),"Flow control");
            Check(Native.FT_SetTimeouts(handle,3000,3000),"Timeout");
            log("FTDI "+serial+"; 9600 baud, 8E2; timeout driver 3000 ms; cereri strict read-only.");
            byte latency; uint driver;
            uint latencyStatus=Native.FT_GetLatencyTimer(handle,out latency);
            uint driverStatus=Native.FT_GetDriverVersion(handle,out driver);
            log("FTDI_CONFIG latency_api="+latencyStatus+" latency_ms="+latency+" driver_api="+driverStatus+" driver_hex="+driver.ToString("X8"));
            log("FTDI_DIAG_MODE continuous="+continuousDiagnostics+"; open, error and close diagnostics retained");
            SampleStatus("opened",true);
        } catch { Dispose(); throw; }
    }
    void SampleStatus(string reason,bool queues) {
        if(handle==IntPtr.Zero || !diagnosticAvailable) return;
        try {
            var timer=Stopwatch.StartNew(); uint value;
            uint status=Native.FT_GetModemStatus(handle,out value);
            if(status==0) {diagnosticSamples++;uint errors=FtdiLineStatus.Errors(value);lineErrorUnion|=errors;if(errors!=0)lineErrorSamples++;}
            log("FTDI_DIAG reason="+reason+" modem_api="+status+" modem_hex="+value.ToString("X8")+" line_errors="+(status==0?FtdiLineStatus.Describe(value):"UNKNOWN")+" elapsed_ms="+timer.ElapsedMilliseconds);
            if(queues) {
                uint rx,tx,events;timer.Restart();uint result=Native.FT_GetStatus(handle,out rx,out tx,out events);
                log("FTDI_QUEUES reason="+reason+" api="+result+" rx_bytes="+rx+" tx_bytes="+tx+" events_hex="+events.ToString("X8")+" elapsed_ms="+timer.ElapsedMilliseconds);
            }
        } catch(EntryPointNotFoundException ex) {
            diagnosticAvailable=false;log("FTDI_DIAG unavailable: "+ex.Message);
        }
    }
    public void Write(byte[] bytes) {
        Protocol.Guard(bytes,allowFull); if(handle==IntPtr.Zero) throw new InvalidOperationException("Cablu inchis.");
        var timer=Stopwatch.StartNew(); uint written;uint status=Native.FT_Write(handle,bytes,(uint)bytes.Length,out written);
        log("FT_Write requested="+bytes.Length+" written="+written+" status="+status+" elapsed_ms="+timer.ElapsedMilliseconds);
        if(status!=0 || written!=bytes.Length) SampleStatus("write_failure",true);
        Check(status,"Transmitere cerere read-only");
        if(written!=bytes.Length) throw new InvalidOperationException("Cerere transmisa incomplet. Sesiune oprita.");
    }
    public byte[] Read() {
        if(handle==IntPtr.Zero) throw new InvalidOperationException("Cablu inchis.");
        var timer=Stopwatch.StartNew(); uint count; uint queueStatus=Native.FT_GetQueueStatus(handle,out count);
        if(timer.ElapsedMilliseconds>200) log("DRIVER DELAY FT_GetQueueStatus "+timer.ElapsedMilliseconds+" ms; status="+queueStatus+" bytes="+count);
        Check(queueStatus,"Coada RX");
        if(count==0) return new byte[0];
        if(count>512) throw new InvalidOperationException("Trafic neasteptat pe interfata.");
        var data=new byte[count]; uint got; timer.Restart(); uint readStatus=Native.FT_Read(handle,data,count,out got);
        if(timer.ElapsedMilliseconds>200) log("DRIVER DELAY FT_Read "+timer.ElapsedMilliseconds+" ms; status="+readStatus+" requested="+count+" returned="+got);
        if(continuousDiagnostics || readStatus!=0 || got!=count) SampleStatus("queued_read",readStatus!=0 || got!=count);
        Check(readStatus,"Citire RX");
        if(got>count) throw new InvalidOperationException("Driver FTDI: numar invalid de bytes.");
        return data.Take((int)got).ToArray();
    }
    public byte[] ReadExact(int count,CancellationToken cancel) {
        if(handle==IntPtr.Zero) throw new InvalidOperationException("Cablu inchis.");
        if(count<1 || count>128) throw new ArgumentOutOfRangeException("count");
        LastReadEndedQuiet=false;
        return ExactReadBuffer.Collect(count,remaining=>{
            var data=new byte[remaining]; uint got; var timer=Stopwatch.StartNew();
            uint status=Native.FT_Read(handle,data,(uint)remaining,out got);
            log("FT_Read exact requested="+remaining+" returned="+got+" elapsed_ms="+timer.ElapsedMilliseconds+" status="+status);
            long nativeMilliseconds=timer.ElapsedMilliseconds;
            if(continuousDiagnostics || status!=0 || got!=remaining) SampleStatus(got==remaining && status==0?"exact_read":"partial_read",status!=0 || got!=remaining);
            Check(status,"Citire RX exacta");
            LastReadEndedQuiet=got==0 && nativeMilliseconds>=3000;
            if(got>remaining) throw new InvalidOperationException("Driver FTDI: numar invalid de bytes.");
            return data.Take((int)got).ToArray();
        },cancel,log);
    }
    public void Dispose() {
        if(handle!=IntPtr.Zero) {
            try {SampleStatus("closing",true);}
            finally {
                var h=handle;handle=IntPtr.Zero;uint status=Native.FT_Close(h);
                log("FT_Close status="+status+"; diagnostic_samples="+diagnosticSamples+" line_error_samples="+lineErrorSamples+" line_error_union_hex="+lineErrorUnion.ToString("X2"));
            }
        }
    }
}
}
