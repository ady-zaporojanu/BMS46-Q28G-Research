using System;
using System.IO;
using System.Collections.Generic;
using System.Threading;
using System.Web.Script.Serialization;

namespace BmwLab {
public sealed class BenchPreflightRecord {
    public bool NativeTransport,TwoReadsIdentical,UnchangedCalibration,WriteRequested,Fast;
    public string Serial,VIN,Firmware,IntendedSha256,BeforeSha256,FullLogicalSha256;
}
public sealed class BenchVerificationSession {
    public string Folder {get; private set;}
    public BenchPreflightRecord Preflight {get; private set;}
    public byte[] Intended {get; private set;}
    public byte[] Before {get; private set;}
    static T Read<T>(string folder,string name) {
        return new JavaScriptSerializer().Deserialize<T>(File.ReadAllText(Path.Combine(folder,name)));
    }
    public static BenchVerificationSession Load(string folder) {
        var p=Read<BenchPreflightRecord>(folder,"preflight.json");
        var r=Read<WriteSimulationResult>(folder,"write-result.json");
        if(p==null || r==null || !p.NativeTransport || !p.TwoReadsIdentical || !p.UnchangedCalibration || !p.WriteRequested ||
            p.Serial!="DEMO0001" || p.VIN!="WBA00000000000001" || p.Firmware!="01119700F000Q28G" ||
            r.OfflineOnly || !r.SequenceCompleted || !r.DestructivePhaseEntered || r.NeedsRecoveryAssessment ||
            !String.IsNullOrEmpty(r.Error) || r.CalibrationBytesAcknowledged!=32752 || r.CalibrationBlocksAcknowledged!=134 ||
            r.State!="AwaitingPowerCycleAndReadback" || r.Mode!=(p.Fast?"Fast capture":"Standard capture"))
            throw new InvalidOperationException("Sesiunea nu contine o scriere reala incheiata cu modul consecvent. Nu poate fi declarata verificata.");
        var intended=new Q28gWriteImage(File.ReadAllBytes(Path.Combine(folder,"intended_partial.bin")));
        var before=new Q28gWriteImage(File.ReadAllBytes(Path.Combine(folder,"before_partial.bin")));
        if(intended.InputHash!=p.IntendedSha256 || before.InputHash!=p.BeforeSha256 ||
            intended.CalibrationHash!=before.CalibrationHash || intended.CalibrationHash!=r.CalibrationSha256)
            throw new InvalidOperationException("Backupurile nu corespund sesiunii de scriere.");
        return new BenchVerificationSession {Folder=Path.GetFullPath(folder),Preflight=p,Intended=intended.Partial,Before=before.Partial};
    }
    public void CheckIdentity(Dictionary<string,string> id) {
        if(!id.ContainsKey("VIN") || !id.ContainsKey("Firmware") || id["VIN"]!=Preflight.VIN || id["Firmware"]!=Preflight.Firmware)
            throw new InvalidOperationException("ECU-ul conectat nu corespunde sesiunii. Verificarea a fost oprita.");
    }
    public Q28gReadbackComparison Compare(byte[] data) {
        var result=PartialWriteSimulation.CompareReadback(Intended,data);
        if(!result.CalibrationMatches) throw new InvalidOperationException("Calibrarea recitita difera de cea transferata. Nu relua automat scrierea.");
        return result;
    }
    public string Verify(bool powerCycleConfirmed,CancellationToken cancel,Action<string> log,Action<PartialProgress> progress) {
        if(!powerCycleConfirmed) throw new InvalidOperationException("Confirma oprirea bancului minimum 10 secunde si repornirea lui.");
        return Readback(true,cancel,log,progress);
    }
    public string CheckWithoutPowerCycle(CancellationToken cancel,Action<string> log,Action<PartialProgress> progress) {
        return Readback(false,cancel,log,progress);
    }
    string Readback(bool powerCycleConfirmed,CancellationToken cancel,Action<string> log,Action<PartialProgress> progress) {
        cancel.ThrowIfCancellationRequested();
        // Reload immutable artifacts at the start; never trust a previous UI preview.
        var current=Load(Folder);
        var result=Program.ReadPartial(current.Preflight.Serial,log,current.CheckIdentity,progress,cancel,2);
        var bytes=File.ReadAllBytes(result.BinPath);
        var comparison=current.Compare(bytes);
        if(!result.CrcValid || !result.TwoReadsIdentical || result.ReadPasses!=2 || result.Sha256!=PartialReader.Hash(bytes))
            throw new InvalidOperationException("Recitirea nu indeplineste conditiile de validare.");
        string folder=Path.Combine(Folder,"verification_"+DateTime.UtcNow.ToString("yyyyMMdd_HHmmss_fff")+"_"+Guid.NewGuid().ToString("N").Substring(0,8));
        Directory.CreateDirectory(folder);
        File.Copy(result.BinPath,Path.Combine(folder,"readback.bin"),false);
        File.Copy(result.ReportPath,Path.Combine(folder,"readback.json"),false);
        File.Copy(result.Transcript,Path.Combine(folder,"readback.log"),false);
        if(PartialReader.Hash(File.ReadAllBytes(Path.Combine(folder,"readback.bin")))!=result.Sha256)
            throw new IOException("Copia arhivata a recitirii nu corespunde.");
        string report=Path.Combine(folder,"verification.json");
        using(var stream=new StreamWriter(new FileStream(report,FileMode.CreateNew,FileAccess.Write,FileShare.Read)))
            stream.Write(new JavaScriptSerializer().Serialize(new {
                CalibrationReadbackVerified=true,VerifiedUtc=DateTime.UtcNow.ToString("o"),PowerCycleConfirmedByUser=powerCycleConfirmed,
                VerifiedAfterPowerCycle=powerCycleConfirmed,
                PowerCycleObservedByTool=false,TwoReadsIdentical=true,CRCValid=true,VIN=current.Preflight.VIN,
                Firmware=current.Preflight.Firmware,ReadbackSha256=result.Sha256,Comparison=comparison,Fast=current.Preflight.Fast,
                MatchesWholeBeforePartial=result.Sha256==current.Preflight.BeforeSha256,
                Scope=(current.Preflight.Fast?"Fast":"Standard")+" unchanged calibration only; "+
                    (powerCycleConfirmed?"after user-confirmed power cycle; ":"WITHOUT power cycle; persistence and startup after reset remain unverified; ")+
                    "not full physical flash or engine operation validation."
            }));
        return report;
    }
}
}
