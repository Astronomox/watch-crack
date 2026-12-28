"""Runs talk.py with no window and starts it with Windows.

  python background.py on       start now, and every time you log in to Windows
  python background.py off      stop it, and don't start it again
  python background.py status   is it running, and what has it been doing?
"""
import asyncio
import socket
import subprocess
import sys
import time
import traceback
from pathlib import Path

ME = Path(__file__).resolve()
LOG = ME.with_name("talk.log")
DOOR = ("127.0.0.1", 47632)
RUN_KEY, NAME = r"Software\Microsoft\Windows\CurrentVersion\Run", "TalkingWatch"


class Log:
    """Takes the place of the missing window. Starts over at 1 MB."""

    def __init__(self):
        self.file = open(LOG, "a", encoding="utf-8", errors="replace", buffering=1)

    def write(self, text):
        if self.file.tell() > 1_000_000:
            self.file.truncate(0)
        self.file.write(time.strftime("%d %b %H:%M:%S  ") + text if text.strip() else text)

    def flush(self):
        self.file.flush()


def command():
    python = Path(sys.executable).with_name("pythonw.exe")
    return [str(python), str(ME), "run"]


def launch():
    subprocess.Popen(command(), cwd=ME.parent, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def running(message=b"hello"):
    try:
        with socket.create_connection(DOOR, timeout=1) as s:
            s.sendall(message)
            return s.recv(10) == b"watch"
    except OSError:
        return False


def wait_until(wanted):
    for _ in range(40):
        if running() == wanted:
            return True
        time.sleep(0.25)
    return False


async def serve():
    import talk
    stop = asyncio.Event()

    async def visitor(reader, writer):
        message = await reader.read(10)
        writer.write(b"watch")
        await writer.drain()
        writer.close()
        if message == b"stop":
            stop.set()

    try:
        server = await asyncio.start_server(visitor, *DOOR)
    except OSError:
        return
    print("Started.")
    async with server:
        work, stopping = asyncio.create_task(talk.main()), asyncio.create_task(stop.wait())
        await asyncio.wait({work, stopping}, return_when=asyncio.FIRST_COMPLETED)
        if stop.is_set():
            work.cancel()
            await asyncio.wait({work}, timeout=5)
            print("Stopped.")
        else:
            work.result()


def run():
    sys.stdout = sys.stderr = Log()
    try:
        asyncio.run(serve())
    except BaseException:
        print("Crashed, restarting in 15 seconds:\n" + traceback.format_exc())
        time.sleep(15)
        launch()


def main():
    action = sys.argv[1] if len(sys.argv) == 2 else ""
    if action == "run":
        run()
        return
    if action not in ("on", "off", "status"):
        sys.exit(__doc__)
    import winreg
    if action == "on":
        import talk
        talk.watch_address()
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.SetValueEx(key, NAME, 0, winreg.REG_SZ, subprocess.list2cmdline(command()))
        if not running():
            launch()
        print("It's on. Close this window whenever you like." if wait_until(True)
              else f"It didn't start. The reason is in {LOG}")
    elif action == "off":
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, NAME)
        except FileNotFoundError:
            pass
        running(b"stop")
        print("It's off." if wait_until(False) else "It's still running. Restart the laptop.")
    else:
        print("Running." if running() else "Not running.")
        if LOG.exists():
            print("\n".join(LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]))


if __name__ == "__main__":
    main()
