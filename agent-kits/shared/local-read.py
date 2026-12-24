#!/usr/bin/env python3
"""Bounded read-only access to regular UTF-8 project files for local views."""
import ntpath
import hashlib
import os
from pathlib import Path
import stat

MAX_BYTES = 256 * 1024
MAX_SORTED_NAMES = 4096   # names read before an ordered cut (`newest_first`)
_WINDOWS_READ = os.name == 'nt'


def check_json_depth(data, maximum=32):
    """Enforce a structural budget independently of JSON parser/encoder recursion."""
    pending = [(data, 0)]
    while pending:
        value, depth = pending.pop()
        if depth > maximum:
            raise RecursionError('JSON nesting budget exceeded')
        children = value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()
        pending.extend((child, depth + 1) for child in children if isinstance(child, (dict, list)))


class _ReadStatus(ValueError):
    """Only deliberately assigned status codes may leave this module."""


def _result(status, text=None, size=0):
    return {'status': status, 'text': text, 'bytes': size}


def _redirected(info):
    if stat.S_ISLNK(info.st_mode):
        return True
    if not getattr(info, 'st_file_attributes', 0) & 0x400:
        return False
    # Cloud placeholders describe storage, whereas junctions and symlinks redirect.
    return (getattr(info, 'st_reparse_tag', 0) & 0xFFFF0FFF) != 0x9000001A


def _identity(info):
    return info.st_dev, info.st_ino, stat.S_IFMT(info.st_mode)


def _generation(info):
    return info.st_size, info.st_mtime_ns, info.st_ctime_ns


def _content_stamp(info):
    """Only ctime may differ when considering a bounded Windows reread."""
    return (_identity(info), info.st_mode, info.st_nlink, info.st_size, info.st_mtime_ns,
            getattr(info, 'st_birthtime_ns', None), getattr(info, 'st_file_attributes', None),
            getattr(info, 'st_reparse_tag', None))


def _paths(root, relative, *, resolved=False):
    if not isinstance(relative, str) or not relative or '\x00' in relative:
        raise ValueError('invalid_path')
    relative = relative.replace('\\', '/')
    if ntpath.splitdrive(relative)[0] or relative.startswith('/') or ':' in relative:
        raise ValueError('invalid_path')
    parts = relative.split('/')
    if any(part in ('', '.', '..') for part in parts):
        raise ValueError('invalid_path')
    # fix3 (B): the project root is the trust anchor, resolved ONCE (a `/tmp` of macOS, a linked
    # `~/code` or a Windows junction above it is the user's choice); below it, redirects stay refused.
    root = Path(root) if resolved else Path(os.path.realpath(os.path.abspath(root)))
    target = root.joinpath(*parts)
    return root, target


def _checked(root, target):
    """Snapshot every ancestor from the (resolved) root down without following redirects; keep
    directory identities. Components above the root are not checked: the root is the anchor."""
    ancestors = [path for path in list(reversed(target.parent.parents)) + [target.parent]
                 if path == root or root in path.parents]
    snapshots = []
    for path in ancestors:
        info = os.lstat(path)
        if _redirected(info):
            raise _ReadStatus('redirected_path')
        if not stat.S_ISDIR(info.st_mode):
            raise _ReadStatus('not_regular')
        snapshots.append((path, _identity(info)))
    info = os.lstat(target)
    if _redirected(info):
        raise _ReadStatus('redirected_path')
    return info, snapshots


def _unchanged(snapshots):
    for path, identity in snapshots:
        info = os.lstat(path)
        if _redirected(info) or _identity(info) != identity:
            return False
    return True


