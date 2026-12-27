# Dead Mile Beta: plush cast builder. Produced by Jack Orville Rose Jr
# Builds every runner and every kind of dead as a stuffed toy, on the exact skeleton of the
# original person (same joints, same height), and writes the game's own people/<id>.bin format.
# Only numpy and Pillow are needed. Usage: python3 plush.py <original people dir> <out dir> [ids]
import json, struct, sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from readbin import read

BN = ['hips','spine','chest','neck','head','uaR','faR','haR','uaL','faL','haL','thR','shR','ftR','thL','shL','ftL']
BI = {n: i for i, n in enumerate(BN)}
BP = [-1,0,1,2,3,2,5,6,2,8,9,0,11,12,0,14,15]
AD = np.array([.643, -.766, 0.])

def C(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) / 255 for i in (0, 2, 4)])

def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- value noise
class Noise:
    def __init__(s, seed):
        s.r = np.random.RandomState(seed)
    def fbm(s, h, w, octs=((8, 1), (16, .5), (32, .25), (64, .12))):
        out = np.zeros((h, w), np.float32)
        for n, a in octs:
            g = s.r.rand(n + 1, n + 1).astype(np.float32)
            im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
            out += a * np.asarray(im, np.float32) / 255
        out -= out.min(); out /= max(out.max(), 1e-6); return out

# ---------------------------------------------------------------- parts
class Part:
    """A stuffed piece: an ellipsoid grid (nu around, nv from pole to pole)."""
    def __init__(s, name, zone, col, **k):
        s.name = name; s.zone = zone; s.col = C(col) if isinstance(col, str) else np.array(col)
        s.k = k
def ellip(c, ax, r1, r2, half, nu, nv, taper=0., bulge=0., flat=0., side=None, seam=0.):
    """Points of an ellipsoid. c centre, ax unit axis, half its half-length, r1/r2 the two radii."""
    ax = ax / np.linalg.norm(ax)
    if side is None:
        side = np.array([1., 0, 0]) if abs(ax[0]) < .9 else np.array([0, 0, 1.])
    e1 = side - ax * side.dot(ax); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    th = np.linspace(0, np.pi, nv)[:, None]; ph = (np.linspace(0, 2 * np.pi, nu)[None, :] + seam)
    ct, st = np.cos(th), np.sin(th)
    sq = np.sign(st) * np.abs(st) ** (1 - flat)          # a little boxier when flat>0
    rr = 1 + taper * ct + bulge * st ** 4
    P = (c[None, None] + ax[None, None] * (half * ct)[..., None] +
         e1[None, None] * (r1 * sq * rr * np.cos(ph))[..., None] + e2[None, None] * (r2 * sq * rr * np.sin(ph))[..., None])
    t = (1 - ct) / 2  # 0 at the +axis pole, 1 at the other
    u = np.broadcast_to(np.linspace(0, 1, nu)[None, :], (nv, nu)); v = np.broadcast_to(np.linspace(0, 1, nv)[:, None], (nv, nu))
    return P, np.broadcast_to(t, (nv, nu)), u, v

def grid_tris(nv, nu, off):
    I = []
    for i in range(nv - 1):
        for j in range(nu - 1):
            a = off + i * nu + j; b = a + 1; c = a + nu; d = c + 1
            I += [a, c, b, b, c, d]
    return np.array(I, np.int64)

def normals(P, F):
    n = np.zeros_like(P); f = P[F]
    fn = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0])
    for k in range(3): np.add.at(n, F[:, k], fn)
    l = np.linalg.norm(n, axis=1, keepdims=True); return n / np.maximum(l, 1e-9)

