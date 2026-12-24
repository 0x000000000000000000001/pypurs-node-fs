# pypurs: raw
import asyncio
import base64
import os
import shutil
import sys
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


def _pending_tasks():
    s = sys.modules.get("_pypurs_pending_tasks")
    if s is None:
        s = set()
        sys.modules["_pypurs_pending_tasks"] = s
    return s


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


def _run_async(fn, cb, single_err=False):
    async def _worker():
        try:
            res = await asyncio.to_thread(fn)
        except Exception as exc:
            if single_err:
                cb(exc)
            else:
                cb(exc, None)
            return
        if single_err:
            cb(None)
        else:
            cb(None, res)

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        try:
            res = fn()
        except Exception as exc:
            if single_err:
                cb(exc)
            else:
                cb(exc, None)
            return
        if single_err:
            cb(None)
        else:
            cb(None, res)
        return
    pending = _pending_tasks()
    task = loop.create_task(_worker())
    pending.add(task)
    task.add_done_callback(pending.discard)


def accessImpl(path, mode, cb):
    def _op():
        if not os.access(path, mode):
            raise PermissionError(f"EACCES: permission denied, access '{path}'")

    _run_async(_op, cb, single_err=True)


def copyFileImpl(src, dest, mode, cb):
    def _op():
        if (mode & 1) and os.path.exists(dest):
            raise FileExistsError(f"EEXIST: file already exists, copyfile '{src}' -> '{dest}'")
        shutil.copy2(src, dest)

    _run_async(_op, cb)


def mkdtempImpl(prefix, _encoding, cb):
    def _op():
        d, base = os.path.split(prefix)
        if d:
            return tempfile.mkdtemp(prefix=base, dir=d)
        return os.path.relpath(tempfile.mkdtemp(prefix=base, dir="."), ".")

    _run_async(_op, cb)


def renameImpl(old_path, new_path, cb):
    _run_async(lambda: os.rename(old_path, new_path), cb)


def truncateImpl(path, length, cb):
    _run_async(lambda: os.truncate(path, length), cb)


def chownImpl(path, uid, gid, cb):
    _run_async(lambda: os.chown(path, uid, gid), cb)


def chmodImpl(path, mode, cb):
    _run_async(lambda: os.chmod(path, _parse_mode(mode, 0o666)), cb)


def statImpl(path, cb):
    _run_async(lambda: os.stat(path), cb)


def lstatImpl(path, cb):
    _run_async(lambda: os.lstat(path), cb)


def linkImpl(src, dst, cb):
    _run_async(lambda: os.link(src, dst), cb)


def symlinkImpl(src, dst, _ty, cb):
    _run_async(lambda: os.symlink(src, dst), cb)


def readlinkImpl(path, cb):
    _run_async(lambda: os.readlink(path), cb)


def realpathImpl(path, _cache, cb):
    _run_async(lambda: os.path.realpath(path), cb)


def unlinkImpl(path, cb):
    _run_async(lambda: os.unlink(path), cb)


def rmdirImpl(path, _opts, cb):
    _run_async(lambda: os.rmdir(path), cb)


def rmImpl(path, opts, cb):
    def _op():
        o = opts or {}
        force = bool(o.get("force", False))
        recursive = bool(o.get("recursive", False))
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

    _run_async(_op, cb)


def mkdirImpl(path, opts, cb):
    def _op():
        o = opts or {}
        recursive = bool(o.get("recursive", False))
        mode = _parse_mode(o.get("mode"), 0o777)
        if recursive:
            os.makedirs(path, mode=mode, exist_ok=True)
        else:
            os.mkdir(path, mode=mode)

    _run_async(_op, cb)


def readdirImpl(path, cb):
    _run_async(lambda: os.listdir(path), cb)


def utimesImpl(path, atime, mtime, cb):
    _run_async(lambda: os.utime(path, (atime, mtime)), cb)


def readFileImpl(path, opts, cb):
    def _op():
        with open(path, "rb") as f:
            raw = f.read()
        enc = opts.get("encoding") if isinstance(opts, dict) else None
        if enc:
            return _decode_bytes(raw, enc)
        return memoryview(bytearray(raw))

    _run_async(_op, cb)


def writeFileImpl(path, data, opts, cb):
    def _op():
        enc = opts.get("encoding", "utf8") if isinstance(opts, dict) else "utf8"
        raw = _encode_str(data, enc) if isinstance(data, str) else bytes(data)
        with open(path, "wb") as f:
            f.write(raw)

    _run_async(_op, cb)


def appendFileImpl(path, data, opts, cb):
    def _op():
        enc = opts.get("encoding", "utf8") if isinstance(opts, dict) else "utf8"
        raw = _encode_str(data, enc) if isinstance(data, str) else bytes(data)
        with open(path, "ab") as f:
            f.write(raw)

    _run_async(_op, cb)


def openImpl(path, flags, mode, cb):
    oflags = _FLAG_MAP.get(flags, os.O_RDONLY)
    _run_async(lambda: os.open(path, oflags, _parse_mode(mode, 0o666)), cb)


def readImpl(fd, buf, offset, length, position, cb):
    def _op():
        data = os.pread(fd, length, position) if position is not None else os.read(fd, length)
        n = len(data)
        if n > 0:
            buf[offset : offset + n] = data
        return n

    _run_async(_op, cb)


def writeImpl(fd, buf, offset, length, position, cb):
    def _op():
        chunk = bytes(buf[offset : offset + length])
        return os.pwrite(fd, chunk, position) if position is not None else os.write(fd, chunk)

    _run_async(_op, cb)


def closeImpl(fd, cb):
    _run_async(lambda: os.close(fd), cb)
