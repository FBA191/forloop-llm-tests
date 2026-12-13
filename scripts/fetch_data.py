"""Download HumanEval-X (Java) from the CodeGeeX repo into data/. Run once."""
import gzip, pathlib, urllib.request
URL = ("https://raw.githubusercontent.com/THUDM/CodeGeeX/main/codegeex/"
       "benchmark/humaneval-x/java/data/humaneval_java.jsonl.gz")
out = pathlib.Path(__file__).resolve().parent.parent / "data" / "humaneval_java.jsonl"
raw = urllib.request.urlopen(URL, timeout=60).read()
out.write_bytes(gzip.decompress(raw))
print("saved", out, out.stat().st_size, "bytes")
