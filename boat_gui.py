"""Model-ship bridge console (laptop side).

Bridge-style replacement for: Wi-Fi join -> ssh -> sudo python3 motor_servo_demo_hw.py -> arrow keys.
  * Engine order telegraph (STOP / AHEAD; the boat's motor is on/off only)
  * Rudder angle indicator with helm order pointer and actual (boat-reported) needle
  * Helm order buttons P35 ... MIDSHIPS ... S35, click-to-order on the dial
  * Alarm panel with flashing unacknowledged alarms, ACK, audible alarm
  * DAY / DUSK / NIGHT palettes
Connection plumbing lives in boat_link.py, hardware side in boat_agent.py.
"""
import math
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk

from boat_link import DEFAULTS, resource, SimLink, SSHLink, load_config, save_config, wifi_connect

try:
    import winsound
except ImportError:
    winsound = None

APP_NAME = "Model Ship Bridge Console"
VERSION = "2.0"

# ---------------------------------------------------------------- palettes (IEC 62288-like day / dusk / night)
PAL = {
    "DAY": dict(bg="#cfd5dc", panel="#e9edf1", edge="#8a96a3", fg="#0d1117", dim="#5b6672",
                face="#f8fafc", order="#0077b6", port="#c1121f", stbd="#2b9348", ok="#2b9348",
                warn="#d08700", alarm="#d00000", btn="#bfc8d2", btnfg="#0d1117", off="#9aa3ad",
                estop="#c1121f", estopfg="#ffffff", sel="#0077b6", selfg="#ffffff"),
    "DUSK": dict(bg="#10161e", panel="#19222d", edge="#3a4757", fg="#d4dde8", dim="#7d8b9b",
                 face="#0c1118", order="#36c5f0", port="#e5383b", stbd="#3fbf3f", ok="#3fbf3f",
                 warn="#f4a261", alarm="#ff3b3b", btn="#2a3644", btnfg="#d4dde8", off="#2f3a47",
                 estop="#b3141c", estopfg="#ffffff", sel="#1f6f8b", selfg="#ffffff"),
    "NIGHT": dict(bg="#000000", panel="#060606", edge="#2b1a0c", fg="#a36a2c", dim="#5a3a1a",
                  face="#030303", order="#2f7480", port="#8e1616", stbd="#1f6a1f", ok="#1f6a1f",
                  warn="#8a5a10", alarm="#b01010", btn="#140c06", btnfg="#a36a2c", off="#1a1108",
                  estop="#6e0c0c", estopfg="#c08a50", sel="#3a2410", selfg="#c08a50"),
}

# ---------------------------------------------------------------- texts (bridge terms stay English, as on real ships)
T = {
    "zh": {
        "connect": "連線並啟動", "disconnect": "中斷連線", "sim": "模擬模式",
        "settings": "設定", "shutdown": "關閉 Pi 電源",
        "st_idle": "未連線", "st_wifi": "連接 Wi-Fi…", "st_ssh": "SSH 連線中…",
        "st_start": "啟動船上程式…", "st_ok": "操控中", "st_off": "Pi 關機中",
        "keys": "↑ AHEAD　↓ STOP　← → 轉舵 5°　M 正舵　Space / 0 / Esc 緊急停止　A 確認警報",
        "ask_shutdown": "要讓 Raspberry Pi 關機嗎？（推進器會先停止）",
        "countdown": "Pi 關機中，還要 {n} 秒，請勿切斷電源開關",
        "safe_off": "現在可以切斷電源開關了",
        "need_conn": "請先連線", "quit_ask": "推進器仍在運轉，要停止並離開嗎？",
        "ssh_fail": "SSH 連線失敗：{e}\n\n請確認：船的電源已開、筆電已連上 Wi-Fi「{ssid}」。",
        "start_fail": "船上程式啟動失敗：\n{e}", "save": "儲存", "cancel": "取消",
        "apply_next": "（下次連線時生效）",
        "need_pw": "第一次使用：請在［設定］填入 SSH 密碼和 Wi-Fi 密碼（見操作說明書）。",
    },
    "ja": {
        "connect": "接続して起動", "disconnect": "切断", "sim": "シミュレーション",
        "settings": "設定", "shutdown": "ラズパイ終了",
        "st_idle": "未接続", "st_wifi": "Wi-Fi 接続中…", "st_ssh": "SSH 接続中…",
        "st_start": "船側プログラム起動中…", "st_ok": "操船中", "st_off": "ラズパイ終了中",
        "keys": "↑ AHEAD　↓ STOP　← → 転舵 5°　M 舵中央　Space / 0 / Esc 緊急停止　A 警報確認",
        "ask_shutdown": "ラズパイをシャットダウンしますか？（プロペラは先に停止します）",
        "countdown": "ラズパイ終了中 残り {n} 秒 — まだ電源スイッチを切らないで",
        "safe_off": "電源スイッチを切って大丈夫です",
        "need_conn": "先に接続してください", "quit_ask": "プロペラが回っています。停止して終了しますか？",
        "ssh_fail": "SSH 接続に失敗：{e}\n\n確認：船の電源が入っているか、PC が Wi-Fi「{ssid}」に繋がっているか。",
        "start_fail": "船側プログラムの起動に失敗：\n{e}", "save": "保存", "cancel": "キャンセル",
        "apply_next": "（次回接続時に反映）",
        "need_pw": "初回のみ：［設定］で SSH パスワードと Wi-Fi パスワードを入力してください（操作方法の資料を参照）。",
    },
    "en": {
        "connect": "Connect & start", "disconnect": "Disconnect", "sim": "Simulation",
        "settings": "Settings", "shutdown": "Shut down Pi",
        "st_idle": "OFFLINE", "st_wifi": "Joining Wi-Fi…", "st_ssh": "Connecting SSH…",
        "st_start": "Starting boat program…", "st_ok": "IN CONTROL", "st_off": "Pi shutting down",
        "keys": "↑ AHEAD   ↓ STOP   ← → helm 5°   M midships   Space / 0 / Esc E-STOP   A ack alarms",
        "ask_shutdown": "Shut down the Raspberry Pi? (The propeller is stopped first.)",
        "countdown": "Pi shutting down, {n} s left — do NOT switch power off yet",
        "safe_off": "You can switch the power off now",
        "need_conn": "Connect first", "quit_ask": "The propeller is running. Stop it and quit?",
        "ssh_fail": "SSH failed: {e}\n\nCheck the boat is powered and this PC is on Wi-Fi \"{ssid}\".",
        "start_fail": "Boat program failed to start:\n{e}", "save": "Save", "cancel": "Cancel",
        "apply_next": "(applies on next connect)",
        "need_pw": "First run: enter the SSH and Wi-Fi passwords in Settings (see the operating instructions).",
    },
}
LANGS = {"中文": "zh", "日本語": "ja", "English": "en"}

