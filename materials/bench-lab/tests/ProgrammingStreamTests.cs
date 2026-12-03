using System;
using System.Linq;
using System.Collections.Generic;
using System.Threading;

namespace BmwLab {
public static class ProgrammingStreamTests {
    sealed class ByteStream : IProgrammingByteStream {
        internal Queue<byte> Pending=new Queue<byte>();
        internal byte[] Response;
        internal Func<byte[],byte[]> Echo=b=>b;
        internal int Writes,Chunk=64,EmptyReads;
        internal long Now;
        internal bool Written;
        public byte[] ReadAvailable(int maximum) {
            if(Written && EmptyReads>0) {EmptyReads--;return new byte[0];}
            var result=new List<byte>();
            while(result.Count<Math.Min(maximum,Chunk) && Pending.Count>0) result.Add(Pending.Dequeue());
            return result.ToArray();
        }
        public void Write(byte[] request) {
            Writes++;Written=true;
            foreach(var b in Echo(request).Concat(Response)) Pending.Enqueue(b);
        }
        internal ProgrammingStreamConversation Conversation(CancellationToken token) {
            return new ProgrammingStreamConversation(this,()=>Now,ms=>Now+=ms,token,100);
        }
    }
    public static IEnumerable<string> Run() {
        var report=new List<string>();
        Action<bool,string> check=(ok,name)=>{if(!ok) throw new Exception("FAIL: "+name);report.Add("PASS: WRITE STREAM "+name);};
        var request=Q28gProgramming.Memory(2,0x8010,Enumerable.Range(0,246).Select(n=>(byte)n).ToArray());
        var ack=Q28gProgramming.Frame(0xA0,request.Skip(3).Take(5).Concat(new byte[]{1}).ToArray());
        foreach(int chunk in new[]{1,2,7,62,64,128,255}) {
            var bytes=new ByteStream {Chunk=chunk,Response=ack,EmptyReads=7};
            var conversation=bytes.Conversation(CancellationToken.None);
            check(conversation.Exchange(request).SequenceEqual(ack) && bytes.Writes==1 && bytes.Now==7,
                "255-byte echo + reply preserved with chunk "+chunk+" and delayed bytes");
            conversation.RequireEnd();
        }
        foreach(string fault in new[]{"missing echo","wrong echo","truncated echo","truncated response","bad XOR","wrong header","trailing bytes","stale input","timeout"}) {
            var bytes=new ByteStream {Response=ack,Chunk=7};
            switch(fault) {
                case "missing echo":bytes.Echo=b=>new byte[0];break;
                case "wrong echo":bytes.Echo=b=>b.Select((v,i)=>(byte)(i==10?v^1:v)).ToArray();break;
                case "truncated echo":bytes.Echo=b=>b.Take(100).ToArray();bytes.Response=new byte[0];break;
                case "truncated response":bytes.Response=ack.Take(5).ToArray();break;
                case "bad XOR":bytes.Response=ack.ToArray();bytes.Response[9]^=1;break;
                case "wrong header":bytes.Response=ack.ToArray();bytes.Response[0]=0;break;
                case "trailing bytes":bytes.Response=ack.Concat(new byte[]{0x12}).ToArray();break;
                case "stale input":bytes.Pending.Enqueue(0x12);break;
                case "timeout":bytes.EmptyReads=1000;break;
            }
            var conversation=bytes.Conversation(CancellationToken.None);bool stopped=false;
            try {conversation.Exchange(request);}catch(InvalidOperationException){stopped=true;}catch(TimeoutException){stopped=true;}
            int count=bytes.Writes;
            check(stopped && count==(fault=="stale input"?0:1),fault+" stops without retransmission");
            bool reuseBlocked=false;
            try {conversation.Exchange(request);}catch(InvalidOperationException){reuseBlocked=true;}
            check(reuseBlocked && bytes.Writes==count,fault+" prohibits reuse after ambiguous result");
        }
        using(var cts=new CancellationTokenSource()) {
            var bytes=new ByteStream {Response=ack,EmptyReads=2};
            var conversation=new ProgrammingStreamConversation(bytes,()=>bytes.Now,ms=>{bytes.Now+=ms;cts.Cancel();},cts.Token,100);
            bool stopped=false;try {conversation.Exchange(request);}catch(OperationCanceledException){stopped=true;}
            check(stopped && bytes.Writes==1,"cancellation during RX stops without cleanup request");
        }
        return report;
    }
}
}
