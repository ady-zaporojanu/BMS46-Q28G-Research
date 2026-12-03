param(
    [Parameter(Mandatory=$true)]
    [ValidatePattern('^\\\\\.\\USBPcap[1-9][0-9]*$')]
    [string]$CaptureDevice,
    [Parameter(Mandatory=$true)]
    [ValidateRange(1,127)]
    [int]$UsbDeviceAddress,
    [string]$CaptureExe = 'C:\Program Files\USBPcap\USBPcapCMD.exe',
    [string]$OutputFile = (Join-Path $PSScriptRoot ('capture_' + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.pcap'))
)
$ErrorActionPreference = 'Stop'
$captureIdentity = [Security.Principal.WindowsIdentity]::GetCurrent()
$capturePrincipal = New-Object Security.Principal.WindowsPrincipal($captureIdentity)
if (-not $capturePrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Capture requires an administrator process. No capture was started.'
}
if (-not (Test-Path -LiteralPath $CaptureExe -PathType Leaf)) { throw 'USBPcapCMD is not installed at the selected path.' }
if (Test-Path -LiteralPath $OutputFile) { throw 'Output already exists; choose a fresh capture path.' }
$captureOutput = [IO.Path]::GetFullPath($OutputFile)
if (-not (Test-Path -LiteralPath ([IO.Path]::GetDirectoryName($captureOutput)) -PathType Container)) {
    throw 'Output directory must already exist.'
}
Write-Host "Recording USB address $UsbDeviceAddress on $CaptureDevice to $captureOutput"
Write-Host 'Keep this running until QuickFlash finishes. Ctrl+C stops the recorder only.'
& $CaptureExe -d $CaptureDevice --devices ([string]$UsbDeviceAddress) --inject-descriptors -s 1048576 -b 16777216 -o $captureOutput
if ($LASTEXITCODE -ne 0) { throw "USBPcapCMD returned $LASTEXITCODE; inspect the capture before using it." }
