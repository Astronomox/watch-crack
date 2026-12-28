# watch-crack

**A ₦7,376 smartwatch with a dead screen, turned into a talking monitor for my laptop.**

Switch the watch on and a voice welcomes me. While I work, she tells me when the battery is low, when my data has finished and when the CPU is struggling. When the watch leaves, she says goodbye and locks the laptop.

![Python](https://img.shields.io/badge/python-3.12+-3776AB?logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/windows-10%20%7C%2011-0078D6)
![Bluetooth LE](https://img.shields.io/badge/bluetooth-low%20energy-0082FC?logo=bluetooth&logoColor=white)

**Jump to:** [Quick start](#quick-start) · [Daily use](#daily-use) · [What she says](#what-she-says) · [The story](#the-story) · [How it works](#how-it-works) · [Settings](#settings) · [Fixing problems](#fixing-problems) · [Questions](#questions)

---

## Quick start

**You need:**
- Windows 10 or 11
- Python 3.12 or newer
- A laptop with Bluetooth
- A watch that uses the **Laxasfit** or **HryFine** app. It can have a broken screen.

**1. Get the code**
```
git clone https://github.com/Astronomox/watch-crack.git
cd watch-crack
python -m pip install -r requirements.txt
```

**2. Find your watch**

Turn the watch on and turn your phone's Bluetooth off, or the phone may connect to it first.
```
python check.py find
```
You get a list of the Bluetooth devices around you. Type the number beside your watch. It gets saved to `config.json`, so you only do this once.

**3. Switch it on**
```
python background.py on
```
Close the window and carry on. The first time, she records about 40 voice lines, so give her a few minutes on good internet. Run `python background.py status` and look for `Recording finished`.

**4. Hear her**
```
python check.py test
```
Type `a` to play every alert, or `q` to leave.

## Daily use

There is nothing to run each day. Log in to Windows, switch the watch on, and she starts talking when it connects.

| I want to | Do this |
|---|---|
| Make her stop talking | Press **Ctrl+Alt+Q** in any window |
| Stop her from locking the laptop | Press **Ctrl+Alt+Q** while she says goodbye |
| See what is happening right now | `python check.py live` |
| See whether she is running, and her latest log | `python background.py status` |
| Restart her after changing a setting | `python background.py off`, then `python background.py on` |
| Stop her for good | `python background.py off` |
| Find out what is broken | `python check.py fix` |
| Hear the welcome and goodbye without locking | `python talk.py test` |

The watch never has to be plugged into the laptop. Its dock is only for charging.

## What she says

| When | She says | How quickly she notices |
|---|---|---|
| The watch comes on | "Hello, welcome. It seems it's finally on." Then, five seconds later, "Alright, let's continue what we're doing." | A few seconds |
| The watch leaves or dies | "Oh, it's off now. Well, looks like I have to lock." Then the laptop locks | 10 to 20 seconds after it disconnects |
| The watch comes back | "Hey, welcome back. Let's continue what we're doing." | A few seconds |
| Battery reaches 20%, then 10% | "Battery is at 20%. Please connect the charger." | About a second |
| CPU averages 90% | "90% CPU has been used." | About 5 seconds |
| RAM reaches 70% | "70% RAM has been used." | About a second |
| A new Wi-Fi connects | "You are now connected to *name*." | About 3 seconds |
| Wi-Fi is on with no internet | "*Name* is connected, but there is no internet. Your data may have finished." | 4 to 13 seconds |
| The network drops | "You have lost your network connection." | 4 to 13 seconds |

Each warning plays once. She waits for the problem to clear before she mentions it again.

**The watch vibrates too:**

| Buzzes | Meaning |
|---|---|
| 1 | The watch has connected |
| 2 | The laptop was unlocked |
| 3 | The laptop was locked while the watch is nearby, for example with Win+L |

It can't buzz at the moment it disconnects, because the connection that carries the buzz has just gone.

---

## The story

### The watch

In November 2025 I bought a "2025 New Model Smart Watch T10Ultra Series 10" for ₦7,376, marked down from ₦10,990. A year later the screen was dead, the return window was long gone, and I was annoyed enough to open it.

The inside did not match the listing.

| The promise | What I found |
|---|---|
| 2025 New Model | A board printed `BZ38_MB_V3.0_20240104`, so January 2024 |
| T10 Ultra | Over Bluetooth, it introduces itself as `i8 Ultra Max` |
| A big battery | A 90mAh cell. Another shop lists the T10 Ultra at 300mAh |
| Heart rate sensor | Four dots printed on the back glass, and one small LED behind it |
| Step counter | An empty spot on the board where a motion sensor looks like it should sit |

### Plan A: wipe it and start again

I wanted to replace the entire firmware. The logo on the main chip looked like a Bluetrum, a RISC-V Bluetooth chip, and the board even had a pad marked `DEBUG`. The trouble was the software. I couldn't find a public development kit for the chip it seemed to be, so writing new firmware would have meant weeks of guessing.

### Plan B: just talk to it

The screen was gone, but was the Bluetooth? I charged it, scanned from my laptop, and there it was.

The scan also showed the channel it listens on:

```
6e400001-b5a3-f393-e0a9-e50e24dcca9f
```

Other people had already decoded that exact channel on similar watches. I sent it ten bytes:

```
df 00 06 f5 02 01 0b 00 01 01
```

It answered, and it buzzed. No soldering, no new parts, and a watch I had written off was taking orders from Python.

### The part where I nearly quit

A buzz is fun for about five minutes. Every idea after that felt like a chore, and at three in the morning I decided hardware was not for me.

Then I started a sentence: *"I want to make it a device that whenever I connect it to my laptop..."*

That was the project. The watch didn't need to do anything clever. It only had to be there, and the laptop could do the rest.

### Giving it a voice

- **The first voice** was the one built into Windows. It worked, and it sounded like a lift.
- **The second voice** was a natural one from Microsoft, and it refused to speak. The package I had was too old and the service was turning it away. One update fixed that.
- **Then she was slow.** She recorded each line online at the moment she needed it, so some replies took 30 seconds. Now she records everything in advance.
- **Then she interrupted me.** I was dictating the next feature out loud when she cut in to say my data may have finished.

### The lock

The last piece was leaving. When the watch goes, she says goodbye and locks the laptop, once, with no loop of locking and unlocking.

My first test failed. I walked off and all she said was "Oh, it's off now." She had been told to leave the laptop open if someone was using it. I removed that rule. If the watch goes, the laptop locks.

It all happened in one night, between half past ten and six in the morning.

---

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

The watch is a presence key. Its own firmware is untouched, and all the thinking happens on the laptop. Her voice comes out of whichever speaker Windows is using.

| File | Job |
|---|---|
| `talk.py` | The voice, the alerts and the watch connection |
| `background.py` | Runs it with no window and starts it with Windows |
| `check.py` | Finds your watch, plays the alerts and looks for faults |

**When the watch disappears**, she waits 10 seconds in case the signal is only weak. If it is still missing, she says goodbye and locks once. She won't lock again until the watch has come back and left again. If it returns and vanishes within a minute, she skips that lock.

**To check the internet**, she opens a tiny Microsoft test page and compares the text. Some networks show a "buy data" page when you run out, and that page loads perfectly well, so checking that *something* loaded isn't enough.

**Her voice lines** are recorded once and kept in `voice_cache`. If a line isn't ready within 4 seconds, a plain Windows voice says it instead.

### Talking to the watch yourself

This is the packet that makes it buzz:

| Bytes | Meaning |
|---|---|
| `df` | Start of a message |
| `00 06` | How many bytes follow the checksum |
| `f5` | Checksum: every other byte added up, keeping the last 8 bits |
| `02` | Settings group |
| `01` | Protocol version |
| `0b` | Find my watch |
| `00 01` | One byte of data |
| `01` | On. Send `00` to stop |

Write it to `6e400002-b5a3-f393-e0a9-e50e24dcca9f`. The watch replies on `6e400003-b5a3-f393-e0a9-e50e24dcca9f`.

## Settings

Everything you can change is at the top of `talk.py`, including every line she says.

| Setting | Default | Meaning |
|---|---|---|
| `CPU_LIMIT` | `90` | CPU percentage that triggers a warning |
| `RAM_LIMIT` | `70` | RAM percentage that triggers a warning |
| `BATTERY_LEVELS` | `(20, 10)` | Battery levels that trigger a warning |
| `VOICE` | `en-US-AvaMultilingualNeural` | Who speaks |
| `SPEED`, `PITCH` | `-10%`, `-8Hz` | Lower numbers sound slower and deeper |
| `WELCOME_PAUSE` | `5` | Seconds between the two welcome lines |
| `GONE_AFTER` | `10` | Seconds without the watch before it counts as gone |
| `LOCK_WHILE_IN_USE` | `True` | Set to `False` to skip the lock while you are typing |
| `LOCK_GAP` | `60` | Shortest time in seconds between two locks |
| `BUZZ_CONNECTED` | `1` | Buzzes when the watch connects. `0` turns it off |
| `BUZZ_UNLOCKED` | `2` | Buzzes when the laptop is unlocked |
| `BUZZ_LOCKED` | `3` | Buzzes when the laptop is locked nearby |

Try a voice before you choose it:
```
python talk.py test en-NG-EzinneNeural
python talk.py test en-GB-SoniaNeural
```

Restart her after any change:
```
python background.py off
python background.py on
```

## Fixing problems

Start with `python check.py fix`. It checks each part, marks it `OK` or `FIX`, and prints the command that repairs it.

| Problem | Likely cause and fix |
|---|---|
| She never says hello | The watch is off or flat, or your phone has it. Charge it, hold its power button and turn the phone's Bluetooth off |
| The watch isn't in the `find` list | Same as above. Bring it close and run `find` again |
| The voice sounds robotic | That is the backup voice. The real one is still recording, or your internet is slow |
| The log mentions `403` | The voice package is too old: `python -m pip install -U edge-tts` |
| She doesn't notice me leaving | The watch is still in range. Go further, or switch it off to test |
| The laptop locks but opens without a password | Set a PIN in **Settings > Accounts > Sign-in options** |
| A change to `talk.py` did nothing | Run `background.py off`, then `on` |
| I moved the folder and she stopped starting | Run `python background.py on` from the new place |

### Reading the log

`talk.log` opens in Notepad. Every line has a time.

| Line | Meaning |
|---|---|
| `SAYS: ...` | What she said |
| `Lost the signal` | The watch dropped, and she is waiting to see if it returns |
| `The signal is back` | It was only a short drop |
| `Watch disconnected` | It is really gone |
| `Locking the laptop` | She sent the lock |
| `Not locking` | She locked less than a minute ago, or `LOCK_WHILE_IN_USE` is off and you were typing |
| `Laptop locked`, `Laptop unlocked` | The lock changed while the watch was connected |
| `Lock cancelled` | You pressed Ctrl+Alt+Q in time |
| `Watch problem` | Bluetooth trouble. The reason follows |
| `Using the offline voice` | The backup voice spoke. The reason follows |

## Questions

**Does she work without the watch?**
She keeps running and waiting, but only speaks while the watch is connected.

**Can the watch unlock the laptop?**
No. It only locks.

**Will locking close my work?**
No. Everything stays open behind the lock screen.

**Can she tell how much data I have left?**
No. She can only tell that nothing is loading.

**What leaves my laptop?**
The text of each voice line goes to Microsoft's online speech service when it is recorded, including your Wi-Fi name. `config.json`, `talk.log` and `voice_cache` stay on your machine, and Git ignores all three.

**Does it work on Mac or Linux?**
Not yet. The voice playback, lock screen and startup are built on Windows.

**How do I remove it?**
Run `python background.py off`, then delete the folder.

## Credits

This was possible because other people had already worked out how these watches talk:

- [Gadgetbridge](https://gadgetbridge.org/gadgets/wearables/laxasfit/), for its Laxasfit support and notes
- [polosmart-pbs163-ble](https://github.com/jsphu/polosmart-pbs163-ble) by jsphu, for the packet format
- [bluetrum-tools](https://github.com/kagaimiq/bluetrum-tools) by kagaimiq, for help identifying the chip

Built with [bleak](https://github.com/hbldh/bleak), [edge-tts](https://github.com/rany2/edge-tts) and [psutil](https://github.com/giampaolo/psutil).

Made in Lagos by [Astronomox](https://github.com/Astronomox).
