# watch-crack

A cheap smartwatch with a dead screen, turned into a talking monitor for my laptop.

Switch the watch on and a voice says hello. While I work, it tells me when the battery is low, the data has finished, or the CPU is struggling. When the watch leaves, it says goodbye and locks the laptop.

![Python](https://img.shields.io/badge/python-3.12+-3776AB?logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/windows-10%20%7C%2011-0078D6)
![Bluetooth LE](https://img.shields.io/badge/bluetooth-low%20energy-0082FC?logo=bluetooth&logoColor=white)

## The story

I paid ₦7,376 for a "2025 New Model" smartwatch. Then the screen died and I opened it up.

| What was advertised | What was inside |
|---|---|
| 2025 New Model | A board dated January 2024 |
| T10 Ultra | A watch that calls itself `i8 Ultra Max` over Bluetooth |
| Heart rate sensor | No sensor that I could find behind the glass |

The Bluetooth still worked, so I built around that.

## What it says

| When | She says |
|---|---|
| The watch comes on | "Hello, welcome. It seems it's finally on." |
| Five seconds later | "Alright, let's continue what we're doing." |
| The watch leaves or dies | "Oh, it's off now. Well, looks like I have to lock." Then the laptop locks |
| The watch comes back | "Hey, welcome back. Let's continue what we're doing." |
| Battery reaches 20%, then 10% | "Battery is at 20%. Please connect the charger." |
| CPU stays at 90% | "90% CPU has been used." |
| RAM reaches 70% | "70% RAM has been used." |
| A new Wi-Fi connects | "You are now connected to *name*." |
| Wi-Fi is on with no internet | "*Name* is connected, but there is no internet. Your data may have finished." |
| The network drops | "You have lost your network connection." |

Each warning plays once, then waits for the problem to clear before it can play again.

**Ctrl+Alt+Q** makes her stop talking. Press it during the goodbye and the laptop stays unlocked.

## How it works

```mermaid
flowchart LR
    W[Watch] -- Bluetooth --> T[talk.py]
    L[Battery, CPU, RAM,<br>Wi-Fi, internet] --> T
    T --> V[Voice]
    T --> K[Lock screen]
    B[background.py] -- starts with Windows --> T
    C[check.py] -- tests and repairs --> T
```

The watch is a presence key. Its own firmware stays untouched, and the laptop does all the work. The voice plays through whichever speaker Windows is using.

| File | Job |
|---|---|
| `talk.py` | The voice, the alerts and the watch connection |
| `background.py` | Runs it with no window and starts it with Windows |
| `check.py` | Finds your watch, plays every alert and checks for faults |

## Set it up

You need Windows, Python 3.12 or newer, and a watch that uses the **Laxasfit** or **HryFine** app.

```
git clone https://github.com/Astronomox/watch-crack.git
cd watch-crack
python -m pip install -r requirements.txt
python check.py find
python background.py on
```

`find` lists the Bluetooth devices around you. Pick your watch and it gets saved to `config.json`.

Keep your phone's Bluetooth off, or the phone may grab the watch first. The first run records about 40 voice lines, so give it a few minutes on good internet. After that, it starts by itself whenever you log in.

## Commands

| Command | What it does |
|---|---|
| `python background.py on` | Start it now and at every login |
| `python background.py off` | Stop it and remove it from startup |
| `python background.py status` | Show whether it is running, with the latest log lines |
| `python check.py live` | Watch the readings and the log as they change |
| `python check.py test` | Play any alert on demand |
| `python check.py fix` | Check each part and show the command that repairs it |
| `python talk.py test` | Hear the welcome and goodbye without locking |

## Make it yours

The settings are at the top of `talk.py`.

| Setting | Default | Meaning |
|---|---|---|
| `CPU_LIMIT` | `90` | CPU percentage that triggers a warning |
| `RAM_LIMIT` | `70` | RAM percentage that triggers a warning |
| `BATTERY_LEVELS` | `(20, 10)` | Battery levels that trigger a warning |
| `VOICE` | `en-US-AvaMultilingualNeural` | Try `en-NG-EzinneNeural` or `en-GB-SoniaNeural` |
| `GONE_AFTER` | `10` | Seconds without the watch before it counts as gone |
| `LOCK_WHILE_IN_USE` | `True` | Set to `False` to skip the lock while you are typing |

Every line she says is there too. After a change, run `background.py off`, then `on`.

## Good to know

- **Alerts only play while the watch is connected.**
- **The lock is as strong as your Windows password.** With no password or PIN, any key opens it.
- **Bluetooth range varies.** The watch may still be in range from the next room.
- **The voice lines are recorded by Microsoft's online speech service**, so the text is sent there once, including your Wi-Fi name. A built-in Windows voice takes over when a line isn't ready.
- **`config.json`, `talk.log` and `voice_cache` stay on your laptop.** Git ignores all three.

## Credits

People who had already worked out how these watches talk made this much easier:

- [Gadgetbridge](https://gadgetbridge.org/gadgets/wearables/laxasfit/) and its Laxasfit notes
- [polosmart-pbs163-ble](https://github.com/jsphu/polosmart-pbs163-ble) by jsphu

Built with [bleak](https://github.com/hbldh/bleak), [edge-tts](https://github.com/rany2/edge-tts) and [psutil](https://github.com/giampaolo/psutil).

Made in Lagos by [Astronomox](https://github.com/Astronomox).