ALARM_TEXT = {
    "link": "COMMUNICATION LOST",
    "wd": "ENGINE STOPPED BY WATCHDOG",
    "temp": "Pi CPU TEMPERATURE HIGH",
    "agent": "BOAT PROGRAM ERROR",
    "mismatch": "ENGINE NOT FOLLOWING ORDER",
}

# telegraph sectors, degrees clockwise from top
TG = {"ASTERN": (-115, -22), "STOP": (-22, 22), "AHEAD": (22, 115)}
TG_ANGLE = {False: 0.0, True: 68.0}

FONT = "Segoe UI"
MONO = "Consolas"


class App:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        if self.cfg.get("palette") not in PAL:
            self.cfg["palette"] = "DUSK"
        self.link = None
        self.ready = False
        self.busy = False
        self.helm = 0.0            # ordered rudder [deg, + = starboard]
        self.eng = False           # ordered engine (True = AHEAD)
        self.st = {}               # last status from the boat
        self.st_time = 0.0
        self.order_time = 0.0
        self.state_key = "st_idle"
        self.off_deadline = None
        self.alarms = {}           # id -> dict(t, active, acked)
        self.blink = False
        self._paint = []           # (widget, {option: palette key})
        self._tw = []              # (widget, text key)
        self.S = root.winfo_fpixels("1i") / 96.0

        root.title(f"{APP_NAME} {VERSION}")
        try:
            root.iconbitmap(default=str(resource("icon.ico")))
        except Exception:
            pass
        self._build()
        self._bind_keys()
        self.apply_palette()
        self._apply_lang()
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        root.after(100, self._poll)
        root.after(200, self._heartbeat)
        root.after(500, self._blink)

    # ================================================================ helpers
    @property
    def P(self):
        return PAL[self.cfg["palette"]]

    def t(self, key, **kw):
        return T[self.cfg["lang"]][key].format(**kw)

    def paint(self, w, **opts):
        self._paint.append((w, opts))
        return w

    def tw(self, w, key):
        self._tw.append((w, key))
        return w

    def log(self, msg):
        def add():
            self.logbox.configure(state="normal")
            self.logbox.insert("end", time.strftime("%H:%M:%S  ") + msg + "\n")
            self.logbox.see("end")
            self.logbox.configure(state="disabled")
        self.root.after(0, add)

    def set_state(self, key):
        self.state_key = key

    def beep(self, pattern):
        if not (winsound and self.cfg.get("sound", True)):
            return
        def run():
            for f, d, gap in pattern:
                try:
                    winsound.Beep(f, d)
                except Exception:
                    return
                time.sleep(gap)
        threading.Thread(target=run, daemon=True).start()

    # rudder units
    def deg_to_pos(self, deg):
        c = self.cfg
        sgn = -1.0 if c["rudder_invert"] else 1.0
        return sgn * deg / c["rudder_max_deg"] * c["servo_limit"]

    def pos_to_deg(self, pos):
        c = self.cfg
        sgn = -1.0 if c["rudder_invert"] else 1.0
        return sgn * pos / c["servo_limit"] * c["rudder_max_deg"]

    # ================================================================ layout
    def panel(self, parent, title, **grid):
        outer = self.paint(tk.Frame(parent, highlightthickness=1), bg="panel", highlightbackground="edge")
        outer.grid(**grid, sticky="nsew", padx=4, pady=4)
        self.paint(tk.Label(outer, text=title, font=(FONT, 9, "bold"), anchor="w", padx=8),
                   bg="panel", fg="dim").pack(fill="x", pady=(4, 0))
        return outer

    def button(self, parent, text=None, cmd=None, font=(FONT, 10, "bold"), key=None, **kw):
        b = tk.Button(parent, text=text or "", command=cmd, font=font, relief="flat", bd=0,
                      takefocus=0, cursor="hand2", padx=8, pady=4, **kw)
        self.paint(b, bg="btn", fg="btnfg", activebackground="sel", activeforeground="selfg")
        if key:
            self.tw(b, key)
        return b

    def _build(self):
        r = self.root
        self.paint(r, bg="bg")
        S = self.S

        # ---- top bar
        top = self.paint(tk.Frame(r, padx=8, pady=6), bg="bg")
        top.pack(fill="x")
        self.paint(tk.Label(top, text="MODEL SHIP · BRIDGE CONSOLE", font=(FONT, 13, "bold")),
                   bg="bg", fg="fg").pack(side="left")
        self.lbl_state = self.paint(tk.Label(top, font=(FONT, 11, "bold"), padx=12), bg="bg", fg="dim")
        self.lbl_state.pack(side="left", padx=12)
        self.lbl_clock = self.paint(tk.Label(top, font=(MONO, 13, "bold")), bg="bg", fg="fg")
        self.lbl_clock.pack(side="right", padx=(10, 0))
        self.btn_set = self.button(top, cmd=self.open_settings, key="settings", font=(FONT, 9))
        self.btn_set.pack(side="right", padx=3)
        self.lang_var = tk.StringVar(value=[k for k, v in LANGS.items() if v == self.cfg["lang"]][0])
        cb = ttk.Combobox(top, textvariable=self.lang_var, values=list(LANGS), width=8,
                          state="readonly", takefocus=0)
        cb.pack(side="right", padx=3)
        cb.bind("<<ComboboxSelected>>", lambda e: self._change_lang())
        self.pal_btns = {}
        for name in ("NIGHT", "DUSK", "DAY"):
            b = self.button(top, text=name, font=(FONT, 9), cmd=lambda n=name: self.set_palette(n))
            b.pack(side="right", padx=1)
            self.pal_btns[name] = b
        self.sim_var = tk.BooleanVar(value=False)
        self.chk_sim = self.paint(tk.Checkbutton(top, variable=self.sim_var, takefocus=0, font=(FONT, 9)),
                                  bg="bg", fg="fg", selectcolor="panel", activebackground="bg",
                                  activeforeground="fg")
        self.tw(self.chk_sim, "sim")
        self.chk_sim.pack(side="right", padx=8)
        self.btn_conn = self.button(top, cmd=self.toggle_connect, font=(FONT, 10, "bold"))
        self.btn_conn.pack(side="right", padx=6)

        self.banner = self.paint(tk.Label(r, font=(FONT, 12, "bold"), pady=3), bg="bg", fg="warn")
        self.banner.pack(fill="x")

        # ---- main grid
        main = self.paint(tk.Frame(r, padx=4), bg="bg")
        main.pack(fill="both", expand=True)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        # engine telegraph
        pe = self.panel(main, "ENGINE ORDER TELEGRAPH", row=0, column=0)
        self.cv_tg = self.paint(tk.Canvas(pe, width=280 * S, height=300 * S, highlightthickness=0),
                                bg="panel")
        self.cv_tg.pack(padx=8)
        self.cv_tg.bind("<Button-1>", self._click_telegraph)
        bf = self.paint(tk.Frame(pe), bg="panel")
        bf.pack(fill="x", padx=8, pady=(0, 8))
        self.btn_ahead = self.button(bf, "AHEAD  ↑", lambda: self.engine(True), font=(FONT, 12, "bold"))
        self.btn_ahead.pack(side="left", expand=True, fill="x", padx=2, ipady=6)
        self.btn_stop = self.button(bf, "STOP  ↓", lambda: self.engine(False), font=(FONT, 12, "bold"))
        self.btn_stop.pack(side="left", expand=True, fill="x", padx=2, ipady=6)

        # rudder
        pr = self.panel(main, "RUDDER ANGLE INDICATOR  ·  HELM ORDER", row=0, column=1)
        self.cv_rud = self.paint(tk.Canvas(pr, width=560 * S, height=300 * S, highlightthickness=0),
                                 bg="panel")
        self.cv_rud.pack(padx=8)
        self.cv_rud.bind("<Button-1>", self._click_rudder)
        self.cv_rud.bind("<B1-Motion>", self._click_rudder)
        hf = self.paint(tk.Frame(pr), bg="panel")
        hf.pack(pady=(0, 8))
        self.helm_btns = []
        self._make_helm_buttons(hf)

        # right column: status, alarms, e-stop
        right = self.paint(tk.Frame(main), bg="bg")
        right.grid(row=0, column=2, sticky="nsew")
        right.rowconfigure(1, weight=1)
        ps = self.panel(right, "SYSTEM STATUS", row=0, column=0)
        self.lamps = {}
        for key, label in (("link", "LINK"), ("prog", "BOAT PROGRAM"), ("eng", "ENGINE"),
                           ("wd", "WATCHDOG"), ("temp", "Pi CPU TEMP"), ("mode", "MODE")):
            row = self.paint(tk.Frame(ps), bg="panel")
            row.pack(fill="x", padx=10, pady=1)
            lamp = self.paint(tk.Label(row, text="●", font=(FONT, 12)), bg="panel", fg="off")
            lamp.pack(side="left")
            self.paint(tk.Label(row, text=label, font=(FONT, 9), width=14, anchor="w"),
                       bg="panel", fg="dim").pack(side="left", padx=4)
            val = self.paint(tk.Label(row, font=(MONO, 10, "bold"), anchor="e", width=9),
                             bg="panel", fg="fg")
            val.pack(side="right")
            self.lamps[key] = (lamp, val)
        self.paint(tk.Frame(ps, height=6), bg="panel").pack()

        pa = self.panel(right, "ALARMS", row=1, column=0)
        self.alarm_list = self.paint(tk.Text(pa, height=6, width=42, wrap="none", font=(MONO, 9, "bold"),
                                             relief="flat", state="disabled", cursor="arrow",
                                             takefocus=0),
                                     bg="face", fg="fg")
        self.alarm_list.pack(fill="both", expand=True, padx=8)
        af = self.paint(tk.Frame(pa), bg="panel")
        af.pack(fill="x", padx=8, pady=6)
        self.btn_ack = self.button(af, "ACK (A)", self.ack_alarms)
        self.btn_ack.pack(side="left")
        self.sound_var = tk.BooleanVar(value=self.cfg.get("sound", True))
        self.chk_sound = self.paint(tk.Checkbutton(af, text="SOUND", variable=self.sound_var, takefocus=0,
                                                   font=(FONT, 9), command=self._sound_changed),
                                    bg="panel", fg="fg", selectcolor="face", activebackground="panel",
                                    activeforeground="fg")
        self.chk_sound.pack(side="right")

        self.btn_estop = tk.Button(right, text="EMERGENCY STOP\nSTOP + MIDSHIPS", font=(FONT, 14, "bold"),
                                   relief="raised", bd=3, takefocus=0, cursor="hand2", command=self.estop,
                                   height=3)
        self.paint(self.btn_estop, bg="estop", fg="estopfg", activebackground="alarm",
                   activeforeground="estopfg")
        self.btn_estop.grid(row=2, column=0, sticky="ew", padx=4, pady=4)
        self.btn_shut = self.button(right, cmd=self.shutdown_pi, key="shutdown", font=(FONT, 9))
        self.btn_shut.grid(row=3, column=0, sticky="ew", padx=4, pady=(0, 4))

        # ---- bottom: key help + event log
        self.lbl_keys = self.paint(tk.Label(r, font=(FONT, 9)), bg="bg", fg="dim")
        self.tw(self.lbl_keys, "keys")
        self.lbl_keys.pack(pady=(2, 0))
        self.logbox = self.paint(tk.Text(r, height=5, state="disabled", font=(MONO, 9), relief="flat",
                                         takefocus=0, cursor="arrow"),
                                 bg="face", fg="dim")
        self.logbox.pack(fill="x", padx=8, pady=(2, 8))

    def _make_helm_buttons(self, parent):
        for b in self.helm_btns:
            b.destroy()
        self.helm_btns = []
        mx = self.cfg["rudder_max_deg"]
        steps = [d for d in (35, 20, 10) if d <= mx]
        if mx not in steps:
            steps = [mx] + steps
        orders = [(-d, f"P{d:g}") for d in steps] + [(0, "MID")] + [(d, f"S{d:g}") for d in reversed(steps)]
        for deg, lab in orders:
            b = self.button(parent, lab, lambda d=deg: self.set_helm(d), font=(FONT, 10, "bold"))
            b.configure(width=5)
            b.pack(side="left", padx=2, ipady=3)
            b._deg = deg
            self.helm_btns.append(b)
        self._helm_parent = parent

    def _bind_keys(self):
        def b(seq, fn):
            def h(e):
                if isinstance(e.widget, (tk.Entry, ttk.Entry, ttk.Combobox)) or \
                        e.widget.winfo_toplevel() is not self.root:
                    return None
                fn()
                return "break"
            self.root.bind_all(seq, h)
        b("<Left>", lambda: self.set_helm(self.helm - self.cfg["rudder_step_deg"]))
        b("<Right>", lambda: self.set_helm(self.helm + self.cfg["rudder_step_deg"]))
        b("<Up>", lambda: self.engine(True))
        b("<Down>", lambda: self.engine(False))
        b("m", lambda: self.set_helm(0))
        b("a", self.ack_alarms)
        for k in ("<space>", "<Escape>", "0", "<KP_0>"):
            b(k, self.estop)

    # ================================================================ palette / language
    def set_palette(self, name):
        self.cfg["palette"] = name
        save_config(self.cfg)
        self.apply_palette()

    def apply_palette(self):
        P = self.P
        for w, opts in self._paint:
            try:
                w.configure(**{k: P[v] for k, v in opts.items()})
            except tk.TclError:
                pass
        for n, b in self.pal_btns.items():
            sel = n == self.cfg["palette"]
            b.configure(bg=P["sel"] if sel else P["btn"], fg=P["selfg"] if sel else P["btnfg"])
        self.alarm_list.tag_configure("unack", foreground=P["alarm"])
        self.alarm_list.tag_configure("ack", foreground=P["warn"])
        self.alarm_list.tag_configure("clr", foreground=P["dim"])
        self._refresh()

    def _change_lang(self):
        self.cfg["lang"] = LANGS[self.lang_var.get()]
        save_config(self.cfg)
        self._apply_lang()

    def _apply_lang(self):
        for w, k in self._tw:
            w.configure(text=self.t(k))
        self._refresh()

    def _sound_changed(self):
        self.cfg["sound"] = self.sound_var.get()
        save_config(self.cfg)

    # ================================================================ drawing
    def _draw_telegraph(self):
        cv, P, S = self.cv_tg, self.P, self.S
        cv.delete("all")
        cx, cy, R = 140, 160, 118
        cv.create_oval(cx - R - 8, cy - R - 8, cx + R + 8, cy + R + 8, fill=P["edge"], outline="")
        cv.create_oval(cx - R, cy - R, cx + R, cy + R, fill=P["face"], outline=P["dim"], width=2)
        fills = {"ASTERN": P["off"], "STOP": P["panel"], "AHEAD": P["panel"]}
        for name, (a1, a2) in TG.items():
            cv.create_arc(cx - R + 6, cy - R + 6, cx + R - 6, cy + R - 6, start=90 - a2, extent=a2 - a1,
                          fill=fills[name], outline=P["dim"], width=1, style="pieslice")
            am = math.radians((a1 + a2) / 2)
            rr = R * 0.74
            tx, ty = cx + rr * math.sin(am), cy - rr * math.cos(am)
            col = P["dim"] if name == "ASTERN" else (P["stbd"] if name == "AHEAD" else P["fg"])
            label = "ASTERN\n(N/A)" if name == "ASTERN" else ("FULL\nAHEAD" if name == "AHEAD" else "STOP")
            cv.create_text(tx, ty, text=label, fill=col, font=(FONT, 10, "bold"), justify="center")
        cv.create_oval(cx - R * 0.25, cy - R * 0.25, cx + R * 0.3, cy + R * 0.25, fill=P["face"], outline=P["dim"])
        # answer pointer (engine actually running?) on the rim
        if self.ready:
            ans = bool(self.st.get("motor"))
            a = math.radians(TG_ANGLE[ans])
            match = ans == self.eng
            col = P["ok"] if match else (P["alarm"] if self.blink else P["face"])
            r1, r2 = R + 2, R + 16
            p = [cx + r1 * math.sin(a), cy - r1 * math.cos(a),
                 cx + r2 * math.sin(a + 0.08), cy - r2 * math.cos(a + 0.08),
                 cx + r2 * math.sin(a - 0.08), cy - r2 * math.cos(a - 0.08)]
            cv.create_polygon(p, fill=col, outline=P["edge"])
        # order lever
        a = math.radians(TG_ANGLE[self.eng])
        L = R * 0.5
        cv.create_line(cx, cy, cx + L * math.sin(a), cy - L * math.cos(a), fill=P["order"], width=10,
                       capstyle="round", arrow="last", arrowshape=(16, 18, 9))
        cv.create_oval(cx - 14, cy - 14, cx + 14, cy + 14, fill=P["order"], outline=P["edge"], width=2)
        o = "AHEAD" if self.eng else "STOP"
        e = ("AHEAD" if self.st.get("motor") else "STOP") if self.ready else "---"
        cv.create_text(cx, cy + R * 0.55, text=f"ORDER   {o}", fill=P["order"], font=(MONO, 10, "bold"))
        ecol = P["dim"] if not self.ready else (P["ok"] if e == o else P["alarm"])
        cv.create_text(cx, cy + R * 0.74, text=f"ENGINE  {e}", fill=ecol, font=(MONO, 10, "bold"))
        cv.scale("all", 0, 0, S, S)

    def _draw_rudder(self):
        cv, P, S = self.cv_rud, self.P, self.S
        cv.delete("all")
        cx, cy, R = 280, 250, 210
        span = 45
        mx = self.cfg["rudder_max_deg"]

        def pt(deg, r):
            a = math.radians(deg)
            return cx + r * math.sin(a), cy - r * math.cos(a)

        # coloured bands port / starboard
        for lo, hi, col in ((-span, 0, P["port"]), (0, span, P["stbd"])):
            cv.create_arc(cx - R, cy - R, cx + R, cy + R, start=90 - hi, extent=hi - lo, style="arc",
                          outline=col, width=12)
        # ticks
        for d in range(-span, span + 1, 5):
            long_ = d % 10 == 0
            x0, y0 = pt(d, R - 8 - (16 if long_ else 8))
            x1, y1 = pt(d, R - 8)
            cv.create_line(x0, y0, x1, y1, fill=P["fg"] if long_ else P["dim"], width=2 if long_ else 1)
            if long_:
                tx, ty = pt(d, R - 42)
                cv.create_text(tx, ty, text=str(abs(d)), fill=P["fg"], font=(FONT, 10, "bold"))
        # hard-over limits
        for d in (-mx, mx):
            x0, y0 = pt(d, R + 8)
            x1, y1 = pt(d, R - 26)
            cv.create_line(x0, y0, x1, y1, fill=P["warn"], width=3)
        cv.create_text(cx - R * 0.78, cy - 18, text="PORT", fill=P["port"], font=(FONT, 14, "bold"))
        cv.create_text(cx + R * 0.78, cy - 18, text="STBD", fill=P["stbd"], font=(FONT, 14, "bold"))

        # helm order pointer (outside the arc)
        a = math.radians(self.helm)
        r1, r2 = R + 9, R + 28
        cv.create_polygon(cx + r1 * math.sin(a), cy - r1 * math.cos(a),
                          cx + r2 * math.sin(a + 0.045), cy - r2 * math.cos(a + 0.045),
                          cx + r2 * math.sin(a - 0.045), cy - r2 * math.cos(a - 0.045),
                          fill=P["order"], outline=P["edge"])
        # actual rudder needle (boat-reported); falls back to order in grey when offline
        if self.ready and "servo" in self.st:
            act, col = self.pos_to_deg(self.st["servo"]), P["fg"]
        else:
            act, col = self.helm, P["off"]
        x1, y1 = pt(act, R - 20)
        cv.create_line(cx, cy, x1, y1, fill=col, width=5, capstyle="round")
        cv.create_oval(cx - 12, cy - 12, cx + 12, cy + 12, fill=P["edge"], outline=col, width=2)

        def fmt(d):
            if abs(d) < 0.5:
                return "MIDSHIPS"
            return f"{'STBD' if d > 0 else 'PORT'} {abs(d):.0f}°"
        side_col = P["fg"] if abs(act) < 0.5 else (P["stbd"] if act > 0 else P["port"])
        cv.create_text(cx, cy - 78, text=fmt(act) if self.ready else "---", fill=side_col,
                       font=(MONO, 26, "bold"))
        cv.create_text(cx, cy - 42, text=f"ORDER  {fmt(self.helm)}", fill=P["order"], font=(MONO, 11, "bold"))
        cv.create_text(cx, cy + 32, text="click / drag on the dial to order helm", fill=P["dim"],
                       font=(FONT, 8))
        cv.scale("all", 0, 0, S, S)

    def _draw_alarms(self):
        al = self.alarm_list
        al.configure(state="normal")
        al.delete("1.0", "end")
        if not self.alarms:
            al.insert("end", " NO ALARMS\n", "clr")
        for aid, a in sorted(self.alarms.items(), key=lambda kv: kv[1]["t"]):
            if not a["acked"]:
                tag = "unack"
                text = ALARM_TEXT[aid] if self.blink or not a["active"] else ""
            else:
                tag, text = "ack", ALARM_TEXT[aid]
            state = "" if a["active"] else "  (CLEARED)"
            al.insert("end", f" {time.strftime('%H:%M:%S', time.localtime(a['t']))} {text}{state if text else ''}\n", tag)
        al.configure(state="disabled")

    def _refresh(self):
        P = self.P
        now = time.monotonic()
        age = now - self.st_time if self.st_time else 1e9
        live = self.ready and age < 1.5

        self.lbl_clock.configure(text=time.strftime("%H:%M:%S"))
        st_key = self.state_key
        col = {"st_ok": P["ok"], "st_idle": P["dim"]}.get(st_key, P["warn"])
        txt = self.t(st_key)
        if self.ready and not live:
            txt, col = "LINK LOST", P["alarm"]
        self.lbl_state.configure(text="● " + txt, fg=col)
        self.btn_conn.configure(text=self.t("disconnect" if self.link else "connect"),
                                state="disabled" if self.busy else "normal")

        if self.off_deadline is not None:
            n = int(self.off_deadline - now) + 1
            self.banner.configure(text=self.t("countdown", n=n) if n > 0 else self.t("safe_off"),
                                  fg=P["warn"] if n > 0 else P["ok"])
        else:
            self.banner.configure(text="")

        # lamps
        temp = self.st.get("temp")
        def lamp(k, colour, value):
            l, v = self.lamps[k]
            l.configure(fg=colour)
            v.configure(text=value)
        lamp("link", P["ok"] if live else (P["alarm"] if self.ready else P["off"]),
             f"{age:4.1f} s" if self.ready else "---")
        lamp("prog", P["ok"] if self.ready else P["off"], "RUN" if self.ready else "---")
        eng_on = self.ready and bool(self.st.get("motor"))
        lamp("eng", P["stbd"] if eng_on else P["off"], ("AHEAD" if eng_on else "STOP") if self.ready else "---")
        wd = self.ready and bool(self.st.get("wd"))
        lamp("wd", P["alarm"] if wd else (P["ok"] if self.ready else P["off"]),
             "TRIPPED" if wd else ("ARMED" if self.ready else "---"))
        if temp is not None and temp == temp:
            lamp("temp", P["alarm"] if temp > 75 else (P["warn"] if temp > 65 else P["ok"]), f"{temp:.1f}°C")
        else:
            lamp("temp", P["off"], "---")
        lamp("mode", P["warn"] if self.sim_var.get() else P["ok"], "SIM" if self.sim_var.get() else "LIVE")

        # helm buttons: highlight current order
        for b in self.helm_btns:
            sel = abs(b._deg - self.helm) < 0.01
            b.configure(bg=P["sel"] if sel else P["btn"], fg=P["selfg"] if sel else P["btnfg"])
        self.btn_ahead.configure(bg=P["stbd"] if self.eng else P["btn"], fg=P["selfg"] if self.eng else P["btnfg"])
        self.btn_stop.configure(bg=P["sel"] if not self.eng else P["btn"],
                                fg=P["selfg"] if not self.eng else P["btnfg"])

        self._draw_telegraph()
        self._draw_rudder()
        self._draw_alarms()

    # ================================================================ alarms
    def alarm(self, aid, active):
        a = self.alarms.get(aid)
        if active and (a is None or not a["active"]):
            self.alarms[aid] = dict(t=time.time(), active=True, acked=False)
            self.log("ALARM  " + ALARM_TEXT[aid])
        elif not active and a is not None and a["active"]:
            a["active"] = False
            if a["acked"]:
                del self.alarms[aid]

    def ack_alarms(self):
        for aid in list(self.alarms):
            a = self.alarms[aid]
            a["acked"] = True
            if not a["active"]:
                del self.alarms[aid]

    def _check_alarms(self):
        now = time.monotonic()
        if self.ready:
            self.alarm("link", now - self.st_time > 1.5)
            self.alarm("wd", bool(self.st.get("wd")))
            temp = self.st.get("temp")
            self.alarm("temp", temp is not None and temp == temp and temp > 75)
            self.alarm("mismatch", now - self.order_time > 2.0 and now - self.st_time < 1.5
                       and bool(self.st.get("motor")) != self.eng)
        else:
            for k in ("link", "mismatch"):
                self.alarm(k, False)

    def _blink(self):
        self.blink = not self.blink
        self._check_alarms()
        if self.blink and any(not a["acked"] for a in self.alarms.values()):
            self.beep([(880, 180, 0)])
        self.root.after(500, self._blink)

    # ================================================================ orders
    def send(self, line):
        if not (self.link and self.ready):
            return False
        try:
            self.link.send(line)
            return True
        except Exception as e:
            self.log(f"send failed: {e}")
            return False

    def engine(self, ahead):
        self.root.focus_set()
        if not self.ready:
            self.log(self.t("need_conn"))
            return
        if ahead != self.eng:
            self.beep([(1300, 90, 0.06), (1300, 90, 0)])  # telegraph bell
            self.log(f"ENGINE ORDER  {'AHEAD' if ahead else 'STOP'}")
        self.eng = ahead
        self.order_time = time.monotonic()
        self.send(f"M {int(ahead)}")
        self._refresh()

    def set_helm(self, deg):
        self.root.focus_set()
        mx = self.cfg["rudder_max_deg"]
        deg = round(max(-mx, min(mx, deg)), 1)
        if deg != self.helm:
            self.helm = deg
            self.send(f"S {self.deg_to_pos(deg):.4f}")
        self._refresh()

    def estop(self):
        self.root.focus_set()
        self.eng = False
        self.helm = 0.0
        self.order_time = time.monotonic()
        if self.send("Z"):
            self.log("EMERGENCY STOP")
        self._refresh()

    def _click_telegraph(self, e):
        S = self.S
        dx, dy = e.x / S - 140, e.y / S - 160
        if math.hypot(dx, dy) > 135:
            return
        ang = math.degrees(math.atan2(dx, -dy))
        if TG["AHEAD"][0] <= ang <= TG["AHEAD"][1]:
            self.engine(True)
        elif TG["STOP"][0] <= ang <= TG["STOP"][1] or math.hypot(dx, dy) < 40:
            self.engine(False)

    def _click_rudder(self, e):
        S = self.S
        dx, dy = e.x / S - 280, e.y / S - 250
        if dy > 0 or math.hypot(dx, dy) < 60:
            return
        self.set_helm(round(math.degrees(math.atan2(dx, -dy))))

    # ================================================================ connection
    def agent_args(self):
        c = self.cfg
        return ["--chip", str(c["pwm_chip"]), "--channel", str(c["pwm_channel"]),
                "--gpio", str(c["motor_gpio"]), "--limit", str(c["servo_limit"]),
                "--trim", str(c["servo_trim"]), "--watchdog", str(c["watchdog_s"])]

    def toggle_connect(self):
        self.root.focus_set()
        if self.link:
            self.disconnect()
        else:
            self.connect()

    def connect(self):
        if not self.sim_var.get() and not self.cfg.get("password"):
            messagebox.showinfo(APP_NAME, self.t("need_pw"))
            self.open_settings()
            return
        self.busy = True
        self.off_deadline = None
        sim = self.sim_var.get()

        def work():
            try:
                if sim:
                    link = SimLink(self.agent_args())
                else:
                    if self.cfg["auto_wifi"]:
                        self.set_state("st_wifi")
                        wifi_connect(self.cfg["wifi_ssid"], self.cfg["wifi_password"], self.log)
                    try:
                        link = SSHLink(self.cfg, self.agent_args(), self.set_state)
                    except Exception as e:
                        msg = self.t("ssh_fail", e=e, ssid=self.cfg["wifi_ssid"])
                        self.root.after(0, lambda: messagebox.showerror(APP_NAME, msg))
                        raise
                self.link = link
                self.log("link opened" + (" (simulation)" if sim else ""))
            except Exception as e:
                self.log(f"connect failed: {type(e).__name__}: {e}")
                self.set_state("st_idle")
            finally:
                self.busy = False
        threading.Thread(target=work, daemon=True).start()

    def disconnect(self, wait=False):
        link, self.link = self.link, None
        was_ready, self.ready = self.ready, False
        self.eng = False
        self.set_state("st_idle")
        if not link:
            return

        def work():
            try:
                if was_ready:
                    link.send("Z")
                    link.send("Q")
                    time.sleep(0.8)
            except Exception:
                pass
            link.close()
            self.log("disconnected")
        th = threading.Thread(target=work, daemon=True)
        th.start()
        if wait:
            th.join(5)

    def _poll(self):
        link = self.link
        if link:
            try:
                while True:
                    tag, line = link.q.get_nowait()
                    self._handle(tag, line)
            except queue.Empty:
                pass
        self._refresh()
        self.root.after(100, self._poll)

    def _handle(self, tag, line):
        if tag == "eof":
            self.log("boat program ended")
            self.ready = False
            self.link = None
            self.eng = False
            self.set_state("st_idle")
            return
        if tag == "err":
            if line.strip():
                self.log("[pi] " + line)
            return
        if line.startswith("READY"):
            self.ready = True
            self.st_time = time.monotonic()
            self.eng = False
            self.set_state("st_ok")
            self.log(line)
            self.send(f"S {self.deg_to_pos(self.helm):.4f}")
        elif line.startswith("ST "):
            st = {}
            for kv in line[3:].split():
                k, _, v = kv.partition("=")
                try:
                    st[k] = float(v)
                except ValueError:
                    pass
            if st.get("wd") and not self.st.get("wd"):
                self.eng = False  # the boat stopped the engine; telegraph follows
            self.st = st
            self.st_time = time.monotonic()
        elif line.startswith("ERR"):
            self.log(line)
            self.alarm("agent", True)
            if not self.ready:
                messagebox.showerror(APP_NAME, self.t("start_fail", e=line[4:]))
        else:
            self.log(line)

    def _heartbeat(self):
        if self.ready:
            self.send("H")
        self.root.after(200, self._heartbeat)

    # ================================================================ shutdown / settings / close
    def shutdown_pi(self):
        self.root.focus_set()
        if not self.link:
            messagebox.showinfo(APP_NAME, self.t("need_conn"))
            return
        if not messagebox.askyesno(APP_NAME, self.t("ask_shutdown")):
            return
        link = self.link
        self.link, self.ready, self.eng = None, False, False
        self.busy = True
        self.set_state("st_off")

        def work():
            try:
                try:
                    link.send("Z")
                    link.send("Q")
                except Exception:
                    pass
                time.sleep(1.5)
                link.poweroff(self.cfg["password"])
                self.log("poweroff sent")
                self.off_deadline = time.monotonic() + 60
            except Exception as e:
                self.log(f"poweroff failed: {e}")
            finally:
                try:
                    link.client.close() if hasattr(link, "client") else link.close()
                except Exception:
                    pass
                self.busy = False
                self.set_state("st_idle")
        threading.Thread(target=work, daemon=True).start()

    def open_settings(self):
        win = tk.Toplevel(self.root)
        win.title(self.t("settings"))
        win.transient(self.root)
        win.grab_set()
        fields = [("host", "Pi IP"), ("user", "SSH user"), ("password", "SSH password"),
                  ("wifi_ssid", "Wi-Fi SSID"), ("wifi_password", "Wi-Fi password"),
                  ("pwm_chip", "PWM chip"), ("pwm_channel", "PWM channel"),
                  ("motor_gpio", "Motor GPIO"), ("servo_limit", "Servo limit (0–1)"),
                  ("rudder_max_deg", "Rudder at limit [deg]"), ("rudder_step_deg", "Arrow-key step [deg]"),
                  ("servo_trim", "Servo trim"), ("watchdog_s", "Watchdog [s]"),
                  ("remote_dir", "Folder on Pi")]
        vars_ = {}
        for i, (k, lab) in enumerate(fields):
            ttk.Label(win, text=lab).grid(row=i, column=0, sticky="e", padx=6, pady=2)
            v = tk.StringVar(value=str(self.cfg[k]))
            ttk.Entry(win, textvariable=v, width=24,
                      show="*" if "password" in k else "").grid(row=i, column=1, padx=6, pady=2)
            vars_[k] = v
        n = len(fields)
        aw = tk.BooleanVar(value=self.cfg["auto_wifi"])
        inv = tk.BooleanVar(value=self.cfg["rudder_invert"])
        ttk.Checkbutton(win, text="Auto-join Wi-Fi on connect", variable=aw).grid(row=n, column=0, columnspan=2)
        ttk.Checkbutton(win, text="Reverse rudder direction (PORT ↔ STBD)", variable=inv).grid(
            row=n + 1, column=0, columnspan=2)

        def ok():
            for k, v in vars_.items():
                try:
                    self.cfg[k] = type(DEFAULTS[k])(v.get())
                except ValueError:
                    messagebox.showerror(APP_NAME, f"{k}: {v.get()}", parent=win)
                    return
            self.cfg["auto_wifi"] = aw.get()
            self.cfg["rudder_invert"] = inv.get()
            save_config(self.cfg)
            self._make_helm_buttons(self._helm_parent)
            self.set_helm(self.helm)
            self.apply_palette()
            win.destroy()
            self.root.focus_set()
        bf = ttk.Frame(win)
        bf.grid(row=n + 2, column=0, columnspan=2, pady=8)
        ttk.Button(bf, text=self.t("save"), command=ok).pack(side="left", padx=4)
        ttk.Button(bf, text=self.t("cancel"), command=win.destroy).pack(side="left", padx=4)
        ttk.Label(win, text="PWM / GPIO / trim / watchdog " + self.t("apply_next"), foreground="#666").grid(
            row=n + 3, column=0, columnspan=2, pady=(0, 6))

    def on_close(self):
        if self.ready and self.st.get("motor"):
            if not messagebox.askyesno(APP_NAME, self.t("quit_ask")):
                return
        self.disconnect(wait=True)
        self.root.destroy()


def main():
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
