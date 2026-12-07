import os
import sqlite3
import threading
import time

import config

_lock = threading.Lock()
_conn = sqlite3.connect(os.path.join(config.DATA_DIR, "bot.db"), check_same_thread=False)
_conn.row_factory = sqlite3.Row


def _run(sql, args=(), fetch=None):
    with _lock:
        cur = _conn.execute(sql, args)
        _conn.commit()
        if fetch == "one":
            return cur.fetchone()
        if fetch == "all":
            return cur.fetchall()
        return cur.lastrowid


def init():
    _run("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY, username TEXT, name TEXT,
        premium_until INTEGER DEFAULT 0, banned INTEGER DEFAULT 0, joined INTEGER)""")
    _run("""CREATE TABLE IF NOT EXISTS files(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, name TEXT,
        path TEXT, autostart INTEGER DEFAULT 0, added INTEGER)""")
    _run("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")
    _run("""CREATE TABLE IF NOT EXISTS payments(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, days INTEGER, amount INTEGER,
        photo TEXT, status TEXT DEFAULT 'pending', created INTEGER)""")


# ---------- users ----------
def upsert_user(uid, username, name):
    if _run("SELECT id FROM users WHERE id=?", (uid,), "one"):
        _run("UPDATE users SET username=?, name=? WHERE id=?", (username, name, uid))
    else:
        _run("INSERT INTO users(id,username,name,joined) VALUES(?,?,?,?)",
             (uid, username, name, int(time.time())))


def get_user(uid):
    return _run("SELECT * FROM users WHERE id=?", (uid,), "one")


def all_users():
    return _run("SELECT * FROM users ORDER BY joined DESC", (), "all")


def is_banned(uid):
    r = get_user(uid)
    return bool(r and r["banned"])


def set_ban(uid, val):
    _run("UPDATE users SET banned=? WHERE id=?", (1 if val else 0, uid))


def premium_left(uid):
    r = get_user(uid)
    if not r:
        return 0
    return max(0, (r["premium_until"] or 0) - int(time.time()))


def is_premium(uid):
    return premium_left(uid) > 0


def add_premium(uid, days):
    r = get_user(uid)
    base = max(int(time.time()), (r["premium_until"] or 0)) if r else int(time.time())
    _run("UPDATE users SET premium_until=? WHERE id=?", (base + days * 86400, uid))


def remove_premium(uid):
    _run("UPDATE users SET premium_until=0 WHERE id=?", (uid,))


# ---------- files ----------
def add_file(uid, name, path):
    return _run("INSERT INTO files(user_id,name,path,added) VALUES(?,?,?,?)",
                (uid, name, path, int(time.time())))


def get_file(fid):
    return _run("SELECT * FROM files WHERE id=?", (fid,), "one")


def get_file_by_name(uid, name):
    return _run("SELECT * FROM files WHERE user_id=? AND name=?", (uid, name), "one")


def list_files(uid):
    return _run("SELECT * FROM files WHERE user_id=? ORDER BY id", (uid,), "all")


def count_files(uid):
    return _run("SELECT COUNT(*) c FROM files WHERE user_id=?", (uid,), "one")["c"]


def del_file(fid):
    _run("DELETE FROM files WHERE id=?", (fid,))


def set_auto(fid, val):
    _run("UPDATE files SET autostart=? WHERE id=?", (1 if val else 0, fid))


def autostart_files():
    return _run("SELECT * FROM files WHERE autostart=1", (), "all")


def total_files():
    return _run("SELECT COUNT(*) c FROM files", (), "one")["c"]


# ---------- settings ----------
def get_setting(key, default=""):
    r = _run("SELECT value FROM settings WHERE key=?", (key,), "one")
    return r["value"] if r else default


def set_setting(key, value):
    _run("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
         (key, value))


# ---------- payments ----------
def add_payment(uid, days, amount, photo):
    return _run("INSERT INTO payments(user_id,days,amount,photo,created) VALUES(?,?,?,?,?)",
                (uid, days, amount, photo, int(time.time())))


def get_payment(pid):
    return _run("SELECT * FROM payments WHERE id=?", (pid,), "one")


def set_payment_status(pid, status):
    _run("UPDATE payments SET status=? WHERE id=?", (status, pid))


def pending_payments():
    return _run("SELECT * FROM payments WHERE status='pending' ORDER BY id", (), "all")


def earnings():
    r = _run("SELECT COALESCE(SUM(amount),0) s, COUNT(*) c FROM payments WHERE status='approved'", (), "one")
    return r["s"], r["c"]
