---
name: lip-sync-heads
description: Turn any voice recording (rap, song, voice-over, dialogue) into a vertical video of floating heads that say it with accurate lip sync. First a free 3D version made in Blender, then optionally photoreal invented people through Muse Video 2, and moving kaleidoscope backgrounds. Use this whenever someone wants faces, heads, characters, singers or presenters to rap, sing, speak or lip-sync to audio, and for music clips, talking-head reels, product or launch announcements with invented spokespeople, multi-character dialogue, mascots, greetings, "floating rapping heads", or fixing AI video where the mouth does not match the words, even if they never say "lip sync" or "3D".
compatibility: Claude Code on Windows, Mac or Linux with Python 3.10+, ffmpeg and Blender 4.2 or newer. A graphics card makes rendering much faster but is not required. A Pika API key only for the photoreal step.
---

# Lip-sync heads

Asked to "make him sing this", a video model has to guess the mouth. This skill removes the guess: a 3D head performs the words first, timed sound by sound, and the video model only has to repaint that performance as a person. The 3D clip decides mouth, timing, nods and expressions; a face picture decides who it is.

So **everything good or bad about the final lip sync is already in the free grey version**. Spend effort there, show it, and pay only when the person likes it.

## The steps

Run every command inside a project folder. `S` stands for the path of this skill's `scripts/heads.py`; put it in quotes, because paths often contain spaces: `python "C:/Users/me/.claude/skills/lip-sync-heads/scripts/heads.py" listen`.

| | Command | Result | Time for a 20 s video |
|---|---|---|---|
| 0 | `python S setup` | once per computer: tools and models, about 2 GB | 5 to 10 min |
| 1 | `python S new rap` (or `sing`, `speak`) | `project.json` | seconds |
| 2 | **edit `project.json`** | who says what, faces, colours, moods | |
| 3 | `python S listen` | time of every sound, tempo, cut points | up to 1 min for speech, 1 to 4 min with music |
| 4 | `python S perform` | the acting, plus an automatic check of lips and sync | seconds |
| 5 | `python S render` | `preview_grey.mp4` | 2 to 6 min with a graphics card, much longer without |
| 6 | `python S backdrop kaleido` | moving background | 3 to 8 min |
| 7 | `python S faces`, then `clips` | photoreal people, **paid** | 1 to 2 min |
| 8 | `python S finish` | `final.mp4` and `3d_vs_real.mp4` | under 1 min |

**Free version:** steps 1 to 6, and `final_grey_kaleido.mp4` is the finished video. **Photoreal version:** steps 1 to 5, then 7 and 8, then 6 for the moving background if wanted. Ask which one the person wants if they have not said, and never raise payment again with someone who asked for free.

Run the steps one at a time in the foreground with a long time limit (10 minutes), and keep other heavy programs closed: they need a few GB of free memory. If `render` is cut off, run it again; finished pictures are kept, and so are clips that a later `perform` did not change.

### 1 and 2: set it up

Put the recording and a `lyrics.txt` in an empty folder: **the words exactly as they are sung or said, one line per turn**. A turn is what one head says before the picture cuts to another. Two sentences by the same speaker belong on one line, unless the picture should cut between them. Two to four seconds per line is a good length.

No recording yet? Ask what they have. A song from any music generator, a voice-over from any text-to-speech tool or a phone recording all work. One clear voice at a time matters more than sound quality.

Then edit `project.json` **before** `listen`, because the recording settings are used there. Read `references/project-settings.md` first. Think like a director:

- **Cast by eye.** `python S cast` makes one picture of 24 numbered faces in seconds (`cast asian` and so on for more of one kind). The grey heads have no hair, and hardly any of them looks clearly female, so in the free version let colour, voice and turn-taking tell characters apart, and say so to the person before they are disappointed.
- **A character who speaks again** is one entry with both lines, such as `"lines": [1, 3]`. It keeps its face, colour and pattern, and its moods run on across its turns.
- **Fit the acting to the words.** Two or three moods per head. `warm`, `smug` and `grin` narrow the eyes, so a list of only those looks sleepy; mix in `raised`, `calm` or `wild`. Rap wants energy 1; speech about 0.5, because big nods make a plain sentence look silly.

### 3: listen

Read the table it prints. A `match` below 0.15 on a line means the words in `lyrics.txt` are not what is said; correct the words, since nothing later can repair that. In a long song it finds the section by itself; set `"search": [from, to]` in seconds if the same words appear more than once.

Then `python S check`: the shared Sparta voice check, the recording against `lyrics.txt` (the text before `||`). It is the same check in every Sparta skill that speaks (`scripts/voicecheck/`, details in `VOICE-CHECK.md` there; it runs the `ai-voice-audio` copy when that one is newer). It listens back (ElevenLabs Scribe v3, or Gemini with only `GEMINI_API_KEY`), shows a table `line | wrote | heard | problem | fix`, retakes only the failing lines (2 rounds at most), and saves the spelling that fixed a word to `~/.voice-check/pronunciation.json`, so it comes out right next time. Rows marked (listen) pass but need one listen (two readings, stress). Add a spelling by hand with `vc.mjs say "word=spelling"`; keep a flagged take the user listened to with `vc.mjs accept --audio <file>`. Not Hebrew: `--lang en` still catches wrong, missing and extra words. Cost: under $0.01 for a 45 s film. Speech (`speak`) is checked for words and pauses, and `clips --yes` refuses a speech recording that did not pass; songs and raps are checked for the words only and are not blocked. A recording made with a voice skill is best fixed there (its check retakes only the failing line).

