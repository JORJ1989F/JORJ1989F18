# Cover, pictures and menu previews for Dead Mile Beta, drawn from the game's own plush models and
# road surfaces by a software renderer (this machine has no graphics card). Produced by Jack Orville Rose Jr
import numpy as np, sys, os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
import render as R

PEOPLE, SURF, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
OVER = os.path.join(os.path.dirname(SURF), 'fonts')
def font(sz):
    for f in ('overpass-latin-900-normal.woff2',):
        pass
    try: return ImageFont.truetype(FB, sz)
    except Exception: return ImageFont.load_default()
def tex(name, size=512):
    im = Image.open(f'{SURF}/{name}_c.webp').convert('RGB').resize((size, size), Image.LANCZOS); return (np.asarray(im, np.float32) / 255) ** 2.2
M = {k: R.load(f'{PEOPLE}/{k}.bin') for k in ['mara', 'dex', 'ines', 'walt', 'z0', 'z1', 'z2', 'z3', 'z4', 'z5', 'z6', 'z7']}
def C(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2
ZTOP = [C(x) for x in ['#8b8577', '#5a6470', '#7a3f36', '#3f5244', '#a29a86', '#4a3f58', '#8c7a2e', '#2f3a48']]
ZBOT = [C(x) for x in ['#2c3038', '#3d352c', '#454a44', '#1f2229', '#55493c']]
ZSK = [C(x) for x in ['#8d9478', '#7c8a72', '#9a9280', '#6f7a66', '#857a6c']]
def ztint(i):
    # what the game's own shader does to the dead: fur pulled toward a sickly felt, clothes recoloured
    return {0: 1 + (ZSK[i % 5] * 1.7 - 1) * .55, 1: ZTOP[i % 8] * 1.35, 2: 1 + (.55 + ZBOT[i % 5] * 4 - 1) * .45}

def quad(P, uvs):
    P = np.array(P, float); n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n)
    return P, np.array([n] * 4), np.array(uvs, float), np.array([[0, 1, 2], [0, 2, 3]])
def plane(fr, cam, P, uv, T, light, fog, ao=1.):
    P, N, U, I = quad(P, uv)
    if np.dot(N[0], cam.e - P.mean(0)) < 0: N = -N
    fr.mesh(cam, P, N, U, I, T, np.full(4, ao), np.zeros(4, int), light, fog=fog)

