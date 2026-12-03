using System;
using System.IO;
using System.Collections.Generic;
using System.Threading;
using System.Web.Script.Serialization;

namespace BmwLab {
public static class BenchVerificationTests {
    public static IEnumerable<string> Run() {
        var results=new List<string>();
        Action<bool,string> check=(ok,name)=>{if(!ok)throw new Exception("FAIL: "+name);results.Add("PASS: "+name);};
        Action<Action,string> reject=(call,name)=>{bool blocked=false;try{call();}catch(InvalidOperationException){blocked=true;}check(blocked,name);};
        string folder=Path.Combine(Path.GetTempPath(),"BMWLab_verify_test_"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(folder);
        try {
            var data=File.ReadAllBytes(Path.Combine(Program.Root,"tests","fixtures","partial_write","reference_partial.bin"));
            var image=new Q28gWriteImage(data);var serializer=new JavaScriptSerializer();
            var p=new BenchPreflightRecord {NativeTransport=true,TwoReadsIdentical=true,UnchangedCalibration=true,WriteRequested=true,
                Serial="DEMO0001",VIN="WBA00000000000001",Firmware="01119700F000Q28G",IntendedSha256=image.InputHash,BeforeSha256=image.InputHash};
            var r=new WriteSimulationResult {OfflineOnly=false,SequenceCompleted=true,DestructivePhaseEntered=true,
                State="AwaitingPowerCycleAndReadback",Mode="Standard capture",CalibrationBytesAcknowledged=32752,CalibrationBlocksAcknowledged=134,CalibrationSha256=image.CalibrationHash};
            Action save=()=>{File.WriteAllText(Path.Combine(folder,"preflight.json"),serializer.Serialize(p));File.WriteAllText(Path.Combine(folder,"write-result.json"),serializer.Serialize(r));};
            File.WriteAllBytes(Path.Combine(folder,"intended_partial.bin"),data);File.WriteAllBytes(Path.Combine(folder,"before_partial.bin"),data);save();
            var session=BenchVerificationSession.Load(folder);
            check(session.Compare(data).CalibrationMatches,"Saved completed write accepts exact calibration");
            p.Fast=true;save();reject(()=>BenchVerificationSession.Load(folder),"Mismatched fast mode metadata rejected");
            r.Mode="Fast capture";save();check(BenchVerificationSession.Load(folder).Preflight.Fast,"Completed fast session can be verified after reset");
            p.Fast=false;r.Mode="Standard capture";save();
            var id=new Dictionary<string,string>{{"VIN",p.VIN},{"Firmware",p.Firmware}};session.CheckIdentity(id);
            id["VIN"]="WBA00000000000003";reject(()=>session.CheckIdentity(id),"Readback rejects another ECU before acquisition");
            reject(()=>session.Verify(false,CancellationToken.None,s=>{},v=>{}),"No native access without user reset confirmation");
            var cancelled=new CancellationToken(true);bool stopped=false;
            try{session.Verify(true,cancelled,s=>{},v=>{});}catch(OperationCanceledException){stopped=true;}check(stopped,"Cancelled verification never opens native transport");
            stopped=false;
            try{session.CheckWithoutPowerCycle(cancelled,s=>{},v=>{});}catch(OperationCanceledException){stopped=true;}check(stopped,"Explicit pre-reset readback obeys cancellation before native access");
            r.OfflineOnly=true;save();reject(()=>BenchVerificationSession.Load(folder),"Simulation cannot become verified live write");r.OfflineOnly=false;
            r.SequenceCompleted=false;save();reject(()=>BenchVerificationSession.Load(folder),"Incomplete write cannot enter normal readback verification");r.SequenceCompleted=true;
            r.NeedsRecoveryAssessment=true;save();reject(()=>BenchVerificationSession.Load(folder),"Recovery-required session rejected");r.NeedsRecoveryAssessment=false;
            r.CalibrationBytesAcknowledged--;save();reject(()=>BenchVerificationSession.Load(folder),"Short transfer rejected");r.CalibrationBytesAcknowledged++;
            r.Error="transport failure";save();reject(()=>BenchVerificationSession.Load(folder),"Reported programming failure rejected");r.Error=null;
            p.TwoReadsIdentical=false;save();reject(()=>BenchVerificationSession.Load(folder),"Missing double backup rejected");p.TwoReadsIdentical=true;
            p.BeforeSha256="wrong";save();reject(()=>BenchVerificationSession.Load(folder),"Backup hash mismatch rejected");p.BeforeSha256=image.InputHash;save();
            var modified=(byte[])data.Clone();modified[0x100]^=1;ushort crc=PartialReader.Crc16(modified,0x40,0x7FFA-0x40);modified[0x7FFA]=(byte)(crc>>8);modified[0x7FFB]=(byte)crc;
            reject(()=>session.Compare(modified),"Different calibration with valid CRC is not successful readback");
            File.WriteAllBytes(Path.Combine(folder,"intended_partial.bin"),modified);
            reject(()=>BenchVerificationSession.Load(folder),"Changed session BIN rejected on reload");
        } finally {
            // Only delete the explicitly created, unique test directory.
            if(!Path.GetFullPath(folder).StartsWith(Path.GetFullPath(Path.GetTempPath()),StringComparison.OrdinalIgnoreCase) ||
                !Path.GetFileName(folder).StartsWith("BMWLab_verify_test_",StringComparison.Ordinal))throw new IOException("Unexpected test directory.");
            Directory.Delete(folder,true);
        }
        return results;
    }
}
}
