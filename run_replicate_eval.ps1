# Evaluate the four replicate-2 runs. Run this AFTER run_replicate.ps1 has finished generating.
# Finds a JDK 11 and puts it first in PATH for this window only (nothing is changed on the system).
$ErrorActionPreference = "Continue"  # java -version prints to stderr; Stop would treat that as an error
Set-Location -Path $PSScriptRoot
$cands = @()
foreach ($root in @("C:\Program Files\Eclipse Adoptium","C:\Program Files\Java","C:\Program Files\Microsoft","C:\Program Files\Zulu","C:\Program Files\Amazon Corretto","$env:USERPROFILE\.jdks")) {
  if (Test-Path $root) { $cands += Get-ChildItem $root -Directory | Where-Object { $_.Name -match "11" -and (Test-Path "$($_.FullName)\bin\javac.exe") } }
}
if ($env:JAVA_HOME -and (Test-Path "$env:JAVA_HOME\bin\javac.exe")) { $cands += Get-Item $env:JAVA_HOME }
$jdk = $cands | Where-Object { (& "$($_.FullName)\bin\java.exe" -version 2>&1 | Out-String) -match 'version "11' } | Select-Object -First 1
if (-not $jdk) { throw "No JDK 11 found automatically. Run: Get-ChildItem 'C:\Program Files' -Recurse -Filter javac.exe -ErrorAction SilentlyContinue | Select FullName   and tell me the path of the one that is 11." }
$env:PATH = "$($jdk.FullName)\bin;$env:PATH"
Write-Host "Using JDK: $($jdk.FullName)"; java -version; javac -version
$env:JUNIT_JAR    = (Resolve-Path lib\junit-4.13.2.jar).Path
$env:HAMCREST_JAR = (Resolve-Path lib\hamcrest-core-1.3.jar).Path
$env:PYTHONIOENCODING = "utf-8"
foreach ($n in @("qwen2.5_7b_rep2","qwen2.5_7b_loop_rep2","qwen2.5-coder_7b_rep2","qwen2.5-coder_7b_loop_rep2")) {
  Write-Host "--- evaluating $n"
  python scripts\evaluate.py $n
}
Write-Host "`nDone. Send me the four results\eval_*_rep2.json files."
