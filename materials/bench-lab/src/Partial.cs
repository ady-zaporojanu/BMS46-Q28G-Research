using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Globalization;
using System.Threading;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Web.Script.Serialization;

namespace BmwLab {
public sealed class PartialProgress {
    public int Pass,Bytes,TotalPasses=1; public int Percent {get {return ((Pass-1)*32768+Bytes)*100/(32768*TotalPasses);}}
}
public sealed class PartialResult {
    public string BinPath {get;set;}
    public string ReportPath {get;set;}
    public string Sha256 {get;set;}
    public string StoredCrc {get;set;}
    public string CalculatedCrc {get;set;}
    public bool CrcValid {get;set;}
    public bool TwoReadsIdentical {get;set;}
    public int ReadPasses {get;set;}
    public double ReadSeconds {get;set;}
    public int Bytes {get;set;}
    public int BaseAddress {get;set;}
    public int ReadRetries {get;set;}
    public string Source {get;set;}
    public string CapturedUtc {get;set;}
    public Dictionary<string,string> Identity {get;set;}
    public string Transcript {get;set;}
}
public static class PartialReader {
    public static ushort Crc16(byte[] bytes,int offset,int count) {
        if(offset<0 || count<0 || offset>bytes.Length-count) throw new ArgumentOutOfRangeException();
        ushort crc=0;
        for(int i=offset;i<offset+count;i++) {
            crc^=bytes[i]; for(int bit=0;bit<8;bit++) crc=(ushort)(((crc&1)!=0)?(crc>>1)^0xA001:crc>>1);
        }
        return crc;
    }
    public static string Hash(byte[] data) {using(var sha=SHA256.Create()) return BitConverter.ToString(sha.ComputeHash(data)).Replace("-","").ToLowerInvariant();}
    public static void ValidateImage(byte[] image,string flashId) {
        if(image.Length!=32768) throw new InvalidOperationException("Partial incomplet: trebuie 32768 bytes.");
        if(Encoding.ASCII.GetString(image,16,16)!=flashId) throw new InvalidOperationException("Flash ID din partial nu corespunde identificarii ECU.");
        // The Q28G calibration CRC pointer, included in the CRC-covered region.
        if(!image.Skip(0x7FF6).Take(4).SequenceEqual(Protocol.Hex("00 00 FF FA")))
            throw new InvalidOperationException("Structura CRC partial necunoscuta; salvare oprita.");
    }
    public static byte[] Acquire(IWire wire,Dictionary<string,string> identity,Action<string> log,Action<PartialProgress> progress,CancellationToken cancel,int gapMs=0,Action<int> retried=null,int passes=1) {
        if(passes<1 || passes>2) throw new InvalidOperationException("Numar de citiri permis: 1 sau 2.");
        if(!identity.ContainsKey("ECU") || identity["ECU"]!="BMS46" || !identity.ContainsKey("Firmware") || identity["Firmware"]!="01119700F000Q28G")
            throw new InvalidOperationException("Citirea partiala necesita profilul verificat BMS46 Q28G.");
        var exchange=new Exchange(wire,log,cancel); var first=new byte[32768];
        int retries=0;
        Func<string,Func<byte[]>,byte[]> read=(name,request)=>{
            for(int attempt=0;;attempt++) {
                try{return request();}
                catch(Exception ex) {
                    // A quiet interval did not prevent a late tail in the real
                    // capture. Never create a second request after a timeout.
                    if(!(ex is ReadIntegrityException)) throw;
                    if(attempt>=2 || retries>=8) throw new InvalidOperationException("Limita reluarilor de citire atinsa; sesiune oprita. "+ex.Message,ex);
                    exchange.RequireQuiet(100); retries++;
                    log("READ RETRY "+retries+"/8; "+name+"; attempt="+(attempt+2)+"/3; "+ex.Message);
                    if(retried!=null) retried(retries);
                }
            }
        };
        for(int pass=1;pass<=passes;pass++) {
            log("PARTIAL PASS "+pass+" START; range [0x008000,0x010000)");
            for(int block=0;block<Protocol.PartialBlockCount;block++) {
                cancel.ThrowIfCancellationRequested();
                if(gapMs>0 && cancel.WaitHandle.WaitOne(gapMs)) cancel.ThrowIfCancellationRequested();
                byte[] data=read("PARTIAL_BLOCK_"+block,()=>exchange.ReadPartialBlock(block)); int offset=block*Protocol.PartialBlockSize;
                if(pass==1) Array.Copy(data,0,first,offset,data.Length);
                else for(int i=0;i<data.Length;i++) if(first[offset+i]!=data[i])
                    throw new InvalidOperationException("Cele doua citiri difera la adresa ECU 0x"+(0x8000+offset+i).ToString("X6")+"; niciun BIN validat nu a fost salvat.");
                progress(new PartialProgress{Pass=pass,TotalPasses=passes,Bytes=offset+data.Length});
            }
            ValidateImage(first,identity["Firmware"]);
            if(Crc16(first,0x40,0x7FFA-0x40)!=(ushort)((first[0x7FFA]<<8)|first[0x7FFB]))
                throw new InvalidOperationException("CRC partial invalid; citirea nu este validata si nu se salveaza BIN. Datele brute raman in log.");
            log("PARTIAL PASS "+pass+" COMPLETE");
        }
        cancel.ThrowIfCancellationRequested();
        return first;
    }
    public static PartialResult Save(byte[] image,Dictionary<string,string> identity,string directory,string transcript,CancellationToken cancel,int readRetries=0,int readPasses=1,double readSeconds=0) {
        if(readPasses<1 || readPasses>2) throw new InvalidOperationException("Numar de citiri permis: 1 sau 2.");
        ValidateImage(image,identity["Firmware"]); cancel.ThrowIfCancellationRequested();
        ushort stored=(ushort)((image[0x7FFA]<<8)|image[0x7FFB]); ushort computed=Crc16(image,0x40,0x7FFA-0x40);
        Directory.CreateDirectory(directory);
        string stem=identity["VIN"]+"_BMS46_"+DateTime.UtcNow.ToString("yyyyMMdd_HHmmss_fff")+"_"+Guid.NewGuid().ToString("N").Substring(0,8)+"_partial";
        // Identity is ECU supplied. Constrain it before constructing a filesystem path.
        if(!System.Text.RegularExpressions.Regex.IsMatch(identity["VIN"],@"^[A-HJ-NPR-Z0-9]{17}$")) throw new InvalidOperationException("VIN invalid pentru numele fisierului.");
        string bin=Path.Combine(directory,stem+".bin"),temporary=bin+".incomplete";
        var result=new PartialResult {BinPath=bin,ReportPath=Path.Combine(directory,stem+".json"),Sha256=Hash(image),StoredCrc=stored.ToString("X4"),CalculatedCrc=computed.ToString("X4"),CrcValid=stored==computed,TwoReadsIdentical=readPasses==2,ReadPasses=readPasses,ReadSeconds=readSeconds,Bytes=image.Length,BaseAddress=0x8000,Source=identity.ContainsKey("Source")?identity["Source"]:"UNSPECIFIED",CapturedUtc=DateTime.UtcNow.ToString("o"),Identity=new Dictionary<string,string>(identity),Transcript=transcript};
        result.ReadRetries=readRetries;
        using(var f=new FileStream(temporary,FileMode.CreateNew,FileAccess.Write,FileShare.None)) {f.Write(image,0,image.Length); f.Flush(true);}
        cancel.ThrowIfCancellationRequested();
        if(Hash(File.ReadAllBytes(temporary))!=result.Sha256) throw new IOException("Verificarea fisierului pe disc a esuat.");
        using(var report=new StreamWriter(new FileStream(result.ReportPath,FileMode.CreateNew,FileAccess.Write,FileShare.Read),Encoding.UTF8)) report.Write(new JavaScriptSerializer().Serialize(result));
        cancel.ThrowIfCancellationRequested(); File.Move(temporary,bin); // Never overwrite an existing file.
        return result;
    }
    public static string Compare(string own,string reference) {
        byte[] a=File.ReadAllBytes(own),b=File.ReadAllBytes(reference);
        if(a.Length!=b.Length || (a.Length!=32768 && a.Length!=262144)) throw new InvalidOperationException("Compararea necesita doua BIN-uri de aceeasi dimensiune: 32768 sau 262144 bytes.");
        int different=0,first=-1; for(int i=0;i<a.Length;i++) if(a[i]!=b[i]) {different++; if(first<0) first=i;}
        return "Fisier citit: "+own+"\r\nReferinta: "+reference+"\r\nSHA-256 citit: "+Hash(a)+"\r\nSHA-256 referinta: "+Hash(b)+"\r\n"+(different==0?"IDENTICE: "+a.Length+" / "+a.Length+" bytes.":"DIFERITE: "+different+" bytes; prima diferenta la offset 0x"+first.ToString("X4")+". Nu s-a aplicat nicio conversie de format.");
    }
}
}
