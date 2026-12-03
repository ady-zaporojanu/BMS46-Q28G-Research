using System;
using System.Globalization;
// Minimal reproduction of the observed parser failure. No QuickFlash/FTDI/ECU dependency.
class ReproduceE1 {
 static int Main() {
  int parsed = 1749;
  string formatted=parsed.ToString("X",CultureInfo.InvariantCulture);
  Console.WriteLine("Input decimal: {0}; hexadecimal: {1}; string length: {2}",parsed,formatted,formatted.Length);
  try { Console.WriteLine("0"+formatted.Substring(1,3)); return 1; }
  catch(ArgumentOutOfRangeException e) {
   Console.WriteLine("Reproduced: {0}; HRESULT=0x{1:X8}; parameter={2}",e.GetType().Name,e.HResult,e.ParamName);
   return formatted=="6D5" && e.HResult==unchecked((int)0x80131502) ? 0 : 2;
  }
 }
}
