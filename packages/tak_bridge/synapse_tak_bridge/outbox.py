"""Optional single-writer FIFO. Only completed writes retire a valid message."""

import asyncio
import json
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from synapse_cdm import times

from . import wire


def private_directory(path):
    root = Path(path)
    root.mkdir(mode=0o700, exist_ok=True)
    info = root.stat()
    if (
        root.is_symlink()
        or not root.is_dir()
        or (os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077))
    ):
        raise ValueError("use a private, owner-only directory")
    return root


class Outbox:
    """A single consumer leases the head until acknowledge. A restart releases the lease."""

    def __init__(self, directory, endpoint, capacity):
        root = private_directory(directory)
        path = root / "outbox.sqlite"
        if path.is_symlink():
            raise ValueError("refusing outbox symlink")
        fd = os.open(path, os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0), 0o600)
        os.close(fd)
        binding = json.dumps(
            [
                endpoint.transport,
                endpoint.host,
                endpoint.port,
                endpoint.uid,
                endpoint.login[0] if endpoint.login else None,
                endpoint.interface,
            ]
        )
        self.capacity = capacity
        self._changed = asyncio.Event()
        self._head = None
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tak-outbox")
        try:
            self._worker.submit(self._open, path, binding).result()
        except Exception:
            self._worker.shutdown()
            raise

    def _open(self, path, binding):
        db = sqlite3.connect(path, timeout=0.5)
        try:
            db.execute("PRAGMA locking_mode=EXCLUSIVE")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("PRAGMA secure_delete=ON")
            with db:
                db.execute("BEGIN EXCLUSIVE")
                db.execute(
                    "CREATE TABLE IF NOT EXISTS destination(id INTEGER PRIMARY KEY, target TEXT)"
                )
                db.execute("INSERT OR IGNORE INTO destination VALUES (1, ?)", (binding,))
                if db.execute("SELECT target FROM destination WHERE id=1").fetchone() != (binding,):
                    raise ValueError("outbox belongs to a different endpoint or sender")
                db.execute(
                    "CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, expires REAL, data BLOB)"
                )
            self.db = db
        except Exception:
            db.close()
            raise

    def _insert(self, data, expires):
        now = times.utc_now().timestamp()
        if expires <= now:
            raise ValueError("message expired waiting for outbox capacity")
        with self.db as db:
            db.execute("DELETE FROM messages WHERE expires<=? AND id IS NOT ?", (now, self._head))
            if db.execute("SELECT count(*) FROM messages").fetchone()[0] >= self.capacity:
                return False
            db.execute("INSERT INTO messages(expires,data) VALUES (?,?)", (expires, data))
            return True

    def _peek(self):
        row = self.db.execute("SELECT id,data FROM messages ORDER BY id LIMIT 1").fetchone()
        if row:
            self._head = row[0]
            return row[1]

    def _ack(self):
        if self._head is None:
            raise RuntimeError("no leased message")
        with self.db as db:
            db.execute("DELETE FROM messages WHERE id=?", (self._head,))
        self._head = None

    async def _call(self, fn, *args):
        return await asyncio.get_running_loop().run_in_executor(self._worker, fn, *args)

    async def put(self, data):
        expires = times.parse(wire.parse(data).get("stale")).timestamp()
        while True:
            self._changed.clear()
            if await self._call(self._insert, data, expires):
                self._changed.set()
                return
            # Expiration can release space even during a prolonged disconnection.
            try:
                await asyncio.wait_for(self._changed.wait(), 1)
            except TimeoutError:
                pass

    async def get(self):
        while True:
            self._changed.clear()
            data = await self._call(self._peek)
            if data is not None:
                return data
            await self._changed.wait()

    async def acknowledge(self):
        await self._call(self._ack)
        self._changed.set()

    async def join(self):
        while True:
            self._changed.clear()
            if not await self._call(
                lambda: self.db.execute("SELECT 1 FROM messages LIMIT 1").fetchone()
            ):
                return
            await self._changed.wait()

    def close(self):
        try:
            self._worker.submit(self.db.close).result()
        finally:
            self._worker.shutdown()
