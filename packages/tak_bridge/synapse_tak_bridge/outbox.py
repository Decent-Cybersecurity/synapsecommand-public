"""Single-writer queue, in memory or on disk. Only completed writes retire a valid message.

Of several waiting reports of one marker for the same recipients, only the newest is kept. After an
outage the recipients then see where a marker is, and not everywhere it has been. All other
messages keep their order, and none of them is ever merged.
"""

import asyncio
import json
import os
import sqlite3
import weakref
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from synapse_cdm import times

from . import events, wire


def _subject(root):
    """What a waiting event is about: (marker, recipients, time, deletion target)."""
    kind = root.get("type")
    if events.is_marker(kind):
        to = sorted(sorted(dest.items()) for dest in root.iterfind("./detail/marti/dest"))
        return root.get("uid"), json.dumps(to), times.parse(root.get("time")).timestamp(), None
    if kind == "t-x-d-d":
        links = root.findall("./detail/link")
        # An unclear deletion counts as one of every marker, so that no report moves ahead of it.
        return None, None, None, links[0].get("uid", "") if len(links) == 1 else ""
    return None, None, None, None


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
    """A single consumer leases the head until acknowledge. A restart releases the lease.

    Without a directory the messages live in memory. `dropped(reason, number)` hears of every
    message that leaves the queue unsent.
    """

    def __init__(self, directory, endpoint, capacity, dropped=lambda reason, number: None):
        self.capacity, self._dropped = capacity, dropped
        self._changed = asyncio.Event()
        self._head = self._worker = None
        if directory is None:
            # Used on the event loop only. A caller may drop it without closing it.
            self._open(":memory:", "", check_same_thread=False)
            weakref.finalize(self, self.db.close)
            return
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
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tak-outbox")
        try:
            self._worker.submit(self._open, path, binding).result()
        except Exception:
            self._worker.shutdown()
            raise
        # The previous process may have stopped while it wrote the first message.
        if replaced := self._worker.submit(self._release).result():
            dropped("replaced", replaced)

    def _open(self, path, binding, **options):
        db = sqlite3.connect(path, timeout=0.5, **options)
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
                # Messages stored before these columns existed have no subject and are never merged.
                present = {row[1] for row in db.execute("PRAGMA table_info(messages)")}
                for column in ("marker TEXT", "recipients TEXT", "time REAL", "target TEXT"):
                    if column.split()[0] not in present:
                        db.execute("ALTER TABLE messages ADD COLUMN " + column)
                db.execute("CREATE INDEX IF NOT EXISTS markers ON messages(marker, recipients)")
            self.db = db
        except Exception:
            db.close()
            raise

    def _insert(self, data, expires, subject):
        """Return whether the message is settled, and how many expired and were replaced."""
        now = times.utc_now().timestamp()
        if expires <= now:
            raise wire.Rejected("message expired waiting for outbox capacity", "expired")
        with self.db as db:
            expired = db.execute(
                "DELETE FROM messages WHERE expires<=? AND id IS NOT ?", (now, self._head)
            ).rowcount
            marker, recipients, time, _ = subject
            replaced = 0
            if marker is not None:
                same = db.execute(
                    "SELECT id,time FROM messages WHERE marker=? AND recipients=? ORDER BY id",
                    (marker, recipients),
                ).fetchall()
                if any(other > time for _, other in same):
                    return True, expired, 1
                for old, _ in same:
                    if old == self._head:
                        continue
                    replaced += 1
                    # Taking the old place keeps a busy marker from waiting forever. After a
                    # deletion of the marker it would bring the marker back too early.
                    if not db.execute(
                        "SELECT 1 FROM messages WHERE id>? AND target IN (?,'') LIMIT 1",
                        (old, marker),
                    ).fetchone():
                        db.execute(
                            "UPDATE messages SET expires=?, data=?, time=? WHERE id=?",
                            (expires, data, time, old),
                        )
                        return True, expired, replaced
                    db.execute("DELETE FROM messages WHERE id=?", (old,))
            if db.execute("SELECT count(*) FROM messages").fetchone()[0] >= self.capacity:
                return False, expired, replaced
            db.execute(
                "INSERT INTO messages(expires,data,marker,recipients,time,target)"
                " VALUES (?,?,?,?,?,?)",
                (expires, data, *subject),
            )
            return True, expired, replaced

    def _release(self):
        """End the lease. A message with a newer report behind it is out of date, the rest stay."""
        self._head = None
        with self.db as db:
            return db.execute(
                "DELETE FROM messages WHERE EXISTS (SELECT 1 FROM messages AS newer"
                " WHERE newer.id>messages.id AND newer.marker=messages.marker"
                " AND newer.recipients=messages.recipients)"
            ).rowcount

    def _waiting(self):
        return self.db.execute("SELECT 1 FROM messages LIMIT 1").fetchone() is not None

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
        if self._worker is None:
            return fn(*args)
        return await asyncio.get_running_loop().run_in_executor(self._worker, fn, *args)

    async def put(self, data):
        root = wire.parse(data)
        expires = times.parse(root.get("stale")).timestamp()
        subject = _subject(root)
        while True:
            self._changed.clear()
            settled, expired, replaced = await self._call(self._insert, data, expires, subject)
            for reason, number in (("expired", expired), ("replaced", replaced)):
                if number:
                    self._dropped(reason, number)
            if settled:
                self._changed.set()
                return
            # Expiration can release space even during a prolonged disconnection.
            try:
                await asyncio.wait_for(self._changed.wait(), 1)
            except TimeoutError:
                pass

    async def wait(self):
        """Return when a message waits, without taking it: a newer report can still replace it."""
        while True:
            self._changed.clear()
            if await self._call(self._waiting):
                return
            await self._changed.wait()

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

    async def release(self):
        """Give a leased message back, for example after a failed write."""
        if replaced := await self._call(self._release):
            self._dropped("replaced", replaced)
        self._changed.set()

    async def join(self):
        while True:
            self._changed.clear()
            if not await self._call(self._waiting):
                return
            await self._changed.wait()

    def close(self):
        if self._worker is None:
            self.db.close()
            return
        try:
            self._worker.submit(self.db.close).result()
        finally:
            self._worker.shutdown()