def read_bytes(root, relative, *, max_bytes=MAX_BYTES, include_digest=False, include_identity=False, prefix=False,
               _checked_parent=None, _checked_identity=None):
    """Return an explicit status; never echo exception text, write files or follow redirects.

    File and parent identity checks run before reading the descriptor; reads are
    bounded. Optional digest, identity and generation refer to that descriptor.
    A Windows ctime-only change permits one same-descriptor reread: all other
    stamps must match, bytes must be identical, and the final generation stable.
    Both reads share max_bytes + 1; `bytes` reports their cumulative consumption.
    These observations do not establish an atomic snapshot across multiple files.
    A batch supplying an identity from a validated native inventory must recheck
    that inventory before accepting its results. The opened descriptor is still
    checked before reading any bytes.
    With `prefix=True` a larger file is not `too_large`: only its first max_bytes
    bytes are read, `truncated` says whether more exist and `size` gives its size
    (a header reader; the caller decides whether a prefix is enough).
    """
    def _result(status, data=None, size=0):
        return {'status': status, 'data': data, 'bytes': size}

    if (type(include_digest) is not bool or type(include_identity) is not bool or type(prefix) is not bool
            or (_checked_identity is not None and _checked_parent is None)):
        return _result('invalid_options')
    if type(max_bytes) is not int or max_bytes <= 0:
        return _result('invalid_limit')
    try:
        root, target = _paths(root, relative, resolved=_checked_parent is not None)
    except (TypeError, ValueError, OSError):
        return _result('invalid_path')
    fd = None
    descriptor_opened = False
    read_cost = 0
    try:
        if _checked_parent is None:
            # Distinguish a missing root from a missing entry without following root links.
            root_info = os.lstat(root)
            if _redirected(root_info):
                return _result('redirected_path')
            if not stat.S_ISDIR(root_info.st_mode):
                return _result('root_unavailable')
        elif not root.is_absolute() or target.parent != _checked_parent:
            return _result('invalid_path')
    except OSError:
        return _result('root_unavailable')
    try:
        if _checked_parent is None:
            info, snapshots = _checked(root, target)
        elif _checked_identity is None:
            # The batch caller checks the parent chain before and after the batch.
            info, snapshots = os.lstat(target), []
            if _redirected(info):
                return _result('redirected_path')
        else:
            info, snapshots = None, []
        if info is not None:
            if not stat.S_ISREG(info.st_mode):
                return _result('not_regular')
            if info.st_size > max_bytes and not prefix:
                return _result('too_large')
        expected = _checked_identity if info is None else _identity(info)
        flags = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0) | getattr(os, 'O_BINARY', 0)
        fd = os.open(target, flags)
        descriptor_opened = True
        opened = os.fstat(fd)
        if _identity(opened) != expected or not _unchanged(snapshots):
            return _result('changed_path')
        if opened.st_size > max_bytes and not prefix:
            return _result('too_large')
        with os.fdopen(fd, 'rb') as handle:
            fd = None
            # A failed read may have consumed part of this allocation; charge it
            # conservatively instead of allowing callers to retry for free.
            read_cost = max_bytes + 1
            raw = handle.read(max_bytes if prefix else max_bytes + 1)
            read_cost = len(raw)
            after = os.fstat(handle.fileno())
            observed_paths = snapshots + [(target, expected)] if info is not None else []
            if _identity(after) != _identity(opened) or not _unchanged(observed_paths):
                return _result('changed_path', size=read_cost)
            if _generation(after) != _generation(opened):
                if (prefix or not _WINDOWS_READ or _content_stamp(after) != _content_stamp(opened)
                        or after.st_ctime_ns == opened.st_ctime_ns or 2 * len(raw) > max_bytes):
                    return _result('changed_path', size=read_cost)
                repeat_start = os.fstat(handle.fileno())
                if (_content_stamp(repeat_start) != _content_stamp(opened)
                        or not _unchanged(observed_paths)):
                    return _result('changed_path', size=read_cost)
                handle.seek(0)
                consumed = read_cost
                remaining = max_bytes + 1 - consumed
                read_cost = consumed + remaining  # Reserve only the remaining allocation on failure.
                repeated = handle.read(remaining)
                read_cost = consumed + len(repeated)
                after = os.fstat(handle.fileno())
                if (raw != repeated or _identity(after) != _identity(repeat_start)
                        or _generation(after) != _generation(repeat_start)
                        or not _unchanged(observed_paths)):
                    return _result('changed_path', size=read_cost)
        if len(raw) > max_bytes:
            return _result('too_large', size=read_cost)
        result = _result('ok', raw, read_cost)
        if prefix:
            result['truncated'] = after.st_size > len(raw)
            result['size'] = after.st_size
        if include_digest:
            result['sha256'] = hashlib.sha256(raw).hexdigest()
        if include_identity:
            result['identity'] = _identity(after)
            result['generation'] = _generation(after)
        return result
    except FileNotFoundError:
        return _result('changed_path' if descriptor_opened else 'not_found', size=read_cost)
    except _ReadStatus as exc:
        return _result(str(exc), size=read_cost)
    except (OSError, ValueError):
        return _result('unreadable', size=read_cost)
    finally:
        if fd is not None:
            os.close(fd)


