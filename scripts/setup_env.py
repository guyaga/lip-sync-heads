"""One-time setup: private Python environment, free models (about 2 GB on disk), and a check for ffmpeg and Blender."""
import hashlib, os, shutil, subprocess, sys, urllib.request
from common import HOME, MODELS, die, find_blender, venv_python

GNM = 'https://raw.githubusercontent.com/google/GNM/aa3c1150a8b0ab75304cd8784a840accb5a47f0c/gnm/shape/data/'
HF = 'https://huggingface.co/'
PH = HF + 'onnx-community/wav2vec2-lv-60-espeak-cv-ft-ONNX/resolve/main/'
FILES = [  # (address, name, sha256 or None)
    (HF + 'google/gnm-v4/resolve/main/v4_0/gnm_head.npz', 'gnm_head.npz', '89bfb586614cf9baf7afbbe552877d6e96ea9d1877117fb8d01ebca0b0a2fc44'),
    (GNM + 'semantic_sampler/expression_decoder_model.npz', 'expression_decoder.npz', 'c49f8c409bb179ead7765aaea1606eaf3b7d2220064f8bdfe3db4a1b833eec4a'),
    (GNM + 'semantic_sampler/identity_decoder_model.npz', 'identity_decoder.npz', '8fea40438bcf168a4e921964900576f45b480fad5bb7bd73601aab6f7b2ea309'),
    (GNM + 'landmarks/head_sparse_68.txt', 'landmarks68.txt', 'd8b6066a87ca37c48bcf4d0834542db841709b65cb983e873fa1e441a22219d0'),
    (PH + 'onnx/model_fp16.onnx', 'phonemes.onnx', None), (PH + 'vocab.json', 'phoneme_vocab.json', None)]
PACKAGES = ['numpy', 'scipy', 'opencv-python-headless', 'soundfile', 'onnxruntime', 'phonemizer', 'espeakng-loader', 'demucs']


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def main():
    if sys.version_info < (3, 10): die('Python 3.10 or newer is needed.')
    miss = [t for t in ('ffmpeg', 'ffprobe') if not shutil.which(t)]
    if miss: die('ffmpeg is not installed or not on PATH. Get it from https://ffmpeg.org (Windows: winget install Gyan.FFmpeg, Mac: brew install ffmpeg).')
    b = find_blender()
    if not b: die('Blender was not found. Install it from https://www.blender.org/download (free), or set the BLENDER environment variable to its program file.')
    print('Blender:', b); MODELS.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(HOME).free < 4e9: die('at least 4 GB of free disk space is needed.')
    py = venv_python()
    if not py.exists(): print('making a private Python environment'); subprocess.run([sys.executable, '-m', 'venv', str(HOME / 'venv')], check=True)
    pip = [str(py), '-m', 'pip', 'install', '-q', '--no-cache-dir']
    print('installing packages (several minutes the first time)', flush=True); subprocess.run(pip + ['--upgrade', 'pip'], check=True)
    # the CPU build of torch is a tenth of the size, and separating one short clip does not need a graphics card
    subprocess.run(pip + ['torch', 'torchaudio'] + ([] if sys.platform == 'darwin' else ['--index-url', 'https://download.pytorch.org/whl/cpu']), check=True); subprocess.run(pip + PACKAGES, check=True)
    for url, name, want in FILES:
        p = MODELS / name
        if p.exists() and (want is None or sha(p) == want): continue
        print('downloading', name, flush=True); t = p.with_suffix('.part')
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'python-client'}), timeout=120) as r, open(t, 'wb') as f: shutil.copyfileobj(r, f, 1 << 20)
        if want and sha(t) != want: t.unlink(); die(f'{name} did not match its checksum; the download was thrown away.')
        os.replace(t, p)
    subprocess.run([str(py), '-c', 'import torch, demucs, onnxruntime, phonemizer, cv2, soundfile, espeakng_loader'], check=True); print('READY. Everything is in', HOME)
