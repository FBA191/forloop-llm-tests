# Second independent run (replicate 2) of the whole 2x2 design, written to folders with the suffix _rep2.
# The first run in results\generated\ is not touched. Safe to stop and re-run: finished problems are skipped.
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
$models  = @("qwen2.5:7b", "qwen2.5-coder:7b")
$prompts = @("generic", "loop")
$probs   = Get-Content problems_valid.txt | Where-Object { $_.Trim() -ne "" }
$env:LLM_BASE_URL = "http://localhost:11434/v1"
$env:JUNIT_JAR    = (Resolve-Path lib\junit-4.13.2.jar).Path
$env:HAMCREST_JAR = (Resolve-Path lib\hamcrest-core-1.3.jar).Path
$env:PYTHONIOENCODING = "utf-8"
foreach ($m in $models) {
  foreach ($p in $prompts) {
    $safe = $m.Replace(":", "_"); if ($p -ne "generic") { $safe = "${safe}_$p" }; $safe = "${safe}_rep2"
    Write-Host "--- $m / $p -> $safe"
    python scripts\generate.py $m --prompt $p --tag _rep2 --problems $probs
    python scripts\evaluate.py $safe
  }
}
Write-Host "`nDone. Send me: eval_qwen2.5_7b_rep2.json, eval_qwen2.5_7b_loop_rep2.json, eval_qwen2.5-coder_7b_rep2.json, eval_qwen2.5-coder_7b_loop_rep2.json (from results\)"
