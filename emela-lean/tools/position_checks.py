"""Check position units on compiler JSON, public Rust APIs and a private LSP session."""
import asyncio
from itertools import product
import json
import os
from pathlib import Path
import tempfile

from extract import require
from source_checks import encode
from targets import COMPILER, driver, oracle, run


def examples():
    for i, label in enumerate(["abc", "あいう", "🙂🌿", "é", "字🌿é", "👩‍💻"]):
        newline = "\n" if i % 2 == 0 else "\r\n"
        yield newline.join(["fn main() {", "  known = 23",
                            f'  dbg(("{label}",\t known, missing))', "  ()", "}", ""])


def samples(tmp, docs):
    chars = "aéあ🌿\u0301\r\n\t"
    words = ["".join(s) for i in range(5) for s in product(chars, repeat=i)]
    words += ["\u007f\u0080\u07ff\u0800\uffff\U00010000\U0010ffff", "👩‍💻", *docs]
    data = "".join(encode(w) + "\n" for w in words)
    answers = oracle("PositionOracle", stdin=data)
    actual = driver("positions", tmp, ["emela_driver", "emela_lsp"], data).splitlines()
    require(len(answers) == len(actual) == len(words), "missing position rows")
    count = 0
    for text, desired, observed in zip(words, answers, actual):
        require(desired == observed and len(desired.split()) == len(text)+1,
                f"positions {text!r}: {observed}, expected {desired}")
        count += len(text)+1
    print(f"driver and LSP: {count} scalar boundaries in {len(words)} strings", flush=True)
    return [[tuple(map(int, x.split(","))) for x in row.split()] for row in answers[-len(docs):]]


def span(rows, offset, length, editor):
    def point(i):
        _, row, _, wide, line, column = rows[i]
        return dict(line=row, character=wide) if editor else dict(line=line, column=column)
    return {"start": point(offset), "end": point(offset+length)}


def compiler_check(root, src, doc, rows):
    src.write_bytes(doc.encode())
    p = run([COMPILER, "compiler", "check", root])
    require(p.returncode == 1 and not p.stderr, f"compiler check: {p.stderr}")
    answer = json.loads(p.stdout)
    diagnostics = answer["diagnostics"]
    require(not answer["ok"] and [d["code"] for d in diagnostics] == ["E2101"], str(diagnostics))
    location = diagnostics[0]["location"]
    require(Path(location["path"]).resolve() == src.resolve(), str(location))
    expected = span(rows, doc.index("missing"), len("missing"), False)
    require({k: location[k] for k in expected} == expected, f"diagnostic {location}, expected {expected}")


async def editor_check(root, src, docs, answers):
    uri = src.resolve().as_uri()
    src.write_text("fn main() { () }\n")
    env = dict(os.environ, HOME=str(root))
    proc = await asyncio.create_subprocess_exec(COMPILER, "lsp", cwd=root, env=env,
                                                stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
                                                stderr=asyncio.subprocess.PIPE)

    async def send(method, params, key=None):
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        if key is not None:
            message["id"] = key
        payload = json.dumps(message, ensure_ascii=False).encode()
        proc.stdin.write(f"Content-Length: {len(payload)}\r\n\r\n".encode() + payload)
        await proc.stdin.drain()

    async def receive(key=None):
        while True:
            header = await proc.stdout.readuntil(b"\r\n\r\n")
            size = int(header.split(b"Content-Length: ", 1)[1].split(b"\r\n", 1)[0])
            msg = json.loads(await proc.stdout.readexactly(size))
            require("error" not in msg, f"LSP: {msg}")
            if key is not None and msg.get("id") == key:
                return msg["result"]
            if key is None and msg.get("method") == "textDocument/publishDiagnostics":
                if msg["params"]["uri"] == uri:
                    return msg["params"]["diagnostics"]

    async def check():
        await send("initialize", {"processId": None, "rootUri": root.resolve().as_uri(), "capabilities": {}}, 1)
        await receive(1)
        await send("initialized", {})
        for i, (doc, rows) in enumerate(zip(docs, answers), 1):
            file = dict(uri=uri, version=i)
            if i == 1:
                await send("textDocument/didOpen", {"textDocument": dict(file, languageId="emela", text=doc)})
            else:
                await send("textDocument/didChange", {"textDocument": file, "contentChanges": [{"text": doc}]})
            expected = span(rows, doc.index("missing"), len("missing"), True)
            issues = await receive()
            require([(d.get("code"), d["range"]) for d in issues] == [("E2101", expected)],
                    f"LSP issue: {issues}, expected {expected}")
            cursor = span(rows, doc.rindex("known") + 2, 0, True)["start"]
            await send("textDocument/definition", {"textDocument": {"uri": uri}, "position": cursor}, 1+i)
            answer = await receive(1+i)
            target = dict(uri=uri, range=span(rows, doc.index("known"), len("known"), True))
            require(answer == target, f"LSP definition {answer}, expected {target}")
        await send("shutdown", None, 99)
        await receive(99)
        await send("exit", None)
        proc.stdin.close()
        errors = await proc.stderr.read()
        require(await proc.wait() == 0, f"LSP exit: {errors[:500]}")

    try:
        await asyncio.wait_for(check(), timeout=180)
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.wait()


def verify():
    docs = list(examples())
    with tempfile.TemporaryDirectory(prefix="emela-positions-") as tmp:
        root = Path(tmp).resolve()
        (root / "src").mkdir()
        (root / "Pome.toml").touch()
        src = root / "src/main.emel"
        answers = samples(tmp, docs)
        for doc, rows in zip(docs, answers):
            compiler_check(root, src, doc, rows)
        asyncio.run(editor_check(root, src, docs, answers))
    print(f"compiler check and LSP: {len(docs)} Unicode source files, diagnostic ranges and definitions", flush=True)
