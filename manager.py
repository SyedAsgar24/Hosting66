import os
import signal
import subprocess
import sys

procs = {}  # file_id -> Popen


def is_running(fid):
    p = procs.get(fid)
    return p is not None and p.poll() is None


def running_ids():
    return [fid for fid in list(procs) if is_running(fid)]


def start(fid, script, log):
    if is_running(fid):
        return True
    env = {k: v for k, v in os.environ.items() if k not in ("BOT_TOKEN", "ADMIN_IDS")}
    env["PYTHONUNBUFFERED"] = "1"
    logf = open(log, "ab")
    kw = {"start_new_session": True} if os.name == "posix" else {}
    try:
        procs[fid] = subprocess.Popen(
            [sys.executable, "-u", os.path.basename(script)],
            cwd=os.path.dirname(script), stdout=logf, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, env=env, **kw)
        return True
    except Exception as e:
        logf.write(f"\n[HOST ERROR] {e}\n".encode())
        return False


def _kill(p, sig):
    try:
        if os.name == "posix":
            os.killpg(os.getpgid(p.pid), sig)
        else:
            p.terminate() if sig == signal.SIGTERM else p.kill()
    except Exception:
        pass


def stop(fid):
    p = procs.pop(fid, None)
    if not p or p.poll() is not None:
        return
    _kill(p, signal.SIGTERM)
    try:
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        _kill(p, signal.SIGKILL)


def tail(log, n=3000):
    if not os.path.exists(log):
        return "(abhi tak koi log nahi)"
    with open(log, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - n))
        data = f.read().decode("utf-8", "ignore")
    return data.strip() or "(log khali hai)"
