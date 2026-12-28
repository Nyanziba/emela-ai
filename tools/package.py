"""Pack the inventoried release files, preserving executable entry points."""

import argparse
import os
import stat
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import catalog
import certificate
import proofdocs
import scoreboard

ROOT = catalog.ROOT
FILES = ROOT / "tools/distribution.txt"
BUNDLE = ROOT / "dist/emela-ai-0.1.0.zip"
COMMANDS = {"api", "check", "evaluate", "certificate", "tools/run"}


def inventory():
    paths = FILES.read_text(encoding="utf-8").splitlines()
    if paths != sorted(set(paths)) or not COMMANDS.issubset(paths):
        raise ValueError("Use a sorted inventory of unique paths including every command")
    for rel in paths:
        src = ROOT / rel
        if (
            not src.is_file()
            or src.resolve() != src
            or ".." in Path(rel).parts
            or not src.is_relative_to(ROOT)
            or any(
                segment in {"target", ".lake", ".git", "dist", "__pycache__"}
                for segment in Path(rel).parts
            )
        ):
            raise ValueError(f"Not a regular distribution file: {rel}")
        mode = 0o755 if rel in COMMANDS else 0o644
        yield "emela-ai/" + rel, src, mode


def write(path):
    with ZipFile(path, "w") as archive:
        for name, source, mode in inventory():
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)


def verify(path):
    with ZipFile(path) as archive:
        if archive.namelist() != [name for name, _, _ in inventory()]:
            raise ValueError("Unexpected or missing files")
        for name, source, mode in inventory():
            if (
                archive.read(name) != source.read_bytes()
                or archive.getinfo(name).external_attr >> 16 != stat.S_IFREG | mode
            ):
                raise ValueError(f"Check contents or permissions of {name}")
        print(f"{len(archive.namelist())} files, SHA-256 {sha256(path.read_bytes()).hexdigest()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the existing archive")
    args = parser.parse_args()
    try:
        proofdocs.write(ROOT / "docs/PROOFS.md", proofdocs.render(), True)
        scoreboard.build(True, False)
        models, roots = certificate.inventory()
        catalog.TARGET.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=catalog.TARGET) as tmp:
            certificate.replay(Path(tmp), models, roots)
            if args.check:
                verify(BUNDLE)
            else:
                draft = Path(tmp) / "bundle.zip"
                write(draft)
                verify(draft)
                BUNDLE.parent.mkdir(exist_ok=True)
                os.replace(draft, BUNDLE)
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
