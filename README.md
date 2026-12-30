# Lip-Sync Heads: a Claude Code skill

**A voice recording becomes floating heads that rap, sing or speak it, with the lips on every sound. Free in 3D, optional real-looking invented people.**

![cover](assets/cover.jpg)

## At a glance

- **What it makes:** a vertical 9:16 video (MP4) of floating heads, one per line or per character, saying your recording with matched lips. Three looks: grey 3D heads (free), real-looking invented people (paid), and moving kaleidoscope, tunnel or rays backgrounds on the beat (free).
- **Good for:** a rap or song clip, a product announcement said by three different characters, a multi-character dialogue, a greeting, a mascot, or repairing an AI video whose mouth does not match the words.
- **Models and tools:** Blender with Google's GNM 3D head, Demucs (separates the voice from music), a wav2vec2 phoneme model and eSpeak NG (times every sound), ffmpeg. Paid step on Pika: Seedream 5.5 for face sheets and Muse Video 2 (video-to-video) for the people.
- **What you need:** Python 3.10+, ffmpeg, Blender 4.2 or newer, about 4 GB of free disk. A graphics card makes rendering faster but is not required. For the paid step only: a Pika API key (`PIKA_API_KEY`, https://dev.pika.art/keys).
- **Cost:** the 3D version and the backgrounds are free. Real-looking people: about $0.03 per face and $0.18 per second of clip (a 9-second, 3-head Hebrew test cost $2.23). Every paid step shows the price first and does nothing until you say yes, and a budget cap stops it from going over.
- **Time:** setup once, 5-10 minutes (about 2 GB). For a 10-20 second video: 1-6 minutes to render, 1-2 minutes for the paid clips.
- **Hebrew:** works. Claude writes a pronunciation next to each Hebrew line, because Hebrew is written without vowels.
- **Works with:** ai-voice-audio, gemini-tts, cartesia-hebrew-tts (to make the recording), ultimate-subs-maker (subtitles), ai-video-titles, h3-lipsync (one real-looking person from a photo).
- **Voice check:** before the paid photoreal clips, the voice is heard back and compared with the script (the shared Sparta voice check): a table of written / heard / fix, retakes of only the failing lines, and fixes saved to your pronunciation list for next time. Uses your ElevenLabs key (Scribe) or your Gemini key, under $0.01 a film.
- **Install:** Members: copy the install prompt from the skill's page at guyaga.club. Or by hand: `git clone https://github.com/guyaga/lip-sync-heads ~/.claude/skills/lip-sync-heads`

## Install: paste this into Claude Code
```
Install the lip-sync-heads skill from https://github.com/guyaga/lip-sync-heads by cloning it to
~/.claude/skills/lip-sync-heads (or run git pull there if it already exists). Then check that Python 3.10+, ffmpeg
and Blender 4.2+ are installed and help me install what is missing, run
python ~/.claude/skills/lip-sync-heads/scripts/heads.py setup (about 2 GB, 5-10 minutes),
and tell me in plain words when it is ready.
```

## Use
Put your song or voice-over in an empty folder, open Claude Code there and say, for example:

> Make floating heads rap this song. The words are in lyrics.txt.

> Three different characters should say this Hebrew product message. Friendly, not too much movement.

> Use the free grey version only, with a rays background.

Claude sets up `project.json`, times every sound, acts out each head, checks that the lips close on every P, B and M, and shows you the grey preview first. Only if you like it does it offer the paid real-looking version, with the price.

![3D vs real](assets/3d-vs-real.jpg)

*The grey 3D head decides the mouth and the timing; the video model only repaints it as a person. The original recording is always put back on the final video.*

## Who may appear
Invented people only. Do not make a real person, famous or private, say or sing something they did not. Label AI video when you publish it, and check you may use the song.

**Built on:** [GNM Head](https://github.com/google/GNM) by Google (Apache 2.0), [Demucs](https://github.com/adefossez/demucs) (MIT), a wav2vec2 phoneme model, eSpeak NG, Blender and ffmpeg. They are downloaded during setup, each under its own licence. The method of driving a video model with a 3D head follows a public tutorial by Marktech Studios and @jagu.builds.

Use invented people only, and label AI video when you publish it.

---

Made by Guy Aga for **Sparta by Guyaga**, the Hebrew-first AI club at https://guyaga.club. Members get the step-by-step video for this skill, the courses, hourly AI news and the community.
