using System;
using System.IO.Ports;
using System.Linq;
using System.Threading;
using System.Diagnostics;
using Microsoft.Win32;

namespace BmwLab {
// Independent implementation of the COM read path observed in Ronin.
// No Ronin modules or application code are loaded by BMW Lab.
public sealed class ComWire : IQuietWire, IReceiveWire {
    readonly SerialPort port;
    readonly Action<string> log;
    readonly Stopwatch quiet=Stopwatch.StartNew();
    public long ReceiveQuietMilliseconds {get {return quiet.ElapsedMilliseconds;}}
    public static string ResolvePort(string serial) {
        if(String.IsNullOrWhiteSpace(serial) || !System.Text.RegularExpressions.Regex.IsMatch(serial,@"^[A-Za-z0-9]+$"))
            throw new InvalidOperationException("Serial FTDI invalid.");
        using(var device=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Enum\FTDIBUS\VID_0403+PID_6001+"+serial+"A")) {
            if(device==null) throw new InvalidOperationException("Portul COM al adaptorului selectat nu a fost gasit.");
            var ports=new System.Collections.Generic.List<string>();
            foreach(string instance in device.GetSubKeyNames())
                using(var parameters=device.OpenSubKey(instance+@"\Device Parameters")) {
                    string name=parameters==null?null:parameters.GetValue("PortName") as string;
                    if(name!=null && SerialPort.GetPortNames().Contains(name,StringComparer.OrdinalIgnoreCase)) ports.Add(name);
                }
            if(ports.Count!=1) throw new InvalidOperationException("Portul COM nu este identificat unic pentru cablul selectat.");
            return ports[0];
        }
    }
    public ComWire(string serial,Action<string> logger) {
        log=logger; FtdiWire.CheckOtherApps();
        var selected=FtdiWire.List().Where(d=>d.Serial==serial).ToArray();
        if(selected.Length!=1 || selected[0].Type!=5 || selected[0].Id!=0x04036001 || (selected[0].Flags&1)!=0)
            throw new InvalidOperationException("Adaptor FT232R necunoscut, indisponibil sau ocupat.");
        string name=ResolvePort(serial);
        port=new SerialPort(name,9600,Parity.Even,8,StopBits.Two);
        port.Handshake=Handshake.None; port.ReadTimeout=20; port.WriteTimeout=2000;
        port.DtrEnable=true; port.RtsEnable=false; port.DiscardNull=false; port.ParityReplace=0;
        try {
            port.Open(); Thread.Sleep(100);
            log("COM "+name+"; FTDI "+serial+"; 9600 8E2; DTR=True RTS=False; read timeout 20 ms; response deadline 3000 ms; no purge/reset.");
        } catch {port.Dispose();throw;}
    }
    public void Write(byte[] bytes) {
        Protocol.Guard(bytes);
        port.Write(bytes,0,bytes.Length);
        quiet.Restart();
        var timer=Stopwatch.StartNew();
        while(port.BytesToWrite!=0) {
            if(timer.ElapsedMilliseconds>=2000) throw new TimeoutException("Coada TX COM nu s-a golit; sesiune oprita.");
            Thread.Sleep(1);
        }
    }
    public byte[] Read() {
        int count=port.BytesToRead;
        if(count==0) return new byte[0];
        return ReceiveCount(count);
    }
    public byte[] Receive() {
        // Match the observed Ronin read path: submit a short blocking read
        // even when the queue counter says zero. Never do this before TX.
        int count=Math.Max(1,port.BytesToRead);
        try {return ReceiveCount(count);} catch(TimeoutException) {return new byte[0];}
    }
    byte[] ReceiveCount(int count) {
        if(count>512) throw new InvalidOperationException("Trafic COM neasteptat; sesiune oprita.");
        var bytes=new byte[count]; int got=port.Read(bytes,0,count);
        if(got>0) quiet.Restart();
        return bytes.Take(got).ToArray();
    }
    public void Dispose() {port.Dispose();log("COM closed.");}
}
}
