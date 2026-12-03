using System;
using System.IO;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text;
class PortOwners {
 [DllImport("ntdll.dll")] static extern int NtQuerySystemInformation(int kind,IntPtr data,int size,out int needed);
 [DllImport("ntdll.dll")] static extern int NtQueryObject(IntPtr h,int kind,IntPtr data,int size,out int needed);
 [DllImport("kernel32.dll")] static extern IntPtr OpenProcess(uint access,bool inherit,int pid);
 [DllImport("kernel32.dll")] static extern bool DuplicateHandle(IntPtr from,IntPtr handle,IntPtr to,out IntPtr copy,uint access,bool inherit,uint options);
 [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
 [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
 [DllImport("kernel32.dll")] static extern uint GetFileType(IntPtr h);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode)] static extern uint QueryDosDevice(string name,StringBuilder target,int size);
 static void Main() {
  var target=new StringBuilder(2048); QueryDosDevice("COM1",target,target.Capacity); Console.WriteLine("COM1 -> "+target);
  int size=1024*1024,needed;IntPtr buffer=IntPtr.Zero;
  try {
   for(;;){buffer=Marshal.AllocHGlobal(size);int status=NtQuerySystemInformation(64,buffer,size,out needed);if(status==0)break;Marshal.FreeHGlobal(buffer);buffer=IntPtr.Zero;if(status!=unchecked((int)0xC0000004)||size>128*1024*1024)throw new Exception("Handle inventory failed");size=Math.Max(size*2,needed+65536);}
   long count=Marshal.ReadInt64(buffer);if(count<0||count>(size-16)/40)throw new Exception("Invalid handle inventory");
   for(long i=0;i<count;i++){
    IntPtr row=IntPtr.Add(buffer,checked(16+(int)i*40));long pid=Marshal.ReadInt64(row,8);if(pid<1||pid>int.MaxValue||pid==Process.GetCurrentProcess().Id)continue;
    IntPtr proc=OpenProcess(0x40,false,(int)pid);if(proc==IntPtr.Zero)continue;
    IntPtr copy=IntPtr.Zero;
    try {
     if(!DuplicateHandle(proc,new IntPtr(Marshal.ReadInt64(row,16)),GetCurrentProcess(),out copy,0,false,2))continue;
     // Only character devices: never query named pipes or perform device IO.
     if(GetFileType(copy)!=2)continue;
     IntPtr name=Marshal.AllocHGlobal(16384);
     try {if(NtQueryObject(copy,1,name,16384,out needed)!=0)continue;int bytes=Marshal.ReadInt16(name)&65535;IntPtr ptr=Marshal.ReadIntPtr(name,8);string value=bytes==0?"":Marshal.PtrToStringUni(ptr,bytes/2);if(value.Length==0)continue;string processName="?";try{processName=Process.GetProcessById((int)pid).ProcessName;}catch{}Console.WriteLine(pid+" "+processName+" "+value);}
     finally{Marshal.FreeHGlobal(name);}
    } finally {if(copy!=IntPtr.Zero)CloseHandle(copy);CloseHandle(proc);}
   }
  }finally{if(buffer!=IntPtr.Zero)Marshal.FreeHGlobal(buffer);}
 }
}
