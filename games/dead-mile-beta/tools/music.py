# Dead Mile Beta soundtrack, composed in code. Produced by Jack Orville Rose Jr
# Every loop is rendered on a circle, so the end runs straight into the start, then written with one
# second of the loop on each side so the game can loop it exactly whatever the decoder adds.
import numpy as np, subprocess, os, sys
SR = 44100; PAD = 1.0
rng = np.random.RandomState(7)
def mtof(m): return 440 * 2 ** ((m - 69) / 12)

class Track:
    def __init__(s, bpm, bars, beats=4):
        s.bpm = bpm; s.beat = 60 / bpm; s.bars = bars; s.L = int(round(bars * beats * s.beat * SR)); s.buf = np.zeros((2, s.L)); s.bus = {}
    def bus_(s, name):
        if name not in s.bus: s.bus[name] = np.zeros((2, s.L))
        return s.bus[name]
    def add(s, t, sig, pan=0., g=1., bus='dry'):
        i0 = int(round(t * SR)) % s.L; n = len(sig); idx = (np.arange(n) + i0) % s.L
        l = np.cos((pan + 1) * np.pi / 4) * g; r = np.sin((pan + 1) * np.pi / 4) * g
        B = s.bus_(bus); np.add.at(B[0], idx, sig * l); np.add.at(B[1], idx, sig * r)
    def mix(s, rev=.25, revlen=2.2, width=1.):
        out = np.zeros((2, s.L))
        for k, b in s.bus.items(): out += b
        if 'verb' in s.bus or rev > 0:
            src = s.bus.get('verb', np.zeros((2, s.L))) + out * .35
            n = min(s.L, int(revlen * SR)); t = np.arange(n) / SR
            for ch in range(2):
                ir = np.zeros(s.L); ir[:n] = rng.randn(n) * np.exp(-t * 6.9 / revlen) * (t > .012)
                ir[:n] = lpf(ir[:n], 5500, 1)
                out[ch] += rev * np.real(np.fft.ifft(np.fft.fft(src[ch]) * np.fft.fft(ir))) * .06
        return out

def env(n, a=.005, d=.1, sus=0., rel=.05, dur=None):
    t = np.arange(n) / SR; dur = dur or n / SR
    e = np.where(t < a, t / a, sus + (1 - sus) * np.exp(-(t - a) / max(d, 1e-4)))
    e *= np.clip((dur - t) / rel, 0, 1); return e
def lp1(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); z = 0.
    # vectorised enough: use lfilter-like recursion in blocks
    from itertools import accumulate
    out = np.zeros_like(x); prev = 0.
    for i in range(0, len(x), 4096):
        seg = x[i:i + 4096]; k = np.arange(len(seg)); pw = a ** k
        acc = np.cumsum(seg * (1 - a) / np.maximum(a ** k, 1e-300)) * pw if len(seg) < 2000 else None
        if acc is None:
            res = np.empty_like(seg)
            for j in range(len(seg)): prev = prev * a + (1 - a) * seg[j]; res[j] = prev
            out[i:i + 4096] = res
        else:
            out[i:i + 4096] = acc + prev * a ** (k + 1); prev = out[i + len(seg) - 1]
    return out
def lpf(x, fc, order=2):
    # FFT low pass for single notes (they are short)
    n = len(x); X = np.fft.rfft(x, n * 2); f = np.fft.rfftfreq(n * 2, 1 / SR)
    if np.isscalar(fc): H = 1 / np.sqrt(1 + (f / fc) ** (2 * order))
    else: H = fc
    return np.fft.irfft(X * H, n * 2)[:n]
def saw(f, n, det=0.):
    t = np.arange(n) / SR; ph = (f * t) % 1; return 2 * ph - 1
def sq(f, n, pw=.5):
    t = np.arange(n) / SR; return np.where((f * t) % 1 < pw, 1., -1.)
def tri(f, n):
    t = np.arange(n) / SR; return 2 * np.abs(2 * ((f * t) % 1) - 1) - 1
def noise(n): return rng.randn(n)

# ---- instruments
def kick(g=1.):
    n = int(.42 * SR); t = np.arange(n) / SR; f = 48 + 110 * np.exp(-t * 34); ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) * np.exp(-t * 7) + .25 * noise(n) * np.exp(-t * 90)) * g
def snare(g=1.):
    n = int(.3 * SR); t = np.arange(n) / SR; nz = lpf(noise(n), 7000) * np.exp(-t * 16)
    return (.7 * nz + .5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 26)) * g
def hat(g=1., open_=False):
    n = int((.32 if open_ else .06) * SR); t = np.arange(n) / SR; x = noise(n); x = x - lpf(x, 7000)
    return x * np.exp(-t * (9 if open_ else 70)) * g
def tom(m, g=1.):
    n = int(.5 * SR); t = np.arange(n) / SR; f = mtof(m) * (1 + .5 * np.exp(-t * 20)); ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t * 7) * g
def bass(m, dur, g=1., cut=900, drive=1.5):
    n = int(dur * SR); x = saw(mtof(m), n) + .5 * sq(mtof(m) / 2, n); x = lpf(x, cut, 2); x = np.tanh(x * drive) / np.tanh(drive)
    return x * env(n, .004, dur * .7, .6, .02) * g
