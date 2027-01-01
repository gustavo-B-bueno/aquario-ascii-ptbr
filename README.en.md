# ASCII Aquarium

[Português](README.md) · **English**

An animated aquarium made only of text characters that lives in a corner of your Windows desktop. The fish eat, grow, play, lay eggs, and react to you and to your PC.

![Aquarium preview](previa.gif)

*Simulated preview. On Windows, the dark background becomes transparent.*

## Download

The [latest release](../../releases/latest) has three options. They are all the same aquarium:

| File | For | Needs |
| --- | --- | --- |
| [`AquarioASCII.exe`](../../releases/latest/download/AquarioASCII.exe) | the easiest: double-click and you're done | nothing (Python comes inside) |
| [`AquarioASCII-portatil.zip`](../../releases/latest/download/AquarioASCII-portatil.zip) | if your antivirus complains about the `.exe` | nothing: unzip and open **Abrir o Aquario.cmd** |
| [`aquario.pyw`](../../releases/latest/download/aquario.pyw) | the lightest, if you already have Python | Python 3.8 or newer, with **tcl/tk and IDLE** checked during installation |

The links above always download the newest version: big versions come out right away and fixes every Sunday. To have the aquarium update itself every time it starts, turn on **Settings > Updates > Install by itself every time it starts**.

### About antivirus

