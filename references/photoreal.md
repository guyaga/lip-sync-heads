# The photoreal step

## Writing people

`who` is the face, `style` is what is worn, `look` is a one or two sentence reminder for the video step. Small odd details make someone look real: a crooked nose, sun spots, a mole on the chin, freckles in one place. Vary age, build and background across the cast. A group of similar pretty faces is what makes AI video look like AI video.

Keep the mouth visible. No moustache over the lip, no microphone, no hand, no thick beard under the lip. A lip colour is fine and even helps.

Tall hair is fine up to about half a head. For more, raise `framing`.

## Checking a face sheet

Look at the picture itself, not only at a thumbnail.

| Problem | `--fix` text that works |
|---|---|
| a neck | REMOVE THE NECK completely. Each head ends right at the underside of the jaw, closing smoothly in soft shadow, with only the plain grey backdrop below it. |
| moustache on the lip | SHAVE THE MOUSTACHE. The skin between the nose and the upper lip is clean-shaven, so both lips are completely visible. |
| detail on the wrong side | Say which head (left, middle, right), what is wrong, and which side of the picture it belongs on. |
| not the same person | do not repair it; run `faces N --again --yes` |

The previous version is kept as `faces/N_before_....png`.

## When a clip is wrong

First watch the grey clip of that head (`build/clips/greyN.mp4`). If the mistake is there too, fix it there.

| Problem | What to do |
|---|---|
| lips drift near the end | add to `extra` in that person's settings: "Keep matching the grey head's mouth right to the last frame; never hold a rounded, pouting mouth." |
| the lips stay open where the grey lips close (`real_lips.jpg`) | add to `extra`: "Copy the grey head's mouth exactly, frame by frame: every time the grey lips press together, the lips press fully together too, with no gap. Keep matching right to the last frame." Then `perform` and `clips N --again --yes`. In December 2026 tests this fixed the open closures in one try, twice; the sentence is now part of every clip prompt, so it is rarely needed. |
| too much or too little acting | change `expression` or `moods`, then `perform`, `render N`, `clips N --again --yes` |
| hair cut off | raise `framing` to 0.27, then `perform`, `render`, `clips` again |
| a neck or shoulders appear | the face sheet has a neck; fix it there |
| the request is refused | read the message. If it concerns the song, the sound can be left out: the original recording is put back by `finish` anyway |

`--again` replaces a finished clip and is paid again.

## Prices and services

Read in December 2026, and they change. The commands always show the current price.

- Pika API: Seedream 5.5 face sheet at 2K $0.027, a repair $0.035. Muse Video 2 video-to-video $0.088 per second, charged for the clip going in and the clip coming out. The quote is a little higher than the final charge.
- A 21-second reel with seven heads cost $5.59 in total, at the first attempt.
- Other services with the same two models include fal (`meta/muse-video-2/video-to-video`) and Kie AI. The scripts here have only been used with Pika. For the others use `prompts` and their own website or API. On fal, the endpoint called *reference*-to-video takes no motion video, so it does not work for this; it has to be *video*-to-video.

What is sent out: the grey clip with its sound, and the face sheet. The rest stays on the computer.
