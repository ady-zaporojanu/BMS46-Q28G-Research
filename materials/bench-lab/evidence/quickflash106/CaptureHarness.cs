using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;
using System.Runtime.InteropServices;

internal static class QuickFlashCaptureHarness
{
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern IntPtr LoadLibraryW(string path);
    private sealed class Options
    {
        public string Target = "BMS46 Quickflash.exe";
        public string ClickText = null;
        public int WaitBeforeClickMs = 2500;
        public int CaptureAfterClickMs = 7000;
        public int TotalTimeoutMs = 30000;
    }

    [STAThread]
    private static int Main(string[] args)
    {
        Options options = Parse(args);
        string targetPath = Path.GetFullPath(options.Target);
        string targetDirectory = Path.GetDirectoryName(targetPath);
        if (!File.Exists(targetPath))
        {
            Console.Error.WriteLine("Target not found: " + targetPath);
            return 2;
        }

        Directory.SetCurrentDirectory(targetDirectory);
        AppDomain.CurrentDomain.AssemblyResolve += delegate(object sender, ResolveEventArgs eventArgs)
        {
            string name = new AssemblyName(eventArgs.Name).Name + ".dll";
            string candidate = Path.Combine(targetDirectory, name);
            return File.Exists(candidate) ? Assembly.LoadFrom(candidate) : null;
        };

        string fake = Path.Combine(targetDirectory,"FTD2XX.dll");
        if(LoadLibraryW(fake)==IntPtr.Zero) throw new Exception("Fake DLL preload failed");
        Console.WriteLine("PRELOADED " + fake);
        Assembly target = Assembly.LoadFrom(targetPath);
        MethodInfo entryPoint = target.EntryPoint;
        if (entryPoint == null)
        {
            Console.Error.WriteLine("Target has no entry point.");
            return 3;
        }

        Exception workerError = null;
        Thread worker = new Thread(delegate()
        {
            try
            {
                RunCaptureWorker(options);
            }
            catch (Exception ex)
            {
                workerError = ex;
                Console.Error.WriteLine("CAPTURE_WORKER_ERROR " + ex);
            }
        });
        worker.IsBackground = true;
        worker.Name = "QuickFlash controlled capture worker";
        worker.SetApartmentState(ApartmentState.STA);
        worker.Start();

        try
        {
            ParameterInfo[] parameters = entryPoint.GetParameters();
            object[] invokeArgs = parameters.Length == 0 ? null : new object[] { new string[0] };
            entryPoint.Invoke(null, invokeArgs);
        }
        catch (TargetInvocationException ex)
        {
            Console.Error.WriteLine("TARGET_ERROR " + (ex.InnerException ?? ex));
            return 4;
        }

        if (workerError != null) return 5;
        return 0;
    }

    private static void RunCaptureWorker(Options options)
    {
        Stopwatch timeout = Stopwatch.StartNew();
        Form form = null;
        while (timeout.ElapsedMilliseconds < options.TotalTimeoutMs)
        {
            try
            {
                if (Application.OpenForms.Count > 0)
                {
                    form = Application.OpenForms.Cast<Form>().FirstOrDefault(f => !f.IsDisposed);
                    if (form != null) break;
                }
            }
            catch (InvalidOperationException)
            {
                // OpenForms can change while the UI thread creates the form.
            }
            Thread.Sleep(100);
        }
        if (form == null) throw new TimeoutException("QuickFlash form did not appear.");

        form.BeginInvoke((Action)delegate
        {
            Console.WriteLine("FORM name={0} text={1} type={2}", form.Name, form.Text, form.GetType().FullName);
            foreach (Control control in Descendants(form))
            {
                if (control is Button || control is CheckBox || control is RadioButton || control is TabPage)
                {
                    Console.WriteLine("CONTROL type={0} name={1} text={2} enabled={3} visible={4}",
                        control.GetType().Name, control.Name, control.Text, control.Enabled, control.Visible);
                }
            }
        });

        if (options.ClickText == null)
        {
            Thread.Sleep(options.CaptureAfterClickMs);
            CloseForm(form);
            return;
        }

        Thread.Sleep(options.WaitBeforeClickMs);
        bool clicked = false;
        form.Invoke((Action)delegate
        {
            foreach(ProcessModule m in Process.GetCurrentProcess().Modules) if(m.ModuleName.Equals("ftd2xx.dll",StringComparison.OrdinalIgnoreCase)) Console.WriteLine("TRANSPORT_MODULE "+m.FileName);
            Button button = Descendants(form)
                .OfType<Button>()
                .FirstOrDefault(b => string.Equals(b.Text.Trim(), options.ClickText, StringComparison.OrdinalIgnoreCase));
            if (button == null)
            {
                Console.Error.WriteLine("BUTTON_NOT_FOUND text=" + options.ClickText);
                return;
            }
            Console.WriteLine("CLICK text={0} name={1} enabled={2}", button.Text, button.Name, button.Enabled);
            if (!button.Enabled)
            {
                Console.Error.WriteLine("BUTTON_DISABLED text=" + options.ClickText);
                return;
            }
            button.PerformClick();
            clicked = true;
        });

        Thread.Sleep(options.CaptureAfterClickMs);
        Console.WriteLine("CAPTURE_DONE clicked=" + clicked);
        CloseForm(form);
    }

    private static void CloseForm(Form form)
    {
        if (form == null || form.IsDisposed) return;
        try
        {
            form.BeginInvoke((Action)delegate { if (!form.IsDisposed) form.Close(); });
        }
        catch (InvalidOperationException) { }
    }

    private static IEnumerable<Control> Descendants(Control root)
    {
        foreach (Control child in root.Controls)
        {
            yield return child;
            foreach (Control nested in Descendants(child)) yield return nested;
        }
    }

    private static Options Parse(string[] args)
    {
        Options options = new Options();
        for (int i = 0; i < args.Length; ++i)
        {
            switch (args[i])
            {
                case "--target": options.Target = args[++i]; break;
                case "--click": options.ClickText = args[++i]; break;
                case "--before-ms": options.WaitBeforeClickMs = int.Parse(args[++i]); break;
                case "--after-ms": options.CaptureAfterClickMs = int.Parse(args[++i]); break;
                case "--timeout-ms": options.TotalTimeoutMs = int.Parse(args[++i]); break;
                default: throw new ArgumentException("Unknown argument: " + args[i]);
            }
        }
        return options;
    }
}

