# Screen playlist design

**Status:** proposal, not built. Written 2026-12-06.

Python code sets the order and timing of every screen today, not a config file. Every screen follows the same two-step pattern, but no single list controls the order. Adding a screen means editing Python in up to three places. This doc describes the current setup and proposes a playlist file that makes new screens easy to add.

Terms used in this doc:

- **Board:** the LED sign.
- **Screen:** one thing the board shows for a few seconds, such as the clock or an animation.
- **Playlist:** one file that lists every screen, its order and its timing. The playlist does not exist yet. This doc proposes it.

## How it works now

### The train cycle

A train screen lists the next two trains on the 7 line in one direction. The board repeats this 8-screen sequence:

1. Flushing-bound trains, 3 seconds.
2. Clock, weather and wedding countdown, 3 seconds each.
3. Manhattan-bound trains, 3 seconds.
4. Clock, weather and wedding countdown again, 3 seconds each.

The clock, weather and countdown are the recurring screens. The train screen's code creates them and sets their order. To change them, edit `views/mta_display.py`.

### Interludes

An interlude is a semi-recurring screen. After every 5 minutes of train cycles, the board plays one interlude and then goes back to the trains. The interludes take turns: snowman animation, Knicks logo, Ateez logo. So each one comes back about every 15 minutes.

An interlude plays for at least 10 seconds. An animation always plays all its frames at least once. When the board starts, the first interlude plays for 30 seconds. To change the interludes, edit `run_main_display.py`.

### Parts you can already reuse

- **The two-step pattern.** Every screen is a Python class with a setup step and a run step. Setup receives the board's drawing surface. Run draws for a given number of seconds.
- **Flicker-free drawing.** Every screen draws a full frame out of sight, then swaps it onto the board in one step. A new screen gets this for free from `screen.py`.
- **The animation player.** One class plays any GIF or WebP file. A new animation needs the file plus a two-line function in `views/gif_anim_display.py`.
- **Two small settings files.** Neither one controls screen order:
  - `clock_themes.json` sets the clock picture, font and colors, such as the Santa theme.
  - `display_config.json` has a `freeze` setting that holds the board on one screen forever.

### Problems

- Order and timing live in two Python files, not in one place.
- The train screen's code creates the recurring screens. You cannot reorder them or turn one off without editing that code.
- A new screen needs edits in up to three places:
  1. The new class.
  2. The interlude list.
  3. The list of screens that `freeze` accepts.
- Nothing switches by season. You turn the Santa theme and the snowman on and off by hand.
- The board loads every interlude at startup, even ones that will not play for a long time.

## Proposed design

One playlist file and a small scheduler.

### 1. The playlist file

The file has three sections:

- `cycle` lists the train cycle's screens, in order.
- `interludes` lists the screens that play between train cycles.
- `freeze` names a screen or an animation file to show forever, or is `null` for normal play.

```json
{
  "cycle": [
    {"screen": "trains", "direction": "flushing", "seconds": 3},
    {"screen": "clock", "seconds": 3},
    {"screen": "weather", "seconds": 3},
    {"screen": "countdown", "date": "2027-04-17", "seconds": 3, "until": "2027-04-24"},
    {"screen": "trains", "direction": "manhattan", "seconds": 3},
    {"screen": "clock", "seconds": 3},
    {"screen": "weather", "seconds": 3},
    {"screen": "countdown", "date": "2027-04-17", "seconds": 3, "until": "2027-04-24"}
  ],
  "interludes": {
    "every_minutes": 5,
    "first_seconds": 30,
    "screens": [
      {"animation": "assets/snowman-2.webp", "min_seconds": 10, "season": ["12-01", "12-31"]},
      {"animation": "assets/soccer_nerd_dribble.gif", "min_seconds": 10, "season": ["01-01", "11-30"]},
      {"screen": "knicks", "min_seconds": 10},
      {"screen": "ateez", "min_seconds": 10}
    ]
  },
  "freeze": null
}
```

How to read the example:

- The soccer animation is the interlude that the snowman replaced. In this example, it comes back on January 1.
- `every_minutes` is the minutes of train cycles between two interludes.
- `first_seconds` is how long the first interlude plays at startup.
- A train cycle screen plays for exactly `seconds`. An interlude plays for at least `min_seconds`, and an animation also finishes its frames.
- In the countdown entry, `date` is the wedding day it counts down to. `until` removes the screen one week after the wedding.

### 2. Seasons

A `season` value is a month-day range, such as `["12-01", "12-31"]`. That entry plays only inside the range, every year. An `until` value is a date, and the entry stops after it. An entry with neither always plays. `clock_themes.json` gets the same `season` ranges, so the Santa theme also switches by date.

### 3. Screen names

Each screen class gets a short name, such as `clock`, from one line of code above the class. The playlist uses these names. An `animation` entry needs no new class, because the animation player plays the file. Extra values in an entry, such as `direction`, go to the screen's setup step.

### 4. The scheduler

The scheduler is new code that reads the playlist and runs the board. It replaces the timing code in `run_main_display.py` and `views/mta_display.py`. It plays the train cycle and counts the minutes. When an interlude is due, it plays the next interlude that is in season.

### 5. Setup on first use

The scheduler sets up each screen the first time that screen plays. Startup gets faster, and out-of-season animations do not load at all.

## Adding a screen with this design

1. If the screen is an animation, put the file in `assets/`. Then add one `animation` entry to the playlist. You write no code.
2. If the screen draws its own content, write a class with a setup step and a run step. Give it a name with one line of code. Then add that name to the playlist.

## Cost

About 200 to 300 lines of Python across five or six files.

- **New:** the playlist file, the scheduler, seasons, screen names and setup on first use.
- **Changed:** the train screen code draws only trains. The playlist handles the clock, weather and countdown.
- **Unchanged:** every screen keeps its drawing code.
