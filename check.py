"""See, hear and repair everything.

  python check.py find     pick your watch and save it (do this first)
  python check.py live     watch the numbers and the log as they change
  python check.py test     hear every alert without waiting for it to happen
  python check.py fix      check every part and say how to repair it
"""
import asyncio
import importlib.metadata
import json
import os
import subprocess
import sys

import background
import talk

NORMAL = dict(cpu=10, ram=40, battery=80, plugged=False, online=True, wifi="Home Wi-Fi")
SCENES = [
    ("Battery drops to 20%", dict(battery=20)),
    ("Battery drops to 10%", dict(battery=10)),
    ("CPU reaches 93%", dict(cpu=93)),
    ("RAM reaches 75%", dict(ram=75)),
    ("You join a new Wi-Fi", dict(wifi="Cafe Wi-Fi")),
    ("Wi-Fi is on but data is finished", dict(online=False)),
    ("Network drops completely", dict(online=False, wifi=None)),
]


def log_lines():
    if not background.LOG.exists():
        return []
    return background.LOG.read_text(encoding="utf-8", errors="replace").splitlines()


def watch_connected():
    if not background.running():
        return False
    for line in reversed(log_lines()):
        if talk.GREETING in line or talk.BACK in line:
            return True
        if any(s in line for s in ("Watch disconnected", "Watch problem", "Started.", "Stopped.")):
            return False
    return False


async def find():
    print("Scanning for 12 seconds. Keep the watch on and close by...")
    found = await talk.BleakScanner.discover(timeout=12, return_adv=True)
    devices = sorted(found.values(), key=lambda d: d[1].rssi, reverse=True)
    if not devices:
        print("Nothing found. Turn the watch on and turn your phone's Bluetooth off.")
        return
    for i, (device, signal) in enumerate(devices, 1):
        print(f"  {i}. {signal.local_name or device.name or '(no name)'}  {device.address}")
    choice = (await asyncio.to_thread(input, "\nWhich one is your watch? ")).strip()
    if choice.isdigit() and 1 <= int(choice) <= len(devices):
        talk.CONFIG.write_text(json.dumps({"address": devices[int(choice) - 1][0].address}, indent=2) + "\n")
        print("Saved. Now run:  python background.py on")
    else:
        print("Nothing saved.")


async def live():
    laptop = talk.Laptop()
    jobs = [asyncio.create_task(j) for j in
            (laptop.follow_wifi(), laptop.follow_internet(), laptop.follow_cpu())]
    try:
        while True:
            n = laptop.now()
            charge = "no battery" if n["battery"] is None else f"{n['battery']:.0f}%"
            rows = [
                ("Program", "running" if background.running() else "NOT RUNNING", ""),
                ("Watch", "connected" if watch_connected() else "NOT CONNECTED (so she stays quiet)", ""),
                ("CPU", f"{n['cpu']:.0f}%", f"speaks at {talk.CPU_LIMIT}%"),
                ("RAM", f"{n['ram']:.0f}%", f"speaks at {talk.RAM_LIMIT}%"),
                ("Battery", charge + (", charging" if n["plugged"] else ""),
                 "speaks at " + " and ".join(f"{b}%" for b in talk.BATTERY_LEVELS)),
                ("Wi-Fi", n["wifi"] or "none", "speaks when it changes"),
                ("Internet", "working" if n["online"] else "NOT WORKING", "speaks when it stops"),
            ]
            os.system("cls" if os.name == "nt" else "clear")
            print("TALKING WATCH, LIVE   (Ctrl+C to close)\n")
            for name, value, rule in rows:
                print(f"  {name:<10}{value:<38}{rule}")
            print("\nLAST THINGS IN THE LOG\n")
            print("\n".join("  " + line for line in log_lines()[-10:]) or "  (empty)")
            await asyncio.sleep(2)
    finally:
        for job in jobs:
            job.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)


async def push_cpu(seconds=30):
    print(f"Pushing every CPU core for {seconds} seconds. The laptop will feel slow...")
    burners = [subprocess.Popen([sys.executable, "-c", "while True: pass"])
               for _ in range(os.cpu_count() or 4)]
    try:
        await asyncio.sleep(seconds)
    finally:
        for b in burners:
            b.kill()
    print("Done. If the watch is connected, she should have spoken by herself.")


