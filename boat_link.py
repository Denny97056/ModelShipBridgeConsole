"""Laptop-side plumbing for the model-ship console: config, Wi-Fi join, links.

SSHLink uploads boat_agent.py to the Pi, starts it with sudo and exchanges
text lines with it; SimLink runs the same agent in-process with fake hardware.
"""
import json
import os
import queue
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import boat_agent



# ---------------------------------------------------------------- paths / config
def app_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def resource(name):
    """File shipped next to the scripts (or inside the PyInstaller bundle)."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / name


def agent_source():
    return resource("boat_agent.py")


CONFIG_PATH = app_dir() / "config.json"
DEFAULTS = {
    "lang": "zh",
    "palette": "DUSK",
    "sound": True,
    "host": "10.42.0.1",
    "user": "user-mode-pi5",
    "password": "",          # set in Settings (kept only in local config.json)
    "wifi_ssid": "mode-pi5",
    "wifi_password": "",     # set in Settings (kept only in local config.json)
    "auto_wifi": True,
    "pwm_chip": 0,
    "pwm_channel": 0,
    "motor_gpio": 17,
    "servo_limit": 0.5,
    "rudder_max_deg": 35.0,
    "rudder_step_deg": 5.0,
    "rudder_invert": False,
    "servo_trim": 0.0,
    "watchdog_s": 1.0,
    "remote_dir": "boat_gui",
}


def load_config():
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
    except FileNotFoundError:
        save_config(cfg)
    except Exception:
        pass
    return cfg


def save_config(cfg):
    try:
        CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


# ---------------------------------------------------------------- Wi-Fi (Windows netsh)
def _netsh(*args):
    flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
    r = subprocess.run(["netsh", "wlan", *args], capture_output=True, creationflags=flags)
    return r.returncode, r.stdout.decode("mbcs" if os.name == "nt" else "utf-8", "replace")


def current_ssid():
    if os.name != "nt":
        return None
    _, out = _netsh("show", "interfaces")
    for line in out.splitlines():
        k, _, v = line.partition(":")
        if k.strip() == "SSID":
            return v.strip()
    return None


def wifi_connect(ssid, key, log):
    if os.name != "nt":
        log("Wi-Fi auto-join only on Windows; skipped")
        return False
    if current_ssid() == ssid:
        return True
    rc, out = _netsh("connect", f"name={ssid}", f"ssid={ssid}")
    if rc != 0:  # no saved profile yet -> create one
        from xml.sax.saxutils import escape
        ssid_x, key_x = escape(ssid), escape(key)
        xml = f"""<?xml version="1.0"?>
<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">
 <name>{ssid_x}</name><SSIDConfig><SSID><name>{ssid_x}</name></SSID></SSIDConfig>
 <connectionType>ESS</connectionType><connectionMode>manual</connectionMode>
 <MSM><security><authEncryption><authentication>WPA2PSK</authentication>
 <encryption>AES</encryption><useOneX>false</useOneX></authEncryption>
 <sharedKey><keyType>passPhrase</keyType><protected>false</protected>
 <keyMaterial>{key_x}</keyMaterial></sharedKey></security></MSM></WLANProfile>"""
        p = Path(tempfile.gettempdir()) / "modelship_wifi.xml"
        p.write_text(xml, encoding="utf-8")
        try:
            _netsh("add", "profile", f"filename={p}", "user=current")
        finally:
            p.unlink(missing_ok=True)
        rc, out = _netsh("connect", f"name={ssid}", f"ssid={ssid}")
        if rc != 0:
            log("Wi-Fi: " + out.strip())
            return False
    for _ in range(30):
        if current_ssid() == ssid:
            time.sleep(1.0)  # let DHCP finish
            return True
        time.sleep(0.5)
    log(f"Wi-Fi: '{ssid}' not joined (out of range?)")
    return False


# ---------------------------------------------------------------- links
class LinkBase:
    """Delivers ('out'|'err', text) and ('eof', None) into self.q."""
    def __init__(self):
        self.q = queue.Queue()
        self._lock = threading.Lock()

    def _pump(self, stream, tag):
        try:
            for line in stream:
                self.q.put((tag, line.rstrip("\r\n")))
        except Exception as e:
            self.q.put(("err", f"{type(e).__name__}: {e}"))
        if tag == "out":
            self.q.put(("eof", None))


class SimLink(LinkBase):
    def __init__(self, agent_args):
        super().__init__()
        r1, w1 = os.pipe()
        r2, w2 = os.pipe()
        self._to = os.fdopen(w1, "w", buffering=1, encoding="utf-8")
        fin = os.fdopen(r1, "r", encoding="utf-8")
        fout = os.fdopen(w2, "w", buffering=1, encoding="utf-8")
        frm = os.fdopen(r2, "r", encoding="utf-8")

        def agent():
            try:
                boat_agent.run(boat_agent.parse(agent_args + ["--sim"]), fin, fout)
            finally:
                fout.close()
        threading.Thread(target=agent, daemon=True).start()
        threading.Thread(target=self._pump, args=(frm, "out"), daemon=True).start()

    def send(self, line):
        with self._lock:
            self._to.write(line + "\n")

    def close(self):
        try:
            self._to.close()
        except Exception:
            pass

    def poweroff(self, password):
        pass


class SSHLink(LinkBase):
    def __init__(self, cfg, agent_args, status):
        super().__init__()
        import paramiko
        self.cfg = cfg
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        status("st_ssh")
        self.client.connect(cfg["host"], username=cfg["user"], password=cfg["password"],
                            timeout=6, banner_timeout=6, auth_timeout=6,
                            look_for_keys=False, allow_agent=False)
        self.client.get_transport().set_keepalive(2)
        status("st_start")
        sftp = self.client.open_sftp()
        home = sftp.normalize(".")
        rdir = f"{home}/{cfg['remote_dir']}"
        try:
            sftp.mkdir(rdir)
        except IOError:
            pass
        sftp.put(str(agent_source()), f"{rdir}/boat_agent.py")
        sftp.close()
        cmd = "sudo -S -p '' python3 -u {}/boat_agent.py {}".format(rdir, " ".join(agent_args))
        self.stdin, self.stdout, self.stderr = self.client.exec_command(cmd)
        self.stdin.write(cfg["password"] + "\n")
        self.stdin.flush()
        threading.Thread(target=self._pump, args=(self.stdout, "out"), daemon=True).start()
        threading.Thread(target=self._pump, args=(self.stderr, "err"), daemon=True).start()

    def send(self, line):
        with self._lock:
            self.stdin.write(line + "\n")
            self.stdin.flush()

    def close(self):
        try:
            self.stdin.close()
        except Exception:
            pass
        try:
            self.stdout.channel.status_event.wait(3)
        except Exception:
            pass
        self.client.close()

    def poweroff(self, password):
        i, o, e = self.client.exec_command("sudo -S -p '' poweroff")
        i.write(password + "\n")
        i.flush()
        time.sleep(1.0)
