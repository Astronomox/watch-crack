"""The voice, the alerts and the watch connection.

  python talk.py                          run it in this window
  python talk.py test                     hear the welcome and goodbye, without locking
  python talk.py test en-GB-SoniaNeural   try another voice
"""
import asyncio
import ctypes
import hashlib
import json
import os
import socket
import sys
import threading
import time
import urllib.request
from collections import deque
from pathlib import Path

try:
    import edge_tts
    import psutil
    from bleak import BleakClient, BleakScanner
except ImportError:
    sys.exit("Install the packages first:  python -m pip install -r requirements.txt")

CPU_LIMIT = 90
RAM_LIMIT = 70
BATTERY_LEVELS = (20, 10)

VOICE = "en-US-AvaMultilingualNeural"
SPEED = "-10%"
PITCH = "-8Hz"

WELCOME_PAUSE = 5
GONE_AFTER = 10
LOCK_WHILE_IN_USE = True
LOCK_GAP = 60
RECORDING_WAIT = 4

BUZZ_CONNECTED = 1
BUZZ_UNLOCKED = 2
BUZZ_LOCKED = 3

GREETING = "Hello, welcome. It seems it's finally on."
CONTINUE = "Alright, let's continue what we're doing."
BACK = "Hey, welcome back. Let's continue what we're doing."
GOODBYE = "Oh, it's off now. Well, looks like I have to lock."
STILL_HERE = "Oh, it's off now."
NO_NETWORK = "You have lost your network connection."
NO_DATA = "{} is connected, but there is no internet. Your data may have finished."
LOW_BATTERY = "Battery is at {:.0f}%. Please connect the charger."
CPU_HIGH = "{}% CPU has been used."
RAM_HIGH = "{}% RAM has been used."
NEW_WIFI = "You are now connected to {}."

CACHE = Path(__file__).with_name("voice_cache")
CONFIG = Path(__file__).with_name("config.json")
FROM_WATCH = "6e400003-b5a3-f393-e0a9-e50e24dcca9f"
TO_WATCH = "6e400002-b5a3-f393-e0a9-e50e24dcca9f"
VIBRATE_ON = bytes.fromhex("df0006f502010b000101")
VIBRATE_OFF = bytes.fromhex("df0006f402010b000100")

# Half a second of silent MP3, so a Bluetooth speaker doesn't swallow the first word.
SILENCE = (b"\xff\xf3\x64\xc4" + bytes(140)) * 21

OFFLINE_VOICE = """Add-Type -AssemblyName System.Speech
$v = New-Object System.Speech.Synthesis.SpeechSynthesizer
$v.SelectVoiceByHints('Female')
$v.Rate = -1
$v.Speak($env:SAY)"""

WIFI = """[Console]::OutputEncoding = [Text.Encoding]::UTF8
while ($true) {
  $n = Get-NetConnectionProfile -ErrorAction SilentlyContinue |
    Where-Object { $_.InterfaceAlias -like 'Wi-Fi*' } | Select-Object -First 1
  try { [Console]::WriteLine('wifi=' + $n.Name) } catch { exit }
  Start-Sleep 2
}"""


def watch_address():
    try:
        return json.loads(CONFIG.read_text())["address"]
    except (OSError, ValueError, KeyError):
        sys.exit("No watch saved yet. Run:  python check.py find")


