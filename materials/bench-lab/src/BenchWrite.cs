using System;
using System.IO;
using System.Linq;
using System.Threading;
using System.Diagnostics;
using System.Security.Cryptography;
using System.Collections.Generic;
using System.Web.Script.Serialization;

namespace BmwLab {
public static class BenchWrite {
    const string BenchSerial="DEMO0001";
    const string FullHash="79aee1f7e6bd1f132c09ff39700ecf0c8754e0d77dd604d68c8adc8ea932b0b5";
    static void SaveJson(string path,object value) {
        using(var file=new StreamWriter(new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.Read))) file.Write(new JavaScriptSerializer().Serialize(value));
    }
    static void SaveBytes(string path,byte[] value) {
        using(var f=new FileStream(path,FileMode.CreateNew,FileAccess.Write,FileShare.Read)) {f.Write(value,0,value.Length);f.Flush(true);}
        if(PartialReader.Hash(File.ReadAllBytes(path))!=PartialReader.Hash(value)) throw new IOException("Backup verification failed: "+path);
    }
    static byte RandomNonce() {using(var rng=RandomNumberGenerator.Create()) {var b=new byte[1];rng.GetBytes(b);return b[0];}}
    public static int Run(string serial,string inputPath,string fullBackupPath,bool write,bool fast=false) {
        return Run(serial,inputPath,fullBackupPath,write,CancellationToken.None,null,null,null,null,fast);
    }
    // UI observers cannot interrupt a programming exchange. Confirmation is
    // deliberately synchronous, before Arm, with fresh backups on the same handle.
    static void Notify(Action<string> observer,string message) {
        if(observer!=null) try {observer(message);} catch(Exception) { }
    }
    public static int Run(string serial,string inputPath,string fullBackupPath,bool write,CancellationToken token,
        Action<string> folderCreated,Action<string> progress,Action<int> percent,Func<string,bool> confirm,bool fast=false) {
        token.ThrowIfCancellationRequested();
        if(serial!=BenchSerial) throw new InvalidOperationException("Proba calificarii este limitata la adaptorul de banc DEMO0001.");
        var image=new Q28gWriteImage(File.ReadAllBytes(inputPath));
        var full=File.ReadAllBytes(fullBackupPath);
        if(PartialReader.Hash(full)!=FullHash) throw new InvalidOperationException("Referinta Full logic difera de copia verificata a acestui ECU.");
        bool created;
        using(var mutex=new Mutex(true,"Local\\BmwLab_EcuIdentifier_ReadOnly",out created)) {
            if(!created) throw new InvalidOperationException("O alta sesiune BMW Lab ocupa interfata.");
            try {
                string folder=Path.Combine(Program.Root,"evidence","bench_writer_native",DateTime.UtcNow.ToString("yyyyMMdd_HHmmss_fff")+"_"+Guid.NewGuid().ToString("N").Substring(0,8));
                Directory.CreateDirectory(folder);
                Notify(folderCreated,folder);
                using(var writer=new StreamWriter(new FileStream(Path.Combine(folder,"transcript.log"),FileMode.CreateNew,FileAccess.Write,FileShare.Read)))
                using(var cancellation=CancellationTokenSource.CreateLinkedTokenSource(token))
                using(var abortMonitor=new Timer(state=>{
                    if(File.Exists(Path.Combine(folder,"abort.request"))) {
                        try {cancellation.Cancel();}catch(ObjectDisposedException){}
                    }
                },null,100,100)) {
                    writer.AutoFlush=true;
                    Action<string> log=s=>{
                        writer.WriteLine(DateTime.UtcNow.ToString("o")+" "+s);
                        if(s.StartsWith("STATE ") || s.StartsWith("PROGRESS ") || s.StartsWith("PREFLIGHT ")) Notify(progress,s);
                    };
                    WriteSimulationResult result=null;
                    try {
                        SaveBytes(Path.Combine(folder,"intended_partial.bin"),image.Partial);
                        SaveBytes(Path.Combine(folder,"full_logical_reference.bin"),full);
                        using(var wire=new FtdiProgrammingWire(new NativeProgrammingD2xx(serial,log),log)) {
                            Notify(progress,"Identificare ECU; verificarea referintei complete.");
                            var id=Identifier.Run(wire,log,cancellation.Token);
                            FullReader.Validate(full,id);SaveJson(Path.Combine(folder,"identity.json"),id);
                            Notify(progress,"Backup: doua citiri comparate, inainte de orice scriere.");
                            var before=PartialReader.Acquire(wire,id,log,p=>{
                                if(percent!=null) try {percent(p.Percent);} catch(Exception) { }
                                if(p.Bytes==32768)log("PREFLIGHT pass "+p.Pass+" complete");
                            },cancellation.Token,0,null,2);
                            wire.CheckLine();
                            var permit=new UnchangedBenchPermit(image.Partial,before,id);
                            SaveBytes(Path.Combine(folder,"before_partial.bin"),before);
                            // Re-identify after both reads, on the same handle. No cached
                            // session file can arm a later connection or another ECU.
                            var again=Identifier.Run(wire,log,cancellation.Token);
                            if(again["VIN"]!=id["VIN"] || again["Firmware"]!=id["Firmware"] || again["Numar BMW"]!=id["Numar BMW"])
                                throw new InvalidOperationException("Identitatea s-a schimbat in timpul verificarii.");
                            SaveJson(Path.Combine(folder,"preflight.json"),new {
                                NativeTransport=true,TwoReadsIdentical=true,UnchangedCalibration=true,Serial=serial,
                                VIN=id["VIN"],Firmware=id["Firmware"],IntendedSha256=PartialReader.Hash(image.Partial),
                                BeforeSha256=PartialReader.Hash(before),FullLogicalSha256=FullHash,
                                FullCoverage=FullReader.CoverageNote,WriteRequested=write,VoltageMeasured=false,Fast=fast});
                            log("PREFLIGHT COMPLETE: two equal reads; valid CRC; unchanged calibration; backups persisted.");
                            if(!write) return 0;
                            if(confirm!=null && !confirm(folder)) {
                                SaveJson(Path.Combine(folder,"cancelled-before-write.json"),new {Cancelled=true,DestructivePhaseEntered=false});
                                return 2;
                            }
                            cancellation.Token.ThrowIfCancellationRequested();
                            Notify(progress,"ARMING: scriere "+(fast?"fast":"standard")+"; nu opri alimentarea.");
                            wire.Arm(permit,fast);
                            var timer=Stopwatch.StartNew();
                            Action<int> wait=ms=>{if(cancellation.Token.WaitHandle.WaitOne(ms)) cancellation.Token.ThrowIfCancellationRequested();};
                            var stream=new ProgrammingStreamConversation(wire,()=>timer.ElapsedMilliseconds,wait,cancellation.Token,5000);
                            var paced=new StandardProgrammingPacer(stream,wait,log,fast?wire:null);
                            var session=new Q28gPartialWriteSession(paced,cancellation.Token,true,log);
                            result=session.Run(permit.Image,id["VIN"],fast,RandomNonce(),RandomNonce());
                            // File remains explicitly unverified until reset and fresh readback.
                            if(result.SequenceCompleted) wire.CheckLine();
                            SaveJson(Path.Combine(folder,"write-result.json"),result);
                            return result.SequenceCompleted?0:1;
                        }
                    } catch(Exception ex) {
                        log("STOP "+ex);
                        SaveJson(Path.Combine(folder,"failure.json"),new {Error=ex.ToString(),Programming=result,LiveWriteValidated=false});
                        throw;
                    }
                }
            } finally {mutex.ReleaseMutex();}
        }
    }
}
}
