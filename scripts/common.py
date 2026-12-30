"""Paths, project settings and helpers shared by every step."""
import json, os, shutil, subprocess, sys
from pathlib import Path

HOME = Path(os.environ.get('LIPSYNC_HOME', Path.home() / '.cache' / 'lip-sync-heads'))
MODELS = HOME / 'models'
FPS = 24                      # Muse Video 2 works at 24 fps; keep every step on the same grid
W, H = 720, 1280


def die(msg):
    sys.exit(f'STOP: {msg}')


def venv_python():
    return HOME / 'venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def find_blender():
    c = [os.environ.get('BLENDER'), shutil.which('blender')]
    if os.name == 'nt':
        root = Path(os.environ.get('ProgramFiles', 'C:/Program Files')) / 'Blender Foundation'
        c += sorted(root.glob('Blender */blender.exe'), key=lambda p: [int(x) for x in p.parent.name.split()[-1].split('.') if x.isdigit()], reverse=True) if root.exists() else []
    c += ['/Applications/Blender.app/Contents/MacOS/Blender', '/snap/bin/blender']
    return next((str(p) for p in c if p and Path(p).exists()), None)


def project():
    p = Path('project.json')
    if not p.exists():
        die('no project.json here. Run "heads.py new" in the project folder first.')
    return json.loads(p.read_text(encoding='utf8'))


def save_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding='utf8')


def load_json(path, hint):
    if not Path(path).exists():
        die(f'{path} is missing. Run "{hint}" first.')
    return json.loads(Path(path).read_text(encoding='utf8'))


def ffmpeg(*args):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, args)], capture_output=True, text=True, encoding='utf8', errors='replace')
    if r.returncode:
        die('ffmpeg failed: ' + r.stderr[-800:])


def frames_of(video):
    r = subprocess.run(['ffprobe', '-v', 'error', '-count_packets', '-select_streams', 'v', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', str(video)], capture_output=True, text=True)
    return int(''.join(c for c in r.stdout if c.isdigit()) or 0)
