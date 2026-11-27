"""Standard-library acquisition and integrity checks for the immutable v1.0.0 ZIP.

No scientific source is rewritten. The archive and its manifest are independently
pinned here; extraction is staged and published locally only after every file
has passed verification. An existing modified bundle is never replaced.
"""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import ssl
import stat
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile

CHECKOUT_ROOT = Path(__file__).resolve().parents[1]
BUNDLE_HOME = CHECKOUT_ROOT / "reproduction_bundle"
ARCHIVE_ROOT = "beyond-deletion-stability"
BUNDLE_ROOT = BUNDLE_HOME / ARCHIVE_ROOT
ARCHIVE_NAME = "Beyond_Deletion_Stability_Reproducibility_v1.0.0.zip"
ARCHIVE_URL = (
    "https://github.com/utharamhealthtech/beyond-deletion-stability/"
    "releases/download/v1.0.0/" + ARCHIVE_NAME
)
ARCHIVE_BYTES = 41_596_024
ARCHIVE_SHA256 = "29f8cb75d97fb7033c38105568f0a5fcd00e715ac6f578aa2975b543d950770f"
MANIFEST_NAME = "MANIFEST.sha256.json"
MANIFEST_SHA256 = "08dae146138ba0d15e83f69ae4a2d0e6c2bcb97be29e4370f951d79868c9eb3a"
MANIFEST_ENTRIES = 1_644
UNCOMPRESSED_BYTES = 71_960_890
CHUNK_BYTES = 1024 * 1024


