"""Reader for PMX character files -> plain numpy data (Blender axes: z up, facing -y, metres)."""
import struct, numpy as np
class R:
    def __init__(s, p): s.b = open(p, "rb").read(); s.i = 0
    def u(s, f): r = struct.unpack_from("<" + f, s.b, s.i); s.i += struct.calcsize("<" + f); return r if len(r) > 1 else r[0]
    def t(s): n = s.u("i"); r = s.b[s.i:s.i + n].decode(s.enc, "replace"); s.i += n; return r
    def ix(s, n, un=False): return s.u({1: "B" if un else "b", 2: "H" if un else "h", 4: "i"}[n])
def load(p, scale=.08):
    r = R(p); assert r.b[:4] == b"PMX "; r.i = 4; r.u("f"); n = r.u("B"); g = [r.u("B") for _ in range(n)]; r.enc = ("utf-16-le", "utf-8")[g[0]]; au, vi, ti, mi, bi, moi, ri = g[1:8]; M = {"name": r.t()}; r.t(); r.t(); r.t()
    N = r.u("i"); P = np.zeros((N, 3)); Nm = np.zeros((N, 3)); UV = np.zeros((N, 2)); W = []
    for k in range(N):
        d = r.u("8f"); P[k] = d[:3]; Nm[k] = d[3:6]; UV[k] = d[6:]; r.i += 16 * au; t = r.u("B")
        if t == 0: W.append(((r.ix(bi), 1.),))
        elif t in (1, 3):
            a, b = r.ix(bi), r.ix(bi); w = r.u("f"); W.append(((a, w), (b, 1 - w)))
            if t == 3: r.i += 36
        else: b = [r.ix(bi) for _ in range(4)]; w = r.u("4f"); W.append(tuple(zip(b, w)))
        r.i += 4
    ax = lambda a: np.stack([a[..., 0], a[..., 2], a[..., 1]], -1); M.update(v=ax(P) * scale, n=ax(Nm), uv=UV, w=W)
    c = r.u("i"); dt = {1: "u1", 2: "<u2", 4: "<i4"}[vi]; M["f"] = np.frombuffer(r.b, dt, c, r.i).reshape(-1, 3).astype(int); r.i += c * vi; M["tex"] = [r.t() for _ in range(r.u("i"))]; M["mat"] = []; o = 0
    for _ in range(r.u("i")):
        nm = r.t(); en = r.t(); dif = r.u("4f"); r.i += 28; fl = r.u("B"); r.i += 20; tx = r.ix(ti); r.ix(ti); r.i += 1; sh = r.u("B"); r.u("B") if sh else r.ix(ti); r.t(); c = r.u("i") // 3; M["mat"].append(dict(name=nm, en=en, col=dif, flag=fl, tex=tx, f=(o, o + c))); o += c
    M["bone"] = []
    for _ in range(r.u("i")):
        nm = r.t(); en = r.t(); p = r.u("3f"); pa = r.ix(bi); r.i += 4; fl = r.u("H"); tail = r.ix(bi) if fl & 1 else r.u("3f")
        if fl & 0x300: r.ix(bi); r.i += 4
        if fl & 0x400: r.i += 12
        if fl & 0x800: r.i += 24
        if fl & 0x2000: r.i += 4
        if fl & 0x20:
            r.ix(bi); r.i += 8
            for _ in range(r.u("i")):
                r.ix(bi)
                if r.u("B"): r.i += 24
        M["bone"].append(dict(name=nm, en=en, p=ax(np.array(p)) * scale, par=pa, tail=tail if fl & 1 else ax(np.array(tail)) * scale))
    M["morph"] = {}
    for _ in range(r.u("i")):
        nm = r.t(); en = r.t(); r.u("B"); t = r.u("B"); c = r.u("i"); I, D = [], []
        for _ in range(c):
            if t == 1: I.append(r.ix(vi, True)); D.append(r.u("3f"))
            elif t in (0, 9): r.ix(moi); r.i += 4
            elif t == 2: r.ix(bi); r.i += 28
            elif 3 <= t <= 7: r.ix(vi, True); r.i += 16
            elif t == 8: r.ix(mi); r.i += 113
            else: r.ix(ri); r.i += 25
        if t == 1 and c: M["morph"][nm] = (np.array(I), ax(np.array(D)) * scale, en)
    return M
