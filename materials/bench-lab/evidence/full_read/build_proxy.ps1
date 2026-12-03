$ErrorActionPreference='Stop'
$vcRoot='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207'
$sdkRoot='C:\Program Files (x86)\Windows Kits\10'
$env:INCLUDE="$vcRoot\include;$sdkRoot\Include\10.0.26100.0\ucrt;$sdkRoot\Include\10.0.26100.0\shared;$sdkRoot\Include\10.0.26100.0\um"
$env:LIB="$vcRoot\lib\x64;$sdkRoot\Lib\10.0.26100.0\ucrt\x64;$sdkRoot\Lib\10.0.26100.0\um\x64"
Push-Location (Join-Path $PSScriptRoot 'quickflash106_live')
try {
 & "$vcRoot\bin\Hostx64\x64\cl.exe" /nologo /MT /EHsc /std:c++17 /O2 guard_test.cpp /Foguard_test.obj /Feguard_test.exe
 if($LASTEXITCODE -ne 0){throw 'Guard compile failed'}
 & .\guard_test.exe
 if($LASTEXITCODE -ne 0){throw 'Guard failed'}
 & "$vcRoot\bin\Hostx64\x64\cl.exe" /nologo /LD /MT /EHsc /std:c++17 /O2 proxy.cpp /Foproxy.obj /link /DEF:proxy.def /OUT:FTD2XX.dll
 if($LASTEXITCODE -ne 0){throw 'Proxy compile failed'}
}finally{Pop-Location}
