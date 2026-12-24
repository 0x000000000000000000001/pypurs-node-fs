# pypurs: raw
import base64
import os
import shutil
import tempfile

_FLAG_MAP = {
    "r": os.O_RDONLY,
    "r+": os.O_RDWR,
    "rs": os.O_RDONLY | getattr(os, "O_SYNC", 0),
    "rs+": os.O_RDWR | getattr(os, "O_SYNC", 0),
    "sr": os.O_RDONLY | getattr(os, "O_SYNC", 0),
    "sr+": os.O_RDWR | getattr(os, "O_SYNC", 0),
    "w": os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
    "wx": os.O_WRONLY | os.O_CREAT | os.O_EXCL,
    "xw": os.O_WRONLY | os.O_CREAT | os.O_EXCL,
    "w+": os.O_RDWR | os.O_CREAT | os.O_TRUNC,
    "wx+": os.O_RDWR | os.O_CREAT | os.O_EXCL,
    "xw+": os.O_RDWR | os.O_CREAT | os.O_EXCL,
    "a": os.O_WRONLY | os.O_CREAT | os.O_APPEND,
    "ax": os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_EXCL,
    "xa": os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_EXCL,
    "a+": os.O_RDWR | os.O_CREAT | os.O_APPEND,
    "ax+": os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_EXCL,
    "xa+": os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_EXCL,
}


def _encode_str(s: str, enc: str) -> bytes:
    e = (enc or "utf8").lower().replace("-", "")
    if e in ("utf8", "utf_8"):
        return s.encode("utf-8")
    if e == "ascii":
        return bytes(ord(c) & 0x7F for c in s)
    if e in ("latin1", "binary"):
        return bytes(ord(c) & 0xFF for c in s)
    if e in ("utf16le", "ucs2"):
        return s.encode("utf-16-le", "surrogatepass")
    if e == "hex":
        return bytes.fromhex(s[: len(s) - (len(s) % 2)])
    if e == "base64":
        return base64.b64decode(s + "=" * ((4 - (len(s) % 4)) % 4))
    if e == "base64url":
        return base64.urlsafe_b64decode(s + "=" * ((4 - (len(s) % 4)) % 4))
    return s.encode("utf-8")


def _decode_bytes(raw: bytes, enc: str) -> str:
    e = (enc or "utf8").lower().replace("-", "")
    if e in ("utf8", "utf_8"):
        return raw.decode("utf-8", "replace")
    if e == "ascii":
        return "".join(chr(x & 0x7F) for x in raw)
    if e in ("latin1", "binary"):
        return raw.decode("latin1")
    if e in ("utf16le", "ucs2"):
        return raw[: len(raw) - (len(raw) % 2)].decode("utf-16-le", "replace")
    if e == "hex":
        return raw.hex()
    if e == "base64":
        return base64.b64encode(raw).decode("ascii")
    if e == "base64url":
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    return raw.decode("utf-8", "replace")


def _parse_mode(mode, default=0o777):
    if mode is None:
        return default
    if isinstance(mode, str):
        return int(mode, 8)
    return int(mode)


def accessImpl(path, mode):
    if not os.access(path, mode):
        raise PermissionError(f"EACCES: permission denied, access '{path}'")


def copyFileImpl(src, dest, mode):
    if (mode & 1) and os.path.exists(dest):
        raise FileExistsError(f"EEXIST: file already exists, copyfile '{src}' -> '{dest}'")
    shutil.copy2(src, dest)


def mkdtempImpl(prefix, _encoding="utf8"):
    d, base = os.path.split(prefix)
    if d:
        return tempfile.mkdtemp(prefix=base, dir=d)
    full = tempfile.mkdtemp(prefix=base, dir=".")
    return os.path.relpath(full, ".")


def renameSyncImpl(old_path, new_path):
    os.rename(old_path, new_path)


def truncateSyncImpl(path, length):
    os.truncate(path, length)


def chownSyncImpl(path, uid, gid):
    os.chown(path, uid, gid)


def chmodSyncImpl(path, mode):
    os.chmod(path, _parse_mode(mode, 0o666))


def statSyncImpl(path):
    return os.stat(path)


def lstatSyncImpl(path):
    return os.lstat(path)


def linkSyncImpl(src, dst):
    os.link(src, dst)


def symlinkSyncImpl(src, dst, _ty=None):
    os.symlink(src, dst)


def readlinkSyncImpl(path):
    return os.readlink(path)


def realpathSyncImpl(path, _cache=None):
    return os.path.realpath(path)


def unlinkSyncImpl(path):
    os.unlink(path)


def rmdirSyncImpl(path, _opts=None):
    os.rmdir(path)


def rmSyncImpl(path, opts=None):
    opts = opts or {}
    force = bool(opts.get("force", False))
    recursive = bool(opts.get("recursive", False))
    if not os.path.lexists(path):
        if force:
            return
        raise FileNotFoundError(f"ENOENT: no such file or directory, rm '{path}'")
    if os.path.isdir(path) and not os.path.islink(path):
        if recursive:
            shutil.rmtree(path)
        else:
            os.rmdir(path)
    else:
        os.unlink(path)


def mkdirSyncImpl(path, opts=None):
    opts = opts or {}
    recursive = bool(opts.get("recursive", False))
    mode = _parse_mode(opts.get("mode"), 0o777)
    if recursive:
        os.makedirs(path, mode=mode, exist_ok=True)
    else:
        os.mkdir(path, mode=mode)


def readdirSyncImpl(path):
    return os.listdir(path)


def utimesSyncImpl(path, atime, mtime):
    os.utime(path, (atime, mtime))


def readFileSyncImpl(path, opts=None):
    opts = opts or {}
    with open(path, "rb") as f:
        raw = f.read()
    enc = opts.get("encoding") if isinstance(opts, dict) else None
    if enc:
        return _decode_bytes(raw, enc)
    return memoryview(bytearray(raw))


def writeFileSyncImpl(path, data, opts=None):
    opts = opts or {}
    enc = opts.get("encoding", "utf8") if isinstance(opts, dict) else "utf8"
    raw = _encode_str(data, enc) if isinstance(data, str) else bytes(data)
    with open(path, "wb") as f:
        f.write(raw)


def appendFileSyncImpl(path, data, opts=None):
    opts = opts or {}
    enc = opts.get("encoding", "utf8") if isinstance(opts, dict) else "utf8"
    raw = _encode_str(data, enc) if isinstance(data, str) else bytes(data)
    with open(path, "ab") as f:
        f.write(raw)


def existsSyncImpl(path):
    return os.path.exists(path)


def openSyncImpl(path, flags, mode=None):
    oflags = _FLAG_MAP.get(flags, os.O_RDONLY)
    return os.open(path, oflags, _parse_mode(mode, 0o666))


def readSyncImpl(fd, buf, offset, length, position=None):
    data = os.pread(fd, length, position) if position is not None else os.read(fd, length)
    n = len(data)
    if n > 0:
        buf[offset : offset + n] = data
    return n


def writeSyncImpl(fd, buf, offset, length, position=None):
    chunk = bytes(buf[offset : offset + length])
    if position is not None:
        return os.pwrite(fd, chunk, position)
    return os.write(fd, chunk)


def fsyncSyncImpl(fd):
    os.fsync(fd)


def closeSyncImpl(fd):
    os.close(fd)