class BundleError(RuntimeError):
    """The pinned release could not be obtained or safely verified."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _relative_parts(name: str) -> tuple[str, ...]:
    # Reject POSIX traversal, Windows separators/drives and noncanonical paths.
    if not isinstance(name, str) or not name or "\\" in name or ":" in name or "\x00" in name:
        raise BundleError("Unsafe or invalid path in release metadata.")
    parts = tuple(name.split("/"))
    if any(part in ("", ".", "..") or part.endswith((".", " ")) for part in parts):
        raise BundleError("Unsafe or noncanonical path in release metadata.")
    if PurePosixPath(name).is_absolute():
        raise BundleError("Absolute path in release metadata.")
    return parts


def _regular_file(path: Path) -> None:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError as error:
        raise BundleError(f"Required file is missing: {path}") from error
    if not stat.S_ISREG(mode):
        raise BundleError(f"Expected a regular file, not a symlink or special file: {path}")


def _plain_directory(path: Path, *, create: bool = False) -> None:
    if path.is_symlink():
        raise BundleError(f"Symlink directories are not allowed: {path}")
    if create:
        path.mkdir(exist_ok=True)
    if not path.is_dir():
        raise BundleError(f"Expected a directory: {path}")


def verify_archive(path: Path) -> None:
    """Require the exact preserved ZIP before examining or extracting its contents."""
    _regular_file(path)
    if path.stat().st_size != ARCHIVE_BYTES or _sha256(path) != ARCHIVE_SHA256:
        raise BundleError(
            f"Archive size or SHA256 does not match frozen v1.0.0: {path}. "
            "The file was not extracted or replaced."
        )


def _manifest_rows(raw: bytes) -> dict[str, dict]:
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise BundleError("The release manifest differs from the pinned v1.0.0 manifest.")
    try:
        manifest = json.loads(raw)
        rows = manifest["files"]
        if manifest["algorithm"] != "sha256" or len(rows) != MANIFEST_ENTRIES:
            raise ValueError("Unexpected manifest format or entry count.")
        result = {}
        for row in rows:
            name = row["path"]
            _relative_parts(name)
            if name == MANIFEST_NAME or name in result:
                raise ValueError("Duplicate or self-referential manifest entry.")
            if type(row["size_bytes"]) is not int or row["size_bytes"] < 0:
                raise ValueError("Invalid manifest byte count.")
            if not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]):
                raise ValueError("Invalid manifest hash.")
            result[name] = row
        return result
    except (KeyError, TypeError, ValueError) as error:
        raise BundleError(f"Invalid release manifest: {error}") from error


def verify_bundle(root: Path = BUNDLE_ROOT) -> dict:
    """Check the pinned manifest, every archived byte, and exact file inventory."""
    root = Path(root).absolute()
    _plain_directory(root)
    manifest_path = root / MANIFEST_NAME
    _regular_file(manifest_path)
    rows = _manifest_rows(manifest_path.read_bytes())
    expected_files = set(rows) | {MANIFEST_NAME}
    expected_dirs = set()
    for name in expected_files:
        parts = _relative_parts(name)
        expected_dirs.update("/".join(parts[:index]) for index in range(1, len(parts)))

    actual_files = set()
    actual_dirs = set()
    for current, directories, files in os.walk(root, followlinks=False):
        current_path = Path(current)
        for name in directories:
            path = current_path / name
            _plain_directory(path)
            actual_dirs.add(path.relative_to(root).as_posix())
        for name in files:
            path = current_path / name
            _regular_file(path)
            actual_files.add(path.relative_to(root).as_posix())
    if actual_files != expected_files or actual_dirs != expected_dirs:
        raise BundleError(
            "Extracted bundle inventory differs from frozen v1.0.0 "
            f"({len(expected_files - actual_files)} missing files, "
            f"{len(actual_files - expected_files)} extra files, "
            f"{len(actual_dirs - expected_dirs)} extra directories). "
            "It was not overwritten; preserve any local work and use a fresh bundle location."
        )
    for name, row in rows.items():
        path = root.joinpath(*_relative_parts(name))
        if path.stat().st_size != row["size_bytes"] or _sha256(path) != row["sha256"]:
            raise BundleError(
                f"Extracted release file has changed: {name}. "
                "The bundle was not overwritten; preserve local changes before restoring it."
            )
    return {
        "status": "PASS", "files_checked": len(rows),
        "total_files_including_manifest": len(expected_files),
        "manifest_sha256": MANIFEST_SHA256,
        "release_archive_sha256": ARCHIVE_SHA256,
        "scope": "pinned v1.0.0 manifest and exact file inventory; not independent timestamp attestation",
    }


class _HTTPSRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        if urllib.parse.urlsplit(new_url).scheme.lower() != "https":
            raise BundleError("Refusing a release download redirect to a non-HTTPS URL.")
        return super().redirect_request(request, fp, code, message, headers, new_url)


def _download_archive(cache: Path) -> Path:
    cached = cache / ARCHIVE_NAME
    if cached.exists() or cached.is_symlink():
        verify_archive(cached)
        return cached
    opener = urllib.request.build_opener(
        _HTTPSRedirectHandler(),
        urllib.request.HTTPSHandler(context=ssl.create_default_context()),
    )
    request = urllib.request.Request(
        ARCHIVE_URL,
        headers={"User-Agent": "Beyond-Deletion-Stability-Reproduction/1.0.0",
                 "Accept": "application/octet-stream", "Accept-Encoding": "identity"},
    )
    print(f"Downloading the pinned v1.0.0 bundle ({ARCHIVE_BYTES:,} bytes)...", flush=True)
    fd, temporary_name = tempfile.mkstemp(prefix=".download-", suffix=".zip", dir=cache)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as target, opener.open(request, timeout=60) as response:
            if urllib.parse.urlsplit(response.geturl()).scheme.lower() != "https":
                raise BundleError("The release download did not use HTTPS.")
            length = response.headers.get("Content-Length")
            if length is not None and int(length) != ARCHIVE_BYTES:
                raise BundleError("Release server returned an unexpected archive length.")
            downloaded = 0
            for chunk in iter(lambda: response.read(CHUNK_BYTES), b""):
                downloaded += len(chunk)
                if downloaded > ARCHIVE_BYTES:
                    raise BundleError("Release download exceeded the pinned archive size.")
                target.write(chunk)
        verify_archive(temporary)
        if cached.exists() or cached.is_symlink():
            verify_archive(cached)
        else:
            temporary.rename(cached)
        return cached
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise BundleError(
            f"Could not download frozen v1.0.0: {error}. "
            "Download the release asset separately and pass --archive PATH for offline use."
        ) from error
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def _installation_lock():
    lock = BUNDLE_HOME / ".installation.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise BundleError(
            f"Bundle installation is locked: {lock}. Wait for another launcher to finish. "
            "After an interrupted installation, remove this lock only when no launcher is running."
        ) from error
    os.close(fd)
    try:
        yield
    finally:
        lock.unlink(missing_ok=True)


def _extract_archive(archive: Path, destination_parent: Path) -> Path:
    verify_archive(archive)
    try:
        with zipfile.ZipFile(archive) as zipped:
            entries = zipped.infolist()
            if len(entries) != MANIFEST_ENTRIES + 1:
                raise BundleError("Unexpected number of ZIP entries.")
            seen = set()
            for entry in entries:
                parts = _relative_parts(entry.filename)
                if entry.orig_filename != entry.filename or parts[0] != ARCHIVE_ROOT or len(parts) < 2:
                    raise BundleError("ZIP entry lies outside the required archive root.")
                if entry.filename in seen:
                    raise BundleError("Duplicate ZIP entry.")
                seen.add(entry.filename)
                mode = entry.external_attr >> 16
                if entry.is_dir() or stat.S_IFMT(mode) not in (0, stat.S_IFREG) or entry.flag_bits & 1:
                    raise BundleError("ZIP contains a symlink, special file, directory entry, or encryption.")
            if sum(entry.file_size for entry in entries) != UNCOMPRESSED_BYTES:
                raise BundleError("Unexpected uncompressed ZIP size.")
            rows = _manifest_rows(zipped.read(f"{ARCHIVE_ROOT}/{MANIFEST_NAME}"))
            expected = {f"{ARCHIVE_ROOT}/{name}" for name in rows} | {f"{ARCHIVE_ROOT}/{MANIFEST_NAME}"}
            if seen != expected:
                raise BundleError("ZIP inventory does not match its pinned manifest.")
            for entry in entries:
                relative = entry.filename[len(ARCHIVE_ROOT) + 1:]
                if relative in rows and entry.file_size != rows[relative]["size_bytes"]:
                    raise BundleError("ZIP member size differs from its manifest.")
                target = destination_parent.joinpath(*_relative_parts(entry.filename))
                target.parent.mkdir(parents=True, exist_ok=True)
                with zipped.open(entry) as source, target.open("xb") as sink:
                    shutil.copyfileobj(source, sink, CHUNK_BYTES)
    except (zipfile.BadZipFile, KeyError) as error:
        raise BundleError(f"Invalid release ZIP: {error}") from error
    root = destination_parent / ARCHIVE_ROOT
    verify_bundle(root)
    return root


def ensure_bundle(archive: Path | None = None) -> Path:
    """Return a verified bundle; obtain it once, without replacing modified files."""
    supplied = archive.expanduser().absolute() if archive is not None else None
    if supplied is not None:
        verify_archive(supplied)
    _plain_directory(BUNDLE_HOME, create=True)
    if BUNDLE_ROOT.exists() or BUNDLE_ROOT.is_symlink():
        verify_bundle(BUNDLE_ROOT)
        print(f"Verified and reused v1.0.0 bundle ({MANIFEST_ENTRIES:,} manifest entries).", flush=True)
        return BUNDLE_ROOT
    with _installation_lock():
        if BUNDLE_ROOT.exists() or BUNDLE_ROOT.is_symlink():
            verify_bundle(BUNDLE_ROOT)
            return BUNDLE_ROOT
        cache = BUNDLE_HOME / "cache"
        _plain_directory(cache, create=True)
        source = supplied if supplied is not None else _download_archive(cache)
        with tempfile.TemporaryDirectory(prefix=".extract-", dir=BUNDLE_HOME) as staging:
            staged_root = _extract_archive(source, Path(staging))
            if BUNDLE_ROOT.exists() or BUNDLE_ROOT.is_symlink():
                raise BundleError("Bundle destination appeared during extraction; it was not overwritten.")
            staged_root.rename(BUNDLE_ROOT)
    print(f"Extracted and verified v1.0.0 bundle ({MANIFEST_ENTRIES:,} manifest entries).", flush=True)
    return BUNDLE_ROOT