def read_text(root, relative, *, max_bytes=MAX_BYTES, include_digest=False, include_identity=False,
              prefix=False, _checked_parent=None, _checked_identity=None):
    """Decode the same bounded, validated bytes without changing their optional digest.

    A truncated prefix may end inside a UTF-8 sequence: only that incomplete tail
    (at most three bytes) is dropped; any other invalid byte stays an error."""
    raw = read_bytes(root, relative, max_bytes=max_bytes, include_digest=include_digest,
                     include_identity=include_identity, prefix=prefix, _checked_parent=_checked_parent,
                     _checked_identity=_checked_identity)
    if raw['status'] != 'ok':
        return _result(raw['status'], size=raw['bytes'])
    data = raw['data']
    text = None
    for cut in range(4 if raw.get('truncated') else 1):
        try:
            text = data[:len(data) - cut].decode('utf-8-sig')
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        return _result('invalid_encoding', size=raw['bytes'])
    result = _result('ok', text, raw['bytes'])
    if prefix:
        result['truncated'] = raw['truncated']
        result['size'] = raw['size']
    if include_digest:
        result['sha256'] = raw['sha256']
    if include_identity:
        result.update(identity=raw['identity'], generation=raw['generation'])
    return result


def windows_change_stamps(directory, max_entries, checkpoint):
    """Return file IDs and change stamps from one bounded Windows directory scan.

    The caller checks the directory and individual paths. A missing stamp means
    the caller must use a content digest on that filesystem.
    """
    import ctypes
    import struct
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    open_directory = kernel.CreateFileW
    open_directory.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                               wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
    open_directory.restype = wintypes.HANDLE
    query = kernel.GetFileInformationByHandleEx
    query.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
    query.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.restype = wintypes.BOOL

    # FILE_LIST_DIRECTORY, share read/write/delete, OPEN_EXISTING,
    # FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT.
    handle = open_directory(str(directory), 1, 7, None, 3, 0x02200000, None)
    if handle == wintypes.HANDLE(-1).value:
        return {}
    try:
        before = os.lstat(directory)
        if _redirected(before):
            return {}
        identity = ctypes.create_string_buffer(24)
        if not query(handle, 18, identity, len(identity)):  # FileIdInfo
            return {}
        device, directory_id = struct.unpack("<Q16s", identity)
        if (device, int.from_bytes(directory_id, "little")) != _identity(before)[:2]:
            return {}
        buffer = ctypes.create_string_buffer(64 * 1024)
        # FILE_ID_EXTD_DIR_INFO up to (but excluding) the UTF-16 file name.
        header = struct.Struct("<IIqqqqqqIIII16s")
        stamps = {}
        count = 0
        while True:
            checkpoint()
            if not query(handle, 19, buffer, len(buffer)):  # FileIdExtdDirectoryInfo
                if ctypes.get_last_error() not in (18, 38):  # End of directory
                    return {}
                after = os.lstat(directory)
                return stamps if (_identity(before), _generation(before)) == (
                    _identity(after), _generation(after)) else {}
            offset = 0
            while True:
                next_offset, _, _, _, mtime, change, size, _, attrs, name_bytes, _, _, file_id = header.unpack_from(
                    buffer, offset)
                start = offset + header.size
                name = buffer[start:start + name_bytes].decode("utf-16-le", errors="surrogatepass")
                if name not in (".", ".."):
                    count += 1
                    if count > max_entries:
                        return {}
                    if change > 0 and any(file_id) and not attrs & 0x410:  # Directory or reparse point
                        stamps[name] = (int.from_bytes(file_id, "little"), size,
                                        (mtime - 116444736000000000) * 100, change)
                if not next_offset:
                    break
                offset += next_offset
    finally:
        kernel.CloseHandle(handle)


