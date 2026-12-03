// Opt-in live bench test: invokes the application's existing read-only flow.
// Run only with a selected serial, bounded count and a NEW evidence directory.
using System;
using System.IO;
using System.Linq;
using System.Threading;
using System.Diagnostics;
using System.Web.Script.Serialization;
using BmwLab;
public static class ReadSeries {
    public static int Main(string[] args) {
        if(args.Length!=3) return 2;
        int count;
        if(!Int32.TryParse(args[1],out count) || count<1 || count>3) return 2;
        string root=AppDomain.CurrentDomain.BaseDirectory;
        string evidence=Path.GetFullPath(args[2]);
        if(Directory.Exists(evidence)) return 2;
        Directory.CreateDirectory(evidence);
        Program.Root=root;
        var serializer=new JavaScriptSerializer();
        using(var journal=new StreamWriter(Path.Combine(evidence,"series.log"))) {
            journal.AutoFlush=true;
            Action<string> note=s=>journal.WriteLine(DateTime.UtcNow.ToString("o")+" "+s);
            try {
                byte[] reference=File.ReadAllBytes(Path.Combine(root,"evidence","quickflash106","live","QuickFlash106_20261115_partial.bin"));
                if(reference.Length!=32768 || PartialReader.Hash(reference)!="9ef1d60dca43a1d66f52cddb70e3027442255693621373585fcd465bb79a270a")
                    throw new InvalidOperationException("Unexpected reference; no ECU access.");
                note("Serial="+args[0]+"; count="+count+"; same process PID="+Process.GetCurrentProcess().Id+"; application_sha256="+PartialReader.Hash(File.ReadAllBytes(Path.Combine(root,"BMW Lab Identifier.exe"))));
                for(int i=1;i<=count;i++) {
                    note("START run="+i);
                    var result=Program.ReadPartial(args[0],s=>{},r=>{},p=>{},CancellationToken.None,1);
                    bool identical=File.ReadAllBytes(result.BinPath).SequenceEqual(reference);
                    File.WriteAllText(Path.Combine(evidence,"result"+i+".json"),serializer.Serialize(new {run=i,identical_to_reference=identical,result=result}));
                    if(!identical || !result.CrcValid) throw new InvalidOperationException("Reference or CRC mismatch; stop series.");
                    note("PASS run="+i+"; seconds="+result.ReadSeconds+"; retries="+result.ReadRetries+"; log="+result.Transcript);
                    if(i<count) Thread.Sleep(1000);
                }
                note("COMPLETE; all ports closed by application after each read.");
                return 0;
            } catch(Exception ex) {note("STOP: "+ex); return 1;}
        }
    }
}
