using System;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
class CaptureWindow {
 [StructLayout(LayoutKind.Sequential)] struct Rect {public int L,T,R,B;}
 [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h,out Rect r);
 [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr h,IntPtr dc,uint flags);
 static void Main(string[] args) {
  var p=Process.GetProcessById(int.Parse(args[0]));
  if(!p.MainModule.FileName.Equals(@"D:\BMW Lab\BMW Lab Identifier.exe",StringComparison.OrdinalIgnoreCase))throw new Exception("Wrong target");
  Rect r;var h=p.MainWindowHandle;if(h==IntPtr.Zero || !GetWindowRect(h,out r))throw new Exception("Window unavailable");
  using(var bitmap=new Bitmap(r.R-r.L,r.B-r.T)) {
   using(var g=Graphics.FromImage(bitmap)){var dc=g.GetHdc();try{if(!PrintWindow(h,dc,2))throw new Exception("Capture failed");}finally{g.ReleaseHdc(dc);}}
   bitmap.Save(args[1],ImageFormat.Png);
  }
 }
}
