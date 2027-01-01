"""Stage immutable server libraries without sharing writable installation files."""
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def protected(path):
    import ctypes
    from ctypes import wintypes

    info = os.stat(path, follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode) or info.st_file_attributes & (
            stat.FILE_ATTRIBUTE_REPARSE_POINT | stat.FILE_ATTRIBUTE_READONLY):
        return False
    # OPEN_EXISTING never truncates. Check both rights separately so a sharing
    # violation or denial of some unrelated GENERIC_WRITE right cannot pass.
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create.restype = wintypes.HANDLE
    for access in (2, 4):  # FILE_WRITE_DATA, FILE_APPEND_DATA
        handle = create(str(path), access, 7, None, 3, 0x00200000, None)
        if handle != wintypes.HANDLE(-1).value:
            kernel.CloseHandle(wintypes.HANDLE(handle))
            return False
        if ctypes.get_last_error() != 5:  # ERROR_ACCESS_DENIED
            return False
    return True


def publish(source, pool, digest):
    """Only seal a fresh copy. Never change ACLs on a source or existing object."""
    pool.mkdir(exist_ok=True)
    if pool.resolve() != pool or os.lstat(pool).st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise OSError("Unexpected link in server JAR cache")
    obj = pool / digest
    if not obj.exists():
        with tempfile.NamedTemporaryFile(dir=pool, delete=False) as tmp:
            staging = Path(tmp.name)
        try:
            shutil.copyfile(source, staging)
            # Deny data writes and appends, but permit unlinking an instance.
            # The Windows read-only attribute alone would prevent normal cleanup.
            subprocess.run([os.path.join(os.environ["SystemRoot"], "System32", "icacls.exe"),
                            staging, "/deny", "*S-1-1-0:(WD,AD)"], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           creationflags=subprocess.CREATE_NO_WINDOW)
            if not protected(staging) or sha256(staging) != digest:
                raise OSError("Failed to seal server JAR")
            try:
                os.link(staging, obj)
            except FileExistsError:
                pass  # A concurrent run published the same digest.
        finally:
            staging.unlink()
    if not protected(obj) or sha256(obj) != digest:
        raise OSError("Invalid server JAR cache entry")
    return obj


def copy_library(source, destination, *, pool):
    """copytree callback for a new Forge libraries tree only."""
    src = Path(source)
    if (os.name == "nt" and src.suffix.lower() == ".jar" and not src.is_symlink()
            and pool.drive.lower() == Path(destination).absolute().drive.lower()):
        try:
            obj = publish(src, pool, sha256(src))
            os.link(obj, destination)
            return destination
        except (OSError, subprocess.CalledProcessError):
            # Unsupported ACLs, link limit, cross-volume staging, or a bad cache.
            pass
    # Never overwrite a file another creator has published (possibly a link).
    with open(source, "rb") as inp, open(destination, "xb") as out:
        shutil.copyfileobj(inp, out)
    shutil.copystat(source, destination)
    return destination
