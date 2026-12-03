using System;
using System.Linq;
using System.Threading;

namespace BmwLab {
// Nonblocking/short bounded byte IO contract; the native D2XX adapter reads
// only queued bytes and keeps the original read-only transport separate.
internal interface IProgrammingByteStream {
    byte[] ReadAvailable(int maximum);
    void Write(byte[] frame);
}
internal sealed class ProgrammingStreamConversation : IProgrammingConversation {
    readonly IProgrammingByteStream stream;
    readonly Func<long> milliseconds;
    readonly Action<int> wait;
    readonly CancellationToken cancel;
    readonly int timeout;
    bool faulted;
    internal ProgrammingStreamConversation(IProgrammingByteStream bytes,Func<long> clock,Action<int> delay,CancellationToken token,int timeoutMs=5000) {
        if(bytes==null || clock==null || delay==null || timeoutMs<1 || timeoutMs>30000) throw new ArgumentException("Invalid programming IO configuration");
        stream=bytes;milliseconds=clock;wait=delay;cancel=token;timeout=timeoutMs;
    }
    byte[] Available(int maximum) {
        var data=stream.ReadAvailable(maximum);
        if(data==null || data.Length>maximum) throw new InvalidOperationException("Programming IO violated bounded-read contract");
        return data;
    }
    byte[] Exact(int count,long deadline) {
        var result=new byte[count];int offset=0;
        while(offset<count) {
            cancel.ThrowIfCancellationRequested();
            if(milliseconds()>=deadline) throw new TimeoutException("Programming response incomplete: "+offset+"/"+count+" bytes; no retransmission");
            var chunk=Available(count-offset);
            if(chunk.Length==0) {wait(1);continue;}
            Array.Copy(chunk,0,result,offset,chunk.Length);offset+=chunk.Length;
        }
        cancel.ThrowIfCancellationRequested();
        if(milliseconds()>=deadline) throw new TimeoutException("Programming response exceeded deadline");
        return result;
    }
    public byte[] Exchange(byte[] request) {
        if(faulted) throw new InvalidOperationException("Programming stream is faulted; automatic reuse is forbidden");
        try {
            cancel.ThrowIfCancellationRequested();Q28gProgramming.Validate(request);
            if(Available(1).Length!=0) throw new InvalidOperationException("Unexpected bytes before programming request");
            long deadline=checked(milliseconds()+timeout);
            stream.Write(request.ToArray());
            // Read the complete echo before interpreting any response. Chunking
            // neither truncates a 255-byte echo nor triggers a second write.
            if(!Exact(request.Length,deadline).SequenceEqual(request)) throw new InvalidOperationException("Programming echo mismatch");
            var header=Exact(2,deadline);
            if(header[0]!=0x12 || header[1]<4) throw new InvalidOperationException("Programming response header invalid");
            var response=header.Concat(Exact(header[1]-2,deadline)).ToArray();
            Q28gProgramming.Validate(response);
            if(Available(1).Length!=0) throw new InvalidOperationException("Trailing programming response bytes");
            cancel.ThrowIfCancellationRequested();return response;
        } catch {faulted=true;throw;}
    }
    public void RequireEnd() {
        if(faulted) throw new InvalidOperationException("Programming stream faulted");
        try {
            cancel.ThrowIfCancellationRequested();
            if(Available(1).Length!=0) throw new InvalidOperationException("Unexpected bytes at programming session end");
        } catch {faulted=true;throw;}
    }
}
}
