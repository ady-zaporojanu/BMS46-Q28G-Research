BMS46 Quickflash
https://www.bimmertuningtools.com for more BMW BIN tools

===========================

Requirements:
.NET Framework 4.6 or later
FTDI Driver - https://ftdichip.com/drivers/d2xx-drivers/
FT232RL Cable

Windows 7 users must have the below updates installed: 
https://catalog.update.microsoft.com/search.aspx?q=kb4474419 
https://catalog.update.microsoft.com/search.aspx?q=4490628

If you are experiencing a "path" related error message, copy the FTD2XX_NET.dll to c:\windows\system32 then try running the program with your cable plugged in both with and without the DLL in Quickflash's director location. 

===========================

Using Quickflash:

Functions will remain disabled until your cable is properly detected and installed. If Quickflash remains disabled after connecting your cable, there is a problem with detecting the cable, wrong cable, or cable drivers installed improperly. 

Reading ECU-
Use the read tab. You can read the partial/tune (calibration) or the full (boot, program, calibration) ecu. 

Writing to ECU- 
Use the Write tab. You can write tune (calibration) section or full section. 

To flash EWS delete you must load a full read.

Clear Tab allows you to clear diagnostic trouble codes(DTCs) and adaptations. It also allows you to read DTCs. 
