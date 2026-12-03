param([string]$OutputName='BMW Lab Identifier.exe')
$ErrorActionPreference = 'Stop'
$rootPath = $PSScriptRoot
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$sources = @((Join-Path $rootPath 'src\Protocol.cs'),(Join-Path $rootPath 'src\Ftdi.cs'),(Join-Path $rootPath 'src\ComWire.cs'),(Join-Path $rootPath 'src\App.cs'),(Join-Path $rootPath 'src\MainForm.cs'),(Join-Path $rootPath 'src\Partial.cs'),(Join-Path $rootPath 'tests\Tests.cs'),(Join-Path $rootPath 'tests\PartialTests.cs'))
$sources += @((Join-Path $rootPath 'src\Full.cs'),(Join-Path $rootPath 'tests\FullTests.cs'))
$sources += @((Join-Path $rootPath 'src\PartialWrite.cs'),(Join-Path $rootPath 'tests\PartialWriteTests.cs'))
$sources += @((Join-Path $rootPath 'src\ProgrammingStream.cs'),(Join-Path $rootPath 'tests\ProgrammingStreamTests.cs'))
$sources += @((Join-Path $rootPath 'src\FtdiProgramming.cs'),(Join-Path $rootPath 'src\BenchWrite.cs'))
$sources += @((Join-Path $rootPath 'tests\FtdiProgrammingTests.cs'))
$sources += @((Join-Path $rootPath 'src\BenchVerification.cs'),(Join-Path $rootPath 'src\BenchWriteForm.cs'),(Join-Path $rootPath 'tests\BenchVerificationTests.cs'))
& $compiler /nologo /target:winexe /platform:x64 /optimize+ /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.Core.dll /r:System.Web.Extensions.dll "/out:$rootPath\$OutputName" $sources
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
$testProcess = Start-Process -FilePath (Join-Path $rootPath $OutputName) -ArgumentList '--self-test' -WindowStyle Hidden -Wait -PassThru
if ($testProcess.ExitCode -ne 0) { throw 'Offline tests failed; inspect logs\last_error.txt' }
Get-Content -LiteralPath (Join-Path $rootPath 'tests\results.txt') | Select-Object -Last 1
