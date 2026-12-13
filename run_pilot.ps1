# One-shot pilot: right-click -> Run with PowerShell, or:  powershell -ExecutionPolicy Bypass -File .\run_pilot.ps1
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
$model  = "qwen2.5-coder:7b"
$safe   = $model.Replace(":", "_")
$probs  = @("000","106","129","037","145","160","096","075","147","003")

foreach ($t in @("java","javac","python","ollama")) {
  if (-not (Get-Command $t -ErrorAction SilentlyContinue)) { throw "'$t' not found in PATH. Open a NEW PowerShell window and retry." }
}
New-Item -ItemType Directory -Force lib | Out-Null
$j = "https://repo1.maven.org/maven2/junit/junit/4.13.2/junit-4.13.2.jar"
$h = "https://repo1.maven.org/maven2/org/hamcrest/hamcrest-core/1.3/hamcrest-core-1.3.jar"
if (-not (Test-Path lib\junit-4.13.2.jar))      { Invoke-WebRequest $j -OutFile lib\junit-4.13.2.jar }
if (-not (Test-Path lib\hamcrest-core-1.3.jar)) { Invoke-WebRequest $h -OutFile lib\hamcrest-core-1.3.jar }

Write-Host ">> pulling model $model (skipped if present)"
ollama pull $model

$env:LLM_BASE_URL = "http://localhost:11434/v1"
$env:JUNIT_JAR    = (Resolve-Path lib\junit-4.13.2.jar).Path
$env:HAMCREST_JAR = (Resolve-Path lib\hamcrest-core-1.3.jar).Path
$env:PYTHONIOENCODING = "utf-8"

Write-Host ">> generating tests"
python scripts\generate.py $model --problems $probs
Write-Host ">> evaluating"
python scripts\evaluate.py $safe
Write-Host ">> summary"
python scripts\summarize.py $safe
Write-Host "Done. Send me results\eval_$safe.json"
