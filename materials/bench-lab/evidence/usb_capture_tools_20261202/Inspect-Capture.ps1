$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
Get-CimInstance Win32_Process -Filter "Name='USBPcapCMD.exe'" | Select-Object ProcessId,CommandLine | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $root 'capture_process.json')
& 'C:\Program Files\USBPcap\USBPcapCMD.exe' --extcap-interface '\\.\USBPcap3' --extcap-config 2>&1 | Set-Content -LiteralPath (Join-Path $root 'capture_devices_admin.txt')
