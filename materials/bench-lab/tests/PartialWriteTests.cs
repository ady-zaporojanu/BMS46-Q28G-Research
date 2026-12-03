using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Threading;
using System.Web.Script.Serialization;

namespace BmwLab {
public static class PartialWriteTests {
    static List<string> report;
    static void Check(bool ok,string name) {if(!ok) throw new Exception("FAIL: "+name);report.Add("PASS: WRITE OFFLINE "+name);}
    static void Reject(Action action,string name) {
        bool rejected=false;try {action();}catch(InvalidOperationException){rejected=true;}
        Check(rejected,name);
    }
    sealed class FaultConversation : IProgrammingConversation {
        readonly IProgrammingConversation inner;
        internal int Calls;
        internal int FaultAt=-1;
        internal string Fault;
        internal CancellationTokenSource Cancel;
        internal FaultConversation(IProgrammingConversation conversation) {inner=conversation;}
        public byte[] Exchange(byte[] tx) {
            int current=Calls++;
            if(current==FaultAt && Fault=="timeout") throw new TimeoutException("Injected missing response");
            var rx=inner.Exchange(tx);
            if(current!=FaultAt) return rx;
            switch(Fault) {
                case "xor":rx[rx.Length-1]^=1;return rx;
                case "negative":return Q28gProgramming.Frame(0xA2);
                case "truncate":return rx.Take(rx.Length-1).ToArray();
                case "address":rx[6]^=1;rx[rx.Length-1]=Protocol.Xor(rx.Take(rx.Length-1));return rx;
                case "cancel":Cancel.Cancel();return rx;
                default:throw new Exception("Unknown injected fault");
            }
        }
        public void RequireEnd() {inner.RequireEnd();}
    }
    static ProgrammingFixture Load(string mode) {
        return new JavaScriptSerializer {MaxJsonLength=4*1024*1024}.Deserialize<ProgrammingFixture>(
            File.ReadAllText(Path.Combine(Program.Root,"tests","fixtures","partial_write",mode+".json")));
    }
    public static IEnumerable<string> Run() {
        report=new List<string>();
        byte[] source=File.ReadAllBytes(Path.Combine(Program.Root,"tests","fixtures","partial_write","reference_partial.bin"));
        var image=new Q28gWriteImage(source);
        var transfers=image.Transfers().ToArray();
        Check(transfers.Length==135 && transfers[0][7]==96 && transfers.Last()[7]==34,"prefill + 134 bounded data blocks");
        Check(transfers.Skip(1).Sum(f=>(int)f[7])==32752,"32752 calibration bytes; excludes first 16");
        Check(transfers.Skip(1).Take(133).All(f=>f.Length==255 && f[7]==246),"133 full DS2 blocks");
        foreach(var frame in transfers) Q28gProgramming.Validate(frame);
        Check(true,"every generated block has valid length and XOR");
        byte[] full=Enumerable.Repeat((byte)255,262144).ToArray(); Array.Copy(source,0,full,0x8000,source.Length);
        Check(new Q28gWriteImage(full).CalibrationHash==image.CalibrationHash,"full logical input extracts exactly 0x8000..0xFFFF");
        var changed=source.ToArray();changed[0x100]^=1;
        Reject(()=>new Q28gWriteImage(changed),"changed calibration with stale CRC rejected");
        changed=source.ToArray();changed[0x10]^=1;Reject(()=>new Q28gWriteImage(changed),"wrong firmware rejected");
        changed=source.ToArray();changed[0x7FFC]^=1;Reject(()=>new Q28gWriteImage(changed),"wrong trailer rejected");
        changed=source.ToArray();changed[8]=0;Reject(()=>new Q28gWriteImage(changed),"unknown header rejected");
        changed=source.Skip(16).Concat(new byte[16]).ToArray();Reject(()=>new Q28gWriteImage(changed),"shifted Galletto layout rejected");
        Reject(()=>new Q28gWriteImage(new byte[32767]),"truncated input rejected");
        var marked=source.ToArray();Array.Copy(Protocol.Hex("AA 55 AA 55"),marked,4);
        Check(new Q28gWriteImage(marked).CalibrationHash==image.CalibrationHash,"observed post-reset header preserves payload");
        byte[] actualReadback=File.ReadAllBytes(Path.Combine(Program.Root,"tests","fixtures","partial_write","post_reset_partial.bin"));
        Check(PartialReader.Hash(actualReadback)=="cf291dd1b497fdc55fbe165327680d34d75debf86134242e7d98b354c504885f","post-reset fixture provenance");
        var compared=PartialWriteSimulation.CompareReadback(source,actualReadback);
        Check(compared.CalibrationMatches && !compared.UntransmittedHeaderMatches && compared.FirstDifferentEcuAddress==-1 && !compared.LiveResetObservedByThisTool,
            "actual QuickFlash post-reset readback matches calibration; header difference reported separately");
        changed=actualReadback.ToArray();changed[0x100]^=1;
        ushort newCrc=PartialReader.Crc16(changed,0x40,0x7FFA-0x40);changed[0x7FFA]=(byte)(newCrc>>8);changed[0x7FFB]=(byte)newCrc;
        compared=PartialWriteSimulation.CompareReadback(source,changed);
        Check(!compared.CalibrationMatches && compared.FirstDifferentEcuAddress==0x8100,"valid CRC alone cannot prove intended bytes were written");
        var snapshot=image.Partial;snapshot[16]^=1;
        Check(image.CalibrationHash==PartialReader.Hash(image.Partial.Skip(16).ToArray()),"caller cannot mutate validated image");
        Reject(()=>Q28gProgramming.Memory(2,0x8000,new byte[16]),"header write rejected");
        Reject(()=>Q28gProgramming.Memory(2,0xFFF0,new byte[17]),"calibration boundary crossing rejected");
        Reject(()=>Q28gProgramming.Memory(2,0x8010,new byte[247]),"oversized block rejected");
        Reject(()=>Q28gProgramming.Memory(6,0x10000,new byte[0]),"code erase rejected");
        Reject(()=>Q28gProgramming.Memory(3,0x8010,new byte[0]),"unobserved mode rejected");
        Reject(()=>Q28gProgramming.Frame(7,new byte[252]),"DS2 length overflow rejected");
        Reject(()=>Protocol.Guard(transfers[0]),"read-only transport continues to reject programming frames");
        var nativeFixture=Load("native-standard");
        var nativeRegression=PartialWriteSimulation.Run(source,nativeFixture,CancellationToken.None);
        Check(nativeRegression.SequenceCompleted && nativeRegression.TranscriptMatched && nativeRegression.Requests==159,
            "independent first native bench capture reproduced including fresh nonce and two finalization polls");
        Check(nativeFixture.CaptureSha256=="7a95e0991bb8bc6d5b88633faffcad67bc1ec1f6d6fafba7a5364786c2eba825",
            "native regression fixture provenance");
        foreach(string mode in new[]{"standard","fast"}) {
            var fixture=Load(mode);
            Check(fixture.SourceSha256==PartialReader.Hash(source),mode+" source hash matches captured input");
            var result=PartialWriteSimulation.Run(source,fixture,CancellationToken.None);
            Check(result.TranscriptMatched && result.CalibrationBytesAcknowledged==32752 && result.CalibrationBlocksAcknowledged==134,
                mode+" complete request-by-request agreement with independent USB capture");
            Check(result.OfflineOnly && !result.LiveWriteValidated && !result.NeedsRecoveryAssessment,
                mode+" offline completion never claims live validation");
            Check(result.Requests==fixture.Exchanges.Count,mode+" all exchanges consumed exactly once");
            Check(PartialWriteSimulation.Run(full,fixture,CancellationToken.None).TranscriptMatched,mode+" full/partial produce same protocol");
            Check(PartialWriteSimulation.Run(marked,fixture,CancellationToken.None).TranscriptMatched,mode+" post-reset header not transmitted");
            int erase=fixture.Exchanges.FindIndex(e=>Protocol.Hex(e.Tx).Take(4).SequenceEqual(Protocol.Hex("12 09 07 06")));
            // An ambiguous result at ANY protocol boundary must stop, without
            // another erase, block retry, finalizer, or automatic reconnect.
            for(int step=0;step<fixture.Exchanges.Count;step++) {
                var failing=new FaultConversation(new CaptureProgrammingReplay(fixture)){FaultAt=step,Fault="timeout"};
                var session=new Q28gPartialWriteSession(failing,CancellationToken.None);
                var failed=session.Run(image,fixture.ExpectedVin,fixture.Fast,fixture.Nonce,fixture.FinishNonce);
                Check(!failed.TranscriptMatched && failing.Calls==step+1 && failed.NeedsRecoveryAssessment==(step>=erase),
                    mode+" timeout at step "+step+" stops without retransmission");
            }
            int[] blocks=fixture.Exchanges.Select((e,i)=>new {e,i})
                .Where(x=>Protocol.Hex(x.e.Tx).Skip(2).Take(2).SequenceEqual(new byte[]{7,2})).Select(x=>x.i).ToArray();
            foreach(int step in blocks) foreach(string fault in new[]{"xor","negative","truncate","address"}) {
                var failing=new FaultConversation(new CaptureProgrammingReplay(fixture)){FaultAt=step,Fault=fault};
                var failed=new Q28gPartialWriteSession(failing,CancellationToken.None).Run(image,fixture.ExpectedVin,fixture.Fast,fixture.Nonce,fixture.FinishNonce);
                Check(!failed.TranscriptMatched && failed.NeedsRecoveryAssessment && failing.Calls==step+1,
                    mode+" "+fault+" at data step "+step+" stops immediately");
            }
            var badEcho=Load(mode);badEcho.Exchanges[blocks[0]].Echo="";
            var echoResult=PartialWriteSimulation.Run(source,badEcho,CancellationToken.None);
            Check(!echoResult.TranscriptMatched && echoResult.Requests==blocks[0]+1,mode+" missing echo stops transfer");
            var vinFixture=Load(mode);vinFixture.ExpectedVin="WBA00000000000003";
            var wrongVin=PartialWriteSimulation.Run(source,vinFixture,CancellationToken.None);
            Check(!wrongVin.TranscriptMatched && !wrongVin.DestructivePhaseEntered && wrongVin.Requests==3,mode+" VIN mismatch before erase");
            var busy=Load(mode);int finalizer=busy.Exchanges.FindIndex(e=>e.Tx=="12 04 0a 1c");
            for(int i=0;i<20;i++) busy.Exchanges.Insert(finalizer,new ProgrammingFixtureExchange {
                Tx="12 04 0a 1c",Echo="12 04 0a 1c",Response="12 04 a1 b7"});
            var pending=PartialWriteSimulation.Run(source,busy,CancellationToken.None);
            Check(!pending.TranscriptMatched && pending.Requests==finalizer+20 && pending.Error.StartsWith("TimeoutException"),mode+" busy finalization is bounded");
            foreach(int step in new[]{0,erase-1,erase,blocks.Last()}) {
                using(var cts=new CancellationTokenSource()) {
                    var transport=new FaultConversation(new CaptureProgrammingReplay(fixture)){FaultAt=step,Fault="cancel",Cancel=cts};
                    var canceled=new Q28gPartialWriteSession(transport,cts.Token).Run(image,fixture.ExpectedVin,fixture.Fast,fixture.Nonce,fixture.FinishNonce);
                    Check(!canceled.TranscriptMatched && transport.Calls==step+1 && canceled.NeedsRecoveryAssessment==(step>=erase),
                        mode+" cancellation at "+step+" never emits cleanup writes");
                }
            }
            using(var cts=new CancellationTokenSource()) {
                cts.Cancel();var transport=new FaultConversation(new CaptureProgrammingReplay(fixture));
                var session=new Q28gPartialWriteSession(transport,cts.Token);
                Check(!session.Run(image,fixture.ExpectedVin,fixture.Fast,fixture.Nonce,fixture.FinishNonce).TranscriptMatched && transport.Calls==0,
                    mode+" pre-cancelled run emits no requests");
                Reject(()=>session.Run(image,fixture.ExpectedVin,fixture.Fast,fixture.Nonce,fixture.FinishNonce),mode+" stopped session cannot resume");
            }
        }
        return report;
    }
}
}
