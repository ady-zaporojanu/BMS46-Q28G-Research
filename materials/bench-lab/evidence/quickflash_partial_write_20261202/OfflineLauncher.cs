using System;
using System.IO;
using System.Reflection;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
class OfflineLauncher {
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)] static extern IntPtr LoadLibraryW(string p);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode)] static extern uint GetModuleFileNameW(IntPtr m,StringBuilder p,int n);
 [STAThread] static int Main() {
  string dir=AppDomain.CurrentDomain.BaseDirectory;Directory.SetCurrentDirectory(dir);
  try {
   string dll=Path.Combine(dir,"FTD2XX.dll");
   string expected=File.ReadAllText(Path.Combine(dir,"fake-driver.sha256")).Trim();
   string hash;using(var sha=SHA256.Create())hash=BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(dll))).Replace("-","").ToLowerInvariant();
   if(hash!=expected)throw new Exception("Fake driver hash mismatch");
   IntPtr mod=LoadLibraryW(dll);if(mod==IntPtr.Zero)throw new Exception("Cannot preload fake transport");
   var path=new StringBuilder(2048);GetModuleFileNameW(mod,path,path.Capacity);
   if(!String.Equals(Path.GetFullPath(dll),path.ToString(),StringComparison.OrdinalIgnoreCase))throw new Exception("Wrong transport module");
   File.WriteAllText("isolation.txt","OFFLINE ONLY\r\nTransport="+path+"\r\nSHA256="+hash+"\r\nPID="+Process.GetCurrentProcess().Id);
   AppDomain.CurrentDomain.AssemblyResolve+=(s,e)=>{string p=Path.Combine(dir,new AssemblyName(e.Name).Name+".dll");return File.Exists(p)?Assembly.LoadFrom(p):null;};
   var entry=Assembly.LoadFrom(Path.Combine(dir,"BMS46 Quickflash.exe")).EntryPoint;
   entry.Invoke(null,entry.GetParameters().Length==0?null:new object[]{new string[0]});return 0;
  }catch(Exception e){File.WriteAllText("launcher-error.txt",e.ToString());return 1;}
 }
}
