# Records only USBPcap2 device 2; never opens COM/FTDI or sends ECU commands.
$ErrorActionPreference = 'Stop'
$captureRoot = 'D:\BMW Lab\evidence\quickflash_full_write_20261203\operator_ews_fast_and_normal_014204'
$usbExe = 'C:\Program Files\USBPcap\USBPcapCMD.exe'
try {
    $enumeration = Start-Process -FilePath $usbExe -ArgumentList '--extcap-interface \\.\USBPcap2 --extcap-config' -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput (Join-Path $captureRoot 'admin-devices.txt') -RedirectStandardError (Join-Path $captureRoot 'admin-devices-error.txt')
    $devices = Get-Content -LiteralPath (Join-Path $captureRoot 'admin-devices.txt') -Raw
    if ($enumeration.ExitCode -ne 0 -or -not $devices.Contains('{value=2}{display=[2] USB Serial Converter}')) { throw 'USB device selection changed; capture not started.' }
    $captureFile = Join-Path $captureRoot 'quickflash-full-capture.pcap'
    if (Test-Path -LiteralPath $captureFile) { throw 'Capture already exists; refusing overwrite.' }
    $captureArgs = '-d \\.\USBPcap2 --devices 2 --inject-descriptors -s 65535 -b 1048576 -o "' + $captureFile + '"'
    $recorder = Start-Process -FilePath $usbExe -ArgumentList $captureArgs -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $captureRoot 'admin-capture-out.txt') -RedirectStandardError (Join-Path $captureRoot 'admin-capture-error.txt')
    $recorder.Id | Set-Content -LiteralPath (Join-Path $captureRoot 'admin-capture.pid')
    $timer = [Diagnostics.Stopwatch]::StartNew()
    try {
        while (-not $recorder.HasExited -and $timer.Elapsed.TotalMinutes -lt 60 -and -not (Test-Path -LiteralPath (Join-Path $captureRoot 'capture.stop'))) {
            Start-Sleep -Milliseconds 500
            $recorder.Refresh()
        }
    } finally {
        if (-not $recorder.HasExited) { Stop-Process -Id $recorder.Id }
        'Stopped; validate complete PCAP records before analysis.' | Set-Content -LiteralPath (Join-Path $captureRoot 'capture-finished.txt')
    }
} catch { $_ | Out-String | Set-Content -LiteralPath (Join-Path $captureRoot 'supervisor-error.txt'); exit 1 }