Some antivirus programs, like Kaspersky, may delete the `.exe` right after the download, calling it `HEUR:Trojan.Python.Agent.gen`. It is a **false positive**, a suspicion based on similarity, not a known virus. What tips it over is the sum of things the aquarium does for innocent reasons: it updates itself by replacing its own `.exe`, can start with Windows, captures the screen (for the photo and GIF), notices mouse clicks outside its window (so fish can react) and is a packed Python program without a paid digital signature. The full explanation is in [Antivirus](docs/FEATURES.md#antivirus).

All the code is open here, and the `.exe` is built by GitHub itself from it. If your antivirus complains, use the **portable version** or **`aquario.pyw`**: they are not packed executables. The portable version ships the official Python from python.org, signed by the Python Software Foundation.

Windows may also warn that the `.exe` comes from an unknown publisher, for the same reason: no paid signature.

The program picks English or Portuguese from your Windows language. You can change it in **Settings > Idioma / Language**.

## How to use it

- Hover over the aquarium to see the panel and buttons.
- Click the water to drop food and click a fish to pet it. Hold a fish to carry it around.
- Drag the sand to move the aquarium and drag the edges to resize it.
- Right-click, or click `[menu]`, to see every option.
- The icon next to the Windows clock shows and hides the aquarium.

| Shortcut | Does |
| --- | --- |
| Ctrl+Alt+A | Feed |
| Ctrl+Alt+H | Hide and show |
| Ctrl+Alt+M | Open the menu |

The full guide, with every feature explained, is in **[docs/FEATURES.md](docs/FEATURES.md)**.

## The menu

- **At the top:** feed, pet and shrimp. Clean, trim and open the bottle only show up when there's something to do.
- **Fish:** pick, rename, resize, release, send to a friend and receive from a friend.
- **Shop:** fish, pairing, bait, toys, decorations and themes, with your coin balance in the title.
- **Aquarium:** theme, decorations, water, floor, plants, effects, clock and weather.
- **Focus:** 15, 25 or 50 minute sessions that earn coins.
- **Collection:** species, visitors, achievements, family tree, photo and GIF.
- **Settings:** window, zoom, smoothness, reminders, automatic feeding, PC reactions, shortcuts, language and updates.

## What it does

**Fish**

- Tricks (draw a circle with the mouse, double-click) and a fish card with its special moments
- Fish and aquarium birthdays, Easter eggs, a photo and GIF album and a light theme
- Tunnel, pearl oyster, hot spring, bell, ruins of Atlantis, feeder, snail, little shrimp and plants you sow
- Bubble stone with a water wheel, underwater lighthouse, glowing plankton and a race track with bets
- Up to 12 fish of 16 species: little fish, clownfish, pleco, pufferfish, seahorse, jellyfish, swordfish, betta, axolotl, angelfish, moray eel, nautilus, flying fish, coelacanth, tiktaalik and plesiosaur. When buying, Surprise or Choose... (24 colors in 4 tones, special colors, gradient, body and name)
- They grow through 6 stages, sleep at night, follow the mouse and chew when they eat
- Each one has a personality: curious, shy, greedy, playful or lazy
- Two happy adults lay an egg. The baby blends its parents' colors and inherits one parent's species and personality. Sometimes a legendary fish is born
- They play tag, push the ball around and swim through the ring
- They really sleep (hovering doesn't wake them), make friends, guard territory, get jealous, trust you more or less, and learn when you usually feed them
- They express themselves with ASCII faces like `\o/`, `^-^` and `>:(`

**Visitors**

- 19 visitors, such as a migrating school, a shark, a whale, a turtle, a diver and a message in a bottle
- Some are rare, and others only show up at night, in October or in December

**Care and progress**

- Hunger, dirt and plant growth keep going while the program is closed, but the fish never die
- Reminders: a fish shows up carrying a little sign, like "drink water"
- Automatic feeding at the times you choose
- 26 achievements, 4 of them secret

**Environment**

- 4 themes, 4 decorations, salt or fresh water, a sand, gravel or stone floor and 3 kinds of plants
- Light that follows sunrise and sunset in your city, and rain when it's raining there
- Decorations for Carnival, autumn, June festivals, Halloween, Christmas and New Year's
- Clock and weather anywhere in the aquarium

**On Windows**

- Stays on top of your windows or only on the desktop, and hides during fullscreen games
- Reacts to nearby clicks, your activity, CPU load, internet outages and sound
- Takes photos and records GIFs of the aquarium, saved to Pictures
- Starts with Windows, if you want it to

## Trading fish with friends

In **Fish > Send to a friend**, the fish becomes a text code that is copied automatically. Your friend pastes it in **Fish > Receive a fish from a friend** and gets a copy as a fry, with the same color, species and personality. Your fish stays with you.

## Coins

| Earn | | Spend | |
| --- | --- | --- | --- |
| To start | 50 | Shrimp | 5 |
| Daily visit (grows with days in a row) | 5 to 15 | | |
| Daily missions (3 a day, + bonus) | 5 to 10, + 10 | | |
| Tips: each happy fish, per hour open | 1 (up to 20/day) | | |
| Sinking coin (click it) | 3 | | |
| Fish grows a stage / baby is born | 5 / 10 | | |
| Each minute of focus | 1 | Bait for visitors | 10 |
| Cleaning or trimming, from 40% | 3 | Pair up | 20 |
| Regular achievement | 10 | New fish | 30 to 70 |
| Secret achievement | 25 | Decorations and toys | 15 to 50 |
| Message in a bottle | 15 | Themes | 40 |

## Updates

In **Settings > Updates**, the program checks GitHub for a newer version. If there is one, it shows what's new, updates itself and reopens, with your fish intact. By default it also checks once a day on its own. The previous version is kept, and the menu lets you go back to it.

## Internet and privacy

The program only uses the internet in two cases:

- **Weather:** if you pick a city, it sends the name and coordinates to [Open-Meteo](https://open-meteo.com/).
- **Updates:** when you ask, or once a day if that option is on. It only downloads the program from this repository.

The PC reactions only use levels: how long since your last activity, whether a mouse button was pressed, CPU and memory usage, the internet status as Windows reports it, and the output volume. The program doesn't read keystrokes, doesn't record audio and doesn't store any of these readings.

## Command line

| To | Run |
| --- | --- |
| Open in the terminal | `py aquario.pyw --terminal` |
| Drop food into the open aquarium | `py aquario.pyw alimentar` |
| See how the fish are doing | `py aquario.pyw status` |
| Update from the terminal | `py aquario.pyw atualizar` |

## Where the save file lives

In `.aquario-ascii`, inside your user folder. The program saves every 30 seconds and when it closes, and keeps a backup copy. If something goes wrong, the error is written to `erro.log` in the same folder.

## For developers

- `py -m unittest` runs the simulation tests without opening a window.
- `py janela_windows.py` opens the real aquarium on Windows for a few seconds and tests the tray icon, shortcuts, screen capture and GIF.
- `py bench_windows.py` measures on Windows how much each drawing layer costs in a wide aquarium.
- On every push, GitHub runs the tests on Linux and Windows, opens the real aquarium and measures performance.
- Releases: when `VERSAO` becomes a full version (x.y.0), GitHub builds the `.exe` and the portable version right away and publishes them with the `.pyw`. Fixes (x.y.1…) are published every Sunday. The **Run workflow** button in Actions → Lançamento publishes the current version right away.

The code and its comments are in Portuguese; the user interface is available in both languages.

## Inspiration

[ASCII Aquarium](https://github.com/POWER-PILL/ASCII-Aquarium), for ESP32 screens, and the classic [Asciiquarium](https://robobunny.com/projects/asciiquarium). The code here was written from scratch.

## License

© 2026 Gustavo B. Bueno. [PolyForm Noncommercial 1.0.0](LICENSE):

- **Free** for personal, educational and nonprofit use, including copying and changing it.
- **Commercial use** (selling it, or putting it in a paid product or service) only with the author's permission: open an issue in this repository.
- If you copy or change it, keep the copyright notice and the `Required Notice` line at the top of `aquario.pyw` and of `LICENSE`.

Versions published up to 1.16.0 remain under the MIT license they were distributed with.

### Official version and copies

- The official version is the one in this repository. Each release lists the SHA-256 of its files, so you can check that your download is the original.
- The program shows the author and license in Settings > Updates > About ASCII Aquarium.
- Found a copy without credit, or sold without permission? Please report it in an issue. Copies on GitHub can be reported through [GitHub's DMCA policy](https://docs.github.com/en/site-policy/content-removal-policies/dmca-takedown-policy).
