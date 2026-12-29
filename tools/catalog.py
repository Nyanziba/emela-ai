"""Read local Pome manifests and the compiler's documented public interface."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import tomllib
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "target"
DEFAULT = (ROOT / "data", ROOT / "grid")
STD_CARDS = ROOT / "tools/std.json"


def compiler():
    requested = os.environ.get("EMELA")
    path = (
        shutil.which(requested)
        if requested
        else (shutil.which("emela") or shutil.which(str(Path.home() / ".emela/bin/emela")))
    )
    if not path:
        raise FileNotFoundError("Set EMELA or add emela to PATH")
    return str(Path(path).absolute())


def output(args, cwd=ROOT, timeout=90):
    try:
        p = subprocess.run(
            args,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            check=False,
            encoding="utf-8",
            capture_output=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"Process exceeded {timeout}s: {args[0]}") from exc
    if p.returncode:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip() or f"{args[0]} failed")
    return p.stdout


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as fp:
        json.dump(obj, fp, ensure_ascii=False, indent=2)
        fp.write("\n")
    os.replace(fp.name, path)


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"{path}: duplicate key {key}")
            result[key] = value
        return result

    doc = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    if not isinstance(doc, dict):
        raise TypeError(f"{path}: expected a JSON object")
    return doc


def pascal(segment):
    return "".join(s[:1].upper() + s[1:] for s in re.split("[-_]", segment) if s)


def source_module(path):
    return ".".join(pascal(s) for s in path.with_suffix("").parts)


def hashes(root, files):
    return {
        p.relative_to(root).as_posix(): sha256(p.read_bytes()).hexdigest()
        for p in sorted(files)
        if p.is_file()
    }


@dataclass(frozen=True)
class Pome:
    root: Path
    name: str
    version: str
    module: str
    emela: str

    @classmethod
    def open(cls, path):
        root = Path(path).expanduser().resolve()
        with (root / "Pome.toml").open("rb") as stream:
            meta = tomllib.load(stream).get("pome")
        if not isinstance(meta, dict) or not all(
            isinstance(meta.get(k), str) and meta[k] for k in ("name", "version", "emela")
        ):
            raise ValueError(f"{root}: [pome] needs name, version and emela")
        leaf = re.sub(r"/v[0-9]+$", "", meta["name"]).split("/")[-1]
        module = meta.get("module", pascal(leaf))
        if not isinstance(module, str) or not re.fullmatch(r"[A-Z][A-Za-z0-9]*", module):
            raise ValueError(f"{root}: invalid root module {module!r}")
        return cls(root, meta["name"], meta["version"], module, meta["emela"])

    @property
    def sources(self):
        return sorted((self.root / "src").rglob("*.emel"))

    @property
    def cards_file(self):
        return self.root / "cards.json"

    @property
    def verification(self):
        return self.root / "verification"

    def source_hashes(self):
        return hashes(self.root, [self.root / "Pome.toml", self.root / "Pome.lock", *self.sources])

    def find_symbol(self, name):
        module, _, symbol = name.rpartition(".")
        local = "Lib" if module == self.module else module.removeprefix(self.module + ".")
        for file in self.sources:
            if source_module(file.relative_to(self.root / "src")) != local:
                continue
            for line, content in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
                if re.match(rf"^pub\s+(?:suspend\s+)?fn\s+{re.escape(symbol)}\b", content):
                    return f"{file.relative_to(self.root)}:{line}"
        raise ValueError(f"{name} was not found in {self.root}/src")


def select(paths=None, std_only=False):
    projects = [] if std_only else [Pome.open(p) for p in (paths or DEFAULT)]
    for attr in ("name", "module"):
        keys = [getattr(p, attr) for p in projects]
        if len(set(keys)) != len(keys):
            raise ValueError(f"Conflicting Pome {attr}: {keys}. Select one with --pome.")
    return projects


def read_cards(path):
    cards = read_json(path)
    for name, card in cards.items():
        if not isinstance(card, dict):
            raise TypeError(f"{name}: expected card object")
        for field in ("tags", "extra", "proofs", "sections", "using", "failure"):
            value = card.get(field, [])
            if not isinstance(value, list) or not all(
                isinstance(v, str) and v.strip() for v in value
            ):
                raise ValueError(f"{name}.{field}: expected a list of strings")
        for field in ("note", "example", "edge", "scope", "call"):
            if field in card and (not isinstance(card[field], str) or not card[field].strip()):
                raise ValueError(f"{name}.{field}: expected non-empty text")
        if "test_helper" in card and type(card["test_helper"]) is not bool:
            raise ValueError(f"{name}.test_helper: expected a boolean")
        if "when_available" in card and (path != STD_CARDS or card["when_available"] is not True):
            raise ValueError(f"{name}: when_available is only for optional standard APIs")
        if card.get("test_helper") and card.get("proofs"):
            raise ValueError(f"{name}: test_helper cannot also declare proofs")
        if "failure" in card and len(card["failure"]) != 2:
            raise ValueError(f"{name}.failure: expected [expression, error pattern]")
        if ("failure" in card or "edge" in card) and "example" not in card:
            raise ValueError(f"{name}: add a successful example too")
        if card.get("proofs") and not all(
            card.get(k) for k in ("sections", "scope", "example", "note")
        ):
            raise ValueError(f"{name}: proofs need sections, scope, example and note")
    return cards


def imports_for(module, item, user_module):
    if not user_module and not module.startswith("Std."):
        return []
    return ["import " + module + (".{" + item + "}" if item else "")]


def flags_for(name, signature, flags):
    if "--experimental-option-error-operators" in flags and (
        name.startswith("Result.")
        or name in {"Prelude.Result", "Option.Missing"}
        or re.search(r"\bResult\[", signature)
    ):
        return ["--experimental-option-error-operators"]
    if "--experimental-unsigned-int" in flags and re.search(r"\bUInt(?:8|64)?\b", signature):
        return ["--experimental-unsigned-int"]
    return []


def entries(path, library, flags):
    doc = path.read_text(encoding="utf-8")
    module = path.stem
    if library:
        module = library.module if module == "Lib" else f"{library.module}.{module}"
    sections = re.split(r"(?m)^### (\w+)\n", doc)
    for name, body in zip(sections[1::2], sections[2::2]):
        block = re.match(r"\s*```emela\n(.*?)\n```", body, re.DOTALL)
        if not block:
            raise ValueError(f"Unrecognized emela doc format in {path.name} at {name}")
        sig = block[1].strip()
        detail = re.split(r"(?m)^## ", body[block.end() :])[0].strip()
        key = f"{module}.{name}"
        kind = sig.split()[0]
        imports = imports_for(module, None if kind in {"fn", "suspend"} else name, library)
        yield {
            "name": key,
            "signature": sig,
            "imports": imports,
            "doc": detail,
            "flags": flags_for(key, sig, flags),
            "kind": kind,
        }
        if kind not in {"effect", "trait"}:
            continue
        prefix = module if module.split(".")[-1] == name else key
        for item in re.finditer(
            r"(?m)^- `((?:suspend )?fn (\w+)[^`]*)`([^\n]*(?:\n(?:  .*|$))*)", detail
        ):
            method = prefix + "." + item[2]
            yield {
                "name": method,
                "signature": item[1],
                "imports": imports,
                "doc": item[3].strip(),
                "flags": flags_for(method, item[1], flags),
                "kind": kind + " method",
                "owner": name,
            }


def documented(emela, pome, flags):
    with tempfile.TemporaryDirectory(dir=TARGET) as tmp:
        args = [str(pome.root)] if pome else ["--std"]
        output([emela, "doc", *args, "--format", "md", "--out-dir", tmp])
        rows = []
        for path in sorted(Path(tmp).rglob("*.md")):
            if path.name == "index.md" or (pome and path.stem == "Main"):
                continue
            rows.extend(entries(path, pome, flags))
        return rows


def catalog(emela, projects, refresh=False):
    TARGET.mkdir(exist_ok=True)
    version = output([emela, "--version"]).strip()
    info = Path(emela).stat()
    flags = output([emela, "check", "--help"])
    identity = (
        emela,
        version,
        info.st_size,
        info.st_mtime_ns,
        sha256(Path(__file__).read_bytes()).hexdigest(),
    )
    rows, cards, names = [], {}, set()
    for pome in [*projects, None]:
        src = pome.source_hashes() if pome else {}
        key = (identity, str(pome.root) if pome else "std", src)
        cache = TARGET / ("doc-" + sha256(json.dumps(key).encode()).hexdigest()[:24] + ".json")
        # Local replacements and transitive dependencies can change independently.
        use_cache = pome is None or pome.root in DEFAULT
        batch = None
        if use_cache and cache.is_file() and not refresh:
            try:
                batch = read_json(cache).get("items")
            except (TypeError, ValueError):
                pass
        if not isinstance(batch, list):
            batch = documented(emela, pome, flags)
            if use_cache:
                write_json(cache, {"items": batch})
        card_path = pome.cards_file if pome else STD_CARDS
        extra = read_cards(card_path) if card_path.is_file() else {}
        for row in batch:
            slot = (row["name"], row["kind"])
            if slot in names:
                raise ValueError(f"Ambiguous public symbol {row['name']}")
            names.add(slot)
            row["pome"] = pome
        # Published releases and main can share a version number but expose different functions.
        functions = {r["name"] for r in batch if r["kind"] == "fn"}
        extra = {k: v for k, v in extra.items() if not v.get("when_available") or k in functions}
        absent = extra.keys() - {r["name"] for r in batch}
        if absent:
            raise ValueError(f"{card_path}: API missing from compiler: {sorted(absent)}")
        rows.extend(batch)
        cards.update(extra)
    return version, rows, cards


def recipe(entry, card):
    imports = list(entry["imports"])
    if card.get("using"):
        if not imports or ".{" in imports[0]:
            raise ValueError(f"Cannot extend import of {entry['name']}")
        imports[0] += ".{" + ", ".join(card["using"]) + "}"
    return imports + ["import " + extra for extra in card.get("extra", [])]


def example_source(entry, card):
    lines = recipe(entry, card) + ["", "@test", "fn example() {", "  assert " + card["example"]]
    if "failure" in card:
        expr, pattern = card["failure"]
        lines.extend(
            [
                "  failed = {",
                "    " + expr,
                "    False",
                "  } escape { " + pattern + " -> True }",
                "  assert failed",
            ]
        )
    if "edge" in card:
        lines.append("  assert " + card["edge"])
    return "\n".join(lines + ["}", ""])


def prepare_consumer(folder, projects):
    """Declare the selected Pomes under their real public names in a disposable consumer."""

    def q(value):
        return json.dumps(str(value), ensure_ascii=False)

    manifest = [
        "[pome]",
        'name = "github.com/example/emela-consumer"',
        'version = "0.1.0"',
        'emela = "0.29.2"',
        "",
        "[dependencies]",
    ]
    for p in projects:
        manifest.append(f"{q(p.name)} = {q('v' + p.version)}")
    manifest.extend(["", "[replace]"])
    for p in projects:
        path = os.path.relpath(p.root, folder)
        manifest.append(f"{q(p.name)} = {{ path = {q(path)} }}")
    (folder / "Pome.toml").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    (folder / "src").mkdir()
    if projects:
        shutil.copyfile(ROOT / "tools/local.lock", folder / "Pome.lock")


def write_examples(rows, cards, folder, projects):
    prepare_consumer(folder, projects)
    (folder / "src/lib.emel").write_text("", encoding="utf-8")
    tests = folder / "test"
    tests.mkdir()
    count = 0
    for row in rows:
        card = cards.get(row["name"], {})
        if "example" in card:
            count += 1
            (tests / f"example_{count}.emel").write_text(
                example_source(row, card), encoding="utf-8"
            )
    return count
