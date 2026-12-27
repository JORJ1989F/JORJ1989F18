# Software renderer for the plush cast (no graphics card here). Produced by Jack Orville Rose Jr
import numpy as np, math, sys, os
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from readbin import read

AD = (.643, -.766)
BP = [-1,0,1,2,3,2,5,6,2,8,9,0,11,12,0,14,15]
PK = dict(hy=0, rr=1, sp=4, ch=7, nk=10, hd=13, uR=16, fR=19, uL=22, fL=25, tR=28, sR=30, ftR=31, tL=32, sL=34, ftL=35)
sin, cos, TAU = math.sin, math.cos, math.pi * 2
def mk(**o):
    p = np.zeros(36)
    for k, v in o.items():
        if isinstance(v, (int, float)): p[PK[k]] = v
        else:
            for i, x in enumerate(v): p[PK[k] + i] = x
    return p
def arm(s, th, el, out=.13, inn=-.26): return [[s * out, -cos(th), -sin(th)], [s * inn, -cos(th + el), -sin(th + el)]]
def leg(f, a, b, kn, ph=0):
    t = b + a * sin(f); k = -(.28 + kn * max(0, cos(f - .35 + ph)) ** 1.3 + .25 * max(0, -sin(f))); return t, k
def P_run(t):
    f = t * TAU; a, b = leg(f, .86, .3, 1.75); c, d = leg(f + math.pi, .86, .3, 1.75); R1 = arm(1, -.15 - .95 * sin(f), 1.55 - .25 * sin(f)); L1 = arm(-1, -.15 + .95 * sin(f), 1.55 + .25 * sin(f))
    return mk(hy=-.045 + .05 * cos(2 * f + .9), rr=[-.13, .16 * sin(f), .03 * sin(f)], sp=[-.08, -.12 * sin(f), -.03 * sin(f)], ch=[-.06, -.24 * sin(f), 0], nk=[.08, .1 * sin(f), 0], hd=[.1, .1 * sin(f), 0],
              uR=R1[0], fR=R1[1], uL=L1[0], fL=L1[1], tR=[a, .02], sR=b, ftR=-.15 + .35 * cos(f), tL=[c, -.02], sL=d, ftL=-.15 - .35 * cos(f))
def P_zrun(t):
    f = t * TAU; a, b = leg(f, .72, .32, 1.1); c, d = leg(f + math.pi, .8, .24, 1.3); w = sin(f); v = sin(f * 2 + 1)
    return mk(hy=-.09 + .045 * cos(2 * f + .9), rr=[-.3, .12 * w, .07 * w], sp=[-.2, -.1 * w, .05], ch=[-.12, -.2 * w, -.06], nk=[.25, .1 * w, .12], hd=[.32, .12 * v, .22], uR=[.2, -.12 + .16 * w, -1], fR=[-.05, .12 + .2 * v, -1], uL=[-.24, -.3 - .2 * w, -1], fL=[.05, .05 - .22 * v, -1], tR=[a, .05], sR=b, ftR=-.1, tL=[c, -.05], sL=d, ftL=-.1)
def P_reach(t):
    f = t * TAU; w = sin(f); v = sin(f * 2 + .7)
    return mk(hy=-.06, rr=[-.12, .06 * w, .05 * w], sp=[-.15, .05 * w, .04], ch=[-.12, .12 * v, 0], nk=[.1, 0, .1], hd=[.22, .15 * w, .15], uR=[.18, .05 + .14 * v, -1], fR=[-.02, .28 + .2 * w, -1], uL=[-.18, .12 - .16 * w, -1], fL=[.02, .34 - .2 * v, -1], tR=[.28 + .05 * w, .06], sR=-.35, ftR=.05, tL=[-.18, -.06], sL=-.25, ftL=.1)
def P_rest(t):
    return mk(uR=[.643, -.766, 0], fR=[.643, -.766, 0], uL=[-.643, -.766, 0], fL=[-.643, -.766, 0])
def P_stand(t):
    return mk(rr=[0, 0, 0], uR=[.25, -1, .05], fR=[.15, -1, -.25], uL=[-.25, -1, .05], fL=[-.15, -1, -.25], tR=[.02, .03], sR=-.04, tL=[-.02, -.03], sL=-.04)
POSES = dict(run=P_run, zrun=P_zrun, reach=P_reach, rest=P_rest, stand=P_stand)

def eul(x, y, z):  # three.js order YXZ: R = Ry Rx Rz
    cx, sx, cy, sy, cz, sz = cos(x), sin(x), cos(y), sin(y), cos(z), sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Ry @ Rx @ Rz