def every_line(wifi):
    """Every line to record in advance, so she can answer straight away."""
    return [GREETING, CONTINUE, GOODBYE, BACK, STILL_HERE, NO_NETWORK,
            *([NO_DATA.format(wifi), NEW_WIFI.format(wifi)] if wifi else []),
            *(CPU_HIGH.format(n) for n in range(CPU_LIMIT // 5 * 5, 101, 5)),
            *(RAM_HIGH.format(n) for n in range(RAM_LIMIT // 5 * 5, 101, 5)),
            *(LOW_BATTERY.format(n) for n in range(max(BATTERY_LEVELS), 0, -1))]


def powershell(script, **kw):
    return asyncio.create_subprocess_exec(
        "powershell", "-NoProfile", "-Command", script,
        creationflags=0x08000000 if sys.platform == "win32" else 0, **kw)


def play(path, stop):
    def mci(text):
        answer = ctypes.create_unicode_buffer(128)
        error = ctypes.windll.winmm.mciSendStringW(text, answer, 128, None)
        if error:
            raise OSError(f"Windows audio error {error}")
        return answer.value

    mci(f'open "{path}" type mpegvideo alias watchvoice')
    try:
        mci("play watchvoice")
        while not stop.is_set() and mci("status watchvoice mode") == "playing":
            time.sleep(0.05)
    finally:
        mci("close watchvoice")


def wait_turn(stop):
    """Holding this local port means it is your turn to speak."""
    while not stop.is_set():
        turn = socket.socket()
        try:
            turn.bind(("127.0.0.1", 47633))
            return turn
        except OSError:
            turn.close()
            time.sleep(0.1)


class Voice:
    def __init__(self, name=VOICE):
        self.name, self.queue = name, asyncio.Queue()
        self.stop, self.process, self.hushes = threading.Event(), None, 0
        self.recording = {}

    async def say(self, text):
        self.queue.put_nowait(text)

    async def hush(self):
        print("(quiet)")
        self.hushes += 1
        while not self.queue.empty():
            self.queue.get_nowait()
            self.queue.task_done()
        self.stop.set()
        if self.process and self.process.returncode is None:
            self.process.kill()

    def path(self, text):
        key = hashlib.sha1(f"{self.name}{SPEED}{PITCH}{text}".encode()).hexdigest()[:16]
        return CACHE / f"{key}.mp3"

    async def _record(self, text):
        sound = bytearray(SILENCE)
        async with asyncio.timeout(30):
            async for part in edge_tts.Communicate(
                    text, self.name, rate=SPEED, pitch=PITCH).stream():
                if part["type"] == "audio":
                    sound += part["data"]
        CACHE.mkdir(exist_ok=True)
        self.path(text).write_bytes(sound)

    def record(self, text):
        if text not in self.recording:
            task = self.recording[text] = asyncio.create_task(self._record(text))
            task.add_done_callback(lambda t: (self.recording.pop(text), t.cancelled() or t.exception()))
        return self.recording[text]

    async def prepare(self, texts):
        todo = [t for t in texts if not self.path(t).exists()]

        async def worker():
            while todo:
                try:
                    await asyncio.shield(self.record(todo.pop(0)))
                except Exception:
                    todo.clear()
        if todo:
            print(f"Recording {len(todo)} new lines in the background...")
            await asyncio.gather(*(worker() for _ in range(3)))
            print("Recording finished." if all(self.path(t).exists() for t in texts)
                  else "Some lines are still missing. Trying again later.")

    async def run(self):
        while True:
            text = await self.queue.get()
            self.stop = stop = threading.Event()
            turn = None
            try:
                if not self.path(text).exists():
                    await asyncio.wait({self.record(text)}, timeout=RECORDING_WAIT)
                turn = await asyncio.to_thread(wait_turn, stop)
                if stop.is_set():
                    continue
                print("SAYS:", text)
                try:
                    if not self.path(text).exists():
                        raise RuntimeError("not recorded yet")
                    await asyncio.to_thread(play, self.path(text), stop)
                except Exception as e:
                    print(f"Using the offline voice ({type(e).__name__}: {e})")
                    self.process = await powershell(OFFLINE_VOICE, env={**os.environ, "SAY": text})
                    await self.process.wait()
            finally:
                stop.set()
                if turn:
                    turn.close()
                self.queue.task_done()


class Alerts:
    """Warns once per problem, then stays silent until it clears."""

    def __init__(self, wifi):
        self.wifi, self.active = wifi, set()

    def crossed(self, key, bad, recovered):
        if recovered:
            self.active.discard(key)
        new = bad and key not in self.active
        if new:
            self.active.add(key)
        return new

    def check(self, cpu, ram, battery, plugged, online, wifi):
        out = []
        if self.crossed("cpu", cpu >= CPU_LIMIT, cpu < CPU_LIMIT - 15):
            out.append(CPU_HIGH.format(int(cpu) // 5 * 5))
        if self.crossed("ram", ram >= RAM_LIMIT, ram < RAM_LIMIT - 5):
            out.append(RAM_HIGH.format(int(ram) // 5 * 5))
        low = [n for n in BATTERY_LEVELS if battery is not None and not plugged
               and self.crossed(n, battery <= n, False)]
        if plugged:
            self.active -= set(BATTERY_LEVELS)
        if low:
            out.append(LOW_BATTERY.format(battery))
        if wifi and wifi != self.wifi:
            out.append(NEW_WIFI.format(wifi))
        self.wifi = wifi
        if self.crossed("net", not online, online):
            out.append(NO_DATA.format(wifi) if wifi else NO_NETWORK)
        return out


class Laptop:
    def __init__(self):
        self.wifi, self.failures, self.cpu = None, 0, deque(maxlen=5)
        self.wifi_known = asyncio.Event()

    async def follow_wifi(self):
        process = await powershell(WIFI, stdout=asyncio.subprocess.PIPE)
        try:
            async for line in process.stdout:
                name = line.decode("utf-8", "replace").strip().lstrip("\ufeff").removeprefix("wifi=")
                if not name.startswith(("Identifying", "Unidentified")):
                    self.wifi = name or None
                    self.wifi_known.set()
        finally:
            if process.returncode is None:
                process.kill()

    async def follow_internet(self):
        def works():
            try:
                # Compare the exact text, because a "buy data" page also loads fine.
                url = "http://www.msftconnecttest.com/connecttest.txt"
                with urllib.request.urlopen(url, timeout=3) as r:
                    return r.read(100) == b"Microsoft Connect Test"
            except Exception:
                return False
        while True:
            self.failures = 0 if await asyncio.to_thread(works) else self.failures + 1
            await asyncio.sleep(0.5 if self.failures == 1 else 6)

    async def follow_cpu(self):
        while True:
            self.cpu.append(psutil.cpu_percent())
            await asyncio.sleep(1)

    def now(self):
        b = psutil.sensors_battery()
        full = len(self.cpu) == self.cpu.maxlen
        return dict(cpu=sum(self.cpu) / len(self.cpu) if full else 0,
                    ram=psutil.virtual_memory().percent,
                    battery=b.percent if b else None, plugged=b.power_plugged if b else True,
                    online=self.failures < 2, wifi=self.wifi)


def idle_seconds():
    if sys.platform != "win32":
        return 0
    class LastInput(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint), ("time", ctypes.c_uint)]
    last = LastInput(ctypes.sizeof(LastInput))
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(last))
    return ((ctypes.windll.kernel32.GetTickCount() - last.time) & 0xFFFFFFFF) / 1000


def lock_laptop():
    ctypes.windll.user32.LockWorkStation()


def is_locked():
    """Ask Windows whether this session is locked. None means it can't say."""
    if sys.platform != "win32":
        return None
    wts = ctypes.windll.wtsapi32
    info, size = ctypes.c_void_p(), ctypes.c_ulong()
    this_session, session_details, flags_offset = 0xFFFFFFFF, 25, 16
    if not wts.WTSQuerySessionInformationW(ctypes.c_void_p(), ctypes.c_ulong(this_session), session_details,
                                           ctypes.byref(info), ctypes.byref(size)):
        return None
    flags = ctypes.c_int.from_address(info.value + flags_offset).value
    wts.WTSFreeMemory(info)
    return {0: True, 1: False}.get(flags)


async def vibrate(client, times):
    try:
        for _ in range(times):
            await client.write_gatt_char(TO_WATCH, VIBRATE_ON, response=False)
            await asyncio.sleep(0.7)
            await client.write_gatt_char(TO_WATCH, VIBRATE_OFF, response=False)
            await asyncio.sleep(0.4)
    except Exception as e:
        print(f"Couldn't vibrate: {type(e).__name__}: {e}")


class Presence:
    def __init__(self, voice):
        self.voice, self.last_lock, self.visits = voice, -LOCK_GAP, 0

    async def welcome(self):
        self.visits += 1
        if self.visits > 1:
            await self.voice.say(BACK)
            return
        await self.voice.say(GREETING)
        await self.voice.queue.join()
        await asyncio.sleep(WELCOME_PAUSE)
        await self.voice.say(CONTINUE)

    async def goodbye(self, missing_since):
        def in_use():
            return not LOCK_WHILE_IN_USE and idle_seconds() < time.monotonic() - missing_since

        if in_use() or time.monotonic() - self.last_lock < LOCK_GAP:
            print("Not locking: the laptop is in use, or it was locked recently.")
            await self.voice.say(STILL_HERE)
            return
        hushes = self.voice.hushes
        await self.voice.say(GOODBYE)
        await self.voice.queue.join()
        if in_use() or self.voice.hushes != hushes:
            print("Lock cancelled.")
            return
        self.last_lock = time.monotonic()
        print("Locking the laptop.")
        lock_laptop()


async def watch_link(voice, laptop):
    async def heard(_, data):
        is_reply = data[0] == 0xFD
        is_button = data[0] == 0xDF and len(data) > 4 and data[4] == 0x0C
        if not is_reply:
            print("WATCH SENT:", bytes(data).hex(" "))
        if is_button:
            await voice.hush()

    address = watch_address()
    print("Looking for the watch...")
    # Learn the current Wi-Fi first, or it gets announced as a new one.
    try:
        await asyncio.wait_for(laptop.wifi_known.wait(), 15)
    except asyncio.TimeoutError:
        pass
    presence, here, missing_since, alerts = Presence(voice), False, None, None
    while True:
        lost = asyncio.Event()
        try:
            device = await BleakScanner.find_device_by_address(address, timeout=5)
            if device:
                async with BleakClient(device, disconnected_callback=lambda _: lost.set()) as client:
                    await client.start_notify(FROM_WATCH, heard)
                    missing_since = None
                    locked = is_locked()
                    if here:
                        print("The signal is back.")
                        await vibrate(client, BUZZ_CONNECTED)
                    else:
                        here = True
                        await asyncio.gather(vibrate(client, BUZZ_CONNECTED), presence.welcome())
                        alerts = Alerts(laptop.wifi)
                    while not lost.is_set():
                        before, locked = locked, is_locked()
                        if None not in (before, locked) and before != locked:
                            print("Laptop locked." if locked else "Laptop unlocked.")
                            await vibrate(client, BUZZ_LOCKED if locked else BUZZ_UNLOCKED)
                        for text in alerts.check(**laptop.now()):
                            await voice.say(text)
                        await asyncio.sleep(1)
        except Exception as e:
            print(f"{'Signal trouble' if here else 'Watch problem'}: {type(e).__name__}: {e}")
        if here:
            if missing_since is None:
                missing_since = time.monotonic()
                print("Lost the signal. Waiting to see if it comes back...")
            elif time.monotonic() - missing_since >= GONE_AFTER:
                here = False
                print("Watch disconnected.")
                await presence.goodbye(missing_since)
        await asyncio.sleep(1)


async def keep_recorded(voice, laptop):
    await laptop.wifi_known.wait()
    while True:
        if laptop.failures == 0:
            await voice.prepare(every_line(laptop.wifi))
        await asyncio.sleep(20)


def quiet_key(callback):
    """Listen for Ctrl+Alt+Q in any window."""
    from ctypes import wintypes
    user32, message = ctypes.windll.user32, wintypes.MSG()
    if not user32.RegisterHotKey(None, 1, 0x4003, ord("Q")):
        print("Ctrl+Alt+Q is already used by another program.")
        return
    while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
        if message.message == 0x0312:
            callback()


async def main():
    testing = sys.argv[1:2] == ["test"]
    voice, laptop = Voice(*sys.argv[2:3] if testing else ()), Laptop()
    speaking = asyncio.create_task(voice.run())
    if testing:
        presence = Presence(voice)
        await presence.welcome()
        await voice.say(GOODBYE)
        await presence.welcome()
        await voice.queue.join()
        speaking.cancel()
        return
    if sys.platform == "win32":
        loop = asyncio.get_running_loop()
        threading.Thread(target=quiet_key, daemon=True,
                         args=(lambda: asyncio.run_coroutine_threadsafe(voice.hush(), loop),)).start()
    await asyncio.gather(speaking, laptop.follow_wifi(), laptop.follow_internet(),
                         laptop.follow_cpu(), keep_recorded(voice, laptop), watch_link(voice, laptop))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nStopped.")