# ---------------------------------------------------------------- the cast
FOX = dict(sp='fox', fur='#c8641e', fur2='#f3e6d2', fur3='#2a1a12', ear='tri', ears=(.085, .13), muzzle=(.075, .06, .085), tail='bushy', nose='#1c1412')
CAST = {
 'mara': dict(FOX, top='#31475c', bot='#24272e', shoe='#d9d4c8', gear='pack', pack='#e2591d', trim='#14171b', seed=8, eyes='#1a1410'),
 'dex':  dict(sp='bear', fur='#7a5132', fur2='#c79b6d', fur3='#3a2516', ear='round', ears=(.06, .06), muzzle=(.085, .065, .07), tail='nub', nose='#17110d',
              top='#a98348', bot='#9c7a42', shoe='#17181a', gear='tank', pack='#c4201a', trim='#dfe04a', coat=1, bulk=1.12, seed=11, eyes='#120d0a'),
 'ines': dict(sp='rabbit', fur='#d9d0c4', fur2='#f6f0e8', fur3='#e7a8a6', ear='long', ears=(.05, .22), muzzle=(.06, .05, .055), tail='puff', nose='#d17a7e',
              top='#e4e8e5', bot='#1f3352', shoe='#22262c', gear='bag', pack='#c81f26', trim='#c9e832', vest=1, seed=23, eyes='#2a1a14'),
 'walt': dict(sp='raccoon', fur='#7e7b78', fur2='#d8d4cf', fur3='#1f1d1c', ear='tri', ears=(.07, .085), muzzle=(.07, .055, .075), tail='ringed', nose='#141212', mask=1,
              top='#e0621a', bot='#dc5f19', shoe='#dcd8ce', gear=None, trim='#ffffff', number='D-4417', jump=1, seed=31, eyes='#141110'),
 # the dead: faded felt, patches and loose seams. The game tints fur and clothes for variety
 'z0': dict(sp='cat', fur='#9a948a', fur2='#c9c4ba', fur3='#5d5850', ear='tri', ears=(.07, .1), muzzle=(.06, .045, .05), tail='long', nose='#6f5a5a', top='#c7c2b8', bot='#5b6a86', shoe='#d0ccc2', zed=1, seed=41, eyes='#c8d2a0'),
 'z1': dict(sp='mouse', fur='#a7a29b', fur2='#d9d2ca', fur3='#c99a9a', ear='biground', ears=(.1, .1), muzzle=(.065, .05, .07), tail='string', nose='#b88686', top='#c9c3bb', bot='#55678a', shoe='#cfcac2', zed=1, seed=42, eyes='#cbd59e'),
 'z2': dict(sp='bulldog', fur='#a39a8c', fur2='#d2cabe', fur3='#6b6258', ear='fold', ears=(.06, .05), muzzle=(.1, .08, .07), tail='nub', nose='#2a2422', top='#bfb9ae', bot='#8f8a80', shoe=None, vest=1, trim='#c9d23a', bulk=1.32, zed=1, seed=43, eyes='#cdd79f', brute=1),
 'z3': dict(sp='goat', fur='#b7b2a8', fur2='#ddd8cf', fur3='#7d776c', ear='side', ears=(.045, .09), muzzle=(.07, .055, .08), horns=1, beard=1, tail='nub', nose='#5c5550', top='#b0aca4', bot='#a6a29a', shoe=None, suit=1, zed=1, seed=44, eyes='#d0d9a1'),
 'z4': dict(sp='sheep', fur='#c4beb2', fur2='#e2ddd3', fur3='#6b665e', ear='side', ears=(.045, .07), muzzle=(.06, .05, .06), wool=1, tail='puff', nose='#4f4944', top='#bdb8af', bot='#aca79e', shoe='#c9c4bb', suit=1, zed=1, seed=45, eyes='#cbd59c'),
 'z5': dict(sp='poodle', fur='#8f877c', fur2='#bdb6ab', fur3='#4f4943', ear='floppy', ears=(.05, .12), muzzle=(.075, .05, .08), pom=1, tail='pom', nose='#2c2624', top='#c2bdb4', bot='#56688a', shoe='#cdc8bf', zed=1, seed=46, eyes='#c9d49c'),
 'z6': dict(sp='badger', fur='#8c8780', fur2='#dedad3', fur3='#2c2a28', ear='round', ears=(.04, .035), muzzle=(.07, .05, .08), stripe=1, tail='nub', nose='#1f1d1c', top='#c4bfb6', bot='#5a6b88', shoe='#c8c3ba', zed=1, seed=47, eyes='#ccd69e'),
 'z7': dict(sp='monkey', fur='#7d6c5c', fur2='#d6c2a8', fur3='#4a3d31', ear='monkey', ears=(.05, .05), muzzle=(.075, .06, .06), tail='curl', nose='#4a3a30', top='#c6c1b7', bot='#55678a', shoe='#cfcac1', zed=1, seed=48, eyes='#cad59e'),
}

