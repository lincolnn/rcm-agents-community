"""Validate a release source ZIP against the policy from the trusted checkout."""
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile

POLICY = Path(__file__).with_name("files.json")
ROOT = re.compile(r"rcm-agents-\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?")
MAX_BYTES = 32 * 1024 * 1024


class Rejected(ValueError):
    pass


def check(archive):
    approved = json.loads(POLICY.read_text())
    seen = set()
    roots = set()
    total = 0
    # Scan as text without path-based exclusions (including lockfiles). Never
    # execute archive contents or extract archive-controlled paths to disk.
    with tempfile.TemporaryFile() as scan, ZipFile(archive) as z:
        for entry in z.infolist():
            name = entry.filename.removesuffix("/")
            root, *parts = name.split("/")
            roots.add(root)
            if not ROOT.fullmatch(root) or len(roots) != 1:
                raise Rejected("unexpected release root")
            path = "/".join(parts)
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if entry.is_dir():
                if mode not in (0, stat.S_IFDIR) or (parts and not any(
                    item.startswith(path + "/") for item in approved
                )):
                    raise Rejected("unapproved directory")
                continue
            if path not in approved or path in seen or mode not in (0, stat.S_IFREG):
                raise Rejected("unapproved, duplicate, or non-regular file")
            if any(p.lower().startswith(".env") for p in parts) and path != ".env.example":
                raise Rejected("environment file")
            seen.add(path)
            total += entry.file_size
            if total > MAX_BYTES:
                raise Rejected("archive exceeds inspection size limit")
            data = z.read(entry)
            digest = approved[path]
            if digest and hashlib.sha256(data).hexdigest() != digest:
                raise Rejected("reviewed data or binary content changed")
            if path == "src/assets/hero.png" and digest:
                continue  # Exact bytes of the reviewed image.
            if b"\x00" in data:
                raise Rejected("unexpected binary content")
            data.decode("utf-8")
            # Also reject recognizable token formats regardless of entropy.
            if re.search(rb"(?:gh[pousr]_[A-Za-z0-9]{36,}|sk-ant-[A-Za-z0-9_-]{32,}|-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----)", data):
                raise Rejected("secret detected")
            scan.write(data + b"\n")
        if not {"package.json", "package-lock.json", "LICENSE"} <= seen:
            raise Rejected("missing release source metadata")
        scan.seek(0)
        with tempfile.TemporaryDirectory() as clean:
            config = Path(clean, "scanner.toml")
            config.write_text("[extend]\nuseDefault = true\n")
            result = subprocess.run(
                ["gitleaks", "stdin", "--config", str(config), "--ignore-gitleaks-allow",
                 "--redact", "--no-banner", "--exit-code", "42"],
                stdin=scan, cwd=clean, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        if result.returncode == 42:
            raise Rejected("secret detected")
        if result.returncode:
            raise Rejected("secret scanner failed")
    print(f"Release ZIP passed: {len(seen)} approved files checked.")


if __name__ == "__main__":
    try:
        check(sys.argv[1])
    except Rejected as error:
        sys.exit(f"Release ZIP rejected: {error}")
    except Exception:
        sys.exit("Release ZIP rejected: unable to complete inspection")
