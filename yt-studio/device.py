"""Laptop-side helpers for working away from home: Tailscale address, autostart with Windows, lid-close behaviour.
Everything here changes only this user's settings and can be switched back from the app (⚙)."""
import json, os, re, socket, subprocess
import db

ROOT = db.ROOT
STARTUP = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup")
LINK = os.path.join(STARTUP, "YT Studio.lnk")
TS_EXE = r"C:\Program Files\Tailscale\tailscale.exe"
NOWIN = 0x08000000  # CREATE_NO_WINDOW

def _run(args, timeout=15):
    r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, creationflags=NOWIN, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")

# ---------------------------------------------------------------- Tailscale (private network for the phone, outside home)
def tailscale():
    """{'installed', 'ip', 'name'}: the laptop's address inside the owner's Tailscale network, if any."""
    exe = TS_EXE if os.path.exists(TS_EXE) else None
    info = dict(installed=bool(exe), ip=None, name=None)
    if exe:
        try:
            code, out = _run([exe, "status", "--json"])
            if code == 0:
                s = json.loads(out).get("Self") or {}
                ips = [i for i in s.get("TailscaleIPs") or [] if "." in i]
                info["ip"] = ips[0] if ips else None
                info["name"] = (s.get("DNSName") or "").rstrip(".") or None
        except Exception:
            pass
    if not info["ip"]:                       # fallback: any 100.64.0.0/10 address on this machine
        try:
            for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
                ip = a[4][0]
                if re.match(r"100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.", ip):
                    info["ip"] = ip; break
        except OSError:
            pass
    return info

# ---------------------------------------------------------------- autostart with Windows
def autostart_on():
    return os.path.exists(LINK)

def set_autostart(on):
    if not on:
        if os.path.exists(LINK):
            os.remove(LINK)
        return False
    bat = os.path.join(ROOT, "start.bat")
    ps = ("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:YTS_LINK);"
          "$s.TargetPath=$env:YTS_BAT;$s.Arguments='--no-browser';$s.WorkingDirectory=$env:YTS_DIR;"
          "$s.WindowStyle=7;$s.Description='YT Studio';$s.Save()")
    env = dict(os.environ, YTS_LINK=LINK, YTS_BAT=bat, YTS_DIR=ROOT)
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, env=env,
                       creationflags=NOWIN, timeout=30)
    if not os.path.exists(LINK):
        raise RuntimeError("Не удалось создать ярлык автозапуска: " + (r.stderr or r.stdout or "").strip()[:300])
    return True

# ---------------------------------------------------------------- lid close while on charger
LID = ["SCHEME_CURRENT", "SUB_BUTTONS", "LIDACTION"]

def lid_ac():
    """Current 'close lid on charger' action: 0 nothing, 1 sleep, 2 hibernate, 3 shut down (None if unknown)."""
    code, out = _run(["powercfg", "/qh", *LID])
    vals = re.findall(r"0x0000000([0-3])", out)
    return int(vals[-2]) if code == 0 and len(vals) >= 2 else None   # AC line comes before DC line

def set_lid_awake(on):
    """on=True: closing the lid while on the charger does nothing (the laptop keeps working). Battery behaviour untouched.
    The previous value is remembered and restored with on=False."""
    key = "lid_ac_before"
    if on:
        cur = lid_ac()
        if cur not in (None, 0):
            db.q("INSERT INTO kv (k, v) VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (key, str(cur)))
        value = 0
    else:
        r = db.q("SELECT v FROM kv WHERE k=?", (key,), one=True)
        value = int(r["v"]) if r else 1
    code, out = _run(["powercfg", "/setacvalueindex", *LID, str(value)])
    if code != 0:
        raise RuntimeError("Windows не дал изменить настройку питания: " + out.strip()[:300])
    _run(["powercfg", "/setactive", "SCHEME_CURRENT"])
    return lid_ac() == 0

def state():
    return dict(autostart=autostart_on(), lid_awake=lid_ac() == 0, tailscale=tailscale())