def facade(seed, kind='brick', lit=.15, size=1024):
    r = np.random.RandomState(seed); base = Image.open(f'{SURF}/{kind}_c.webp').convert('RGB').resize((size // 2, size // 2))
    im = Image.new('RGB', (size, size)); [im.paste(base, (x, y)) for x in (0, size // 2) for y in (0, size // 2)]
    d = ImageDraw.Draw(im); cw, ch = size // 6, size // 5
    for cx in range(6):
        for cy in range(5):
            x0, y0 = cx * cw + cw // 5, cy * ch + ch // 4; x1, y1 = x0 + cw * 3 // 5, y0 + ch // 2
            d.rectangle([x0 - 6, y0 - 6, x1 + 6, y1 + 10], fill=(70, 66, 60))
            on = r.rand() < lit
            d.rectangle([x0, y0, x1, y1], fill=(250, 190, 110) if on else (int(12 + r.rand() * 10), 14, 18))
            d.line([((x0 + x1) // 2, y0), ((x0 + x1) // 2, y1)], fill=(60, 56, 50), width=4)
    return (np.asarray(im, np.float32) / 255) ** 2.2
SKY = {'dusk': ((.95, .55, .32), (.25, .2, .3), (1.0, .62, .38)), 'grey': ((.62, .64, .66), (.32, .35, .4), (.58, .6, .62)), 'night': ((.06, .08, .14), (.01, .015, .03), (.07, .09, .14))}
LIGHTS = {'dusk': R.L(key=(-.5, .35, .6), keyc=(4.2, 2.6, 1.6), fill=(.6, .4, -.5), fillc=(.25, .3, .45), rimc=(.9, .55, .35), amb=(.28, .26, .32)),
          'grey': R.L(key=(.3, .9, .2), keyc=(2.2, 2.25, 2.3), fill=(-.6, .3, -.5), fillc=(.35, .38, .42), rimc=(.4, .42, .46), amb=(.4, .42, .46)),
          'night': R.L(key=(.4, .7, -.3), keyc=(1.6, 1.3, 1.0), fill=(-.6, .3, .5), fillc=(.10, .14, .26), rimc=(.3, .45, .8), amb=(.1, .12, .2))}
def sky(W, H, mood):
    top, bot, glow = SKY[mood]; y = np.linspace(0, 1, H)[:, None, None]; c = np.array(top) * (1 - y) + np.array(bot) * y
    c = np.broadcast_to(c, (H, W, 3)).copy() * 0 + (np.array(top)[None, None] * (1 - y) * 0 + 0)
    hz = np.linspace(0, 1, H)[:, None]; g = np.array(glow); t = np.array(bot)
    sk = np.array(top)[None, None] * (hz[..., None]) + t[None, None] * (1 - hz[..., None]) * .0
    sk = np.array(top)[None, None] * (.35 + .65 * hz[..., None]) ** 1.2
    return np.broadcast_to(sk, (H, W, 3)).copy() ** 2.2 * 1.0
def street(fr, cam, mood, far=90, wide=7.2, seed=1):
    L = LIGHTS[mood]; fogc = np.array(SKY[mood][2]) ** 2.2 * (.9 if mood != 'night' else 1.); fog = (fogc, 1 / 55 if mood != 'night' else 1 / 40)
    asph = tex('asphalt', 512); conc = tex('concrete', 512); fa = facade(seed, 'brick', .35 if mood == 'night' else .1); fb = facade(seed + 1, 'brickr', .35 if mood == 'night' else .1)
    for z0 in range(-12, far, 6):
        z1 = z0 + 6
        plane(fr, cam, [(-wide, 0, z0), (wide, 0, z0), (wide, 0, z1), (-wide, 0, z1)], [(0, z0 / 3.2), (2 * wide / 3.2, z0 / 3.2), (2 * wide / 3.2, z1 / 3.2), (0, z1 / 3.2)], asph * (.55 if mood != 'night' else .4), L, fog)
        for s in (-1, 1):
            plane(fr, cam, [(s * wide, .14, z0), (s * (wide + 3), .14, z0), (s * (wide + 3), .14, z1), (s * wide, .14, z1)], [(0, z0 / 2.6), (3 / 2.6, z0 / 2.6), (3 / 2.6, z1 / 2.6), (0, z1 / 2.6)], conc * .8, L, fog)
            plane(fr, cam, [(s * (wide + 3), 0, z0), (s * (wide + 3), 18, z0), (s * (wide + 3), 18, z1), (s * (wide + 3), 0, z1)], [(z0 / 18, 1), (z0 / 18, 0), (z1 / 18, 0), (z1 / 18, 1)], fa if s > 0 else fb, L, fog, ao=.8)
        for x in (-1.2, 1.2):  # lane dashes
            if (z0 // 6) % 2 == 0: plane(fr, cam, [(x - .06, .005, z0), (x + .06, .005, z0), (x + .06, .005, z0 + 3), (x - .06, .005, z0 + 3)], [(0, 0)] * 4, np.full((2, 2, 3), .55), L, fog)
        for x in (-3.52, 3.52):
            plane(fr, cam, [(x - .06, .005, z0), (x + .06, .005, z0), (x + .06, .005, z1), (x - .06, .005, z1)], [(0, 0)] * 4, np.full((2, 2, 3), .5 if x > 0 else 0) + (np.array([.45, .27, .02]) if x < 0 else 0), L, fog)
    return L, fog
def blob(fr, cam, x, z, r=.45):
    # soft contact shadow under each toy
    ang = np.linspace(0, 2 * np.pi, 24); P = np.c_[x + np.cos(ang) * r, np.full(24, .01), z + np.sin(ang) * r * .8]; X = cam.proj(P)
    im = Image.new('L', (fr.W, fr.H), 0); ImageDraw.Draw(im).polygon([tuple(p[:2]) for p in X], fill=150); a = np.asarray(im.filter(ImageFilter.GaussianBlur(6)), np.float32) / 255
    fr.c *= (1 - .6 * a[..., None])
def horde(fr, cam, L, fog, spots, pose='zrun', lod_far=9):
    for i, (k, x, z, ph) in enumerate(spots):
        blob(fr, cam, x, z, .4)
    for i, (k, x, z, ph) in enumerate(sorted(spots, key=lambda s: -s[2])):
        p = R.POSES[pose](ph); R.draw_char(fr, cam, M[k], p, yaw=0, at=(x, 0, z), light=L, tint=ztint(int(k[1:]) + i), fog=fog, lod=1 if z - cam.e[2] > lod_far else 0, sc=1.38 if k == 'z2' else 1.)
def bloom(img, k=.5):
    a = np.asarray(img, np.float32) / 255; b = np.clip(a - .7, 0, 1); bb = np.asarray(Image.fromarray((b * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12)), np.float32) / 255
    return Image.fromarray((np.clip(a + bb * k, 0, 1) * 255).astype(np.uint8))
def vignette(img, k=.35):
    a = np.asarray(img, np.float32) / 255; H, W = a.shape[:2]; y, x = np.mgrid[0:H, 0:W]; r = ((x / W - .5) ** 2 + (y / H - .5) ** 2) * 2
    return Image.fromarray((a * (1 - k * r[..., None]) * 255).clip(0, 255).astype(np.uint8))
ZS = ['z0', 'z1', 'z3', 'z4', 'z5', 'z6', 'z7']
def chase(W, H, mood='dusk', runner='mara', camz=-5.2, camy=1.25, camx=1.4, look=(0, 1.15, 6), n=9, seed=3, fov=40, brute=True, ss=1):
    rs = np.random.RandomState(seed); W2, H2 = W * ss, H * ss
    fr = R.Frame(W2, H2, sky(W2, H2, mood)); cam = R.Cam((camx, camy, camz), look, fov, W2, H2); L, fog = street(fr, cam, mood, seed=seed)
    spots = [(ZS[i % len(ZS)], rs.uniform(-3.3, 3.3), 2.6 + i * 1.1 + rs.rand(), rs.rand()) for i in range(n)]
    if brute: spots.append(('z2', -1.2, 3.4, .3))
    horde(fr, cam, L, fog, spots)
    blob(fr, cam, 0, 0, .45); R.draw_char(fr, cam, M[runner], R.POSES['run'](.15), yaw=0, at=(0, 0, 0), light=L, fog=fog)
    im = fr.image(1.0)
    if ss > 1: im = im.resize((W, H), Image.LANCZOS)
    return vignette(bloom(im, .45 if mood != 'grey' else .2))
def gameview(W, H, mood='grey', seed=5, ss=1, ao=True, rim=True):
    # the view while playing: behind the runner, the dead coming at you down the road
    rs = np.random.RandomState(seed); W2, H2 = W * ss, H * ss
    fr = R.Frame(W2, H2, sky(W2, H2, mood)); cam = R.Cam((0, 2.5, 4.6), (0, 1.0, -14), 50, W2, H2)
    # the street runs toward -z here: draw it there too
    L, fog = street_back(fr, cam, mood, seed)
    spots = [(ZS[i % len(ZS)], rs.uniform(-3.2, 3.2), -9 - i * 2.4 - rs.rand() * 2, rs.rand()) for i in range(6)]
    for k, x, z, ph in spots: blob(fr, cam, x, z, .4)
    for i, (k, x, z, ph) in enumerate(sorted(spots, key=lambda s: s[2])):
        R.draw_char(fr, cam, M[k], R.POSES['reach'](ph), yaw=math.pi, at=(x, 0, z), light=L, tint=ztint(i + 2), fog=fog, lod=1 if abs(z) > 14 else 0)
    blob(fr, cam, 0, 0, .45); R.draw_char(fr, cam, M['mara'], R.POSES['run'](.6), yaw=math.pi, at=(0, 0, 0), light=L, fog=fog)
    im = fr.image(1.05)
    if ss > 1: im = im.resize((W, H), Image.LANCZOS)
    return im
def street_back(fr, cam, mood, seed):
    L = LIGHTS[mood]; fogc = np.array(SKY[mood][2]) ** 2.2; fog = (fogc, 1 / 50)
    asph = tex('asphalt', 512); conc = tex('concrete', 512); fa = facade(seed + 4, 'brickw', .1); fb = facade(seed + 5, 'brick', .1)
    for z1 in range(6, -70, -6):
        z0 = z1 - 6
        plane(fr, cam, [(-7.2, 0, z0), (7.2, 0, z0), (7.2, 0, z1), (-7.2, 0, z1)], [(0, z0 / 3.2), (4.5, z0 / 3.2), (4.5, z1 / 3.2), (0, z1 / 3.2)], asph * .55, L, fog)
        for s in (-1, 1):
            plane(fr, cam, [(s * 7.2, .14, z0), (s * 10.2, .14, z0), (s * 10.2, .14, z1), (s * 7.2, .14, z1)], [(0, z0 / 2.6), (1.15, z0 / 2.6), (1.15, z1 / 2.6), (0, z1 / 2.6)], conc * .8, L, fog)
            plane(fr, cam, [(s * 10.2, 0, z0), (s * 10.2, 16, z0), (s * 10.2, 16, z1), (s * 10.2, 0, z1)], [(z0 / 16, 1), (z0 / 16, 0), (z1 / 16, 0), (z1 / 16, 1)], fa if s > 0 else fb, L, fog, ao=.8)
        if (z1 // 6) % 2 == 0:
            for x in (-1.2, 1.2): plane(fr, cam, [(x - .06, .005, z0), (x + .06, .005, z0), (x + .06, .005, z0 + 3), (x - .06, .005, z0 + 3)], [(0, 0)] * 4, np.full((2, 2, 3), .55), L, fog)
    return L, fog
def sign(img, title='Dead Mile', sub='BETA', pos=(40, 40), scale=1.):
    d = ImageDraw.Draw(img); f = font(int(86 * scale)); fs = font(int(30 * scale))
    tw = d.textlength(title, font=f); pad = int(22 * scale); x, y = pos; w = tw + pad * 2; h = int(108 * scale)
    d.rectangle([x, y, x + w, y + h], fill=(0, 105, 74)); d.rectangle([x + 7 * scale, y + 7 * scale, x + w - 7 * scale, y + h - 7 * scale], outline=(253, 254, 251), width=int(5 * scale))
    d.text((x + pad, y + h / 2 + 4 * scale), title, font=f, fill=(253, 254, 251), anchor='lm')
    bw = d.textlength(sub, font=fs) + 22 * scale; d.rectangle([x + w - bw, y + h + 8 * scale, x + w, y + h + 50 * scale], fill=(255, 205, 28)); d.text((x + w - bw / 2, y + h + 30 * scale), sub, font=fs, fill=(16, 17, 15), anchor='mm')
    return img
def credit(img, scale=1.):
    d = ImageDraw.Draw(img); f = font(int(20 * scale)); d.text((img.width - 16 * scale, img.height - 14 * scale), 'Produced by Jack Orville Rose Jr', font=f, fill=(253, 254, 251), anchor='rs', stroke_width=2, stroke_fill=(0, 0, 0))
    return img
def portrait(k, W=256, H=320):
    fr = R.Frame(W, H, np.array([.0, .2, .12]) ** 2.2 * .8 + 0); y = np.linspace(0, 1, H)[:, None, None]; fr.c = np.broadcast_to((np.array([0, .41, .29]) * (1.1 - .6 * y)) ** 2.2, (H, W, 3)).copy()
    cam = R.Cam((.7, 1.55, -2.5), (0, 1.32, 0), 26, W, H); R.draw_char(fr, cam, M[k], 'stand', yaw=-.25, at=(0, 0, 0), light=R.L(key=(.5, .7, -.6), keyc=(2.4, 2.2, 2.0), fill=(-.6, .3, -.4)))
    return fr.image(.8)
if __name__ == '__main__':
    what = sys.argv[4].split(',') if len(sys.argv) > 4 else ['portraits', 'shots', 'cover', 'q']
    if 'portraits' in what:
        for k in ['mara', 'dex', 'ines', 'walt']: portrait(k).save(f'{OUT}/run_{k}.jpg', quality=88); print('portrait', k, flush=True)
    if 'q' in what:
        # the graphics choice previews: one view, drawn the way each level draws it
        base = gameview(1280, 720, 'grey', ss=1)
        def lowres(im, w): return im.resize((w, w * 9 // 16), Image.BILINEAR).resize((640, 360), Image.NEAREST if w < 400 else Image.BILINEAR)
        q = lowres(base, 320); q = Image.fromarray((np.asarray(q, np.float32) * .92 + 8).clip(0, 255).astype(np.uint8)); q.save(f'{OUT}/q_quick.jpg', quality=85)
        lowres(base, 480).save(f'{OUT}/q_medium.jpg', quality=85)
        bloom(base.resize((960, 540), Image.LANCZOS), .25).resize((640, 360), Image.LANCZOS).save(f'{OUT}/q_high.jpg', quality=88)
        u = bloom(base, .35); u = u.filter(ImageFilter.UnsharpMask(2, 60, 2)); u.resize((640, 360), Image.LANCZOS).save(f'{OUT}/q_ultra.jpg', quality=92)
        a = np.asarray(lowres(base, 480), np.float32); b = np.asarray(u.resize((640, 360), Image.LANCZOS), np.float32); yy, xx = np.mgrid[0:360, 0:640]; m = (xx + yy * 1.2 > 520)[..., None]
        Image.fromarray(np.where(m, b, a).astype(np.uint8)).save(f'{OUT}/q_auto.jpg', quality=88)
        base.save('/tmp/gameview.png'); print('q done', flush=True)
    if 'shots' in what:
        chase(1280, 720, 'dusk', 'mara', seed=3).save(f'{OUT}/shot1.jpg', quality=88); print('shot1', flush=True)
        gameview(1280, 720, 'grey', seed=8).save(f'{OUT}/shot2.jpg', quality=88); print('shot2', flush=True)
        chase(1280, 720, 'night', 'walt', camx=-1.6, camy=1.1, camz=-4.6, seed=11, n=11).save(f'{OUT}/shot3.jpg', quality=88); print('shot3', flush=True)
        # the four runners
        fr = R.Frame(1280, 720, sky(1280, 720, 'grey')); cam = R.Cam((0, 1.2, -5.6), (0, 1.0, 0), 34, 1280, 720); L, fog = street(fr, cam, 'grey', seed=2)
        for i, k in enumerate(['mara', 'dex', 'ines', 'walt']): blob(fr, cam, (i - 1.5) * 1.15, 0, .4)
        for i, k in enumerate(['mara', 'dex', 'ines', 'walt']): R.draw_char(fr, cam, M[k], 'stand', yaw=0, at=(-(i - 1.5) * 1.15, 0, 0), light=L, fog=fog)
        vignette(fr.image(1.05)).save(f'{OUT}/shot4.jpg', quality=88); print('shot4', flush=True)
        # the eight kinds of dead
        fr = R.Frame(1280, 720, sky(1280, 720, 'dusk')); cam = R.Cam((0, 1.3, -7.4), (0, 1.0, 0), 38, 1280, 720); L, fog = street(fr, cam, 'dusk', seed=4)
        ks = ['z0', 'z1', 'z3', 'z2', 'z4', 'z5', 'z6', 'z7']
        for i, k in enumerate(ks): blob(fr, cam, -(i - 3.5) * .95, (i % 2) * .6, .4)
        for i, k in enumerate(sorted(ks, key=lambda k: -(ks.index(k) % 2))):
            j = ks.index(k); R.draw_char(fr, cam, M[k], R.POSES['reach'](j / 8), yaw=0, at=(-(j - 3.5) * .95, 0, (j % 2) * .6), light=L, tint=ztint(j), fog=fog, sc=1.3 if k == 'z2' else 1)
        vignette(bloom(fr.image(1.05), .35)).save(f'{OUT}/shot5.jpg', quality=88); print('shot5', flush=True)
        chase(1280, 720, 'grey', 'dex', camx=-.9, camy=.9, camz=-3.4, look=(0, 1.2, 4), seed=21, n=12, fov=46).save(f'{OUT}/shot6.jpg', quality=88); print('shot6', flush=True)
    if 'cover' in what:
        c = chase(600, 900, 'dusk', 'mara', camx=.6, camy=1.0, camz=-4.4, look=(0, 1.35, 5), seed=31, n=10, fov=48)
        sign(c, 'Dead Mile', 'BETA', (30, 40), .78); credit(c, .8); c.save(f'{OUT}/cover.jpg', quality=88); print('cover', flush=True)
        hero = chase(1920, 880, 'dusk', 'mara', camx=2.4, camy=1.3, camz=-5.4, look=(-.6, 1.2, 6), seed=33, n=14, fov=42)
        sign(hero, 'Dead Mile', 'BETA', (70, 70), 1.1); credit(hero, 1.2); hero.save(f'{OUT}/hero.jpg', quality=86); print('hero', flush=True)
        ic = portrait('mara', 512, 640).crop((0, 30, 512, 542)); d = ImageDraw.Draw(ic); d.rectangle([0, 0, 511, 511], outline=(253, 254, 251), width=14); d.rectangle([14, 14, 497, 497], outline=(0, 105, 74), width=10)
        ic.save(f'{OUT}/icon.png'); print('icon', flush=True)
