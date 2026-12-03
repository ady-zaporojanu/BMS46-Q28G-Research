using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Collections.Generic;
using System.Web.Script.Serialization;

namespace BmwLab {
// Protocol shared by offline tests and the tightly scoped unchanged bench trial.
// Transcript agreement alone is never reported as hardware qualification.
internal interface IProgrammingConversation {
    byte[] Exchange(byte[] request);
    void RequireEnd();
}

public sealed class Q28gWriteImage {
    public const string FlashId="01119700F000Q28G";
    readonly byte[] partial;
    public string InputHash {get; private set;}
    public string CalibrationHash {get; private set;}
    public int InputBytes {get; private set;}
    public byte[] Partial {get {return partial.ToArray();}}
    public Q28gWriteImage(byte[] input) {
        if(input==null || (input.Length!=32768 && input.Length!=262144))
            throw new InvalidOperationException("Se accepta partial QuickFlash 32 KiB sau imagine logica 256 KiB, cu baza calibrarii 0x8000.");
        InputBytes=input.Length; InputHash=PartialReader.Hash(input);
        partial=input.Length==32768?input.ToArray():input.Skip(0x8000).Take(32768).ToArray();
        PartialReader.ValidateImage(partial,FlashId);
        for(int p=0x10;p<=0x30;p+=0x10)
            if(Encoding.ASCII.GetString(partial,p,16)!=FlashId) throw new InvalidOperationException("Identificatori Q28G inconsistenti.");
        if(!partial.Skip(0x7FFC).SequenceEqual(Protocol.Hex("00 55 FF AA")))
            throw new InvalidOperationException("Marcaj final Q28G necunoscut.");
        if(PartialReader.Crc16(partial,0x40,0x7FFA-0x40)!=((partial[0x7FFA]<<8)|partial[0x7FFB]))
            throw new InvalidOperationException("CRC calibrare invalid. Nicio corectie automata.");
        if(!partial.Take(16).All(b=>b==255) &&
           !(partial.Take(4).SequenceEqual(Protocol.Hex("AA 55 AA 55")) && partial.Skip(4).Take(12).All(b=>b==255)))
            throw new InvalidOperationException("Antet partial nerecunoscut; formatul Galletto deplasat nu este acceptat.");
        CalibrationHash=PartialReader.Hash(partial.Skip(16).ToArray());
    }
    internal IEnumerable<byte[]> Transfers() {
        yield return Q28gProgramming.Memory(2,0x8010,Enumerable.Repeat((byte)255,96).ToArray());
        for(int offset=16;offset<partial.Length;offset+=246)
            yield return Q28gProgramming.Memory(2,0x8000+offset,partial.Skip(offset).Take(246).ToArray());
    }
}

internal static class Q28gProgramming {
    internal static void Validate(byte[] frame) {
        if(frame==null || frame.Length<4 || frame.Length>255 || frame[0]!=0x12 || frame[1]!=frame.Length || Protocol.Xor(frame)!=0)
            throw new InvalidOperationException("Cadru DS2 invalid (lungime/adresa/XOR).");
    }
    internal static byte[] Frame(byte command,params byte[] payload) {
        if(payload==null || payload.Length>251) throw new InvalidOperationException("Cadru DS2 prea mare.");
        return Protocol.Frame(command,payload);
    }
    internal static byte[] Memory(byte mode,int address,byte[] data) {
        if(data==null || data.Length>246 || address<0 || address>0xFFFFFF)
            throw new InvalidOperationException("Transfer in afara limitelor.");
        if(mode==2 && (data.Length==0 || address<0x8010 || address>0x10000-data.Length))
            throw new InvalidOperationException("Scriere in afara calibrarii Q28G.");
        if(mode!=2 && !(data.Length==0 && ((mode==6 && address==0x8010) ||
            (mode==15 && (address==0x8010 || address==0 || address==0x3FD60)))))
            throw new InvalidOperationException("Subcomanda/adresa neverificata.");
        return Frame(7,new byte[]{mode,(byte)(address>>16),(byte)(address>>8),(byte)address,(byte)data.Length}.Concat(data).ToArray());
    }
    // Q28G 0x12DC2..0x12EBA: four bytes derived from the returned IDENT frame,
    // not a saved key. Header and checksum participate in modulo-46 indexing.
    internal static byte[] Authentication(byte nonce,byte[] ident) {
        Validate(ident);
        if(ident.Length!=46 || ident[2]!=0xA0) throw new InvalidOperationException("IDENT incompatibil cu pregatirea Q28G.");
        var value=new byte[4];
        for(int i=0;i<4;i++) value[i]=(byte)((ident[(nonce+i)%46]+ident[18+i]+ident[41+i])&255);
        return Frame(0x90,value);
    }
}

public sealed class WriteSimulationResult {
    public bool OfflineOnly=true;
    public bool LiveWriteValidated=false;
    public bool TranscriptMatched;
    public bool SequenceCompleted;
    public bool DestructivePhaseEntered;
    public bool NeedsRecoveryAssessment;
    public string State="NotStarted",Error,InputSha256,CalibrationSha256,CaptureSha256,Mode;
    public int Requests,CalibrationBytesAcknowledged,CalibrationBlocksAcknowledged;
    public List<string> Journal=new List<string>();
}

public sealed class Q28gReadbackComparison {
    public bool OfflineFileComparison=true;
    public bool CalibrationMatches;
    public bool UntransmittedHeaderMatches;
    public bool LiveResetObservedByThisTool=false;
    public string IntendedSha256,ReadbackSha256,CalibrationSha256;
    public int FirstDifferentEcuAddress=-1;
}

internal sealed class Q28gPartialWriteSession {
    readonly IProgrammingConversation conversation;
    readonly CancellationToken cancel;
    readonly bool live;
    readonly Action<string> observer;
    internal readonly WriteSimulationResult Result=new WriteSimulationResult();
    bool started;
    internal Q28gPartialWriteSession(IProgrammingConversation c,CancellationToken token,bool hardware=false,Action<string> logger=null) {
        conversation=c;cancel=token;live=hardware;observer=logger??(s=>{});Result.OfflineOnly=!hardware;
    }
    void State(string state) {Result.State=state;Result.Journal.Add(state);observer("STATE "+state);}
    byte[] Query(byte[] request) {
        cancel.ThrowIfCancellationRequested();
        Q28gProgramming.Validate(request); Result.Requests++;
        var response=conversation.Exchange(request); Q28gProgramming.Validate(response);
        cancel.ThrowIfCancellationRequested(); return response;
    }
    void Exact(byte[] request,byte[] expected) {
        if(!Query(request).SequenceEqual(expected)) throw new InvalidOperationException("Confirmare ECU neasteptata pentru "+Protocol.Dump(request.Take(8).ToArray()));
    }
    void Metadata() {Protocol.ValidateMetadata(Protocol.Payload(Query(Protocol.Request("METADATA")),72));}
    void Memory(byte mode,int address,byte[] data) {
        var request=Q28gProgramming.Memory(mode,address,data);
        Exact(request,Q28gProgramming.Frame(0xA0,request.Skip(3).Take(5).Concat(new byte[]{1}).ToArray()));
    }
    void ProbeEnvironment() {
        // FF is accepted only for this exact probe in these captured sessions.
        Exact(Q28gProgramming.Frame(0xA2),Q28gProgramming.Frame(0xFF));
        Exact(Protocol.Hex("12 09 06 00 00 20 01 0C 30"),Protocol.Hex("12 10 A0 51 11 42 00 38 24 3C 00 00 3F E6 20 79"));
        Metadata();
    }
    internal WriteSimulationResult Run(Q28gWriteImage image,string expectedVin,bool fast,byte nonce,byte finishNonce) {
        if(started) throw new InvalidOperationException("Sesiunea nu poate fi reluata; creati o verificare noua.");
        started=true;
        try {
            if(image==null || !System.Text.RegularExpressions.Regex.IsMatch(expectedVin??"",@"^[A-HJ-NPR-Z0-9]{17}$"))
                throw new InvalidOperationException("Imagine sau VIN lipsa.");
            Result.InputSha256=image.InputHash;Result.CalibrationSha256=image.CalibrationHash;Result.Mode=fast?"Fast capture":"Standard capture";
            State("Identify");
            var before=Query(Protocol.Request("IDENT")); Protocol.Payload(before,42);
            if(Encoding.ASCII.GetString(before,3,7)!="1430940") throw new InvalidOperationException("Identificator hardware diferit de profilul capturat.");
            Metadata();
            if(Protocol.DecodeVin(Protocol.Payload(Query(Protocol.Request("VIN")),13))!=expectedVin)
                throw new InvalidOperationException("VIN diferit de sesiunea asteptata.");
            State("Prepare"); ProbeEnvironment();
            var ident=Query(Q28gProgramming.Frame(0x90,0x42,0x4D,0x57,nonce));
            if(!ident.SequenceEqual(before)) throw new InvalidOperationException("IDENT s-a schimbat inainte de pregatire.");
            Exact(Q28gProgramming.Authentication(nonce,ident),Q28gProgramming.Frame(0xA0,0));
            Memory(15,0x8010,new byte[0]);Memory(15,0x8010,new byte[0]);
            cancel.ThrowIfCancellationRequested();
            State("EraseRequested");Result.DestructivePhaseEntered=true;
            Memory(6,0x8010,new byte[0]);
            Exact(Q28gProgramming.Frame(0x9F),Q28gProgramming.Frame(0xFF));
            var erased=Query(Protocol.Request("IDENT"));Protocol.Payload(erased,42);
            var expectedErased=before.ToArray();
            for(int i=12;i<18;i++) expectedErased[i]=255;
            expectedErased[expectedErased.Length-1]=Protocol.Xor(expectedErased.Take(expectedErased.Length-1));
            if(!erased.SequenceEqual(expectedErased)) throw new InvalidOperationException("Identificare dupa stergere neasteptata.");
            Metadata();
            if(fast) Exact(Q28gProgramming.Frame(0x91,1,0xE8,0x48,3),Q28gProgramming.Frame(0xA0));
            State("Transfer");
            int transfer=0;
            foreach(var frame in image.Transfers()) {
                Exact(frame,Q28gProgramming.Frame(0xA0,frame.Skip(3).Take(5).Concat(new byte[]{1}).ToArray()));
                if(transfer++>0) {Result.CalibrationBytesAcknowledged+=frame[7];Result.CalibrationBlocksAcknowledged++;
                    if(Result.CalibrationBlocksAcknowledged%16==0 || Result.CalibrationBytesAcknowledged==32752) observer("PROGRESS "+Result.CalibrationBytesAcknowledged+"/32752 bytes acknowledged");}
            }
            State("Finalize");Memory(15,0,new byte[0]);Memory(15,0,new byte[0]);
            bool done=false;
            // Only 0A accepts A1 as a pending result. Bound repeated polls;
            // never retry an erase or data transfer after an ambiguous response.
            for(int poll=0;poll<20;poll++) {
                var response=Query(Q28gProgramming.Frame(0x0A));
                if(response.SequenceEqual(Q28gProgramming.Frame(0xA0,0))) {done=true;break;}
                if(!response.SequenceEqual(Q28gProgramming.Frame(0xA1))) throw new InvalidOperationException("Finalizare respinsa.");
            }
            if(!done) throw new TimeoutException("Limita de verificari a finalizarii a fost atinsa.");
            ProbeEnvironment();
            Exact(Q28gProgramming.Frame(0x90,0x42,0x4D,0x57,finishNonce),Q28gProgramming.Frame(0xA0,0));
            Metadata();Memory(15,0x3FD60,new byte[0]);
            if(fast) Exact(Q28gProgramming.Frame(0x91,0,0x25,0x80,3),Q28gProgramming.Frame(0xA0));
            conversation.RequireEnd();
            Result.SequenceCompleted=true;Result.TranscriptMatched=!live;
            State(live?"AwaitingPowerCycleAndReadback":"OfflineSequenceComplete_LiveResetAndReadbackNotPerformed");
        } catch(Exception ex) {
            Result.Error=ex.GetType().Name+": "+ex.Message;
            Result.NeedsRecoveryAssessment=Result.DestructivePhaseEntered;
            State(Result.DestructivePhaseEntered?"Stopped_ProgrammingOutcomeUnknown":"Stopped_BeforeErase");
        }
        return Result;
    }
}

public sealed class ProgrammingFixtureExchange {
    public string Tx {get;set;} public string Echo {get;set;} public string Response {get;set;}
}
public sealed class ProgrammingFixture {
    public string CaptureSha256 {get;set;} public string SourceSha256 {get;set;} public string ExpectedVin {get;set;}
    public bool Fast {get;set;} public byte Nonce {get;set;} public byte FinishNonce {get;set;}
    public List<ProgrammingFixtureExchange> Exchanges {get;set;}
}
internal sealed class CaptureProgrammingReplay : IProgrammingConversation {
    readonly ProgrammingFixture fixture;int next;
    internal int Consumed {get {return next;}}
    internal CaptureProgrammingReplay(ProgrammingFixture f) {fixture=f;}
    public byte[] Exchange(byte[] request) {
        if(next>=fixture.Exchanges.Count) throw new InvalidOperationException("Cerere dupa sfarsitul capturii.");
        var row=fixture.Exchanges[next++];
        if(!Protocol.Hex(row.Tx).SequenceEqual(request)) throw new InvalidOperationException("TX difera de captura la pasul "+next);
        if(!Protocol.Hex(row.Echo).SequenceEqual(request)) throw new InvalidOperationException("Ecou lipsa sau diferit la pasul "+next);
        return Protocol.Hex(row.Response);
    }
    public void RequireEnd() {if(next!=fixture.Exchanges.Count) throw new InvalidOperationException("Au ramas schimburi de mesaje neverificate.");}
}
public static class PartialWriteSimulation {
    public static Q28gReadbackComparison CompareReadback(byte[] intended,byte[] readback) {
        var source=new Q28gWriteImage(intended);var actual=new Q28gWriteImage(readback);
        var a=source.Partial;var b=actual.Partial;
        var result=new Q28gReadbackComparison {
            IntendedSha256=source.InputHash,ReadbackSha256=actual.InputHash,
            CalibrationSha256=actual.CalibrationHash,
            UntransmittedHeaderMatches=a.Take(16).SequenceEqual(b.Take(16)),
            CalibrationMatches=source.CalibrationHash==actual.CalibrationHash};
        for(int i=16;i<a.Length;i++) if(a[i]!=b[i]) {result.FirstDifferentEcuAddress=0x8000+i;break;}
        return result;
    }
    public static WriteSimulationResult Run(byte[] input,ProgrammingFixture fixture,CancellationToken cancel) {
        if(fixture==null || fixture.Exchanges==null || fixture.Exchanges.Count<1 || fixture.Exchanges.Count>2048)
            throw new InvalidOperationException("Captura de verificare invalida.");
        var image=new Q28gWriteImage(input);
        // This is a capture regression test, not permission to transmit this BIN.
        var replay=new CaptureProgrammingReplay(fixture);
        var result=new Q28gPartialWriteSession(replay,cancel).Run(image,fixture.ExpectedVin,fixture.Fast,fixture.Nonce,fixture.FinishNonce);
        result.CaptureSha256=fixture.CaptureSha256;return result;
    }
    public static int RunFile(string binPath,string fixturePath,string reportPath) {
        if(File.Exists(reportPath)) throw new IOException("Raportul exista deja; alegeti un nume nou.");
        var serializer=new JavaScriptSerializer {MaxJsonLength=4*1024*1024};
        var fixture=serializer.Deserialize<ProgrammingFixture>(File.ReadAllText(fixturePath));
        var result=Run(File.ReadAllBytes(binPath),fixture,CancellationToken.None);
        using(var writer=new StreamWriter(new FileStream(reportPath,FileMode.CreateNew,FileAccess.Write,FileShare.Read),Encoding.UTF8))
            writer.Write(serializer.Serialize(result));
        return result.TranscriptMatched?0:1;
    }
}
}
