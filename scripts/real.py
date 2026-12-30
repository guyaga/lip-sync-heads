"""Step 4 and 5 (paid): face sheets with Seedream 5.5 and the realistic clips with Muse Video 2, through the Pika API. Every request is priced first, held to a budget, and written to build/spend.jsonl."""
import hashlib, json, mimetypes, os, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from common import FPS, die, load_json, project, save_json
import render

API = 'https://api.dev.pika.art'; FACE, EDIT, MUSE = 'bytedance/seedream-5.5/text-to-image', 'bytedance/seedream-5.5/image-to-image', 'meta/muse-video-2.0/video-to-video'; LOG = Path('build/spend.jsonl')
usd = lambda m: f'${m / 1e6:.2f}'


def key():
    k = os.environ.get('PIKA_API_KEY')
    if not k and Path('.env').exists(): k = next((l.split('=', 1)[1].strip() for l in Path('.env').read_text(encoding='utf8').splitlines() if l.startswith('PIKA_API_KEY=')), None)
    return k or die('PIKA_API_KEY is not set. Put a line PIKA_API_KEY=... in a file called .env in the project folder (never in the chat). Keys: https://dev.pika.art/keys')


def call(method, path, body=None, extra=None):
    r = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(), headers={'X-API-Key': key(), 'Content-Type': 'application/json', 'User-Agent': 'python-client', **(extra or {})})
    try:
        with urllib.request.urlopen(r, timeout=90) as f: return json.loads(f.read() or b'{}')
    except urllib.error.HTTPError as e:
        t = e.read().decode('utf8', 'replace')
        try: d = json.loads(t)
        except ValueError: d = {'message': t[:300]}
        return {**d, 'http': e.code}


def upload(p):
    data = Path(p).read_bytes(); u = call('POST', '/v1/media/uploads', {'content_type': mimetypes.guess_type(str(p))[0], 'size_bytes': len(data)})
    if 'upload_url' not in u: die(f'upload refused: {u}')
    with urllib.request.urlopen(urllib.request.Request(u['upload_url'], method='PUT', data=data, headers=u['headers']), timeout=300): pass
    return u['url']


def spent(): return sum(json.loads(l).get('charge', 0) for l in LOG.read_text(encoding='utf8').splitlines()) if LOG.exists() else 0


def run(jobs, budget):
    """jobs: [(api, body, output path)]. Prices them all first and submits only inside the budget."""
    if not jobs: print('nothing to do'); return
    q = [call('POST', f'/catalog/apis/{a}/quote', b) for a, b, _ in jobs]; bad = [x for x in q if not isinstance(x.get('micro_usd'), int)]
    if bad: die(f'no price could be read: {bad[0]}')
    tot = sum(x['micro_usd'] for x in q); s = spent(); bal = call('GET', '/billing/balance').get('balance_micro_usd', 0); print(f'{len(jobs)} request(s), quoted at up to {usd(tot)}. Spent on this project so far: {usd(s)}. Balance: {usd(bal)}. Budget: {"not set" if budget is None else f"${budget:.2f}"}')
    if budget is None: die('set "budget_usd" in project.json to the amount the person agreed to.')
    if s + tot > budget * 1e6: die('this would go over the budget; nothing was submitted.')
    if tot > bal: die('the balance is too low; nothing was submitted.')
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(lambda j: one(*j), jobs))
    print(f'spent on this project: {usd(spent())}')
    if not all(res): die('some requests failed (see above). Failed requests are normally not charged; run the same command again to retry only those.')