async def test():
    voice = talk.Voice()
    speaking = asyncio.create_task(voice.run())
    while True:
        print("\n  0. The greeting")
        for i, (title, _) in enumerate(SCENES, 1):
            print(f"  {i}. {title}")
        print("  a. Play all of them\n  c. REAL test: push the CPU and see if she notices\n  q. Quit")
        choice = (await asyncio.to_thread(input, "\nPick one (just Enter = be quiet): ")).strip().lower()
        if choice == "q":
            break
        if choice == "":
            await voice.hush()
        elif choice == "c":
            await push_cpu()
        elif choice == "a" or (choice.isdigit() and int(choice) <= len(SCENES)):
            if choice in ("a", "0"):
                await voice.say(talk.GREETING)
            chosen = SCENES if choice == "a" else [] if choice == "0" else [SCENES[int(choice) - 1]]
            for _, change in chosen:
                for text in talk.Alerts(NORMAL["wifi"]).check(**{**NORMAL, **change}):
                    await voice.say(text)
        await asyncio.sleep(0.2)
    await voice.hush()
    speaking.cancel()


async def fix():
    def report(good, name, detail="", repair=""):
        print(f"  {'OK ' if good else 'FIX'}  {name}: {detail}")
        if not good and repair:
            print(f"       -> {repair}")

    print("\nChecking each part. This can take a minute.\n")
    version = importlib.metadata.version("edge-tts")
    new = tuple(int(x) for x in version.split(".")[:3] if x.isdigit()) >= (7, 4, 2)
    report(new, "Voice package", version, "python -m pip install -U edge-tts")

    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, background.RUN_KEY) as key:
                saved = winreg.QueryValueEx(key, background.NAME)[0]
        except OSError:
            saved = ""
        right = saved == subprocess.list2cmdline(background.command())
        report(right, "Starts with Windows", "yes" if right else "no, or the folder moved",
               "python background.py on")
    alive = background.running()
    report(alive, "Program", "running" if alive else "not running", "python background.py on")

    laptop = talk.Laptop()
    jobs = [asyncio.create_task(laptop.follow_wifi()), asyncio.create_task(laptop.follow_internet())]
    try:
        await asyncio.wait_for(laptop.wifi_known.wait(), 20)
    except asyncio.TimeoutError:
        pass
    await asyncio.sleep(6)
    report(laptop.wifi is not None, "Wi-Fi", laptop.wifi or "not found",
           "Connect to Wi-Fi. If you already are, she can't see its name.")
    report(laptop.failures == 0, "Internet", "working" if laptop.failures == 0 else "not working",
           "Check your data balance or open a website.")
    for job in jobs:
        job.cancel()
    await asyncio.gather(*jobs, return_exceptions=True)

    if watch_connected():
        report(True, "Watch", "connected")
    else:
        try:
            seen = await talk.BleakScanner.find_device_by_address(talk.watch_address(), timeout=12)
            report(False, "Watch", "nearby but not connected" if seen else "can't be seen",
                   "Wait 30 seconds and check again." if seen else
                   "Hold POWER to turn it on, charge it, and turn your phone's Bluetooth off.")
        except Exception as e:
            report(False, "Bluetooth", f"{type(e).__name__}: {e}", "Turn on the laptop's Bluetooth.")
    try:
        async with asyncio.timeout(30):
            async for part in talk.edge_tts.Communicate("Testing.", talk.VOICE).stream():
                if part["type"] == "audio":
                    break
        report(True, "Her voice", "Microsoft answered")
    except Exception as e:
        report(False, "Her voice", f"{type(e).__name__}: {e}",
               "Usually slow internet. If it says 403: python -m pip install -U edge-tts")
    problems = [x for x in log_lines()[-200:] if "problem" in x or "Error" in x or "offline voice" in x]
    print("\nRecent problems in the log:")
    print("\n".join("  " + x for x in problems[-5:]) or "  none")


if __name__ == "__main__":
    action = {"find": find, "live": live, "test": test, "fix": fix}.get(sys.argv[1] if len(sys.argv) == 2 else "")
    if not action:
        sys.exit(__doc__)
    try:
        asyncio.run(action())
    except (KeyboardInterrupt, EOFError):
        print("\nClosed.")
