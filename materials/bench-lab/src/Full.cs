using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Collections.Generic;
using System.Threading;
using System.Web.Script.Serialization;

namespace BmwLab {
public static class FullPlan {
    public const int ImageSize=0x40000,TransferredBytes=211136;
    // QuickFlash 1.06 Q28G capture. End addresses are exclusive; preserve
    // its sector boundaries as well as the deliberate unread gaps.
    static readonly int[,] segments={{0,0x4000},{0x8000,0x10000},{0x10000,0x1335E},
        {0x14000,0x24000},{0x24000,0x34000},{0x34000,0x37562},{0x3F000,0x40000}};
    static readonly byte[][] packets=Build();
    static readonly HashSet<string> allowed=new HashSet<string>(packets.Select(Convert.ToBase64String));
    static byte[][] Build() {
        var result=new List<byte[]>();
        for(int i=0;i<segments.GetLength(0);i++) for(int a=segments[i,0];a<segments[i,1];a+=96)
            result.Add(Protocol.Frame(6,new byte[]{0,(byte)(a>>16),(byte)(a>>8),(byte)a,(byte)Math.Min(96,segments[i,1]-a)}));
        return result.ToArray();
    }
    public static int BlockCount {get{return packets.Length;}}
    public static byte[] Request(int block) {
        if(block<0 || block>=packets.Length) throw new InvalidOperationException("Bloc Full in afara planului Q28G.");
        return (byte[])packets[block].Clone();
    }
    public static int Address(int block) {var p=Request(block);return (p[4]<<16)|(p[5]<<8)|p[6];}
    public static bool Allows(byte[] p) {return p!=null && p.Length==9 && allowed.Contains(Convert.ToBase64String(p));}
    public static string[] ReadRanges {get{return new[]{"000000-004000","008000-01335E","014000-037562","03F000-040000"};}}
    public static string[] FilledRanges {get{return new[]{"004000-008000","01335E-014000","037562-03F000"};}}
}
public sealed class FullProgress {
    public int Pass,TotalPasses,Bytes;
    public int Percent {get{return ((Pass-1)*FullPlan.TransferredBytes+Bytes)*100/(FullPlan.TransferredBytes*TotalPasses);}}
}
public sealed class FullCrc {
    public string Region {get;set;}
    public string Stored {get;set;}
    public string Calculated {get;set;}
    public bool Valid {get;set;}
}
public sealed class FullResult {
    public string BinPath {get;set;}
    public string ReportPath {get;set;}
    public string Sha256 {get;set;}
    public string CalibrationSha256 {get;set;}
    public int Bytes {get;set;}
    public int ReadBytesPerPass {get;set;}
    public int FilledBytes {get;set;}
    public string[] ReadRangesExclusive {get;set;}
    public string[] FilledRangesExclusive {get;set;}
    public string CoverageNote {get;set;}
    public FullCrc[] Checksums {get;set;}
    public bool TwoReadsIdentical {get;set;}
    public int ReadPasses {get;set;}
    public int ReadRetries {get;set;}
    public int GapMilliseconds {get;set;}
    public double ReadSeconds {get;set;}
    public string Source {get;set;}
    public string CapturedUtc {get;set;}
    public Dictionary<string,string> Identity {get;set;}
    public string Transcript {get;set;}
}
public static class FullReader {
    public const string CoverageNote="Full logic compatibil QuickFlash Q28G: 211136 bytes cititi, 51008 bytes completati cu FF. Nu este o copie fizica integrala a cipului; regiunile necitite nu sunt verificate.";
    public static void RequireProfile(Dictionary<string,string> id) {
        if(!id.ContainsKey("ECU") || id["ECU"]!="BMS46" || !id.ContainsKey("Firmware") || id["Firmware"]!="01119700F000Q28G")
            throw new InvalidOperationException("Read Full necesita profilul verificat BMS46 Q28G.");
    }
    static void Expect(byte[] image,int offset,string hex) {
        var expected=Protocol.Hex(hex);
        if(!image.Skip(offset).Take(expected.Length).SequenceEqual(expected))
            throw new InvalidOperationException("Structura Full Q28G necunoscuta la 0x"+offset.ToString("X6")+"; salvare oprita.");
    }
    public static FullCrc[] Validate(byte[] image,Dictionary<string,string> id) {
        RequireProfile(id);
        if(image==null || image.Length!=FullPlan.ImageSize) throw new InvalidOperationException("Full incomplet: trebuie 262144 bytes.");
        PartialReader.ValidateImage(image.Skip(0x8000).Take(32768).ToArray(),id["Firmware"]);
        if(!id.ContainsKey("VIN") || Protocol.DecodeVin(image.Skip(0x3FD60).Take(13).ToArray())!=id["VIN"])
            throw new InvalidOperationException("VIN din Full nu corespunde identificarii.");
        // Pin the actual descriptor layout before using the reviewed CRC ranges.
        Expect(image,0x14200,"00 00 00 06 00 00 00 00 00 00 3F FF 00 00 3F 42 01 01 00 05 00 01 00 00 00 03 FF FF 00 01 44 50 02 01 00 05 00 01 44 D0 00 03 FF FF 00 03 75 5C 03 03 00 03 00 00 80 40 00 00 FF FF 00 00 FF F6 FF FF");
        Expect(image,0x3F42,"00 00 3F 46"); Expect(image,0x14450,"00 01 44 54"); Expect(image,0x3755C,"00 03 75 60");
        foreach(var range in FullPlan.FilledRanges) {
            var ends=range.Split('-'); int start=Convert.ToInt32(ends[0],16),end=Convert.ToInt32(ends[1],16);
            if(image.Skip(start).Take(end-start).Any(b=>b!=255)) throw new InvalidOperationException("Zona de completare Full modificata.");
        }
        var program=image.Skip(0x10000).Take(0x14454-0x10000).Concat(image.Skip(0x144D0).Take(0x37560-0x144D0)).ToArray();
        var results=new[]{Checksum("Boot",image,0x3F46,PartialReader.Crc16(image,0,0x3F46)),
            Checksum("Program",image,0x37560,PartialReader.Crc16(program,0,program.Length)),
            Checksum("Calibrare",image,0xFFFA,PartialReader.Crc16(image,0x8040,0xFFFA-0x8040))};
        foreach(var crc in results) if(!crc.Valid) throw new InvalidOperationException("CRC Full invalid: "+crc.Region+"; calculat="+crc.Calculated+" stocat="+crc.Stored+"; nu se salveaza BIN.");
        return results;
    }
    static FullCrc Checksum(string name,byte[] image,int stored,ushort calculated) {
        ushort value=(ushort)((image[stored]<<8)|image[stored+1]);
        return new FullCrc{Region=name,Stored=value.ToString("X4"),Calculated=calculated.ToString("X4"),Valid=value==calculated};
    }
    public static byte[] Acquire(IWire wire,Dictionary<string,string> id,Action<string> log,Action<FullProgress> progress,CancellationToken cancel,Action<int> retried=null,int passes=1,int gapMs=0) {
        RequireProfile(id);if(passes<1 || passes>2) throw new InvalidOperationException("Numar de citiri permis: 1 sau 2.");
        if(gapMs!=0 && gapMs!=40)throw new InvalidOperationException("Pauza Full permisa: 0 sau 40 ms.");
        var exchange=new Exchange(wire,log,cancel,true);var image=Enumerable.Repeat((byte)255,FullPlan.ImageSize).ToArray();int retries=0;
        log(CoverageNote);
        for(int pass=1;pass<=passes;pass++) {
            int bytes=0;log("FULL PASS "+pass+" START");
            for(int block=0;block<FullPlan.BlockCount;block++) {
                cancel.ThrowIfCancellationRequested();byte[] data;
                if(gapMs>0 && cancel.WaitHandle.WaitOne(gapMs))cancel.ThrowIfCancellationRequested();
                for(int attempt=0;;attempt++) {
                    try{data=exchange.ReadFullBlock(block);break;}
                    catch(ReadIntegrityException ex) {
                        if(attempt>=2 || retries>=8) throw new InvalidOperationException("Limita reluarilor Full atinsa.",ex);
                        exchange.RequireQuiet(100);retries++;if(retried!=null)retried(retries);
                        log("READ RETRY "+retries+"/8; FULL_BLOCK_"+block+"; "+ex.Message);
                    }
                }
                int address=FullPlan.Address(block);
                if(pass==1)Array.Copy(data,0,image,address,data.Length);
                else for(int i=0;i<data.Length;i++)if(image[address+i]!=data[i])
                    throw new InvalidOperationException("Cele doua citiri Full difera la 0x"+(address+i).ToString("X6")+"; nu se salveaza BIN.");
                bytes+=data.Length;progress(new FullProgress{Pass=pass,TotalPasses=passes,Bytes=bytes});
            }
            Validate(image,id);log("FULL PASS "+pass+" COMPLETE; CRC boot, program, calibrare valide");
        }
        cancel.ThrowIfCancellationRequested();return image;
    }
    public static FullResult Save(byte[] image,Dictionary<string,string> id,string directory,string transcript,CancellationToken cancel,int retries,int passes,double seconds,int gapMs=0) {
        var checks=Validate(image,id);
        if(passes<1 || passes>2)throw new InvalidOperationException("Numar de citiri invalid.");
        if(!System.Text.RegularExpressions.Regex.IsMatch(id["VIN"],@"^[A-HJ-NPR-Z0-9]{17}$"))throw new InvalidOperationException("VIN invalid.");
        cancel.ThrowIfCancellationRequested();Directory.CreateDirectory(directory);
        string stem=id["VIN"]+"_BMS46_"+DateTime.UtcNow.ToString("yyyyMMdd_HHmmss_fff")+"_"+Guid.NewGuid().ToString("N").Substring(0,8)+"_full_logical";
        string bin=Path.Combine(directory,stem+".bin"),temp=bin+".incomplete";
        var result=new FullResult{BinPath=bin,ReportPath=Path.Combine(directory,stem+".json"),Sha256=PartialReader.Hash(image),
            CalibrationSha256=PartialReader.Hash(image.Skip(0x8000).Take(32768).ToArray()),Bytes=image.Length,ReadBytesPerPass=FullPlan.TransferredBytes,
            FilledBytes=FullPlan.ImageSize-FullPlan.TransferredBytes,ReadRangesExclusive=FullPlan.ReadRanges,FilledRangesExclusive=FullPlan.FilledRanges,
            CoverageNote=CoverageNote,Checksums=checks,TwoReadsIdentical=passes==2,ReadPasses=passes,ReadRetries=retries,ReadSeconds=seconds,GapMilliseconds=gapMs,
            Source=id.ContainsKey("Source")?id["Source"]:"UNSPECIFIED",CapturedUtc=DateTime.UtcNow.ToString("o"),Identity=new Dictionary<string,string>(id),Transcript=transcript};
        using(var file=new FileStream(temp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){file.Write(image,0,image.Length);file.Flush(true);}
        cancel.ThrowIfCancellationRequested();if(PartialReader.Hash(File.ReadAllBytes(temp))!=result.Sha256)throw new IOException("Verificarea Full pe disc a esuat.");
        using(var report=new StreamWriter(new FileStream(result.ReportPath,FileMode.CreateNew,FileAccess.Write,FileShare.Read),Encoding.UTF8))report.Write(new JavaScriptSerializer().Serialize(result));
        cancel.ThrowIfCancellationRequested();File.Move(temp,bin);return result;
    }
}
}
