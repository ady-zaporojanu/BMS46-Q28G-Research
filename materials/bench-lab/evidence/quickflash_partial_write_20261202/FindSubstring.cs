using System;
using System.Reflection;
class FindSubstring {
 static int Main(string[] args) {
  var a=Assembly.LoadFrom(args[0]);
  foreach(var t in a.GetTypes()) foreach(var m in t.GetMethods(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static|BindingFlags.DeclaredOnly)) {
   var body=m.GetMethodBody(); if(body==null) continue; var b=body.GetILAsByteArray();
   for(int i=0;i+4<b.Length;i++) if(b[i]==0x28||b[i]==0x6f) {
    try { var target=m.Module.ResolveMethod(BitConverter.ToInt32(b,i+1));
     if(target.DeclaringType==typeof(string)&&target.Name=="Substring") Console.WriteLine("0x{0:X8} IL_{1:X4} length={2}",m.MetadataToken,i,b.Length);
    } catch(ArgumentException) {} catch(BadImageFormatException) {}
   }
  } return 0;
 }
}
