using System;
using System.IO;
using System.Runtime.ExceptionServices;

// Diagnostic observer only. Does not handle exceptions or change application behavior.
public sealed class ExceptionObserver : AppDomainManager
{
    [ThreadStatic] private static bool logging;
    private static readonly object Sync = new object();
    public override void InitializeNewDomain(AppDomainSetup setup)
    {
        AppDomain.CurrentDomain.FirstChanceException += Observe;
        File.AppendAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,
            "managed-exceptions.log"), DateTime.Now.ToString("O") + " OBSERVER_READY\r\n");
    }
    private static void Observe(object sender, FirstChanceExceptionEventArgs args)
    {
        if (logging) return;
        logging = true;
        try {
            lock (Sync) {
                File.AppendAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,
                    "managed-exceptions.log"), DateTime.Now.ToString("O") + " TID=" +
                    System.Threading.Thread.CurrentThread.ManagedThreadId + " " +
                    args.Exception.ToString() + "\r\nCURRENT_STACK\r\n" +
                    new System.Diagnostics.StackTrace(true).ToString() + "\r\n---\r\n");
                if (args.Exception is ArgumentOutOfRangeException) {
                    foreach (var frame in new System.Diagnostics.StackTrace().GetFrames()) {
                        var method = frame.GetMethod();
                        if (method == null || method.Module.Assembly == typeof(string).Assembly ||
                            method.Module.Assembly == typeof(ExceptionObserver).Assembly ||
                            method.Module.Assembly.GetName().Name == "System.Windows.Forms") continue;
                        var body = method.GetMethodBody();
                        if (body == null) continue;
                        var bytes = body.GetILAsByteArray();
                        var lines = new System.Text.StringBuilder();
                        lines.AppendLine("METHOD " + method.MetadataToken.ToString("X8") + " OFFSET " + frame.GetILOffset());
                        var pointer=method.MethodHandle.GetFunctionPointer();
                        var native=new byte[1024];
                        System.Runtime.InteropServices.Marshal.Copy(pointer,native,0,native.Length);
                        var prefix=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"exception-method-"+method.MetadataToken.ToString("X8"));
                        File.WriteAllBytes(prefix+".native.bin",native);
                        lines.AppendLine("NATIVE "+pointer.ToInt64().ToString("X")+" OFFSET "+frame.GetNativeOffset());
                        lines.AppendLine(BitConverter.ToString(bytes));
                        for (int i=0;i+4<bytes.Length;i++) {
                            if (bytes[i]!=0x28 && bytes[i]!=0x6f && bytes[i]!=0x72 && bytes[i]!=0x7b && bytes[i]!=0x7e) continue;
                            try { int token=BitConverter.ToInt32(bytes,i+1);
                                string resolved=bytes[i]==0x72 ? method.Module.ResolveString(token) : method.Module.ResolveMember(token).ToString();
                                lines.AppendLine(i.ToString("X4")+" "+token.ToString("X8")+" "+resolved);
                            } catch { }
                        }
                        File.WriteAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"exception-method-"+method.MetadataToken.ToString("X8")+".txt"), lines.ToString());
                    }
                }
            }
        } catch { /* Logging must never suppress or replace the observed exception. */ }
        finally { logging = false; }
    }
}