def one(api, body, out):
    j = call('POST', f'/v1/media/{api}', body, {'Idempotency-Key': hashlib.sha256((api + json.dumps(body) + str(time.time())).encode()).hexdigest()[:40]})
    if 'id' not in j: print(f'{out}: not accepted: {j}'); return False
    i, t, bad = j['id'], time.time(), 0
    while j.get('status') not in ('completed', 'failed', 'cancelled') or (j.get('billing') or {}).get('state') == 'pending':
        if time.time() - t > 1800: print(f'{out}: still running after 30 minutes, job {i}'); return False
        time.sleep(5)
        try: n = call('GET', f'/v1/media/jobs/{i}')
        except OSError as e: n = {'message': str(e)}
        bad = 0 if 'status' in n else bad + 1; j = n if 'status' in n else j
        if bad > 12: print(f'{out}: lost contact, job {i}: {n}'); return False
    c = (j.get('billing') or {}).get('charge_micro_usd') or 0; LOG.parent.mkdir(exist_ok=True)
    with open(LOG, 'a', encoding='utf8') as f: f.write(json.dumps(dict(time=time.strftime('%Y-%m-%d %H:%M:%S'), id=i, api=api, out=str(out), status=j['status'], charge=c, error=j.get('error'))) + '\n')
    if j['status'] != 'completed': print(f'{out}: {j["status"]}: {j.get("error")}'); return False
    def url(v):
        if isinstance(v, dict): return v['url'] if isinstance(v.get('url'), str) else next((u for u in map(url, v.values()) if u), None)
        return next((u for u in map(url, v) if u), None) if isinstance(v, list) else None
    u = url(j['output']); r = urllib.request.Request(u, headers={'User-Agent': 'python-client', **({'X-API-Key': key()} if u.startswith(API) else {})}); Path(out).parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(r, timeout=300) as f: Path(out).write_bytes(f.read())
    print(f'{out}: done in {time.time() - t:.0f} s, {usd(c)}', flush=True); return True


SHEET = """ONE PHOTOREAL IMAGE, 16:9: A FACE REFERENCE SHEET OF ONE PERSON. FLOATING HEADS ONLY, WITH NO NECK.
THE PERSON (invented, not any real or famous person): {who}
STYLING, identical on all three heads: {style} Worn by a real person, photographed, not drawn. Both lips are fully visible; no hair crosses the mouth.
LAYOUT: exactly three heads of this same person side by side, the same size, evenly spaced on one plain, flat mid-grey studio backdrop, with empty space above the hair and below the chin. Each head floats in the air on its own like a balloon: only the face, ears and hair. The head ends right at the underside of the jaw and chin, where the skin curves under and closes smoothly in soft shadow. There is NO neck at all: directly below the jawline there is only empty grey backdrop.
LEFT HEAD: straight to the camera, mouth closed, neutral and confident.
MIDDLE HEAD: turned three-quarters to the left, mouth closed, the same expression.
RIGHT HEAD: straight to the camera, mouth wide open in the middle of a word, upper and lower teeth and tongue clearly visible, brows engaged.
If any neck or throat is visible, or a head looks like a different person from the others, the image is wrong.
LIGHT: soft, even daylight from the front left, a gentle shadow on the far cheek, no coloured light.
REALISM: an unretouched photograph on a real camera, 85mm lens. Visible pores, uneven skin tone, individual hairs, real moisture on lips and teeth, small natural asymmetries. Hair, make-up, tattoos and jewellery are identical in all three heads and on the same side of the face.
NEGATIVE: no neck, no throat, no shoulders, no body, no clothing, no fourth head, no hands, no text, no lettering, no logos, no frame lines, no airbrushed or plastic skin, no gore, no cut or wound, no doll or mannequin look."""
def shave(p):
    """The image model adds a moustache to most men, even when told "clean-shaven"; a moustache hides the upper lip. Say it again, in capitals, unless facial hair was asked for."""
    t = (p.get('who', '') + ' ' + p.get('style', '')).lower()
    return '' if any(w in t for w in ('beard', 'moustache', 'mustache', 'goatee', 'stubble on the face')) else '\nNO MOUSTACHE AND NO BEARD: the skin between the nose and the upper lip, and the chin, are completely clean-shaven and bare.'


