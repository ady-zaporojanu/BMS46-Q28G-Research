# Only manages the USB recorder. Does not open serial ports or send ECU commands.
$ErrorActionPreference = 'Stop'
$root = 'D:\BMW Lab\evidence\usb_capture_tools_20261202'
$exe = 'C:\Program Files\USBPcap\USBPcapCMD.exe'
$previous = Get-Process -Id 6164 -ErrorAction SilentlyContinue
if ($previous -and $previous.Path -eq $exe) { Stop-Process -Id $previous.Id }
& $exe --extcap-interface '\\.\USBPcap2' --extcap-config | Set-Content -LiteralPath ($root + '\admin_devices_write6.txt')
$out = $root + '\read_write6.pcap'
if (Test-Path -LiteralPath $out) { throw 'Refusing to overwrite previous capture.' }
$argsCapture = '-d \\.\USBPcap2 --devices 2 --inject-descriptors -s 65535 -b 1048576 -o ' + [char]34 + $out + [char]34
$captureProcess = Start-Process -FilePath $exe -ArgumentList $argsCapture -WindowStyle Hidden -RedirectStandardOutput ($root + '\write6_stdout.txt') -RedirectStandardError ($root + '\write6_stderr.txt') -PassThru
$captureProcess.Id | Set-Content -LiteralPath ($root + '\write6.pid')
try {
    while (-not $captureProcess.HasExited -and -not (Test-Path -LiteralPath ($root + '\write6.stop'))) {
        Start-Sleep -Milliseconds 500
        $captureProcess.Refresh()
    }
} finally {
    if (-not $captureProcess.HasExited) { Stop-Process -Id $captureProcess.Id }
    'Recorder stopped; verify PCAP record completeness before use.' | Set-Content -LiteralPath ($root + '\write6_finished.txt')
}




