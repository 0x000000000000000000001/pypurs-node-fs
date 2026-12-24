# pypurs: raw
import asyncio
import os
import sys


def _stream_cls():
    return sys.modules["_pypurs_stream_cls"]


def _pending_tasks():
    s = sys.modules.get("_pypurs_pending_tasks")
    if s is None:
        s = set()
        sys.modules["_pypurs_pending_tasks"] = s
    return s


def _make_read_stream(path, fd, opts):
    opts = opts or {}
    st = _stream_cls()()
    if opts.get("encoding"):
        st.setEncoding(opts["encoding"])
    start = opts.get("start")
    end = opts.get("end")
    auto_close = opts.get("autoClose", True)
    emit_close = opts.get("emitClose", True)

    def _read_all():
        try:
            if fd is not None:
                if start is not None:
                    os.lseek(fd, start, os.SEEK_SET)
                chunks = []
                remaining = None if end is None else (end - (start or 0) + 1)
                while True:
                    to_read = 65536 if remaining is None else min(65536, remaining)
                    if to_read <= 0:
                        break
                    chunk = os.read(fd, to_read)
                    if not chunk:
                        break
                    chunks.append(chunk)
                    if remaining is not None:
                        remaining -= len(chunk)
                if auto_close:
                    os.close(fd)
                raw = b"".join(chunks)
            else:
                with open(path, "rb") as f:
                    if start is not None:
                        f.seek(start)
                    if end is not None:
                        raw = f.read(end - (start or 0) + 1)
                    else:
                        raw = f.read()
        except Exception as exc:
            st.destroy(exc)
            return
        if raw:
            st.push_bytes(raw)
        st.push_bytes(None)
        if emit_close and not st.closed:
            st.closed = True
            st.emit("close")

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        _read_all()
        return st

    async def _run():
        await asyncio.sleep(0)
        _read_all()

    pending = _pending_tasks()
    t = loop.create_task(_run())
    pending.add(t)
    t.add_done_callback(pending.discard)
    return st


def _make_write_stream(path, fd, opts):
    opts = opts or {}
    auto_close = opts.get("autoClose", True)
    emit_close = opts.get("emitClose", True)
    start = opts.get("start")
    if fd is not None:
        own_fd = fd
        if start is not None:
            os.lseek(own_fd, start, os.SEEK_SET)
    else:
        flags = opts.get("flags", "w")
        oflags = os.O_WRONLY | os.O_CREAT
        if "a" in flags:
            oflags |= os.O_APPEND
        elif "r+" in flags or start is not None:
            oflags = os.O_RDWR | os.O_CREAT
        else:
            oflags |= os.O_TRUNC
        mode = opts.get("mode", 0o666)
        if isinstance(mode, str):
            mode = int(mode, 8)
        own_fd = os.open(path, oflags, mode)
        if start is not None:
            os.lseek(own_fd, start, os.SEEK_SET)

    closed_box = [False]

    def _on_write(_st, raw):
        os.write(own_fd, raw)

    def _on_end(st):
        if auto_close and not closed_box[0]:
            closed_box[0] = True
            os.close(own_fd)
        st.push_bytes(None)
        if emit_close and not st.closed:
            st.closed = True
            st.emit("close")

    st = _stream_cls()(on_write=_on_write, on_end=_on_end)
    if opts.get("encoding"):
        st.setDefaultEncoding(opts["encoding"])
    return st


def createReadStreamImpl(path):
    return _make_read_stream(path, None, None)


def createReadStreamOptsImpl(path, opts):
    return _make_read_stream(path, None, opts)


def fdCreateReadStreamImpl(fd):
    return _make_read_stream(None, fd, None)


def fdCreateReadStreamOptsImpl(fd, opts):
    return _make_read_stream(None, fd, opts)


def createWriteStreamImpl(path):
    return _make_write_stream(path, None, None)


def createWriteStreamOptsImpl(path, opts):
    return _make_write_stream(path, None, opts)


def fdCreateWriteStreamImpl(fd):
    return _make_write_stream(None, fd, None)


def fdCreateWriteStreamOptsImpl(fd, opts):
    return _make_write_stream(None, fd, opts)