def fuv(a, b):
    a = np.asarray(a, float) / np.linalg.norm(a); b = np.asarray(b, float) / np.linalg.norm(b); v = np.cross(a, b); c = a.dot(b)
    if c < -.99999: return -np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
def solve(p, J):
    J = np.asarray(J); hs = J[0][1] / .95; R = [np.eye(3) for _ in range(17)]
    for i, k in ((0, 1), (1, 4), (2, 7), (3, 10), (4, 13)): R[i] = eul(p[k], p[k + 1], p[k + 2])
    bR = np.array([AD[0], AD[1], 0]); bR /= np.linalg.norm(bR); bL = np.array([-AD[0], AD[1], 0]); bL /= np.linalg.norm(bL)
    for u, k, b in ((5, 16, bR), (8, 22, bL)):
        R[u] = fuv(b, p[k:k + 3]); Ra = fuv(b, p[k + 3:k + 6]); R[u + 1] = R[u].T @ Ra; R[u + 2] = np.eye(3)
    for t, k in ((11, 28), (14, 32)):
        R[t] = eul(p[k], 0, p[k + 1]); R[t + 1] = eul(p[k + 2], 0, 0); R[t + 2] = eul(p[k + 3], 0, 0)
    W = []
    for i in range(17):
        M = np.eye(4); M[:3, :3] = R[i]
        if BP[i] < 0: M[:3, 3] = [J[i][0], J[i][1] + p[0] * hs, J[i][2]]; W.append(M)
        else: M[:3, 3] = J[i] - J[BP[i]]; W.append(W[BP[i]] @ M)
    S = []
    for i in range(17):
        T = np.eye(4); T[:3, 3] = -J[i]; S.append(W[i] @ T)
    return np.array(S)

def load(fn, tex_dir=None):
    h, pos, nr, uv, sk, wt, zo, i0, i1 = read(fn)
    base = fn[:-4]; col = np.asarray(Image.open(base + '_c.webp').convert('RGB'), np.float32) / 255
    nrm = np.asarray(Image.open(base + '_n.jpg').convert('RGB'), np.float32) / 255
    return dict(h=h, pos=pos, nr=nr, uv=uv, sk=sk, wt=wt, zo=zo, I=i0.reshape(-1, 3).astype(int), I1=i1.reshape(-1, 3).astype(int), col=col, nrm=nrm)

def skin(M, pose, yaw=0., at=(0, 0, 0), sc=1.):
    S = solve(POSES[pose](0.0) if isinstance(pose, str) else pose, M['h']['J'])
    P = np.c_[M['pos'], np.ones(len(M['pos']))]; out = np.zeros((len(P), 3)); nout = np.zeros((len(P), 3))
    for k in range(4):
        m = S[M['sk'][:, k]]; w = M['wt'][:, k:k + 1]
        out += w * np.einsum('nij,nj->ni', m[:, :3, :], P); nout += w * np.einsum('nij,nj->ni', m[:, :3, :3], M['nr'])
    c, s = cos(yaw), sin(yaw); Ry = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    out = out @ Ry.T * sc + np.array(at); nout = nout @ Ry.T; nout /= np.maximum(np.linalg.norm(nout, axis=1, keepdims=True), 1e-9)
    return out, nout

class Cam:
    def __init__(s, eye, look, fov, W, H):
        s.e = np.array(eye, float); f = np.array(look, float) - s.e; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f)
        s.R = np.array([r, u, -f]); s.f = 1 / math.tan(math.radians(fov) / 2); s.W = W; s.H = H
    def proj(s, P):
        v = (P - s.e) @ s.R.T; z = -v[:, 2]; x = v[:, 0] * s.f / z * (s.H / 2) + s.W / 2; y = -v[:, 1] * s.f / z * (s.H / 2) + s.H / 2
        return np.c_[x, y, z]

