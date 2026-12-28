"""Self-contained local review page. No file server or CDN is required."""
from functools import lru_cache
import json
from pathlib import Path

from extract import ROOT, EMELA, require


def render(data, tsv):
    @lru_cache(maxsize=None)
    def read(path):
        return path.read_text().splitlines()

    def excerpt(spot):
        lines = read(ROOT / spot["path"])
        start = spot["line"] - 1
        end = start + 1
        while end < len(lines) and (not lines[end] or lines[end][0].isspace()):
            end += 1
        return "\n".join(lines[start:end]).rstrip()

    impl = {}
    for row in tsv.splitlines()[1:]:
        path, role, claims, mentions = row.split("\t")
        if role == "source":
            impl[path] = {"pairs": claims.split(), "mentions": mentions.split()}
    code = {key: excerpt(t) for key, t in data["theorems"].items()}
    definitions = {k: excerpt(t) for k, t in data["graph"]["definitions"].items()}
    sources = {r["path"] + ":" + str(r["line"]): read(EMELA / r["path"])[r["line"]-1].strip()
               for claim in data["pairs"] for r in claim["implementation"]}
    view = dict(data, files=impl, proofText=code, definitionText=definitions, sourceText=sources)
    page = Path(__file__).with_name("report.html").read_text()
    require(page.count("@@DATA@@") == 1, "bad HTML template")
    payload = json.dumps(view, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return page.replace("@@DATA@@", payload)