class Builder:
    def __init__(s, cid, J, hi):
        s.id = cid; s.c = CAST[cid]; s.J = [np.array(j, float) for j in J]; s.hi = hi
        s.parts = []  # list of dicts with P (nv,nu,3), t, u, v, W (nv,nu,17), zone, paint info
    def jnt(s, n): return s.J[BI[n]]
    def add(s, name, zone, col, P, u, v, W, **paint):
        s.parts.append(dict(name=name, zone=zone, col=C(col) if isinstance(col, str) else col, P=P, u=u, v=v, W=W, paint=paint))
    def wseg(s, t, b, parent=None, child=None, k0=.35, k1=.8):
        """Weights for a piece along bone b: parent near the start, child near the end."""
        nv, nu = t.shape; W = np.zeros((nv, nu, 17))
        wp = .5 * ss(k0, 0, t) if parent is not None else 0 * t
        wc = .5 * ss(k1, 1.02, t) if child is not None else 0 * t
        W[..., b] = 1 - wp - wc
        if parent is not None: W[..., parent] += wp
        if child is not None: W[..., child] += wc
        return W
    def limb(s, name, zone, col, a, b, r, bone, parent, child, nu, nv, taper=0., ext=(.0, .0), side=None, bulge=.0, flat=.5, **paint):
        d = b - a; L = np.linalg.norm(d); ax = -d / L  # +axis pole at the start a
        half = L / 2 + (ext[0] + ext[1]) / 2; c = (a + b) / 2 + (-ax) * (ext[1] - ext[0]) / 2
        P, t, u, v = ellip(c, ax, r[0], r[1], half, nu, nv, taper=taper, bulge=bulge, side=side, flat=flat)
        # weights from where the point sits along the real bone
        tt = np.clip(((P - a) @ (d / L)) / L, 0, 1)
        W = s.wseg(tt, bone, parent, child)
        s.add(name, zone, col, P, u, v, W, **paint)

    def build(s):
        c = s.c; J = s.jnt; hi = s.hi; bulk = c.get('bulk', 1.)
        NU = 28 if hi else 20; NV = 18 if hi else 13
        fur, fur2, fur3 = c['fur'], c['fur2'], c['fur3']
        zed = c.get('zed', 0)
        top = c['top']; bot = c['bot']
        # ---- torso: belly down to the hips, chest up to the neck
        hip, ch, nk = J('hips'), J('chest'), J('neck')
        lo = hip + np.array([0, -.08, .005]); up = nk + np.array([0, -.03, .01])
        cen = (lo + up) / 2; half = np.linalg.norm(up - lo) / 2 + .02
        P, t, u, v = ellip(cen, up - lo, .18 * bulk, .15 * bulk * (1.08 if c.get('brute') else 1), half, NU + 4, NV + 4, taper=-.16, bulge=.04,
                           side=np.array([1., 0, 0]), seam=0., flat=.35)
        y = P[..., 1]
        W = np.zeros(P.shape[:2] + (17,))
        a0 = ss(hip[1] + .02, J('spine')[1] + .08, y); a1 = ss(J('spine')[1] + .05, ch[1] + .05, y); a2 = ss(ch[1] + .18, nk[1], y)
        W[..., 0] = 1 - a0; W[..., 1] = a0 * (1 - a1); W[..., 2] = a1 * (1 - a2 * .5); W[..., 3] = a1 * a2 * .5
        # legs pull the very bottom of the hips
        for side_, th in ((1, 'thR'), (-1, 'thL')):
            m = ss(hip[1] - .02, hip[1] - .10, y) * ss(-.01, .07, side_ * P[..., 0])
            W[..., BI[th]] += m * .45; W[..., 0] -= m * .45
        split = (hip[1] + .06)  # trousers below, top above
        s.add('torso', 1, top, P, u, v, W, kind='cloth', lower=split, lowcol=C(bot), seam=1, coat=c.get('coat'), vest=c.get('vest'), suit=c.get('suit'),
              trim=c.get('trim'), number=c.get('number'))
        # ---- head: a big stuffed ball, the classic plush proportion
        hd = J('head'); hc = hd + np.array([0, .07, -.02]); hr = .182 * (1.06 if c.get('brute') else 1)
        P, t, u, v = ellip(hc, np.array([0, 1., 0]), hr * 1.04, hr * .95, hr * .92, NU + 8, NV + 8, side=np.array([1., 0, 0]), seam=0., bulge=.06, flat=.1)
        # flatten the face a little and swell the cheeks
        P[..., 2] += .012 * ss(-.0, -.2, P[..., 2] - hc[2])
        W = np.zeros(P.shape[:2] + (17,)); k = ss(hc[1] - .05, hc[1] - .14, P[..., 1]) * .4
        W[..., 4] = 1 - k; W[..., 3] = k
        s.add('head', 0, fur, P, u, v, W, kind='fur', face=1, mask=c.get('mask'), stripe=c.get('stripe'), wool=c.get('wool'), centre=hc, r=hr)
        # neck stub so the head never floats
        P, t, u, v = ellip((nk + hd) / 2 + np.array([0, .02, -.01]), hd - nk, .095 * bulk, .088 * bulk, .1, NU // 2 + 4, 8, side=np.array([1., 0, 0]), flat=.5)
        W = s.wseg(ss(nk[1], hd[1], P[..., 1]), 3, 2, 4, k0=.4, k1=.6); s.add('neck', 0, fur, P, u, v, W, kind='fur')
        # muzzle
        mz = c['muzzle']; mc = hc + np.array([0, -.05, -hr * .84])
        P, t, u, v = ellip(mc, np.array([0, 0, -1.]), mz[0], mz[1], mz[2] * .55, NU // 2 + 6, 10, side=np.array([1., 0, 0]), seam=np.pi * 1.5, taper=-.12)
        W = np.zeros(P.shape[:2] + (17,)); W[..., 4] = 1; s.add('muzzle', 0, fur2, P, u, v, W, kind='fur', mouth=1, zed=zed)
        # nose
        nz = mc + np.array([0, mz[1] * .45, -mz[2] * .5])
        P, t, u, v = ellip(nz, np.array([0, 0, -1.]), .026 * (1.3 if c['sp'] in ('bulldog', 'bear') else 1), .019, .016, 12, 7, side=np.array([1., 0, 0]))
        W = np.zeros(P.shape[:2] + (17,)); W[..., 4] = 1; s.add('nose', 4, c['nose'], P, u, v, W, kind='gloss')
        # button eyes, mismatched on the dead
        for sd in (1, -1):
            er = .03 if not zed else (.034 if sd > 0 else .024)
            ec = hc + np.array([sd * .07, .03, -hr * .87])
            n = ec - hc; n /= np.linalg.norm(n)
            P, t, u, v = ellip(ec + n * .004, -n, er, er, .009, 16, 7, side=np.array([0, 1., 0]), flat=.5)
            W = np.zeros(P.shape[:2] + (17,)); W[..., 4] = 1
            s.add('eye%d' % sd, 8, c['eyes'], P, u, v, W, kind='button', zed=zed)
        s.ears(hc, hr)
        if c.get('horns'):
            for sd in (1, -1):
                a = hc + np.array([sd * .07, hr * .75, .02]); b = a + np.array([sd * .05, .07, .07])
                s.limb('horn', 4, '#d9cfb8', a, b, (.025, .025), 4, None, None, 10, 8, taper=.6, kind='horn')
        if c.get('beard'):
            P, t, u, v = ellip(mc + np.array([0, -.07, .01]), np.array([0, -1., -.2]), .03, .02, .045, 10, 8, side=np.array([1., 0, 0]), taper=.5)
            W = np.zeros(P.shape[:2] + (17,)); W[..., 4] = 1; s.add('beard', 4, fur2, P, u, v, W, kind='fur')
        if c.get('wool') or c.get('pom'):
            r = np.random.RandomState(c['seed'])
            for i in range(9 if hi else 6):
                a = r.rand() * 2 * np.pi; e = .35 + r.rand() * .5
                d = np.array([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e) * .9 + .15]); d /= np.linalg.norm(d)
                rr = .05 + r.rand() * .02
                P, t, u, v = ellip(hc + d * hr * .92, d, rr, rr, rr * .8, 12, 8)
                W = np.zeros(P.shape[:2] + (17,)); W[..., 4] = 1; s.add('tuft', 4, fur2 if c.get('wool') else fur, P, u, v, W, kind='fur')
        # ---- arms: sleeves on the upper arm, fur paws below
        for sd, ua, fa, ha in ((1, 'uaR', 'faR', 'haR'), (-1, 'uaL', 'faL', 'haL')):
            a, b, w = J(ua), J(fa), J(ha); sl = np.array([0, 0, 1.])
            s.limb('upper' + ua, 1, top, a + (b - a) * -.08, b, (.074 * bulk, .07 * bulk), BI[ua], 2, BI[fa], NU - 6, NV - 4, taper=.06, ext=(.05, .04),
                   side=sl, kind='cloth', seam=1, coat=c.get('coat'))
            s.limb('fore' + ua, 1 if c.get('coat') or c.get('suit') else 0, top if c.get('coat') or c.get('suit') else fur, b, w, (.066 * bulk, .062 * bulk), BI[fa], BI[ua], BI[ha],
                   NU - 8, NV - 5, taper=.05, ext=(.04, .04), side=sl, kind='cloth' if c.get('coat') or c.get('suit') else 'fur', seam=1)
            # cuff ring at the elbow or wrist
            if c.get('coat') or c.get('suit'):
                cc = w + (b - w) * .1
                s.limb('cuff' + ua, 1, top, cc + (b - w) * .06, cc - (b - w) * .06, (.064 * bulk, .061 * bulk), BI[fa], None, BI[ha], 16, 6, kind='cloth', trim=c.get('trim'))
            hd_ = w + AD * np.array([sd, 1, 1]) * .07
            P, t, u, v = ellip(hd_, AD * np.array([sd, 1, 1]), .062 * bulk, .054 * bulk, .07, NU - 10, 10, side=np.array([0, 0, 1.]), bulge=.08, flat=.2)
            W = np.zeros(P.shape[:2] + (17,)); k = ss(.0, -.05, (P - w) @ (AD * np.array([sd, 1, 1]))) * .5
            W[..., BI[ha]] = 1 - k; W[..., BI[fa]] = k
            s.add('paw' + ua, 0, fur, P, u, v, W, kind='fur', pads=1, padc=C(fur3) if c['sp'] != 'rabbit' else C('#e7c0bd'))
        # ---- legs: trousers, then feet (shoes, or bare paws on the barefoot dead)
        for sd, th, sh, ft in ((1, 'thR', 'shR', 'ftR'), (-1, 'thL', 'shL', 'ftL')):
            a, b, w = J(th), J(sh), J(ft)
            s.limb('thigh' + th, 2, bot, a + np.array([0, .05, 0]), b, (.1 * bulk, .095 * bulk), BI[th], 0, BI[sh], NU - 6, NV - 4, taper=.08, ext=(.05, .05), side=np.array([1., 0, 0]), kind='cloth', seam=1)
            s.limb('shin' + th, 2, bot, b, w + np.array([0, .03, 0]), (.085 * bulk, .082 * bulk), BI[sh], BI[th], BI[ft], NU - 8, NV - 5, taper=-.04, ext=(.05, .02), side=np.array([1., 0, 0]), kind='cloth', seam=1, hem=1)
            shoe = c.get('shoe'); fc = w + np.array([0, -.025, -.06])
            P, t, u, v = ellip(fc, np.array([0, 0, -1.]), .082 * bulk ** .5, .065, .145, NU - 8, 12, side=np.array([1., 0, 0]), seam=0., taper=.12, flat=.35)
            P[..., 1] = np.maximum(P[..., 1], .004)  # flat sole on the ground
            W = np.zeros(P.shape[:2] + (17,)); k = ss(w[1] - .02, w[1] + .07, P[..., 1]) * .5
            W[..., BI[ft]] = 1 - k; W[..., BI[sh]] = k
            if shoe: s.add('shoe' + th, 3, shoe, P, u, v, W, kind='shoe', trim=c.get('trim'))
            else: s.add('foot' + th, 0, fur, P, u, v, W, kind='fur', pads=1, padc=C(fur3))
        s.tail()
        s.gear()

    def ears(s, hc, hr):
        c = s.c; e = c['ear']; ew, eh = c['ears']; zed = c.get('zed', 0)
        NU = 16 if s.hi else 12
        for sd in (1, -1):
            droop = zed and sd < 0  # the dead have one ear that has lost its stuffing
            if e in ('tri', 'round', 'biground', 'long', 'monkey'):
                if e == 'monkey':
                    base = hc + np.array([sd * hr * .98, .0, .01]); d = np.array([sd, .15, .1])
                else:
                    base = hc + np.array([sd * hr * .55, hr * .78, .01]); d = np.array([sd * (.35 if e != 'long' else .15), 1, .08])
                if droop: d = np.array([sd * 1., -.25, .2])
                d /= np.linalg.norm(d); L = eh if e in ('tri', 'long') else ew * 1.1
                P, t, u, v = ellip(base + d * L * .55, d, ew, ew * .35, L * .6, NU, 10, side=np.array([0, 0, 1.]), taper=-.55 if e == 'tri' else (-.1 if e == 'long' else .0), flat=.2)
            elif e in ('fold', 'floppy', 'side'):
                base = hc + np.array([sd * hr * .9, hr * .35 if e != 'floppy' else hr * .55, .01]); d = np.array([sd * .6, -.8 if e != 'side' else -.15, .1])
                d /= np.linalg.norm(d); L = eh
                P, t, u, v = ellip(base + d * L * .55, d, ew, ew * .35, L * .6, NU, 10, side=np.array([0, 0, 1.]), taper=.15, flat=.2)
            W = np.zeros(P.shape[:2] + (17,)); W[..., 4] = 1
            s.add('ear', 0, c['fur'], P, u, v, W, kind='fur', inner=C(c['fur3'] if e in ('tri',) and c['sp'] == 'fox' else c['fur2']) if e != 'fold' else None, tip=C(c['fur3']) if c['sp'] == 'fox' else None)

    def tail(s):
        c = s.c; J = s.jnt; tl = c.get('tail'); hip = J('hips'); base = hip + np.array([0, -.04, .14 * c.get('bulk', 1)])
        NU = 16 if s.hi else 12
        if tl == 'bushy':
            segs = [(base, base + np.array([0, -.05, .14]), .06), (base + np.array([0, -.05, .14]), base + np.array([0, -.2, .3]), .085)]
        elif tl == 'ringed':
            segs = [(base, base + np.array([0, -.06, .12]), .05), (base + np.array([0, -.06, .12]), base + np.array([0, -.22, .25]), .06)]
        elif tl in ('long', 'string', 'curl'):
            r = .03 if tl != 'string' else .014
            segs = [(base, base + np.array([.0, -.08, .14]), r), (base + np.array([0, -.08, .14]), base + np.array([.03, -.28, .22]), r * .85)]
            if tl == 'curl': segs.append((base + np.array([.03, -.28, .22]), base + np.array([.05, -.2, .34]), r * .8))
        elif tl in ('puff', 'pom'):
            segs = [(base + np.array([0, .02, .0]), base + np.array([0, .0, .06]), .055 if tl == 'puff' else .05)]
        else:
            segs = [(base, base + np.array([0, -.02, .05]), .04)]
        for i, (a, b, r) in enumerate(segs):
            d = b - a; L = np.linalg.norm(d)
            P, t, u, v = ellip((a + b) / 2, d, r, r, L / 2 + r * .6, NU, 10, side=np.array([1., 0, 0]), taper=-.1)
            W = np.zeros(P.shape[:2] + (17,)); W[..., 0] = 1
            s.add('tail', 0, c['fur'], P, u, v, W, kind='fur', rings=C(c['fur3']) if tl == 'ringed' else None,
                  tip=C(c['fur2']) if tl == 'bushy' and i == len(segs) - 1 else None)

    def gear(s):
        c = s.c; J = s.jnt; g = c.get('gear'); ch = J('chest'); back = np.array([0, 0, 1.])
        NU = 20 if s.hi else 14
        def blob(name, cen, ax, r1, r2, half, col, flat=.35, kind='cloth', **p):
            P, t, u, v = ellip(cen, ax, r1, r2, half, NU, 12, side=np.array([1., 0, 0]), flat=flat)
            W = np.zeros(P.shape[:2] + (17,)); W[..., 2] = .75; W[..., 1] = .25
            s.add(name, 5, col, P, u, v, W, kind=kind, **p)
        if g == 'pack':
            blob('pack', ch + np.array([0, .1, .17]), np.array([0, 1., 0]), .15, .085, .17, c['pack'], seam=1, trim=c.get('trim'))
            blob('flap', ch + np.array([0, .24, .19]), np.array([0, 1., .2]), .14, .06, .05, c['pack'], seam=1)
        elif g == 'tank':
            blob('tank', ch + np.array([0, .08, .2]), np.array([0, 1., 0]), .085, .085, .22, c['pack'], flat=0, kind='gloss')
            blob('frame', ch + np.array([0, .08, .15]), np.array([0, 1., 0]), .14, .03, .2, '#2a2b2e', flat=.6)
        elif g == 'bag':
            P, t, u, v = ellip(J('hips') + np.array([.2, .08, .02]), np.array([0, 0, 1.]), .1, .08, .11, NU, 12, side=np.array([1., 0, 0]), flat=.45)
            W = np.zeros(P.shape[:2] + (17,)); W[..., 0] = .6; W[..., 1] = .4
            s.add('bag', 5, c['pack'], P, u, v, W, kind='cloth', cross=1)

# ---------------------------------------------------------------- texture painting
def paint_part(img, nrm, rgh, rect, p, c, noise, S):
    x0, y0, w, h = rect; name = p['name']; pt = p['paint']; kind = pt.get('kind', 'fur'); base = p['col'].copy()
    uu, vv = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h))
    fb = noise.fbm(h, w); fine = noise.fbm(h, w, ((32, 1), (64, .7), (128, .5)))
    col = np.ones((h, w, 3)) * base; ht = np.zeros((h, w)); ro = np.full((h, w), .88)
    zed = c.get('zed', 0)
    if kind == 'fur':
        strand = noise.fbm(h, w, ((4, .3), (96, 1), (192, .8)))
        col *= (.86 + .22 * fb[..., None]) * (.9 + .14 * strand[..., None])
        ht += .35 * strand + .2 * fine; ro[:] = .92
    elif kind in ('cloth', 'shoe'):
        # woven: two thread directions
        sx = (np.sin(uu * w * .9) * .5 + .5); sy = (np.sin(vv * h * .9) * .5 + .5)
        weave = (sx * sy) ** .5
        col *= (.88 + .16 * fb[..., None]) * (.94 + .08 * weave[..., None])
        ht += .25 * weave + .15 * fine; ro[:] = .84
    elif kind == 'gloss':
        col *= .92 + .12 * fb[..., None]; ro[:] = .32; ht += .05 * fine
    elif kind == 'button':
        r = np.hypot(uu - .5, vv - .5)
        col *= (.7 + .3 * fb[..., None]); ro[:] = .22
    elif kind == 'horn':
        col *= (.75 + .35 * np.sin(vv * 40)[..., None] * .5 + .25 * fb[..., None]); ro[:] = .5
    # where each texel sits on the toy: resample the piece's own grid
    G = p['P']; Pt = np.dstack([np.asarray(Image.fromarray(G[..., k].astype(np.float32), 'F').resize((w, h), Image.BILINEAR)) for k in range(3)])
    ctr = pt.get('centre', G.reshape(-1, 3).mean(0)); D = Pt - ctr; D /= np.maximum(np.linalg.norm(D, axis=2, keepdims=True), 1e-9)
    fz, fy, fx = -D[..., 2], D[..., 1], D[..., 0]  # front, up, side
    yv = Pt[..., 1]
    if name == 'torso':
        lower = pt['lower']
        m = (yv < lower)[..., None]
        col = np.where(m, pt['lowcol'] * (.88 + .16 * fb[..., None]), col)
        belt = np.abs(yv - lower) < .014
        col[belt] = col[belt] * .55; ht[belt] += .6
        # zip or button placket down the front, collar at the top
        zp = (np.abs(fx) < .035) & (fz > 0) & (yv > lower)
        col[zp] *= .7; ht[zp] += .35
        top_ = yv.max(); coll = yv > top_ - .045
        col[coll] *= .8; ht[coll] += .4
        if pt.get('coat') or pt.get('vest'):
            tr = C(pt['trim'])
            band = (np.abs(yv - (lower + .09)) < .02) | (np.abs(yv - (lower + .3)) < .02)
            col[band] = tr * (.9 + .15 * fine[band][:, None]); ro[band] = .45; ht[band] += .4
        if pt.get('vest'):
            vm = (yv > lower + .03) & (yv < lower + .36) & (np.abs(fx) > .25)
            col[vm] = col[vm] * .25 + C(pt['trim']) * .8
        if pt.get('suit'):
            lap = (fz > .3) & (yv > lower + .2) & (np.abs(fx) < (yv - lower - .2) * 1.6) & (np.abs(fx) > .04)
            col[lap] *= .7; ht[lap] += .3
            btn = (fz > .9) & (np.abs(fx) < .03) & (np.sin(yv * 60) > .7) & (yv < lower + .25)
            col[btn] = np.array([.1, .1, .1])
        if pt.get('number'):
            im = Image.new('L', (w, h), 0); dr = ImageDraw.Draw(im)
            from PIL import ImageFont
            try: f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', max(12, int(h * .09)))
            except Exception: f = ImageFont.load_default()
            # back is where fz is lowest: find its column and a height a little above the belt
            yy, xx = np.unravel_index(np.argmin(np.where(np.abs(yv - (lower + .25)) < .02, fz, 9)), fz.shape)
            dr.text((int(xx), int(yy)), pt['number'], fill=255, font=f, anchor='mm')
            al = np.asarray(im, np.float32)[..., None] / 255
            col = col * (1 - al) + np.array([.07, .07, .08]) * al
    if pt.get('face'):
        r = pt['r']
        snout = (fz > .55) & (fy < .15) & (fy > -.75)
        col[snout] = col[snout] * .35 + C(c['fur2']) * .65 * (.92 + .1 * fb[snout][:, None])
        if pt.get('mask'):
            m = (fz > .45) & (fy > .0) & (fy < .32)
            col[m] = C(c['fur3']) * (.9 + .2 * fb[m][:, None])
        if pt.get('stripe'):
            m = (np.abs(fx) < .16) & (fz > -.2) & (fy > -.2)
            col[m] = C(c['fur2']); sd_ = (np.abs(fx) > .2) & (np.abs(fx) < .5) & (fz > -.3) & (fy > -.3)
            col[sd_] = C(c['fur3'])
        if c['sp'] == 'cat':
            st = (np.sin(np.arctan2(fx, fz) * 7 + fb * 3) > .55) & (fy > .35)
            col[st] *= .65
        if c['sp'] == 'fox':  # white cheeks
            m = (fz > .2) & (fy < -.1) & (np.abs(fx) > .3)
            col[m] = C(c['fur2'])
        if c['sp'] == 'monkey':
            m = (fz > .45) & (fy < .45)
            col[m] = C(c['fur2']) * (.92 + .1 * fb[m][:, None])
    if pt.get('mouth'):
        # a stitched smile, or a stitched frown on the dead, under the nose
        curve = -.42 + (-.22 if zed else .25) * fx ** 2 * 4
        m = (np.abs(fy - curve) < .06) & (fz > .2) & (np.abs(fx) < .55)
        col[m] = np.array([.08, .06, .05]); ht[m] -= .5
        m2 = (np.abs(fx) < .04) & (fy < -.05) & (fy > -.42) & (fz > .5)
        col[m2] = np.array([.08, .06, .05]); ht[m2] -= .4
    if pt.get('inner') is not None:
        m = (fz < -.2) | (D[..., 2] < -.05) & (np.abs(fx) < .9)
        m = (Pt[..., 2] < ctr[2] - .003) & (vv > .12) & (vv < .9)
        col[m] = pt['inner'] * (.9 + .15 * fb[m][:, None])
    if pt.get('tip') is not None:
        m = yv > (yv.max() - (yv.max() - yv.min()) * .3) if name == 'ear' else vv > .62
        col[m] = pt['tip'] * (.9 + .15 * fb[m][:, None])
    if pt.get('rings') is not None:
        m = np.sin(vv * 26) > .3; col[m] = pt['rings'] * (.9 + .2 * fb[m][:, None])
    if pt.get('pads'):
        m = ((fy < -.55) & name.startswith('foot')) | ((fz < -.35) & name.startswith('paw'))
        if name.startswith('paw'): m = (D[..., 2] > .35) & (fy < .2)
        col[m] = pt['padc'] * (.85 + .2 * fb[m][:, None]); ht[m] += .3; ro[m] = .7
    if kind == 'button':
        r = np.hypot(uu - .5, (vv - .1) * 2.)
        rim = (vv < .3); col[rim] *= 1.15
        holes = np.zeros_like(uu, bool)
        for a in range(4):
            hu = .5 + .22 * np.cos(a * np.pi / 2 + .785); hv = .07 + .035 * np.sin(a * np.pi / 2 + .785)
            holes |= (np.hypot(uu - hu, (vv - hv) * 4) < .05)
        col[holes] *= .25; ht[holes] -= .8
        th = (np.abs((uu - .5)) < .015) & (vv < .14)
        col[th] = np.array([.85, .82, .74]); ht[th] += .4
    if kind == 'shoe':

        if pt.get('trim'):
            m = (np.abs(vv - .7) < .025); col[m] = C(pt['trim'])
        m = yv < yv.min() + .02; col[m] = np.array([.9, .89, .86]); ro[m] = .7
        lace = (np.abs(fx) < .25) & (fy > .5) & (fz > -.2) & (np.sin(Pt[..., 2] * 140) > .3)
        col[lace] = np.array([.92, .91, .88]); ht[lace] += .5
    if pt.get('hem'):
        m = vv < .08; col[m] *= .82; ht[m] += .3
    if pt.get('trim') and name.startswith('cuff'):
        col[:] = C(pt['trim']) * (.9 + .1 * fine[..., None]); ro[:] = .5
    if pt.get('cross'):
        m = (fx > .5) & (((np.abs(fy) < .12) & (np.abs(D[..., 2]) < .45)) | ((np.abs(D[..., 2]) < .12) & (np.abs(fy) < .45)))
        col[m] = np.array([.96, .96, .96])
    # seams: running stitches down the sides of every piece
    if pt.get('seam') or kind in ('fur', 'cloth'):
        for su in (0., .5):
            d = np.minimum(np.abs(uu - su), np.abs(uu - su - 1))
            if su == 0: d = np.minimum(d, np.abs(uu - 1))
            groove = ss(.02, .0, d); ht -= .55 * groove
            st = (d < .012) & (np.sin(vv * h * .55) > .2)
            thread = C(c['fur3']) if kind == 'fur' else base * .55
            if zed: thread = np.array([.82, .78, .66])
            col[st] = col[st] * .3 + thread * .7; ht[st] += .5
    # the dead: patches, loose stitches and torn spots with stuffing peeking out
    if zed and kind in ('fur', 'cloth') and w > 24:
        r = np.random.RandomState(abs(hash(name)) % 9999 + c['seed'])
        for i in range(2 if w > 60 else 1):
            pu, pv = r.rand(), .2 + .6 * r.rand(); pw_, ph_ = .12 + .12 * r.rand(), .1 + .12 * r.rand()
            m = (np.abs(uu - pu) < pw_) & (np.abs(vv - pv) < ph_)
            pc = np.array([.62, .58, .5]) * (.8 + .4 * r.rand(3))
            col[m] = col[m] * .25 + pc * .75 * (.9 + .15 * fine[m][:, None]); ht[m] += .25
            e = m & ((np.abs(np.abs(uu - pu) - pw_) < .015) | (np.abs(np.abs(vv - pv) - ph_) < .015)) & (np.sin((uu + vv) * w) > 0)
            col[e] = np.array([.85, .8, .68]); ht[e] += .4
        if r.rand() < .7:
            tu, tv = r.rand(), .3 + .4 * r.rand()
            dd = np.hypot((uu - tu) * 2.2, vv - tv)
            hole = dd < .05; tuft = (dd < .075) & ~hole
            col[hole] = np.array([.88, .86, .8]) * (.85 + .25 * fine[hole][:, None]); ht[hole] += .9 * fine[hole]; ro[hole] = .97
            col[tuft] *= .7; ht[tuft] -= .3
        col *= .92
    # soft fold shading on cloth
    if kind == 'cloth':
        fold = np.sin(uu * 2 * np.pi * 5 + fb * 4) * np.sin(vv * np.pi)
        col *= (1 + .05 * fold)[..., None]; ht += .15 * fold
    img[y0:y0 + h, x0:x0 + w] = np.clip(col, 0, 1)
    nrm[y0:y0 + h, x0:x0 + w] = ht
    rgh[y0:y0 + h, x0:x0 + w] = ro

