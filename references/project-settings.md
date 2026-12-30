# project.json

`new rap`, `new sing` and `new speak` fill in sensible values for each kind of voice.

After any change run `perform` again, then `render`. Changing `audio`, `lyrics`, `language`, `start`, `end`, `search`, `music` or `loop` needs `listen` first.

## The recording

| Setting | Meaning |
|---|---|
| `audio`, `lyrics` | file names in the project folder |
| `music` | `true` when there is music under the voice (it is separated first), `false` for a clean voice (faster) |
| `search` | `[from, to]` in seconds: only look for the words here. For songs that repeat a line |
| `start`, `end` | seconds in the recording, to override the section that was found |
| `loop` | `true` for a reel that repeats: whole bars, and the last head flows into the first. `false` for speech |
| `bpm` | override the measured tempo |
| `language` | `en-us`, `en-gb`, `es`, `fr-fr`, `de`, `it`, `pt-br`, `ru`, `he` and other eSpeak codes. For Hebrew use `he` and a pronunciation on every line |
| `say_language` | how pronunciations after `\|\|` are read: `simple` (default, see below) or an eSpeak language code |

### Pronunciations

Write `what is shown || how it sounds` in `lyrics.txt`:

```
שלום חברים, יש סקיל חדש || shalom khaverim, yesh skil khadash
```

In this spelling every letter always has the same sound: vowels `a e i o u` as in Spanish or Hebrew, `kh` for ח and כ, `sh`, `ch` as in "chat", `ts` or `tz` for צ, `ay` as in "my", `ey` as in "day", `y` as in "yes", and `v` for ב and ו. Write what is really said, including swallowed sounds. Use the same trick for Arabic, brand names and slang. Check the `match` column afterwards.

## The acting

| Setting | Meaning |
|---|---|
| `delivery` | `rap`, `sing` or `speak`; goes into the photoreal prompt |
| `energy` | size of nods and turns. Rap 1, singing 0.8, speech 0.5 |
| `expression` | strength of brows and eyes, normally 1 |
| `nod` | `beat`, or `voice` to nod on the loud words. Without a tempo it is always `voice` |
| `framing` | default 0.238; larger makes the head smaller, for very tall or wide hair |
| `samples` | render quality, default 32 |
| `seed` | another number gives other head movements |
| `budget_usd` | the most that may be spent on this project |

## heads

A list, one entry per **character**. Together they must use every line exactly once.

```json
{
  "lines": [8, 1],
  "background": "1F4BFF",
  "moods": ["raised", "smug", "grin"],
  "face": {"female": false, "ancestry": "white", "seed": 3, "strength": 1.0},
  "person": {
    "pronoun": "he",
    "who": "a man in his early sixties with a long, narrow, deeply lined face, a large hooked nose and pale grey eyes",
    "style": "silver hair swept back with one bright red streak; thin round gold glasses with clear lenses; a small gold hoop in each ear",
    "look": "He has silver hair with a red streak, round gold glasses and a small gold hoop in each ear.",
    "background_name": "vivid royal blue",
    "accent": "E0263A"
  }
}
```

- `lines`: lines that follow each other become one clip. `[1, 3]` is a character who speaks, is answered, and speaks again: two clips with the same face. With `loop`, `[last, 1]` makes one unbroken clip that both ends and opens the video.
- `background`: strong flat colours that do not match the person's skin, lips or hair. This colour is also what lets `backdrop` cut the head out.
- `moods`: spread evenly over the character's turns, in order; give a returning character at least one per turn. `calm`, `warm`, `scowl`, `raised`, `smug`, `worried`, `sad`, `grin`, `wild`. They move only brows, eyes and cheeks, never the mouth.
- `face`: shape of the 3D head. `ancestry` is `white`, `black`, `asian` or `middle_eastern`. Match it to the person, so the video model does not have to fight the shape. Another `seed` gives another face; `heads.py cast` shows them. `strength` 1.3 exaggerates the features.
- `person`: only for the photoreal step. `pronoun` (`he` or `she`) sets the wording of the prompt; `noun` can replace "man" or "woman", for example `"elderly woman"`.