def pad(ms, dur, g=1., cut=1400):
    n = int(dur * SR); x = np.zeros(n)
    for m in ms:
        for d in (-.07, .0, .08): x += saw(mtof(m) * 2 ** (d / 12), n)
    x = lpf(x / (3 * len(ms)), cut, 2); t = np.arange(n) / SR
    return x * np.minimum(1, t / (dur * .3)) * np.clip((dur - t) / (dur * .35), 0, 1) * g
import functools
@functools.lru_cache(maxsize=None)
def _pluck(m, dur, bright):
    return pluck0(m, dur, 1., bright)
def pluck(m, dur, g=1., bright=.5):
    return _pluck(m, round(dur, 4), bright) * g
def pluck0(m, dur, g=1., bright=.5):
    # Karplus-Strong: a plucked string, the banjo and the guitar of the dead highway
    f = mtof(m); N = max(2, int(SR / f)); n = int(dur * SR); buf = rng.uniform(-1, 1, N); out = np.zeros(n); i = 0
    damp = .996 - (1 - bright) * .006
    for k in range(n):
        out[k] = buf[i]; j = (i + 1) % N; buf[i] = damp * .5 * (buf[i] + buf[j]); i = j
    return out * env(n, .001, dur, 0, .03) * g
def lead(m, dur, g=1., wave='sq'):
    n = int(dur * SR); f = mtof(m); t = np.arange(n) / SR; vib = 1 + .004 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / .3)
    ph = np.cumsum(f * vib) / SR; x = np.where(ph % 1 < .5, 1., -1.) if wave == 'sq' else 2 * np.abs(2 * (ph % 1) - 1) - 1
    return lpf(x, 3200, 2) * env(n, .01, dur * .5, .45, .06) * g
def power(m, dur, g=1.):
    n = int(dur * SR); x = saw(mtof(m), n) + saw(mtof(m + 7), n) * .8 + saw(mtof(m + 12), n) * .5 + saw(mtof(m) * 1.003, n) * .7
    x = np.tanh(lpf(x, 2400, 2) * 4) * .5; return x * env(n, .005, dur, .7, .05) * g
def bell(m, dur, g=1.):
    n = int(dur * SR); t = np.arange(n) / SR; f = mtof(m); x = np.sin(2 * np.pi * f * t + 2.2 * np.exp(-t * 3) * np.sin(2 * np.pi * f * 3.5 * t))
    return x * np.exp(-t * 2.5) * g

