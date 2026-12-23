"""Foydalanuvchilar bazasi (SQLite, bitta fayl)."""
import json
import sqlite3
import time

TZ = 5 * 3600  # Toshkent vaqti


def day_start(now=None):
    now = int(now or time.time())
    return (now + TZ) // 86400 * 86400 - TZ


class DB:
    def __init__(self, path):
        self.c = sqlite3.connect(path)
        self.c.row_factory = sqlite3.Row
        self.c.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY, name TEXT, username TEXT, lang TEXT,
            created INTEGER, seen INTEGER, searches INTEGER DEFAULT 0,
            blocked INTEGER DEFAULT 0, admin INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS queries(
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, q TEXT, ts INTEGER);
        CREATE TABLE IF NOT EXISTS favs(
            user_id INTEGER, movie_id INTEGER, item TEXT, ts INTEGER, PRIMARY KEY(user_id, movie_id));
        CREATE TABLE IF NOT EXISTS free(
            id INTEGER PRIMARY KEY AUTOINCREMENT, tmdb_id INTEGER, title TEXT, year TEXT, videos TEXT,
            channel TEXT, poster TEXT, seed TEXT UNIQUE, hidden INTEGER DEFAULT 0, ts INTEGER);
        CREATE INDEX IF NOT EXISTS users_seen ON users(seen);
        """)
        self.c.commit()

    def touch(self, uid, name, username):
        now = int(time.time())
        with self.c:
            self.c.execute(
                "INSERT INTO users(id,name,username,created,seen) VALUES(?,?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET name=excluded.name, username=excluded.username, seen=excluded.seen",
                (uid, name, username, now, now))
        return self.user(uid)

    def user(self, uid):
        r = self.c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        return dict(r) if r else None

    def set(self, uid, field, value):
        assert field in ("lang", "blocked", "admin")
        with self.c:
            self.c.execute(f"UPDATE users SET {field}=? WHERE id=?", (value, uid))

    def add_query(self, uid, q):
        now = int(time.time())
        with self.c:
            self.c.execute("DELETE FROM queries WHERE ts<?", (now - 2 * 86400,))
            self.c.execute("UPDATE users SET searches=searches+1 WHERE id=?", (uid,))
            return self.c.execute("INSERT INTO queries(user_id,q,ts) VALUES(?,?,?)", (uid, q, now)).lastrowid

    def query(self, qid, uid):
        r = self.c.execute("SELECT q FROM queries WHERE id=? AND user_id=?", (qid, uid)).fetchone()
        return r["q"] if r else None

    # --- to'liq filmlar. mid: TMDB raqami yoki bazada yo'q film uchun manfiy ichki raqam ---
    @staticmethod
    def _free(r):
        d = dict(r)
        d["videos"] = json.loads(d["videos"])
        d["mid"] = d["tmdb_id"] or -d["id"]
        return d

    def free(self):
        return [self._free(r) for r in self.c.execute("SELECT * FROM free WHERE hidden=0 ORDER BY id DESC LIMIT 500")]

    def free_get(self, mid):
        q = "tmdb_id=?" if mid > 0 else "tmdb_id IS NULL AND id=?"
        r = self.c.execute(f"SELECT * FROM free WHERE hidden=0 AND {q} ORDER BY id DESC", (abs(mid),)).fetchone()
        return self._free(r) if r else None

    def seeds(self):
        return {r[0] for r in self.c.execute("SELECT seed FROM free WHERE seed IS NOT NULL")}

    def add_free(self, tmdb_id, title, year, videos, channel, seed=None, poster=None):
        with self.c:
            if tmdb_id:
                self.c.execute("UPDATE free SET hidden=1 WHERE tmdb_id=?", (tmdb_id,))
            i = self.c.execute("INSERT INTO free(tmdb_id,title,year,videos,channel,poster,seed,ts) VALUES(?,?,?,?,?,?,?,?)",
                               (tmdb_id, title, year, json.dumps(videos), channel, poster, seed, int(time.time()))).lastrowid
        return tmdb_id or -i

    def del_free(self, mid):
        q = "tmdb_id=?" if mid > 0 else "tmdb_id IS NULL AND id=?"
        with self.c:
            self.c.execute(f"UPDATE free SET hidden=1 WHERE {q}", (abs(mid),))

    def favs(self, uid):
        return [json.loads(r["item"]) for r in self.c.execute(
            "SELECT item FROM favs WHERE user_id=? ORDER BY ts DESC LIMIT 500", (uid,))]

    def set_fav(self, uid, mid, item):
        with self.c:
            if item is None:
                self.c.execute("DELETE FROM favs WHERE user_id=? AND movie_id=?", (uid, mid))
            else:
                self.c.execute("INSERT OR REPLACE INTO favs VALUES(?,?,?,?)", (uid, mid, item, int(time.time())))

    def stats(self):
        d = day_start()
        r = self.c.execute(
            "SELECT COUNT(*) total, COALESCE(SUM(created>=?),0) new, COALESCE(SUM(seen>=?),0) day,"
            "COALESCE(SUM(seen>=?),0) week, COALESCE(SUM(searches),0) searches,"
            "COALESCE(SUM(blocked),0) blocked FROM users", (d, d, d - 6 * 86400)).fetchone()
        return dict(r)

    def users(self, page, size=8):
        rows = self.c.execute("SELECT * FROM users ORDER BY seen DESC, id LIMIT ? OFFSET ?",
                              (size + 1, page * size)).fetchall()
        return [dict(r) for r in rows[:size]], len(rows) > size

    def admins(self):
        return self.c.execute("SELECT COUNT(*) FROM users WHERE admin=1").fetchone()[0]

    def clear_admins(self):
        with self.c:
            self.c.execute("UPDATE users SET admin=0")
