param([ValidateSet('baseline','apply','final')][string]$Stage='baseline')
$ErrorActionPreference='Stop'
$taskRoot=$PSScriptRoot
$taskJava='C:\Program Files\Eclipse Adoptium\jdk-25.0.4.101-hotspot\bin\java.exe'
$env:APPDATA=Join-Path $taskRoot 'ghidra_home\AppData'
$env:LOCALAPPDATA=Join-Path $taskRoot 'ghidra_home\LocalAppData'
$taskArgs=@("-Duser.home=$taskRoot\ghidra_home",'-Djava.system.class.loader=ghidra.GhidraClassLoader','-Dfile.encoding=UTF8','--enable-native-access=ALL-UNNAMED','-Xmx2G','-cp','D:\BMS46\ghidra_12.1.2_PUBLIC\Ghidra\Framework\Utility\lib\Utility.jar','ghidra.Ghidra','ghidra.app.util.headless.AnalyzeHeadless',"$taskRoot\project",'Q28G_CPU32_Research','-process','Q28G_MC68020.bin','-noanalysis','-scriptPath',$taskRoot)
if ($Stage -eq 'apply') {
    $taskArgs+=@('-postScript','ApplyDiagnosticEvidence.java',"$taskRoot\annotations.json")
} else {
    $taskArgs+=@('-readOnly','-postScript','ExportMasterEvidence.java',"$taskRoot\$Stage")
}
$taskArgs+=@('-log',"$taskRoot\ghidra_$Stage.log")
& $taskJava @taskArgs
exit $LASTEXITCODE
