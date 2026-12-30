#!/usr/bin/env python3
"""lip-sync-heads: a voice recording -> floating 3D heads that say it -> real-looking people.

Run inside the project folder:
  heads.py setup                      once per computer (free, about 2 GB)
  heads.py new rap|sing|speak         make project.json with defaults for that kind of voice
  heads.py cast [ANCESTRY]            picture of 24 numbered 3D faces to choose from
  heads.py listen                     time every sound
  heads.py check                      the shared voice check: the recording against lyrics.txt (speech: words and pauses; songs: words only)
  heads.py perform                    act it out and check the lips
  heads.py render [CLIP ...]             grey 3D preview -> preview_grey.mp4
  heads.py prompts                    only write the text prompts (for other services)
  heads.py faces [CHARACTER ...] [--yes] [--again] [--fix "what to change"]    paid
  heads.py clips [CLIP ...] [--yes] [--again]                             paid
  heads.py finish                     final.mp4 and 3d_vs_real.mp4
  heads.py backdrop [kaleido|tunnel|rays] [--grey]     moving background (free); uses the photoreal clips when all exist
  heads.py balance
Paid commands only show the price until --yes is added."""
import os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.dont_write_bytecode = True
os.environ.setdefault('PYTHONUTF8', '1')
from common import die, project, save_json, venv_python

DEFAULT = {'audio': 'voice.wav', 'lyrics': 'lyrics.txt', 'music': True, 'delivery': 'rap', 'loop': True, 'language': 'en-us', 'energy': 1.0, 'expression': 1.0, 'budget_usd': None, 'heads': []}


def new(kind):
    if kind not in ('rap', 'sing', 'speak'): die('say what kind of voice it is: "new rap", "new sing" or "new speak".')
    if Path('project.json').exists(): die('project.json is already here.')
    found = [p.name for e in ('wav', 'mp3', 'm4a', 'flac', 'ogg', 'mp4') for p in sorted(Path('.').glob(f'*.{e}'))]
    if len(found) > 1: die('more than one recording here (' + ', '.join(found) + '). Leave only the one to use, or move the others to a sub-folder, then run "new" again.')
    a = found[0] if found else 'voice.wav'; d = {**DEFAULT, 'audio': a}; n = 1
    if Path('lyrics.txt').exists():
        from listen import read_lyrics
        n = len(read_lyrics('lyrics.txt'))
    groups = [[i] for i in range(1, n + 1)]
    if n >= 4: groups = [[n, 1]] + groups[1:-1]                          # the opening face also closes, so the repeat is invisible
    from perform import COLORS
    d['heads'] = [dict(lines=g, background=COLORS[i % len(COLORS)], moods=[['raised', 'smug', 'grin'], ['wild', 'scowl', 'grin'], ['smug', 'raised', 'scowl']][i % 3], face=dict(female=bool(i % 2), ancestry=['white', 'black', 'asian', 'middle_eastern'][i % 4], seed=i + 1), person=dict(pronoun='she' if i % 2 else 'he', who='', style='', look='', background_name='')) for i, g in enumerate(groups)]
    if kind != 'rap': d['delivery'] = kind; d['energy'] = .8 if kind == 'sing' else .5
    if kind == 'speak':
        d.update(music=False, loop=False, nod='voice'); d['heads'] = d['heads'] if n < 4 else [{**h, 'lines': [i + 1]} for i, h in enumerate((d['heads'] * 2)[:n])]
        for i, h in enumerate(d['heads']): h['moods'] = [['raised', 'warm'], ['calm', 'grin'], ['wild', 'warm']][i % 3]
    save_json('project.json', d); print(f'project.json written: {a}, {n} line(s), {len(d["heads"])} head(s). Now edit it, before "listen" (see references/project-settings.md).')


def voice_check(P, gate=False):
    """The shared voice check (scripts/voicecheck/vc.mjs, the same one every Sparta skill that speaks uses)."""
    import shutil
    node = shutil.which('node') or die('the voice check needs Node 18+ (nodejs.org)')
    vc = str(Path(__file__).parent / 'voicecheck' / 'vc.mjs')
    if gate: return subprocess.run([node, vc, 'gate', '--audio', P['audio']]).returncode
    from listen import read_lyrics
    Path('build').mkdir(exist_ok=True); s = Path('build/lyrics_check.txt')
    s.write_text('\n'.join(t for t, _, _ in read_lyrics(P['lyrics'])) + '\n', encoding='utf8')
    args = [node, vc, 'check', '--script', str(s), '--audio', P['audio'], '--lang', str(P.get('language', 'en'))[:2]]
    if P.get('delivery') != 'speak': args += ['--min-stop', '0', '--min-comma', '0']   # a song: the words only
    return subprocess.run(args).returncode


def main():
    a = sys.argv[1:]; cmd = a[0] if a else 'help'
    if cmd in ('help', '-h', '--help'): print(__doc__); return
    if cmd == 'setup': import setup_env; setup_env.main(); return
    py = venv_python()
    if not py.exists(): die('first run "heads.py setup".')
    if Path(sys.prefix).resolve() != py.parent.parent.resolve(): sys.exit(subprocess.run([str(py), str(Path(__file__).resolve()), *a]).returncode)
    only = [int(x) for x in a[1:] if x.isdigit()]; go, again = '--yes' in a, '--again' in a; fix = a[a.index('--fix') + 1] if '--fix' in a else None
    if cmd == 'new': new(a[1] if len(a) > 1 else '')
    elif cmd == 'cast': import cast; cast.main(a[1] if len(a) > 1 else None)
    elif cmd == 'listen': import listen; listen.main()
    elif cmd == 'check': sys.exit(voice_check(project()))
    elif cmd == 'perform': import perform; perform.main()
    elif cmd == 'render': import render; render.main(only)
    elif cmd == 'backdrop': import backdrop; backdrop.main(next((x for x in a[1:] if not x.startswith('-')), 'kaleido'), 'grey' if '--grey' in a else None)
    elif cmd in ('faces', 'clips', 'prompts', 'finish', 'balance'):
        if cmd == 'clips' and go and '--skip-voice-check' not in a:
            P = project()
            if voice_check(P, gate=True) != 0:
                if P.get('delivery') == 'speak': die('the recording has not passed the voice check: run "heads.py check" first (fix the line in its voice skill, or "--skip-voice-check" if the person listened and it is right). Nothing was sent.')
                print('note: the song was not word-checked ("heads.py check"); songs are not blocked.')
        import real
        {'faces': lambda: real.faces(only, go, again, fix), 'clips': lambda: real.clips(only, go, again), 'prompts': real.prompts, 'finish': real.finish, 'balance': lambda: print(real.usd(real.call('GET', '/billing/balance').get('balance_micro_usd', 0)))}[cmd]()
    else: print(__doc__); sys.exit(2)


if __name__ == '__main__': main()