class Frame:
    def __init__(s, W, H, bg):
        s.W, s.H = W, H; s.c = bg.copy() if isinstance(bg, np.ndarray) and bg.ndim == 3 else np.ones((H, W, 3)) * np.array(bg); s.z = np.full((H, W), np.inf)
    def mesh(s, cam, P, N, UV, tri, tex, ao, zone, light, tint=None, fog=None):
        X = cam.proj(P); TH, TW = tex.shape[:2]
        key, keyc, fill, fillc, rimc, amb = light
        for t in tri:
            a, b, c = X[t]
            if min(a[2], b[2], c[2]) < .05: continue
            x0 = int(max(0, math.floor(min(a[0], b[0], c[0])))); x1 = int(min(s.W - 1, math.ceil(max(a[0], b[0], c[0]))))
            y0 = int(max(0, math.floor(min(a[1], b[1], c[1])))); y1 = int(min(s.H - 1, math.ceil(max(a[1], b[1], c[1]))))
            if x1 < x0 or y1 < y0: continue
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-9: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
            l0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / d; l1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d; l2 = 1 - l0 - l1
            m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
            if not m.any(): continue
            iz = l0 / a[2] + l1 / b[2] + l2 / c[2]; z = 1 / iz
            zb = s.z[y0:y1 + 1, x0:x1 + 1]; m &= z < zb
            if not m.any(): continue
            w0 = (l0 / a[2] * z)[m]; w1 = (l1 / b[2] * z)[m]; w2 = (l2 / c[2] * z)[m]
            uv = UV[t[0]] * w0[:, None] + UV[t[1]] * w1[:, None] + UV[t[2]] * w2[:, None]
            tx = np.floor(uv[:, 0] * TW).astype(int) % TW; ty = np.floor(uv[:, 1] * TH).astype(int) % TH
            alb = tex[ty, tx]
            if tint is not None:
                zz = zone[t[0]]; alb = alb * tint.get(int(zz), 1)
            n = N[t[0]] * w0[:, None] + N[t[1]] * w1[:, None] + N[t[2]] * w2[:, None]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            pw = P[t[0]] * w0[:, None] + P[t[1]] * w1[:, None] + P[t[2]] * w2[:, None]
            v = cam.e - pw; v /= np.linalg.norm(v, axis=1, keepdims=True)
            o = ao[t[0]] * w0 + ao[t[1]] * w1 + ao[t[2]] * w2
            ndl = np.clip(n @ key, 0, 1); wrap = np.clip((n @ key + .35) / 1.35, 0, 1)
            nf = np.clip(n @ fill, 0, 1); rim = np.clip(1 - np.sum(n * v, 1), 0, 1) ** 3
            lit = alb * (keyc * (.25 * wrap + .75 * ndl)[:, None] + fillc * nf[:, None] + amb * o[:, None]) + rimc * (rim * o)[:, None]
            if fog is not None:
                fc, fd = fog; f = 1 - np.exp(-(z[m] * fd) ** 1.3); lit = lit * (1 - f[:, None]) + fc * f[:, None]
            reg = s.c[y0:y1 + 1, x0:x1 + 1]; reg[m] = lit; zb[m] = z[m]
    def image(s, exposure=1.0):
        x = s.c * exposure; a, b, c, d, e = 2.51, .03, 2.43, .59, .14
        x = np.clip(x * (a * x + b) / (x * (c * x + d) + e), 0, 1); return Image.fromarray((x ** (1 / 2.2) * 255).astype(np.uint8))

def draw_char(fr, cam, M, pose='stand', yaw=0., at=(0, 0, 0), light=None, tint=None, fog=None, lod=0, sc=1.):
    P, N = skin(M, pose, yaw, at, sc); ao = M['zo'][:, 1] / 255.
    tex = M['col'] ** 2.2
    fr.mesh(cam, P, N, M['uv'], M['I'] if lod == 0 else M['I1'], tex, ao, M['zo'][:, 0], light, tint=tint, fog=fog)

def L(key=(.4, .8, .45), keyc=(3.2, 2.9, 2.6), fill=(-.6, .3, .5), fillc=(.35, .42, .55), rimc=(.5, .55, .7), amb=(.28, .3, .36)):
    k = np.array(key, float); k /= np.linalg.norm(k); f = np.array(fill, float); f /= np.linalg.norm(f)
    return (k, np.array(keyc), f, np.array(fillc), np.array(rimc), np.array(amb))

if __name__ == '__main__':
    d = sys.argv[1]; ids = sys.argv[2].split(','); out = sys.argv[3]; W = 360 * len(ids); H = 560
    fr = Frame(W, H, np.array([.08, .08, .09]))
    for i, cid in enumerate(ids):
        M = load(f'{d}/{cid}.bin'); x = (i - (len(ids) - 1) / 2) * .95
        cam = Cam((0, 1.05, -6.2), (0, .95, 0), 22, W, H)
        draw_char(fr, cam, M, sys.argv[4] if len(sys.argv) > 4 else 'stand', yaw=float(sys.argv[5]) if len(sys.argv) > 5 else 0., at=(x, 0, 0), light=L())
    fr.image().save(out)