FIX = """Edit image 1, a face reference sheet with three floating heads of one invented person. Change only this, on all three heads: {fix}
KEEP EVERYTHING ELSE IDENTICAL: the face and identity, skin, eyes, hair, jewellery, make-up, the size, position, angles and expressions of the three heads, the right head's wide open mouth with its teeth and tongue, the soft daylight and the plain grey backdrop.
NEGATIVE: no neck, no fourth head, no shoulders, no clothes, no changed face, no text, no logos, no plastic skin."""
DELIVERY = dict(rap=('raps', 'a cool, confident rapper looking into the camera', 'a high-end rap music video'), sing=('sings', 'a confident singer looking into the camera', 'a high-end music video'), speak=('speaks', 'a relaxed, natural speaker looking into the camera', 'a high-end commercial'))
listing = lambda L: L[0] if len(L) == 1 else ', '.join(L[:-1]) + ' and ' + L[-1]


def prompt(h, P):
    p = h['person']; female = p.get('pronoun', 'he') == 'she'; g, S, hs = p.get('noun', 'woman' if female else 'man'), 'She' if female else 'He', 'her' if female else 'his'; verb, be, film = DELIVERY[P.get('delivery', 'rap')]; m = h['moods']; mood = '; '.join([f'{m[0][1]} at the start'] + [f'then {b} from {a:.1f} s' for a, b in m[1:]]); shut = f" The lips are fully shut at {listing([f'{x:.2f} s' for x in h['shut']])}." if h['shut'] else ''; col = p.get('background_name', 'colour')
    return f"""@Video1 is the blocking for this clip. Follow its framing and timing, the head's size, position, tilt and turns, and above all its mouth: match every mouth shape, opening and closing of the grey head frame by frame. Restyle @Video1 as real live-action footage, do not continue it.

The grey head in @Video1 is the {g} in @Image1. @Image1 shows the same {g} from three angles: use it for {hs} face, skin, hair and details. {p.get('look', '')} These details stay the same and on the same side for the whole clip. Both lips are fully visible the whole time.

Only {hs} head is in the picture. It floats in the air and ends cleanly under the jaw, with no neck and empty space below it. The background is one flat, plain, solid {col}, the same colour as in @Video1, edge to edge.

The mouth is the focus of this clip. {S} {verb} the vocal of @Video1 in exact lip sync, with clear, crisp pronunciation: {hs} lips press fully shut on every P, B and M, go round on "oh" and "oo" sounds, spread wide on "ee" sounds, and {hs} jaw drops on the loud words.{shut} Every time the grey lips press together, {hs} lips press fully together too, with no gap. Keep matching the grey head's mouth frame by frame right to the end of the clip.

{hs.capitalize()} expressions follow the grey head in @Video1 at the same strength, no bigger and no smaller: {mood}. They show in the brows, eyes and cheeks and never bend the mouth shapes. In between, {S.lower()} is {be}.

Look: {film} shot on a cinema camera, a real person, visible pores, fine lines and single hairs, soft key light from the front, crisp focus on the mouth and eyes, rich colour. {p.get('extra', '')}

Keep @Video1's original audio unchanged."""


def price(api, role):
    c = call('GET', f'/catalog/apis/{api}')['display_pricing']['components']; t = next(x for x in c if x['role'] == role)['price_tiers']; return max(x['micro_usd'] for x in t)


def estimate(what, micro):
    print(f'{what}: about {usd(micro)}. Spent on this project so far: {usd(spent())}.')
    print('Nothing was sent or paid. Ask the person first, then add --yes (with "budget_usd" set in project.json).')


def allowed(P, go):
    if go and P.get('budget_usd') is None: die('set "budget_usd" in project.json to the amount the person agreed to. Nothing was sent.')


def pick(heads, only): return [h for h in heads if not only or h['n'] in only]


