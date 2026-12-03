$ErrorActionPreference = 'Stop'
$vcRoot = 'C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207'
$sdkRoot = 'C:\Program Files (x86)\Windows Kits\10'
$env:INCLUDE = "$vcRoot\include;$sdkRoot\Include\10.0.26100.0\ucrt;$sdkRoot\Include\10.0.26100.0\shared;$sdkRoot\Include\10.0.26100.0\um"
$env:LIB = "$vcRoot\lib\x64;$sdkRoot\Lib\10.0.26100.0\ucrt\x64;$sdkRoot\Lib\10.0.26100.0\um\x64"
Push-Location $PSScriptRoot
try {
 New-Item -ItemType Directory -Path live -Force | Out-Null
 & "$vcRoot\bin\Hostx64\x64\cl.exe" /nologo /MT /EHsc /std:c++17 /O2 proxy_guard_test.cpp /Foproxy_guard_test.obj /Feproxy_guard_test.exe
 if($LASTEXITCODE -ne 0){throw 'Guard test build failed'}
 & .\proxy_guard_test.exe
 if($LASTEXITCODE -ne 0){throw 'Guard tests failed'}
 & "$vcRoot\bin\Hostx64\x64\cl.exe" /nologo /LD /MT /EHsc /std:c++17 /O2 proxy.cpp /Foproxy_live.obj /link /DEF:proxy.def /OUT:live\FTD2XX.dll
 if($LASTEXITCODE -ne 0){throw 'Proxy build failed'}
} finally { Pop-Location }
