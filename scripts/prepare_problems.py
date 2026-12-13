"""Split HumanEval-X Java into problems/<id>/{Solution.java,Main.java,prompt.txt}.
Solution.java = prompt + canonical solution (the CORRECT version).
Main.java     = the benchmark's own reference test (ground truth for filtering mutants)."""
import json, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
for line in (root / "data" / "humaneval_java.jsonl").read_text(encoding="utf-8").splitlines():
    d = json.loads(line)
    pid = d["task_id"].split("/")[1].zfill(3)
    p = root / "problems" / pid
    p.mkdir(parents=True, exist_ok=True)
    (p / "Solution.java").write_text(d["prompt"] + d["canonical_solution"], encoding="utf-8")
    (p / "Main.java").write_text("import java.util.*;\nimport java.lang.*;\n\n" + d["test"], encoding="utf-8")
    (p / "prompt.txt").write_text(d["prompt"], encoding="utf-8")
print("problems:", len(list((root / "problems").iterdir())))