def list_names(root, relative, *, max_entries=128, scan_limit=None, newest_first=False, include_metadata=False,
               include_files=False):
    """List at most max_entries names, counting every directory entry.

    An incomplete scan is deliberately not a complete sorted inventory: its names
    are the sorted bounded prefix supplied by the filesystem. Identity checks run
    before iteration and after it; this is not an atomic filesystem snapshot.
    With `scan_limit` (>= max_entries) up to that many names are read, sorted
    (descending with `newest_first`, for dated folders) and only THEN cut to
    max_entries, so the cut never depends on the filesystem order (fix1, B2).
    `newest_first` without `scan_limit` reads up to MAX_SORTED_NAMES names: beyond that
    many, the sorted prefix is the one the filesystem returned and the result is incomplete
    (documented cap, fix2). With include_metadata, the same scan includes non-following stat
    results for the returned names whose entries still exist. With include_files, `files` holds the
    returned names that the listing itself reports as regular files, opening nothing: a link, a
    junction or an entry of unknown type is never in it.
    """
    def result(status, names=None, complete=False):
        return {'status': status, 'names': [] if names is None else names, 'complete': complete}

    if type(max_entries) is not int or max_entries <= 0:
        return result('invalid_limit')
    if scan_limit is None:
        # An explicit order needs the names first: read up to MAX_SORTED_NAMES, then cut.
        scan_limit = max(max_entries, MAX_SORTED_NAMES) if newest_first is True else max_entries
    if type(scan_limit) is not int or scan_limit < max_entries or type(newest_first) is not bool:
        return result('invalid_limit')
    try:
        root, target = _paths(root, relative)
    except (TypeError, ValueError, OSError):
        return result('invalid_path')
    try:
        root_info = os.lstat(root)
        if _redirected(root_info):
            return result('redirected_path')
        if not stat.S_ISDIR(root_info.st_mode):
            return result('root_unavailable')
    except OSError:
        return result('root_unavailable')
    try:
        info, snapshots = _checked(root, target)
        if not stat.S_ISDIR(info.st_mode):
            return result('not_regular')
        snapshots.append((target, _identity(info)))
        names = []
        metadata = {}
        files = set()
        complete = True
        with os.scandir(target) as entries:
            if (not _unchanged(snapshots)
                    or _generation(os.lstat(target)) != _generation(info)):
                return result('changed_path')
            for entry in entries:
                if len(names) == scan_limit:
                    complete = False
                    break
                names.append(entry.name)
                if include_files:
                    try:
                        if entry.is_file(follow_symlinks=False):
                            files.add(entry.name)
                    except OSError:
                        pass
                if include_metadata:
                    try:
                        metadata[entry.name] = entry.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        continue
            if (not _unchanged(snapshots)
                    or _generation(os.lstat(target)) != _generation(info)):
                return result('changed_path')
        names = sorted(names, reverse=newest_first)
        if len(names) > max_entries:
            names, complete = names[:max_entries], False
        listed = result('ok' if complete else 'incomplete', names, complete)
        if include_files:
            listed['files'] = [name for name in names if name in files]
        if include_metadata:
            listed['metadata'] = {name: metadata[name] for name in names if name in metadata}
            listed['directory_identity'] = _identity(info)
        return listed
    except FileNotFoundError:
        return result('not_found')
    except _ReadStatus as exc:
        return result(str(exc))
    except (OSError, ValueError):
        return result('unreadable')
