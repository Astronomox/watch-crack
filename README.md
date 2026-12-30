# watch-crack

My old smartwatch had a dead screen, so I turned it into a talking monitor for my laptop.

When the watch comes on, a voice welcomes me. While I work, she tells me if my battery is low, my data has finished or my CPU is suffering. When I leave with the watch, she says goodbye and locks the laptop.

## Why I made this

I had this smartwatch lying around and hadn't used it in a long time. The battery was weak, the screen was broken and I had damaged some of the components. So I opened it up to see what was left.

It was sold as a "2025 New Model". The board inside says January 2024. The heart rate sensor on the back? I couldn't find one, just an LED.

First I wanted to wipe it and put my own firmware on it. I couldn't find a public SDK for the chip, so that plan died.

But the Bluetooth still worked. I scanned it from my laptop, found the channel it listens on, and sent it this:

```
df 00 06 f5 02 01 0b 00 01 01
```

It buzzed. That was the moment.

I almost dropped it after that because I didn't know what to use it for. Then it clicked: the watch doesn't have to do much. It just has to be around, and my laptop can do the rest.

At one point I was recording a voice note about the next feature and she cut in to tell me my data may have finished.

## Run it

You need Windows, Python 3.12+, Bluetooth, and a watch that uses the Laxasfit or HryFine app. A broken screen is fine.

```
git clone https://github.com/Astronomox/watch-crack.git
cd watch-crack
python -m pip install -r requirements.txt
python check.py find
python background.py on
```

`find` shows the Bluetooth devices around you. Pick your watch and it saves it. Turn off your phone's Bluetooth first, or the phone might grab the watch before the laptop does.

The first time, she records about 40 voice lines, so give her a few minutes with good internet. After that she starts by herself every time you log in.

## Use it

Just turn on the laptop and the watch.

```
python background.py status   is she running, and what has she said
python background.py off      stop her
python background.py on       start her again
python check.py live          see everything she's checking, live
python check.py test          hear any alert
python check.py fix           find out what's broken and how to fix it
python talk.py test           hear the welcome and goodbye
```

**Ctrl+Alt+Q** shuts her up. Press it while she's saying goodbye and she won't lock the laptop.

## What she says

| When | She says |
|---|---|
| Watch comes on | "Hello, welcome. It seems it's finally on." |
| Watch leaves or dies | "Oh, it's off now. Well, looks like I have to lock." |
| Watch comes back | "Hey, welcome back. Let's continue what we're doing." |
| Battery at 20%, then 10% | "Battery is at 20%. Please connect the charger." |
| CPU at 90% | "90% CPU has been used." |
| RAM at 70% | "70% RAM has been used." |
| New Wi-Fi | "You are now connected to ..." |
| Wi-Fi on, no internet | "... is connected, but there is no internet. Your data may have finished." |
| No network | "You have lost your network connection." |

She says each one once, then waits for it to get fixed before saying it again.

The watch buzzes too: once when it connects, twice when I unlock the laptop, three times when I lock it with the watch nearby.

## Change things

Everything is at the top of `talk.py`: the limits, the voice, how long she waits before locking, and every line she says. If you don't want her locking the laptop while you're typing, set `LOCK_WHILE_IN_USE = False`.

To try another voice:

```
python talk.py test en-NG-EzinneNeural
```

After any change, run `python background.py off` and then `on`.

## If something is off

Run `python check.py fix` first. It tells you what to do.

- **She's not talking:** the watch is off, dead, or connected to your phone.
- **She sounds robotic:** that's the backup voice. The real one is still recording or your internet is slow.
- **`403` in the log:** run `python -m pip install -U edge-tts`
- **I left and she didn't lock:** the watch was still in range. Go further.
- **The laptop locks but opens without a password:** you don't have a PIN. Set one in Windows settings.
- **You moved the folder:** run `python background.py on` again from the new place.

`talk.log` has everything she said and every error, with the time.

## The files

- `talk.py` is the main thing: the voice, the alerts, the watch.
- `background.py` keeps it running with no window.
- `check.py` is for setup, testing and fixing.

## Good to know

- She only talks while the watch is connected.
- The voice comes from the laptop. I haven't got the watch's own speaker working.
- The voice is Microsoft's online one, so the text of each line goes to them once, including your Wi-Fi name.
- Your watch address, log and voice files stay on your laptop.
- Windows only for now.

## Thanks to

[Gadgetbridge](https://gadgetbridge.org/gadgets/wearables/laxasfit/) and [jsphu](https://github.com/jsphu/polosmart-pbs163-ble), who had already figured out how these watches talk. Also [bleak](https://github.com/hbldh/bleak), [edge-tts](https://github.com/rany2/edge-tts) and [psutil](https://github.com/giampaolo/psutil).