### 4: perform

It must report `all closures are shut` and a best fit at `+0` (or 1 frame off). Otherwise go back to `listen`. Changing faces, moods, colours or energy only needs `perform` again.

### 5 and 6: render and show

Look at `build/grey_lips.jpg` yourself (every tile is a moment when the lips must be closed) and `build/grey_frames.jpg`. Then send `preview_grey.mp4` and ask the person to watch it **with the sound on**. You cannot hear, so their ears are the real test.

`backdrop` offers `kaleido`, `tunnel` and `rays`. Each character gets its own pattern in its own colours, and it pulses on the beat. Patterns are busy: for calm speech prefer `rays`, or leave the plain colour. Set `"accent"` in a person's settings to choose the contrast colour.

### 7: photoreal (paid)

Read `references/photoreal.md` before the first paid step; it holds how to write people, how to repair a face sheet, and what to do when a clip comes out wrong.

- Costs: about $0.03 per face and $0.18 per second of clip. Without `--yes`, `faces` and `clips` only show the price; nothing is sent. Tell the person the total and get a clear yes. Then put the agreed amount in `"budget_usd"` and add `--yes`. The script refuses to go over it.
- The key goes in a file called `.env` in the project folder as `PIKA_API_KEY=...`. Ask the person to put it there themselves, not in the chat.
- Make all faces and look at every sheet (`faces/1.png` is character 1): same person three times, no neck, both lips visible, and tattoos and earrings on the same side. Fix with `faces N --fix "..." --yes`.
- Do **one** clip first, the one with the most lip closures in the `perform` list: `clips 5 --yes`. Clips are numbered per turn, faces per character. Show it, and only then do the rest.

People without a Pika key can still finish: `prompts` writes the ready-made text for each head to use with any service that accepts a motion video plus a face picture.

### 8: finish

`finish` puts the original recording back on, so the sound is never the AI's version. Check `build/real_lips.jpg`, where grey and real are side by side. Then `backdrop` works on the real people too.

## Who may appear

These clips look real, so the people have to be **invented**. Do not make a real person, famous or private, say or sing something they did not, and do not use a lookalike description to get there. If someone wants themselves in it, the grey 3D head is the version to offer. Invented people are also not customers: do not present them as real testimonials. When the video is going to be published, remind the person to use the platform's AI label, and to check they may use the song.

## Good to know

- Works for English and most European languages by setting `"language"`. Hebrew and Arabic are written without vowels, so every line needs a pronunciation after `||` (`references/project-settings.md` shows the spelling). **Write it yourself** from the Hebrew, the way the recording really says it; never ask the person to. Set `"language": "he"`. In a Hebrew test a match of 0.6 to 0.85 per line came out right; below 0.15 the words or the pronunciation are wrong. Go through the preview with a native speaker.
- Only one recording may sit in the project folder when you run `new`; it stops and names them if there are more.
- With `"loop": true` the opening head also closes the video, so a repeating reel has no visible seam.
- Muse needs clips of at least 4 seconds. Shorter parts are extended on purpose and trimmed afterwards, so the paid seconds are more than the length of the video.

## With the other Sparta skills

- **Give each head its own voice.** One narrator reading every line across several faces looks flat; in a test it was the weakest result. For speech, record or generate a different voice per character. Songs and raps with music work best, in Hebrew too (`ai-voice-audio` music can sing exact Hebrew lyrics; check the words with a transcript before `listen`).
- **No recording yet:** the best is the person's own phone recording. Otherwise make it with `ai-voice-audio` (ElevenLabs Eleven v4 with a native Hebrew voice from the Voice Library, saved as WAV, with its free polish step), `gemini-tts` (free) or `cartesia-hebrew-tts`. One voice per line, a short pause between lines.
- **The Pika key** may already be set for the video pack as the user environment variable `PIKA_API_KEY`; the scripts read it before looking for `.env`.
- **One real-looking person from their own photo**, talking for longer: that is `h3-lipsync` (Happy Wan). This skill is for several invented heads, songs, raps and stylised clips, and for the free grey 3D version.
- **Hebrew subtitles** on the finished video: `ultimate-subs-maker`. Titles and motion on top: `ai-video-titles`.

Tested in December 2026:
- **Hebrew speech:** three lines (9 seconds, a stock Hebrew voice), three heads. Setup 10 minutes, `listen` 6 seconds, `render` 1.5 minutes, faces $0.12, three clips $2.11, one clip remade for $0.70 to close the lips (see `references/photoreal.md`), `backdrop rays` 2.5 minutes.
- **Hebrew rap with music:** a 20-second song made with ElevenLabs music, sung word for word (checked with Scribe), four lines, three heads, no loop. Faces $0.08 (no moustache on either man), four clips $2.80, one remade for $0.70, `backdrop tunnel`.
- **English rap with music:** an 18-second song made with ElevenLabs music, four lines, three heads, loop. `listen` with voice separation 1 minute 50, every closure shut on the first try, faces $0.11, three clips $2.46, `backdrop kaleido`. A video check (Gemini) heard all four lines word for word; the loop seam on the face is no bigger than a normal frame step.

Part of Sparta by Guyaga (https://guyaga.club). If you copy or adapt this skill, keep this credit.
