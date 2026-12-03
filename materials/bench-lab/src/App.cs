using System;
using System.IO;
using System.Linq;
using System.Drawing;
using System.Text;
using System.Collections.Generic;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Web.Script.Serialization;

namespace BmwLab {
public sealed class SessionLog : IDisposable {
    readonly StreamWriter writer;
    public readonly string PathName;
    public SessionLog(string folder) {
        Directory.CreateDirectory(folder);
        PathName=Path.Combine(folder,"identify_"+DateTime.UtcNow.ToString("yyyyMMdd_HHmmss_fff")+"_"+Guid.NewGuid().ToString("N").Substring(0,6)+".log");
        writer=new StreamWriter(new FileStream(PathName,FileMode.CreateNew,FileAccess.Write,FileShare.Read),Encoding.UTF8); writer.AutoFlush=true;
    }
    public void Write(string line) { writer.WriteLine(DateTime.UtcNow.ToString("o")+" "+line); }
    public void Result(Dictionary<string,string> result) { File.WriteAllText(Path.ChangeExtension(PathName,".json"),new JavaScriptSerializer().Serialize(result),Encoding.UTF8); }
    public void Dispose() { writer.Dispose(); }
}
public static class Program {
    public static string Root=AppDomain.CurrentDomain.BaseDirectory;
    public static string LogDir { get { return Path.Combine(Root,"logs"); } }
    public static FullResult ReadFull(string serial,Action<string> display,Action<Dictionary<string,string>> identified,Action<FullProgress> progress,CancellationToken cancel,int passes=1) {
        if(passes<1 || passes>2)throw new InvalidOperationException("Numar de citiri permis: 1 sau 2.");
        bool created;using(var mutex=new Mutex(true,"Local\\BmwLab_EcuIdentifier_ReadOnly",out created)) {
            if(!created)throw new InvalidOperationException("O alta sesiune BMW Lab ocupa interfata.");
            try{using(var log=new SessionLog(LogDir)) {
                Action<string> emit=s=>{log.Write(s);display(s);};
                var timer=System.Diagnostics.Stopwatch.StartNew();
                emit("READ FULL LOGICAL Q28G; passes="+passes+"; block_size=96; gap_ms=40; no programming commands; log: "+log.PathName);
                try {
                    Dictionary<string,string> id;byte[] data;int retries=0;
                    // Full diagnostic isolation trial: no extra modem-status USB
                    // requests between successfully received frame segments.
                    // Error, opening and closing status sampling remains enabled.
                    using(var wire=new FtdiWire(serial,emit,true,false)) {
                        id=Identifier.Run(wire,emit,cancel);id["Source"]="LIVE ECU";id["Interfata"]=serial;
                        FullReader.RequireProfile(id);log.Result(id);identified(id);
                        data=FullReader.Acquire(wire,id,emit,progress,cancel,n=>retries=n,passes,40);
                    }
                    timer.Stop();var result=FullReader.Save(data,id,Path.Combine(Root,"reads"),log.PathName,cancel,retries,passes,timer.Elapsed.TotalSeconds,40);
                    emit("BIN: "+result.BinPath+"\r\nSHA256: "+result.Sha256+"\r\n"+FullReader.CoverageNote);
                    emit("COMPLETE; cablu inchis.");return result;
                }catch(Exception ex){emit("STOP: "+ex.Message);throw;}
            }}finally{mutex.ReleaseMutex();}
        }
    }
    public static PartialResult ReadPartial(string serial,Action<string> display,Action<Dictionary<string,string>> identified,Action<PartialProgress> progress,CancellationToken cancel,int passes=1) {
        if(passes<1 || passes>2) throw new InvalidOperationException("Numar de citiri permis: 1 sau 2.");
        bool created; using(var mutex=new Mutex(true,"Local\\BmwLab_EcuIdentifier_ReadOnly",out created)) {
            if(!created) throw new InvalidOperationException("O alta sesiune BMW Lab ocupa interfata. Asteapta incheierea sesiunii.");
            try {
                using(var log=new SessionLog(LogDir)) {
                    Action<string> emit=x=>{log.Write(x); display(x);};
                    var timer=System.Diagnostics.Stopwatch.StartNew();
                    emit("READ PARTIAL; passes="+passes+"; block_size=96; gap_ms=0; no programming commands; log: "+log.PathName);
                    try {
                        Dictionary<string,string> identity; byte[] data; int readRetries=0;
                        using(var wire=new FtdiWire(serial,emit)) {
                            identity=Identifier.Run(wire,emit,cancel); identity["Source"]="LIVE ECU"; identity["Interfata"]=serial;
                            log.Result(identity); identified(identity);
                            data=PartialReader.Acquire(wire,identity,emit,progress,cancel,0,n=>readRetries=n,passes);
                        }
                        timer.Stop();
                        emit((passes==2?"Two reads identical":"Single read complete; CRC valid")+"; cablu inchis. Saving...");
                        var result=PartialReader.Save(data,identity,Path.Combine(Root,"reads"),log.PathName,cancel,readRetries,passes,timer.Elapsed.TotalSeconds);
                        emit("BIN: "+result.BinPath+"\r\nSHA256: "+result.Sha256+"\r\nCRC stored="+result.StoredCrc+" calculated="+result.CalculatedCrc+" valid="+result.CrcValid);
                        emit("COMPLETE; cablu inchis."); return result;
                    } catch(Exception ex) {emit("STOP: "+ex.Message); throw;}
                }
            } finally {mutex.ReleaseMutex();}
        }
    }
    public static Dictionary<string,string> Identify(string serial,Action<string> display,CancellationToken cancel) {
        bool created; using(var mutex=new Mutex(true,"Local\\BmwLab_EcuIdentifier_ReadOnly",out created)) {
            if(!created) throw new InvalidOperationException("O alta identificare BMW Lab este in curs.");
            try {
                using(var log=new SessionLog(LogDir)) {
                    Action<string> emit=x=>{ log.Write(x); display(x); };
                    emit("LIVE READ-ONLY; log: "+log.PathName);
                    try {
                        Dictionary<string,string> result;
                        using(var wire=new FtdiWire(serial,emit)) result=Identifier.Run(wire,emit,cancel);
                        result["Interfata"]=serial; result["Transport"]="FTDI D2XX 9600 8E2"; result["Source"]="LIVE ECU";
                        log.Result(result); emit("COMPLETE; cablu inchis."); return result;
                    } catch(Exception ex) { emit("STOP: "+ex.Message); throw; }
                }
            } finally { mutex.ReleaseMutex(); }
        }
    }
    [STAThread] public static int Main(string[] args) {
        try {
            if(args.Length>0 && args[0]=="--list") {
                var list=FtdiWire.List(); File.WriteAllText(Path.Combine(Root,"devices.json"),new JavaScriptSerializer().Serialize(list),Encoding.UTF8); return 0;
            }
            if(args.Length==2 && args[0]=="--identify") { Identify(args[1],s=>Console.WriteLine(s),CancellationToken.None); return 0; }
            if(args.Length==2 && args[0]=="--read-partial") {ReadPartial(args[1],s=>Console.WriteLine(s),r=>{},p=>{},CancellationToken.None); return 0;}
            if(args.Length==4 && args[0]=="--simulate-partial-write") return PartialWriteSimulation.RunFile(args[1],args[2],args[3]);
            if(args.Length==5 && (args[0]=="--bench-write-preflight" || args[0]=="--bench-write-unchanged" || args[0]=="--bench-write-fast-unchanged")) {
                bool fast=args[0]=="--bench-write-fast-unchanged";
                if(args[4]!=(fast?"FAST-BENCH-0000001":"STANDARD-BENCH-0000001")) throw new ArgumentException("Profil de proba neconfirmat in comanda.");
                return BenchWrite.Run(args[1],args[2],args[3],args[0]!="--bench-write-preflight",fast);
            }
            if(args.Length==2 && (args[0]=="--read-full" || args[0]=="--read-full-double")) {ReadFull(args[1],s=>Console.WriteLine(s),r=>{},p=>{},CancellationToken.None,args[0]=="--read-full-double"?2:1); return 0;}
            if(args.Length==3 && args[0]=="--compare") {string comparison=PartialReader.Compare(args[1],args[2]); File.WriteAllText(Path.Combine(LogDir,"comparison_"+DateTime.UtcNow.ToString("yyyyMMdd_HHmmss_fff")+".txt"),comparison); Console.WriteLine(comparison); return 0;}
            if(args.Length>0 && args[0]=="--self-test") { Tests.Run(); return 0; }
            if(args.Length==3 && args[0]=="--verify-bench-readback") {
                if(args[2]!="USER-POWER-CYCLED")throw new ArgumentException("Confirmare restart lipsa.");
                Console.WriteLine(BenchVerificationSession.Load(args[1]).Verify(true,CancellationToken.None,s=>Console.WriteLine(s),p=>{}));return 0;
            }
            if(args.Length==2 && args[0]=="--check-bench-readback-before-reset") {
                Console.WriteLine(BenchVerificationSession.Load(args[1]).CheckWithoutPowerCycle(CancellationToken.None,s=>Console.WriteLine(s),p=>{}));return 0;
            }
            if(args.Length>0 && !(args.Length==2 && (args[0]=="--show-result" || args[0]=="--ui-smoke" || args[0]=="--read-partial-ui"))) throw new ArgumentException("Argument necunoscut.");
            Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false);
            using(var form=new MainForm()) {
                if(args.Length==2 && (args[0]=="--show-result" || args[0]=="--ui-smoke")) form.ShowSavedResult(args[1]);
                if(args.Length==2 && args[0]=="--read-partial-ui") form.Shown+=async (s,e)=>await form.StartPartial(args[1]);
                if(args.Length==2 && args[0]=="--ui-smoke") {
                    form.Show(); Application.DoEvents();
                    using(var bitmap=new Bitmap(form.Width,form.Height)) { form.DrawToBitmap(bitmap,new Rectangle(0,0,form.Width,form.Height)); bitmap.Save(Path.Combine(Root,"tests","ui-smoke.png")); }
                    form.Close(); return 0;
                }
                Application.Run(form);
            } return 0;
        } catch(Exception ex) {
            Directory.CreateDirectory(LogDir); File.WriteAllText(Path.Combine(LogDir,"last_error.txt"),DateTime.UtcNow.ToString("o")+"\r\n"+ex,Encoding.UTF8); Console.Error.WriteLine(ex); return 1;
        }
    }
}
}
