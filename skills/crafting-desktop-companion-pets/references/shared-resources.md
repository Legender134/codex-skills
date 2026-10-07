# Shared resources: cache before acquisition

Read before downloads, tool setup, or declaring a media capability unavailable.
The shared catalog is machine-local, not a project configuration or permission
grant. Other chats using this skill resolve the same default root:

`$CODEX_HOME/cache/desktop-companion-pets` (fallback: `~/.codex/cache/desktop-companion-pets`).

Use [shared_resources.py](../scripts/shared_resources.py) with an already available
Python. `list` is read-only; an empty catalog does not mean no tools are installed.
Malformed entries are reported in `catalogErrors` with `status: partial`; healthy
entries remain discoverable. Listing does not verify their bytes or readiness.
Check project toolchain records, supplied offline bundles and installed commands
before acquiring anything. Do not reinstall Python just to inspect the catalog.

## One location, without duplicating existing installations

- `catalog/*.json`: discoverable resource ID, version/platform, path, size/hash,
  source/role and verification scope. Prefer registered absolute paths to tools
  already installed elsewhere; this avoids a second copy and preserves their owner.
- `objects/<sha256>/<filename>`: shared bytes for newly acquired generic archives,
  wheels, models or other legitimately reusable files. Acquire only when needed
  and authorized. The helper's explicit `register --copy` can retain an existing
  downloaded file here without moving or deleting its original.
- Character references and run art stay in their existing bounded roots. Catalog
  an authorized reusable reference path if useful, with character/era/allowed-use
  restrictions. Do not put a whole member video, authenticated URL, Cookie,
  browser profile or login secret into a generic tool bundle. Keep generated
  candidates, verdicts and installed-pet backups out of the generic objects pool.

Examples (replace paths; the helper never downloads or executes a resource):

```text
python scripts/shared_resources.py list
python scripts/shared_resources.py verify ffmpeg-win-x64
python scripts/shared_resources.py register ffmpeg-win-x64 --path <absolute-executable> --kind tool --version <observed-version> --platform windows-x64 --source <public-source-page> --role local-video-decode
python scripts/shared_resources.py register media-offline-bundle --path <authorized-local-archive> --kind archive --version <lock-digest> --platform windows-x64 --source <public-source-page> --role offline-toolchain --copy
```

## Cache hit is not readiness or trust

Verify bytes before reuse; check version, host/platform and task compatibility.
An entry records when and how it was observed, not a permanent certification.
An executable hash check is not a complete installation/dependency inventory or
license check. Existing lock-based verifiers still own those checks. In this
project family, inspect the selected checkout's toolchain documentation and
`current.json`/lock; a toolchain may already use
`%LOCALAPPDATA%/DesktopCompanionDev/pet-toolchain`. Do not migrate it merely to
make paths uniform. Source permission and reference-role authority remain separate.

On a stale/missing/corrupt cache hit, retain the entry and report the mismatch;
look for another compatible verified local copy. Do not overwrite a known-good
version or silently weaken a pinned lock. Before a necessary download, record
canonical public source, expected bytes/hash when available, platform, license,
destination and existing authorization. Use the project's downloader/staging and
verification mechanism; register only completed verified artifacts. Incomplete
downloads are not reusable hits. Content-addressed objects and per-ID exclusive
registration avoid overwriting another chat's catalog entry; use a new versioned
ID for an update, then explicitly select that ID in the run state.

Record the resolved catalog root/IDs and actual tool paths in the existing run
state. No PATH, provider, billing, trust, role or concurrency changes are implied.