def faces(only, go, again, fix=None):
    P = project(); allowed(P, go); J = load_json('build/heads.json', 'heads.py perform'); jobs = []
    for h in {h['character']: h for h in reversed(J['heads'])}.values():
        c = h['character']; out = Path(f'faces/{c}.png'); p = h['person']
        if only and c not in only: continue
        if fix and not go: jobs.append(out); continue
        if fix:
            if not out.exists(): die(f'{out} does not exist yet.')
            Path(f"faces/{c}_before_{int(time.time())}.png").write_bytes(out.read_bytes())
            jobs.append((EDIT, dict(size='2K', aspect_ratio='16:9', output_format='png', image_urls=[upload(out)], prompt=FIX.format(fix=fix)), out)); continue
        if out.exists() and not again: continue
        if not p.get('who') or not p.get('style'): die(f"character {c}: fill in \"person\": who, style, look, pronoun and background_name in project.json, then run \"heads.py perform\" again.")
        jobs.append((FACE, dict(size='2K', aspect_ratio='16:9', background='opaque', output_format='png', prompt=SHEET.format(who=p['who'], style=p['style']) + shave(p)), out))
    if not go: estimate(f'{len(jobs)} face picture(s)', len(jobs) * (price(EDIT if fix else FACE, 'output') + (price(EDIT, 'input') if fix else 0))); return
    run(jobs, P.get('budget_usd'))


def clips(only, go, again):
    P = project(); allowed(P, go); J = load_json('build/heads.json', 'heads.py perform'); jobs = []
    for h in pick(J['heads'], only):
        n = h['n']; out, face, grey = Path(f'build/clips/real{n}.mp4'), Path(f"faces/{h['character']}.png"), Path(f'build/clips/grey{n}.mp4')
        if out.exists() and not again: continue
        for f in (face, grey):
            if not f.exists(): die(f'{f} is missing.')
        if not go: jobs.append(2 * h['frames'] / FPS); continue
        text = prompt(h, P); Path('build/prompts').mkdir(parents=True, exist_ok=True); Path(f'build/prompts/clip_{n}.txt').write_text(text, encoding='utf8'); jobs.append((MUSE, dict(prompt=text, duration=h['frames'] // FPS, aspect_ratio='9:16', resolution='720p', video_urls=[upload(grey)], image_urls=[upload(face)]), out))
    if not go: estimate(f'{len(jobs)} realistic clip(s)', sum(jobs) * price(MUSE, 'output')); return
    run(jobs, P.get('budget_usd'))


def prompts():
    P = project(); J = load_json('build/heads.json', 'heads.py perform'); Path('build/prompts').mkdir(parents=True, exist_ok=True)
    for h in J['heads']:
        p = h['person']; Path(f"build/prompts/clip_{h['n']}.txt").write_text(prompt(h, P), encoding='utf8'); Path(f"build/prompts/face_of_character_{h['character']}.txt").write_text(SHEET.format(who=p.get('who', '[DESCRIBE THE PERSON]'), style=p.get('style', '[HAIR, GLASSES, JEWELLERY]')), encoding='utf8')
    print('written to build/prompts: use them with any service that takes a motion video plus a face picture')


def finish():
    J = load_json('build/heads.json', 'heads.py perform'); miss = [h['n'] for h in J['heads'] if not Path(f"build/clips/real{h['n']}.mp4").exists()]
    if miss: die(f'realistic clips are missing for heads {miss}.')
    render.join('real', 'final.mp4', scale=True); render.sheets(['grey', 'real'], 'real')
    f = 'scale=540:960:flags=lanczos,pad=1080:960:270:0,fillborders=left=274:right=274:mode=smear'; render.ffmpeg('-i', 'preview_grey.mp4', '-i', 'final.mp4', '-filter_complex', f'[0:v]{f}[a];[1:v]{f}[b];[a][b]vstack,setsar=1[v]', '-map', '[v]', '-map', '1:a', *render.X264, '-crf', 17, '-c:a', 'copy', '-movflags', '+faststart', '3d_vs_real.mp4'); print('3d_vs_real.mp4')
