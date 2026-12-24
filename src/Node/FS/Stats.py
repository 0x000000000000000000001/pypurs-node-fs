# pypurs: raw
import stat as _stat
import sys


def _mk_jsdate(ms: float):
    cls = sys.modules.get("_pypurs_jsdate_cls")
    if cls is not None:
        return cls(ms)
    return ms


def showStatsObj(s):
    return repr(s)


def isBlockDeviceImpl(s):
    return _stat.S_ISBLK(s.st_mode)


def isCharacterDeviceImpl(s):
    return _stat.S_ISCHR(s.st_mode)


def isDirectoryImpl(s):
    return _stat.S_ISDIR(s.st_mode)


def isFIFOImpl(s):
    return _stat.S_ISFIFO(s.st_mode)


def isFileImpl(s):
    return _stat.S_ISREG(s.st_mode)


def isSocketImpl(s):
    return _stat.S_ISSOCK(s.st_mode)


def isSymbolicLinkImpl(s):
    return _stat.S_ISLNK(s.st_mode)


def devImpl(s):
    return float(s.st_dev)


def inodeImpl(s):
    return float(s.st_ino)


def modeImpl(s):
    return float(s.st_mode)


def nlinkImpl(s):
    return float(s.st_nlink)


def uidImpl(s):
    return float(s.st_uid)


def gidImpl(s):
    return float(s.st_gid)


def rdevImpl(s):
    return float(getattr(s, "st_rdev", 0))


def sizeImpl(s):
    return float(s.st_size)


def blkSizeImpl(s):
    return float(getattr(s, "st_blksize", 4096))


def blocksImpl(s):
    return float(getattr(s, "st_blocks", 0))


def accessedTimeMsImpl(s):
    return float(s.st_atime * 1000.0)


def modifiedTimeMsImpl(s):
    return float(s.st_mtime * 1000.0)


def statusChangedTimeMsImpl(s):
    return float(s.st_ctime * 1000.0)


def birthtimeMsImpl(s):
    bt = getattr(s, "st_birthtime", s.st_ctime)
    return float(bt * 1000.0)


def accessedTimeImpl(s):
    return _mk_jsdate(s.st_atime * 1000.0)


def modifiedTimeImpl(s):
    return _mk_jsdate(s.st_mtime * 1000.0)


def statusChangedTimeImpl(s):
    return _mk_jsdate(s.st_ctime * 1000.0)


def birthTimeImpl(s):
    bt = getattr(s, "st_birthtime", s.st_ctime)
    return _mk_jsdate(bt * 1000.0)
