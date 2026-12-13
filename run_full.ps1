# Full run: the 56 problems that have valid for-loop mutants.
# 2 x 2 design: two models of the SAME generation (general-purpose vs code-specialised)
#               x two prompts (generic vs loop-focused). Safe to stop and re-run: finished problems are skipped.
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
$models  = @("qwen2.5:7b", "qwen2.5-coder:7b")
$prompts = @("generic", "loop")
$probs   = Get-Content problems_valid.txt | Where-Object { $_.Trim() -ne "" }

foreach ($t in @("java","javac","python","ollama")) {
  if (-not (Get-Command $t -ErrorAction SilentlyContinue)) { throw "'$t' not found in PATH. Open a NEW PowerShell window and retry." }
}
$env:LLM_BASE_URL = "http://localhost:11434/v1"
$env:JUNIT_JAR    = (Resolve-Path lib\junit-4.13.2.jar).Path
$env:HAMCREST_JAR = (Resolve-Path lib\hamcrest-core-1.3.jar).Path
$env:PYTHONIOENCODING = "utf-8"

foreach ($m in $models) {
  Write-Host "`n===== $m ====="
  ollama pull $m
  foreach ($p in $prompts) {
    # folder name: generic keeps the old name; loop adds the suffix _loop (same rule as generate.py)
    $safe = $m.Replace(":", "_"); if ($p -ne "generic") { $safe = "${safe}_$p" }
    Write-Host "--- prompt: $p  ->  $safe"
    python scripts\generate.py $m --prompt $p --problems $probs
    python scripts\evaluate.py $safe
    python scripts\summarize.py $safe
  }
}
Write-Host "`nDone. Send me the four files in results\: eval_qwen2.5_7b.json, eval_qwen2.5_7b_loop.json, eval_qwen2.5-coder_7b.json, eval_qwen2.5-coder_7b_loop.json"