def write(name, tr, out, loop=True, rev=.25, gain=1.):
    x = tr.mix(rev=rev)
    if loop:
        p = int(PAD * SR); x = np.concatenate([x[:, -p:], x, x[:, :p]], 1)
    x = x / max(1e-6, np.abs(x).max()) * .9 * gain
    raw = f'/tmp/{name}.f32'; x.T.astype(np.float32).tofile(raw)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', raw,
                    '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', str(SR), '-c:a', 'libmp3lame', '-b:a', '80k', f'{out}/{name}.mp3'], check=True)
    os.remove(raw); print(name, round(x.shape[1] / SR, 1), 's', os.path.getsize(f'{out}/{name}.mp3') // 1024, 'KB', flush=True)

# ---- the four road themes and their danger layers. Chords are in the zone's key.
THEMES = [
 dict(name='run0', key=50, bpm=132, prog=[0, 0, -4, -2, 0, 0, 3, -2], style='rock'),       # the city: D minor synth rock
 dict(name='run1', key=52, bpm=132, prog=[0, 1, 0, -2, 0, 1, 3, -1], style='iron'),        # docks and works: E phrygian, metal clanks
 dict(name='run2', key=48, bpm=132, prog=[0, -4, -2, -5, 0, -4, 3, -2], style='neon'),     # night: C minor synthwave
 dict(name='run3', key=45, bpm=132, prog=[0, -2, -4, -5, 0, -2, 3, 2], style='folk')]      # back roads: A minor banjo
def road(th, out, bars=50):
    tr = Track(th['bpm'], bars); x = Track(th['bpm'], bars); b = tr.beat; k = th['key']; sty = th['style']
    for bar in range(bars):
        root = k + th['prog'][bar % 8]; t0 = bar * 4 * b; sec = (bar // 8) % 4  # sections change what plays
        fill = bar % 8 == 7
        for s in range(16):
            t = t0 + s * b / 4
            if sty in ('rock', 'neon', 'iron'):
                if s % 4 == 0 or (sty == 'rock' and s == 10): tr.add(t, kick(.9))
            else:
                if s in (0, 6, 8, 11): tr.add(t, kick(.8))
            if s in (4, 12): tr.add(t, snare(.55 if sty != 'iron' else .7), pan=.05)
            if sty != 'folk' and s % 2 == 1: tr.add(t, hat(.18), pan=.3)
            if sty == 'folk' and s % 4 == 2: tr.add(t, hat(.25, True), pan=.35)
            if fill and s >= 12: tr.add(t, tom(root + 12 - (s - 12) * 3, .5), pan=-.3 + .2 * (s - 12))
            # bass: driving eighths, or the folk walk
            if sty == 'folk':
                if s % 4 == 0: tr.add(t, bass(root - 12 + [0, 7, 12, 7][s // 4], b * .9, .55, 600, 1.2), pan=-.05)
            elif s % 2 == 0:
                pat = [0, 0, 12, 0, 0, 12, 10, 7] if sty != 'iron' else [0, 0, 1, 0, 0, 0, 3, 1]
                tr.add(t, bass(root - 12 + pat[s // 2], b * .45, .5, 700 + 300 * (sec % 2), 2.), pan=-.05)
            # the danger layer: power chords, fast hats and a pulse, in step with the base
            if s % 2 == 0: x.add(t, power(root - 12 + (0 if s < 8 else [0, 0, 3, 5][bar % 4]), b * .48, .35), pan=-.45 if s % 4 == 0 else .45)
            x.add(t, hat(.13), pan=-.25 + .5 * (s % 2))
            if s % 4 == 0: x.add(t, kick(.55))
        # melodic part, different per style, with rests so it breathes
        scale = [0, 2, 3, 5, 7, 8, 10] if sty != 'iron' else [0, 1, 3, 5, 7, 8, 10]
        if sty == 'rock' and sec in (1, 2, 3):
            mot = [0, 3, 5, 7, 5, 3, 2, 3] if sec != 2 else [7, 8, 7, 5, 3, 5, 7, 10]
            for i, d in enumerate(mot): tr.add(t0 + i * b / 2, lead(root + 12 + d, b * .45, .22), pan=.2, bus='verb')
        if sty == 'neon':
            arp = [0, 7, 12, 15, 12, 7, 3, 7] if bar % 2 == 0 else [0, 3, 7, 12, 10, 7, 3, 0]
            for i in range(16): tr.add(t0 + i * b / 4, lead(root + 24 + arp[i % 8], b * .22, .12, 'tri'), pan=.4 * np.sin(i), bus='verb')
            if bar % 2 == 0: tr.add(t0, pad([root + 12, root + 15, root + 19], 8 * b, .32, 1100), bus='verb')
        if sty == 'iron':
            if bar % 2 == 0: tr.add(t0 + 2 * b, bell(root + 24 + 7, 2 * b, .2), pan=-.4, bus='verb')
            tr.add(t0 + 3.5 * b, bell(root + 36, b, .1), pan=.5, bus='verb')
            if sec in (2, 3): tr.add(t0, pad([root + 12, root + 13, root + 19], 4 * b, .22, 900), bus='verb')
        if sty == 'folk':
            roll = [0, 7, 12, 7, 3, 7, 12, 15]
            for i in range(8): tr.add(t0 + i * b / 2, pluck(root + 24 + roll[i], b * 1.2, .38, .7), pan=.3, bus='verb')
            if sec in (1, 3) and bar % 2 == 0: tr.add(t0, pad([root + 12, root + 15, root + 19], 8 * b, .2, 900), bus='verb')
        if sty == 'rock' and bar % 4 == 0: tr.add(t0, pad([root + 12, root + 15, root + 19], 16 * b, .16, 1000), bus='verb')
    write(th['name'], tr, out, rev=.22); write(th['name'] + 'x', x, out, rev=.12, gain=.8)
def menu(out):
    tr = Track(84, 32); b = tr.beat; prog = [0, -4, -2, -5]
    for bar in range(32):
        root = 50 + prog[(bar // 2) % 4]; t0 = bar * 4 * b
        if bar % 2 == 0: tr.add(t0, pad([root, root + 3, root + 7, root + 10], 8 * b, .4, 900), bus='verb')
        for i, d in enumerate([12, 15, 19, 22, 19, 15]):
            if (bar + i) % 3: tr.add(t0 + i * b * .66, pluck(root + d + 12, 2 * b, .2, .4), pan=-.4 + .16 * i, bus='verb')
        tr.add(t0, kick(.25)); tr.add(t0 + 2.5 * b, tom(root - 12, .18))
        if bar % 4 == 3: tr.add(t0 + 3 * b, bell(root + 31, 3 * b, .08), pan=.5, bus='verb')
    write('m_menu', tr, out, rev=.45)
def over(out):
    tr = Track(60, 1.25); tr.add(0, kick(1.)); tr.add(0, tom(38, .9))
    for i, m in enumerate([62, 61, 60, 57]): tr.add(i * .35, power(m - 12, 1.2 if i < 3 else 2.2, .45), pan=-.2 + .13 * i)
    tr.add(0, pad([50, 53, 57], 4.5, .3, 800), bus="verb")
    x = tr.mix(rev=.3); x[:, -int(.4 * SR):] *= np.linspace(1, 0, int(.4 * SR))
    tr.bus = {'dry': x}; write('m_over', tr, out, loop=False, rev=0)
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); which = sys.argv[2].split(',') if len(sys.argv) > 2 else ['menu', 'over', 'run0', 'run1', 'run2', 'run3']
    if 'menu' in which: menu(out)
    if 'over' in which: over(out)
    for th in THEMES:
        if th['name'] in which: road(th, out)