def layout(parts, S, fill=.78):
    # shelf packing: each part gets a rectangle proportional to its surface size
    areas = []
    for p in parts:
        P = p['P']; du = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1).max(); dv = np.linalg.norm(np.diff(P, axis=0), axis=2).sum(0).max()
        areas.append((du, dv))
    tot = sum(a * b for a, b in areas); k = math.sqrt(S * S * fill / tot)
    rects = [None] * len(parts); order = sorted(range(len(parts)), key=lambda i: -areas[i][1])
    x = y = 2; rowh = 0
    for i in order:
        w = max(8, int(areas[i][0] * k)); h = max(8, int(areas[i][1] * k))
        if x + w + 2 > S: x = 2; y += rowh + 3; rowh = 0
        rects[i] = (x, y, w, h); x += w + 3; rowh = max(rowh, h)
    if y + rowh > S: return None
    return rects

def bake(cid, src, out):
    h, *_ = read(f'{src}/{cid}.bin'); J = h['J']; c = CAST[cid]; zed = c.get('zed', 0)
    noise = Noise(c['seed'])
    hiB = Builder(cid, J, True); hiB.build(); loB = Builder(cid, J, False); loB.build()
    S = 1024 if zed else 2048
    k = .8
    while True:
        rects = layout(hiB.parts, S, k)
        if rects: break
        k *= .95
    img = np.zeros((S, S, 3)); nh = np.zeros((S, S)); rg = np.full((S, S), .85)
    for p, r in zip(hiB.parts, rects): paint_part(img, nh, rg, r, p, c, noise, S)
    # bleed colours past the edges of each island
    used = np.zeros((S, S), bool)
    for x0, y0, w, hh in rects: used[y0:y0 + hh, x0:x0 + w] = True
    for _ in range(4):
        b = np.asarray(Image.fromarray((img * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)), np.float32) / 255
        img[~used] = b[~used]
    # normal map from the height field
    hs = nh * (2.2 if zed else 1.8)
    gx = np.zeros_like(hs); gy = np.zeros_like(hs); gx[:, 1:-1] = (hs[:, 2:] - hs[:, :-2]) / 2; gy[1:-1] = (hs[2:] - hs[:-2]) / 2
    nx, ny = -gx, gy; l = np.sqrt(nx * nx + ny * ny + 1); NR = np.dstack([nx / l * .5 + .5, ny / l * .5 + .5, rg])
    ns = S // 2
    Image.fromarray((np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)).convert('RGBA').save(f'{out}/{cid}_c.webp', quality=82, method=6)
    Image.fromarray((np.clip(NR, 0, 1) * 255 + .5).astype(np.uint8)).resize((ns, ns), Image.LANCZOS).save(f'{out}/{cid}_n.jpg', quality=88, subsampling=0)
    # ---- vertices: the far version first, then the near one (they are separate grids)
    def verts(B, rects):
        V = []; F = []; off = 0
        for p, r in zip(B.parts, rects):
            P = p['P']; nv, nu = P.shape[:2]; x0, y0, w, hh = r
            U = (x0 + .5 + p['u'] * (w - 1)) / S; Vv = (y0 + .5 + p['v'] * (hh - 1)) / S
            I = grid_tris(nv, nu, 0)
            pts = P.reshape(-1, 3); tri = I.reshape(-1, 3)
            # drop degenerate triangles at the poles
            a, b2, c2 = pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]]
            ok = np.linalg.norm(np.cross(b2 - a, c2 - a), axis=1) > 1e-10
            tri = tri[ok]; n = normals(pts, tri)
            W = p['W'].reshape(-1, 17)
            zone = np.full(len(pts), p['zone'])
            V.append(dict(P=pts, N=n, U=np.c_[U.reshape(-1), Vv.reshape(-1)], W=W, Z=zone, part=p['name']))
            F.append(tri + off); off += len(pts)
        return V, np.concatenate(F)
    Vh, Fh = verts(hiB, rects); Vl, Fl = verts(loB, rects)
    cat = lambda V, k: np.concatenate([v[k] for v in V])
    Pl, Ph = cat(Vl, 'P'), cat(Vh, 'P'); nL = len(Pl)
    A = {k: np.concatenate([cat(Vl, k), cat(Vh, k)]) for k in ('P', 'N', 'U', 'W', 'Z')}
    i1 = Fl; i0 = Fh + nL
    # ambient occlusion: how close each point is to another piece, and how much it faces down
    allP = A['P']; pid = np.concatenate([np.full(len(v['P']), i) for i, v in enumerate(Vl)] + [np.full(len(v['P']), 1000 + i) for i, v in enumerate(Vh)])
    hiMask = pid >= 1000; HP = allP[hiMask]; HP32 = HP.astype(np.float32); Hid = pid[hiMask]
    ao = np.ones(len(allP))
    for s0 in range(0, len(allP), 1500):
        q = allP[s0:s0 + 1500].astype(np.float32); qi = pid[s0:s0 + 1500] % 1000
        d = np.sqrt(((q[:, None] - HP32[None]) ** 2).sum(2))
        same = (qi[:, None] == (Hid % 1000)[None])
        d[same] = 9
        m = d.min(1)
        ao[s0:s0 + 1500] = .35 + .65 * ss(.0, .07, m)
    ao *= .75 + .25 * ss(-1, .4, A['N'][:, 1])
    # weights: four biggest
    W = A['W']; o = np.argsort(-W, axis=1)[:, :4]; ww = np.take_along_axis(W, o, 1); ww = np.maximum(ww, 0); ww /= np.maximum(ww.sum(1, keepdims=True), 1e-9)
    tint = (1, .45) if zed else (0, 0)
    if cid == 'z2': tint = (.6, .3)
    if cid in ('z3',): tint = (.25, .25)
    zo = np.stack([A['Z'], np.clip(ao, 0, 1) * 255, np.where(A['Z'] == 1, tint[0], np.where(A['Z'] == 2, tint[1], 0)) * 255, 0 * ao], 1).round().astype(np.uint8)
    nv = len(allP); assert nv < 65536, nv
    pos = np.round((allP - [0, 1, 0]) / 1.3 * 32767).astype('<i2'); assert np.abs((allP - [0, 1, 0]) / 1.3).max() < 1
    nr = np.round(np.clip(A['N'], -1, 1) * 127).astype(np.int8); uv = np.round(np.clip(A['U'], 0, 1) * 65535).astype('<u2')
    sk = o.astype(np.uint8); sw = np.round(ww * 255).astype(int); sw[:, 0] += 255 - sw.sum(1)
    hd = json.dumps({'v': nv, 'v1': nL, 'i0': len(i0.ravel()), 'i1': len(i1.ravel()), 'J': J, 'plush': CAST[cid]['sp']}).encode(); hd += b' ' * ((4 - len(hd) % 4) % 4)
    pad = lambda x: x + b'\0' * ((4 - len(x) % 4) % 4)
    open(f'{out}/{cid}.bin', 'wb').write(struct.pack('<I', len(hd)) + hd + np.c_[pos, np.zeros(len(pos), '<i2')].astype('<i2').tobytes() + pad(np.c_[nr, np.zeros(len(nr), np.int8)].tobytes()) + pad(uv.tobytes()) + sk.tobytes() + sw.astype(np.uint8).tobytes() + zo.tobytes() + pad(i0.ravel().astype('<u2').tobytes()) + pad(i1.ravel().astype('<u2').tobytes()))
    print(cid, CAST[cid]['sp'], 'verts', nv, nL, 'tris', len(i0) // 3 if i0.ndim == 1 else len(i0), 'KB', [os.path.getsize(f'{out}/{cid}{e}') // 1024 for e in ('.bin', '_c.webp', '_n.jpg')], flush=True)
    return hiB

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    for k in (sys.argv[3].split(',') if len(sys.argv) > 3 else CAST): bake(k, src, out)
