"""Machine-local resource catalog. No downloads, installs or resource execution."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlsplit


def cache_root() -> Path:
    return Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "cache" / "desktop-companion-pets"


def digest(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def check_id(resource_id: str) -> None:
    reserved = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,95}", resource_id) or resource_id in reserved:
        raise ValueError("Use a portable lowercase resource ID, not a path/device name")


def publish_new(path: Path, writer) -> None:
    """Publish complete bytes without replacing any concurrent/existing entry."""
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    pending = Path(temporary)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            writer(stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(pending, path)  # exclusive publication on the same filesystem
    finally:
        pending.unlink(missing_ok=True)  # only this call's owned staging file


def verify(entry: dict) -> dict:
    path = Path(entry["path"])
    if not path.is_absolute() or not path.is_file():
        raise ValueError("Resource is missing or does not name an absolute file")
    if path.stat().st_size != entry["bytes"] or digest(path) != entry["sha256"]:
        raise ValueError("Resource size/hash mismatch; entry and source retained")
    return {"id": entry["id"], "path": str(path), "status": "bytes-match", "sha256": entry["sha256"]}


def list_catalog(root: Path) -> dict:
    entries, errors = [], []
    for path in sorted((root / "catalog").glob("*.json")):
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(entry, dict) or entry.get("id") != path.stem:
                raise ValueError("Catalog record must be an object with matching ID")
            check_id(entry["id"])
            entries.append(entry)
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append({"path": str(path), "error": str(error)})
    return {"root": str(root.resolve()), "entries": entries, "catalogErrors": errors,
            "status": "partial" if errors else "listed-not-verified"}


def register(root: Path, resource_id: str, path: Path, *, kind: str, version: str,
             platform: str, source: str, role: str, copy: bool = False) -> dict:
    check_id(resource_id)
    if not path.is_absolute() or not path.is_file():
        raise ValueError("--path must be an existing absolute file")
    if not all(value.strip() for value in (kind, version, platform, source, role)):
        raise ValueError("Resource metadata cannot be empty")
    url = urlsplit(source)
    if url.scheme in {"http", "https"} and (url.username or url.password or url.query or url.fragment):
        raise ValueError("Use a public canonical source page without credentials/query/fragment")
    original = path.resolve()
    before = original.stat()
    sha = digest(original)
    after = original.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise ValueError("Resource changed while hashing")
    destination = root / "objects" / sha / original.name if copy else original
    if copy:
        if not destination.exists():
            try:
                def copy_bytes(stream):
                    with original.open("rb") as incoming:
                        shutil.copyfileobj(incoming, stream)
                publish_new(destination, copy_bytes)
            except FileExistsError:
                pass  # concurrent writer published; validate instead of replacing
        if destination.stat().st_size != before.st_size or digest(destination) != sha:
            raise ValueError("Shared object mismatch; preserve it for investigation")
    entry = {"schemaVersion": 1, "id": resource_id, "kind": kind, "version": version,
             "platform": platform, "source": source, "role": role,
             "path": str(destination.resolve()), "originalPath": str(original),
             "storage": "shared-object" if copy else "external-reference",
             "bytes": before.st_size, "sha256": sha,
             "registeredAtUtc": datetime.now(timezone.utc).isoformat(),
             "verificationScope": "file bytes only; compatibility/permission/smoke separate"}
    record = root / "catalog" / f"{resource_id}.json"
    try:
        encoded = (json.dumps(entry, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        publish_new(record, lambda stream: stream.write(encoded))
    except FileExistsError:
        existing = json.loads(record.read_text(encoding="utf-8"))
        if not isinstance(existing, dict):
            raise ValueError("Existing catalog record is not an object; retain it for investigation")
        if any(existing.get(key) != value for key, value in entry.items() if key != "registeredAtUtc"):
            raise ValueError("Catalog ID already differs; use a new versioned ID, do not overwrite")
        verify(existing)
        return existing
    return entry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=cache_root())
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    checker = commands.add_parser("verify")
    checker.add_argument("id")
    creator = commands.add_parser("register")
    creator.add_argument("id")
    creator.add_argument("--path", type=Path, required=True)
    for name in ("kind", "version", "platform", "source", "role"):
        creator.add_argument(f"--{name}", required=True)
    creator.add_argument("--copy", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "list":
            result = list_catalog(args.root)
        elif args.command == "verify":
            check_id(args.id)
            result = verify(json.loads((args.root / "catalog" / f"{args.id}.json").read_text(encoding="utf-8")))
        else:
            result = register(args.root, args.id, args.path, kind=args.kind, version=args.version,
                              platform=args.platform, source=args.source, role=args.role, copy=args.copy)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"status": "blocked", "error": str(error)}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
