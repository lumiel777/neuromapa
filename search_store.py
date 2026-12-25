import os
import re
import secrets
import sqlite3
import threading
import time
from array import array
from collections import OrderedDict
from pathlib import Path

import archivos

PREFIX = "search-store-"
SUFFIX = ".sqlite"
TEMPORARY = ".tmp"
RE_STORE_NAME = re.compile(rf"{PREFIX}[0-9a-f\-]+{re.escape(SUFFIX)}\Z")
LOCK_FILE = "search-store.lock"
UNLOCKED = -1
KEPT_OLD_STORES = 1
ID_BYTES = 4
VALUE_BYTES = 8
POSTING_CACHE_ITEMS = 300_000
SECTION_CACHE_CHARS = 8_000_000
SECTION_BATCH = 500


def valid_name(folder, name):
    if not isinstance(name, str) or not RE_STORE_NAME.match(name) or os.path.basename(name) != name:
        return False
    return not os.path.islink(os.path.join(folder, name))


def pack(pairs):
    return array("I", [unit for unit, _ in pairs]).tobytes() + array("d", [value for _, value in pairs]).tobytes()


def unpack(blob):
    split = len(blob) // (ID_BYTES + VALUE_BYTES) * ID_BYTES
    ids, values = array("I"), array("d")
    ids.frombytes(blob[:split])
    values.frombytes(blob[split:])
    return list(zip(ids.tolist(), values.tolist()))


def write(folder, meta, sections, postings):
    name = f"{PREFIX}{time.time_ns():x}-{secrets.token_hex(3)}{SUFFIX}"
    temporary = Path(folder) / f"{name}{TEMPORARY}"
    try:
        connection = sqlite3.connect(temporary)
        try:
            connection.execute("PRAGMA journal_mode=OFF")
            connection.execute("PRAGMA synchronous=OFF")
            connection.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
            connection.execute("CREATE TABLE sections (id INTEGER PRIMARY KEY, note INTEGER, title TEXT, line INTEGER, "
                               "body TEXT)")
            connection.execute("CREATE TABLE postings (term TEXT PRIMARY KEY, data BLOB)")
            connection.executemany("INSERT INTO meta VALUES (?, ?)", meta.items())
            connection.executemany("INSERT INTO sections VALUES (?, ?, ?, ?, ?)",
                                   ((i, *section) for i, section in enumerate(sections)))
            connection.executemany("INSERT INTO postings VALUES (?, ?)",
                                   ((term, pack(pairs)) for term, pairs in postings.items()))
            connection.commit()
        finally:
            connection.close()
        with open(temporary, "r+b") as handle:
            os.fsync(handle.fileno())
        os.replace(temporary, Path(folder) / name)
    finally:
        discard(temporary)
    return name


def discard(path):
    try:
        os.unlink(path)
    except OSError:
        pass


def clean(folder, current):
    old = []
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return
    for entry in entries:
        if not entry.name.startswith(PREFIX) or entry.name == current:
            continue
        if entry.name.endswith(TEMPORARY):
            discard(entry.path)
        elif RE_STORE_NAME.match(entry.name):
            try:
                old.append((entry.stat().st_mtime_ns, entry.name, entry.path))
            except OSError:
                continue
    for _, _, path in sorted(old, reverse=True)[KEPT_OLD_STORES:]:
        discard(path)


def acquire(folder, wait=0.0):
    path = Path(folder) / LOCK_FILE
    if archivos.msvcrt is None and archivos.fcntl is None:
        return UNLOCKED
    try:
        os.close(os.open(path, os.O_RDWR | os.O_CREAT, 0o600))
    except OSError:
        return UNLOCKED
    return archivos.tomar_candado(path, wait)


def release(lock):
    if lock != UNLOCKED:
        archivos.soltar_candado(lock)


class Store:
    def __init__(self, path):
        self.path = Path(path)
        if not RE_STORE_NAME.match(self.path.name):
            raise ValueError("unexpected store name")
        uri = f"{self.path.resolve().as_uri()}?mode=ro&immutable=1"
        self.connection = sqlite3.connect(uri, uri=True, check_same_thread=False)
        self.lock = threading.RLock()
        self.on_damage = None

    def one(self, query, *values):
        with self.lock:
            return self.connection.execute(query, values).fetchone()

    def meta(self, key):
        row = self.one("SELECT value FROM meta WHERE key = ?", key)
        if row is None:
            raise KeyError(key)
        return row[0]

    def close(self):
        with self.lock:
            self.connection.close()

    def __del__(self):
        connection = getattr(self, "connection", None)
        if connection is not None:
            connection.close()


class Postings:
    def __init__(self, store):
        self.store = store
        self.cache = OrderedDict()
        self.cached_items = 0

    def get(self, term, default=None):
        with self.store.lock:
            found = self.cache.get(term)
            if found is not None:
                self.cache.move_to_end(term)
                return found
            try:
                row = self.store.one("SELECT data FROM postings WHERE term = ?", term)
            except UnicodeError:
                return default
            if row is None:
                return default
            pairs = unpack(row[0])
            self.cache[term] = pairs
            self.cached_items += len(pairs)
            while self.cached_items > POSTING_CACHE_ITEMS and len(self.cache) > 1:
                self.cached_items -= len(self.cache.popitem(last=False)[1])
            return pairs

    def __getitem__(self, term):
        found = self.get(term)
        if found is None:
            raise KeyError(term)
        return found

    def __contains__(self, term):
        with self.store.lock:
            if term in self.cache:
                return True
            try:
                return self.store.one("SELECT 1 FROM postings WHERE term = ?", term) is not None
            except UnicodeError:
                return False

    def __len__(self):
        return self.store.one("SELECT COUNT(*) FROM postings")[0]

    def __iter__(self):
        with self.store.lock:
            rows = self.store.connection.execute("SELECT term FROM postings").fetchall()
        return (term for term, in rows)


class Sections:
    def __init__(self, store, count):
        self.store = store
        self.count = count
        self.cache = OrderedDict()
        self.cached_chars = 0

    def __len__(self):
        return self.count

    def __getitem__(self, number):
        with self.store.lock:
            found = self.cache.get(number)
            if found is not None:
                self.cache.move_to_end(number)
                return found
            row = self.store.one("SELECT note, title, line, body FROM sections WHERE id = ?", number)
            if row is None:
                raise IndexError(number)
            self.cache[number] = row
            self.cached_chars += len(row[3])
            while self.cached_chars > SECTION_CACHE_CHARS and len(self.cache) > 1:
                self.cached_chars -= len(self.cache.popitem(last=False)[1][3])
            return row

    def __iter__(self):
        start = 0
        while start < self.count:
            try:
                with self.store.lock:
                    rows = self.store.connection.execute(
                        "SELECT note, title, line, body FROM sections WHERE id >= ? ORDER BY id LIMIT ?",
                        (start, SECTION_BATCH)).fetchall()
            except sqlite3.DatabaseError:
                if self.store.on_damage is None:
                    raise
                self.store.on_damage()
                return
            if not rows:
                return
            yield from rows
            start += len(rows)
