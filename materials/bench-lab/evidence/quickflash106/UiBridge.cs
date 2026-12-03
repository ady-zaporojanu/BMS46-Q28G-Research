using System;
using System.Diagnostics;
using System.Linq;
using System.Runtime.InteropServices;
using System.Collections.Generic;
using System.Windows.Automation;
class UiBridge {
 delegate bool EnumProc(IntPtr hwnd,IntPtr arg);
 [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc callback,IntPtr arg);
 [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr hwnd,out uint pid);

 [STAThread] static int Main(string[] args) {
  int pid=int.Parse(args[0]); var p=Process.GetProcessById(pid);
  if(!p.MainModule.FileName.StartsWith(@"D:\BMW Lab\evidence\quickflash106\",StringComparison.OrdinalIgnoreCase)) throw new Exception("Wrong process path");
  var found=new List<AutomationElement>();
  EnumWindows((h,a)=>{uint owner;GetWindowThreadProcessId(h,out owner);if(owner==pid){try{var w=AutomationElement.FromHandle(h);if(w.Current.ControlType==ControlType.Window)found.Add(w);}catch(ElementNotAvailableException){}}return true;},IntPtr.Zero);
  var windows=found.ToArray();
  if(args.Length==1) {
   foreach(var w in windows) {
    Console.WriteLine("WINDOW id="+w.Current.AutomationId+" class="+w.Current.ClassName);
    foreach(AutomationElement e in w.FindAll(TreeScope.Descendants,Condition.TrueCondition)) {
     var t=e.Current.ControlType;
     if(t!=ControlType.Button && t!=ControlType.Edit && t!=ControlType.Text && t!=ControlType.ProgressBar && t!=ControlType.Document && t!=ControlType.CheckBox) continue;
     Console.WriteLine(t.ProgrammaticName+" id="+e.Current.AutomationId+" name="+e.Current.Name+" enabled="+e.Current.IsEnabled+" offscreen="+e.Current.IsOffscreen);
     object textPattern; if(e.TryGetCurrentPattern(TextPattern.Pattern,out textPattern))Console.WriteLine("TEXT "+((TextPattern)textPattern).DocumentRange.GetText(10000));
     object v; if(t==ControlType.Edit && e.TryGetCurrentPattern(ValuePattern.Pattern,out v)) Console.WriteLine("VALUE "+((ValuePattern)v).Current.Value);
    }
   }return 0;
  }
  if(args[1]=="close") {var main=windows.Single(w=>w.Current.AutomationId=="Form1");((WindowPattern)main.GetCurrentPattern(WindowPattern.Pattern)).Close();return 0;}
  if(args[1]=="read") {
   var main=windows.Single(w=>w.Current.AutomationId=="Form1");
   var buttons=main.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Button)).Cast<AutomationElement>();
   var b=buttons.Single(x=>x.Current.Name=="Read Tune" && x.Current.AutomationId=="button1");
   if(!b.Current.IsEnabled) throw new Exception("Read Tune disabled");
   ((InvokePattern)b.GetCurrentPattern(InvokePattern.Pattern)).Invoke();return 0;
  }
  if(args[1]=="save") {
   string target=System.IO.Path.GetFullPath(args[2]);
   if(!target.StartsWith(@"D:\BMW Lab\evidence\quickflash106\live\",StringComparison.OrdinalIgnoreCase)||System.IO.File.Exists(target)) throw new Exception("Save requires new file in capture directory");
   var dialog=windows.Single(w=>w.Current.ClassName=="#32770");
   var edit=dialog.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Edit)).Cast<AutomationElement>().Single(e=>e.Current.AutomationId=="1001");
   ((ValuePattern)edit.GetCurrentPattern(ValuePattern.Pattern)).SetValue(target);
   var save=dialog.FindAll(TreeScope.Descendants,new PropertyCondition(AutomationElement.ControlTypeProperty,ControlType.Button)).Cast<AutomationElement>().Single(e=>e.Current.AutomationId=="1" && e.Current.Name=="Save");
   ((InvokePattern)save.GetCurrentPattern(InvokePattern.Pattern)).Invoke();return 0;
  }
  throw new Exception("Unknown action");
 }
}
