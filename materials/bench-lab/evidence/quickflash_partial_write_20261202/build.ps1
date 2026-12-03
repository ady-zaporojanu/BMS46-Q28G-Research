param([string]$Run='run01')
$ErrorActionPreference='Stop'
$vcRoot='C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Tools\MSVC\14.44.35207'
$sdkRoot='C:\Program Files (x86)\Windows Kits\10'
$env:INCLUDE="$vcRoot\include;$sdkRoot\Include\10.0.26100.0\ucrt;$sdkRoot\Include\10.0.26100.0\shared;$sdkRoot\Include\10.0.26100.0\um"
$env:LIB="$vcRoot\lib\x64;$sdkRoot\Lib\10.0.26100.0\ucrt\x64;$sdkRoot\Lib\10.0.26100.0\um\x64"
Push-Location $PSScriptRoot
try {
 & "$vcRoot\bin\Hostx64\x64\cl.exe" /nologo /LD /MT /EHsc /std:c++17 /O2 fake_write.cpp /Fofake_write.obj /link /DEF:fake.def "/OUT:$Run\FTD2XX.dll"
 if($LASTEXITCODE -ne 0){throw 'Fake build failed'}
 & 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /target:winexe /platform:x64 "/out:$Run\OfflineLauncher.exe" OfflineLauncher.cs
 if($LASTEXITCODE -ne 0){throw 'Launcher build failed'}
 (Get-FileHash -LiteralPath "$Run\FTD2XX.dll" -Algorithm SHA256).Hash.ToLowerInvariant() | Set-Content -LiteralPath "$Run\fake-driver.sha256" -Encoding ASCII
} finally {Pop-Location}
