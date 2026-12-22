#!/usr/bin/env python3
"""Boat agent — runs on the Raspberry Pi 5 (started over SSH by boat_gui.py).

Hardware is the same as motor_servo_demo_hw.py:
  * Motor  : on/off through GPIO 17 (gpiozero.OutputDevice)
  * Rudder : servo on /sys/class/pwm/pwmchip0/pwm0, 50 Hz, 1.5 ms +/- 0.5 ms

Protocol (one text line per message):
  GUI -> agent   H                 heartbeat (must arrive at least every WD seconds)
                 S <pos>           rudder position, -1..1 (clamped to --limit)
                 M 0|1             motor off / on
                 Z                 motor off + rudder neutral
                 Q                 quit (cleans up hardware)
  agent -> GUI   READY ...         hardware initialised
                 ST servo=.. motor=.. temp=.. wd=..
                 LOG <text> / ERR <text>

Safety: if no line arrives for --watchdog seconds (Wi-Fi lost, laptop asleep,
GUI crashed) the motor is switched off. It is NOT switched back on automatically.
On exit / SIGTERM / SIGHUP / stdin closed: motor off, rudder neutral, PWM released.
"""
import argparse
import queue
import signal
import sys
import threading
import time
from pathlib import Path


# ---------------------------------------------------------------- hardware
class RealHardware:
    def __init__(self, chip, channel, gpio, trim):
        from gpiozero import OutputDevice  # only needed on the Pi
        self.trim = trim
        self.chip = Path(f"/sys/class/pwm/pwmchip{chip}")
        self.channel = channel
        self.pwm = self.chip / f"pwm{channel}"
        self.motor = OutputDevice(gpio, initial_value=False)
        self.exported_by_us = False
        if not self.pwm.exists():
            (self.chip / "export").write_text(str(channel))
            self.exported_by_us = True
        # the sysfs files can take a moment to become writable after export
        for _ in range(50):
            try:
                self._w("period", 20000000)  # 50 Hz
                break
            except OSError:
                time.sleep(0.02)
        else:
            self._w("period", 20000000)
        self.servo(0.0)
        self._w("enable", 1)

    def _w(self, name, value):
        (self.pwm / name).write_text(str(value))

    def servo(self, pos):
        self._w("duty_cycle", round(1500000 + 500000 * (pos + self.trim)))

    def motor_on(self, on):
        self.motor.value = bool(on)

    def close(self):
        try:
            self.motor.off()
            self.servo(0.0)
            time.sleep(0.5)
        finally:
            try:
                if (self.pwm / "enable").read_text().strip() == "1":
                    self._w("enable", 0)
            finally:
                try:
                    (self.chip / "unexport").write_text(str(self.channel))
                finally:
                    self.motor.close()


class SimHardware:
    """Stand-in used by the GUI's simulation mode (no Pi needed)."""
    def __init__(self, *a, **k):
        pass

    def servo(self, pos):
        pass

    def motor_on(self, on):
        pass

    def close(self):
        pass


def cpu_temp():
    try:
        return int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000.0
    except Exception:
        return float("nan")


# ---------------------------------------------------------------- main loop
def run(args, fin=sys.stdin, fout=sys.stdout):
    def say(msg):
        try:
            fout.write(msg + "\n")
            fout.flush()
        except Exception:
            pass

    hw_cls = SimHardware if args.sim else RealHardware
    try:
        hw = hw_cls(args.chip, args.channel, args.gpio, args.trim)
    except Exception as e:  # report and give up cleanly
        say(f"ERR hardware init failed: {type(e).__name__}: {e}")
        return 2

    inbox = queue.Queue()

    def reader():
        for line in fin:
            inbox.put(line.strip())
        inbox.put(None)  # EOF -> connection gone

    threading.Thread(target=reader, daemon=True).start()

    servo, motor, wd_tripped = 0.0, False, False
    last_rx = time.monotonic()
    last_st = 0.0
    say(f"READY limit={args.limit} sim={int(args.sim)}")
    try:
        while True:
            try:
                line = inbox.get(timeout=0.05)
            except queue.Empty:
                line = ""
            if line is None:
                say("LOG stdin closed")
                break
            changed = False
            if line:
                last_rx = time.monotonic()
                parts = line.split()
                cmd = parts[0]
                try:
                    if cmd == "S" and len(parts) == 2:
                        servo = max(-args.limit, min(args.limit, float(parts[1])))
                        hw.servo(servo)
                        changed = True
                    elif cmd == "M" and len(parts) == 2:
                        motor = parts[1] == "1"
                        hw.motor_on(motor)
                        if motor:
                            wd_tripped = False
                        changed = True
                    elif cmd == "Z":
                        motor, servo = False, 0.0
                        hw.motor_on(False)
                        hw.servo(0.0)
                        changed = True
                    elif cmd == "Q":
                        say("LOG quit requested")
                        break
                    # "H" and unknown lines (e.g. a leftover sudo password) only refresh the watchdog
                except Exception as e:
                    say(f"ERR {cmd}: {type(e).__name__}: {e}")

            now = time.monotonic()
            if motor and now - last_rx > args.watchdog:
                motor, wd_tripped = False, True
                hw.motor_on(False)
                say("LOG watchdog: no signal from GUI, motor stopped")
                changed = True
            if changed or now - last_st > 0.5:
                last_st = now
                say(f"ST servo={servo:+.3f} motor={int(motor)} temp={cpu_temp():.1f} wd={int(wd_tripped)}")
    finally:
        try:
            hw.close()
        except Exception as e:
            say(f"ERR cleanup: {type(e).__name__}: {e}")
        say("LOG hardware released")
    return 0


def parse(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--chip", type=int, default=0)
    p.add_argument("--channel", type=int, default=0)
    p.add_argument("--gpio", type=int, default=17)
    p.add_argument("--limit", type=float, default=0.5)
    p.add_argument("--trim", type=float, default=0.0)
    p.add_argument("--watchdog", type=float, default=1.0)
    p.add_argument("--sim", action="store_true")
    return p.parse_args(argv)


if __name__ == "__main__":
    def _bye(signum, frame):
        raise SystemExit(0)
    for s in (signal.SIGTERM, getattr(signal, "SIGHUP", None)):
        if s is not None:
            signal.signal(s, _bye)
    sys.exit(run(parse()))
