# Right-click -> Run with PowerShell, or: powershell -ExecutionPolicy Bypass -File .\run_determinism.ps1
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
New-Item -ItemType Directory -Force results | Out-Null
$info = "results\model_info.txt"
"Recorded $(Get-Date -Format s)" | Out-File $info -Encoding utf8
foreach ($m in @("qwen2.5:7b","qwen2.5-coder:7b")) { "=== $m" | Out-File $info -Append -Encoding utf8; ollama show $m | Out-File $info -Append -Encoding utf8; ollama list | Select-String ($m.Split(":")[0]) | Out-File $info -Append -Encoding utf8 }
ollama --version | Out-File $info -Append -Encoding utf8
$env:LLM_BASE_URL = "http://localhost:11434/v1"
$env:PYTHONIOENCODING = "utf-8"
python scripts\determinism_check.py
Write-Host "Done. Files: results\model_info.txt and results\determinism.json"
