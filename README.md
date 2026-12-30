# lip-sync-heads

A Claude Code skill. Give it a voice recording and the words, and it makes a vertical video of floating heads that rap, sing or say it, with the lips matching every sound.

1. Free: grey 3D heads perform the words in Blender.
2. Optional, paid: the heads become invented, real-looking people.
3. Free: moving kaleidoscope backgrounds on the beat.

**Install:** unzip into `~/.claude/skills/` (Windows: `C:\Users\YOU\.claude\skills\`), so that `lip-sync-heads/SKILL.md` is inside, and restart Claude Code. You need Python 3.10+, [ffmpeg](https://ffmpeg.org) and [Blender](https://www.blender.org/download).

**Use:** put your song or voice-over in a folder, open Claude Code there and say, for example:

> Make floating heads rap this song. The words are in lyrics.txt.

> Three different characters should say this product message. Friendly, not too much movement.

**Built on:** [GNM Head](https://github.com/google/GNM) by Google (Apache 2.0), [Demucs](https://github.com/adefossez/demucs) (MIT), a wav2vec2 phoneme model, eSpeak NG, Blender and ffmpeg. They are downloaded during setup, each under its own licence. The method of driving a video model with a 3D head follows a public tutorial by Marktech Studios and @jagu.builds.

Use invented people only, and label AI video when you publish it.
