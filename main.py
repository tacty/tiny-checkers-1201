import json, os
from urllib.request import Request, urlopen
E = os.environ["MAKEFUN_ENV_URL"]
BIG = 10**9
CAP = 8000
RANK = (0, 3, 6, 10, 15, 21, 28, 0)
VEC = ((1, 1), (-1, 1), (1, -1), (-1, -1))
def at(x, y):
    return y * 4 + x // 2 if 0 <= x < 8 and 0 <= y < 8 and (x + y) % 2 == 0 else -1
ADJ, JUMP = [], []
for k in range(32):
    r, c = k // 4, (k % 4) * 2 + (k // 4) % 2
    ADJ.append([at(c + dx, r + dy) for dx, dy in VEC])
    JUMP.append([at(c + 2 * dx, r + 2 * dy) for dx, dy in VEC])
def call(path, body):
    q = Request(E + path, data=json.dumps(body).encode(), headers={"content-type": "application/json"})
    with urlopen(q) as r: return json.load(r)
def jumps(b, i, side, route, tk, found):
    me = side.lower()
    last = 7 if me == "b" else 0
    mark = len(found)
    for d in range(4):
        m, t = ADJ[i][d], JUMP[i][d]
        if t < 0: continue
        v = b[m]
        if v == "." or v.lower() == me or b[t] != ".": continue
        b[i] = "."; b[m] = "."; b[t] = side
        route.append(t); tk.append(m)
        if side.islower() and t // 4 == last: found.append((tuple(route), tuple(tk)))
        else: jumps(b, t, side, route, tk, found)
        route.pop(); tk.pop()
        b[i] = side; b[m] = v; b[t] = "."
    if len(found) == mark and tk: found.append((tuple(route), tuple(tk)))
def moves(b, side):
    out = []
    for i in range(32):
        p = b[i]
        if p != "." and p.lower() == side: jumps(b, i, p, [i], [], out)
    if out: return out
    dirs = (0, 1) if side == "b" else (2, 3)
    for i in range(32):
        p = b[i]
        if p == "." or p.lower() != side: continue
        for d in (range(4) if p.isupper() else dirs):
            t = ADJ[i][d]
            if t >= 0 and b[t] == ".": out.append(((i, t), ()))
    out.sort(key=lambda mv: -(mv[0][1] // 4 if side == "b" else 7 - mv[0][1] // 4))
    return out
def do(b, mv):
    route, tk = mv
    nb = b[:]
    p = nb[route[0]]
    nb[route[0]] = "."
    for c in tk: nb[c] = "."
    if p == "b" and route[-1] >= 28: p = "B"
    elif p == "w" and route[-1] < 4: p = "W"
    nb[route[-1]] = p
    return nb
def score(b, side):
    s = 0
    for i in range(32):
        p = b[i]
        if p == "b": s += 100 + RANK[i // 4]
        elif p == "B": s += 315
        elif p == "w": s -= 100 + RANK[7 - i // 4]
        elif p == "W": s -= 315
    return s if side == "b" else -s
used = 0
def negamax(b, side, depth, lo, hi, q, ply):
    global used
    used += 1
    if used > CAP: raise TimeoutError
    if q >= 40: return 0
    ms = moves(b, side)
    if not ms: return -100000 + ply
    o = "w" if side == "b" else "b"
    if depth <= 0 and not ms[0][1]:
        v = score(b, side)
        return v - q // 8 if v > 0 else v
    top = -BIG
    for mv in ms:
        top = max(top, -negamax(do(b, mv), o, depth - 1, -hi, -lo, 0 if mv[1] else q + 1, ply + 1))
        lo = max(lo, top)
        if lo >= hi: break
    return top
def parse(text):
    route = [(ord(text[i + 1]) - 49) * 4 + (ord(text[i]) - 97) // 2 for i in range(0, len(text), 2)]
    tk = []
    for a, c in zip(route, route[1:]):
        if abs(a // 4 - c // 4) == 2:
            fa, ra = (a % 4) * 2 + (a // 4) % 2, a // 4
            fc, rc = (c % 4) * 2 + (c // 4) % 2, c // 4
            tk.append(at((fa + fc) // 2, (ra + rc) // 2))
    return route, tk
def pick(position, legal):
    global used
    f = position.split()
    b, side, q = list(f[0]), f[1], int(f[2])
    o = "w" if side == "b" else "b"
    best = legal[0]
    used = 0
    try:
        for depth in range(1, 40):
            cur, val = None, -BIG
            for text in legal:
                mv = parse(text)
                s = -negamax(do(b, mv), o, depth - 1, -BIG, BIG, 0 if mv[1] else q + 1, 1)
                if s > val: cur, val = text, s
            best = cur
    except TimeoutError:
        pass
    return best
while True:
    g = call("/game", {})
    if g["status"] == "done": break
    while g["status"] == "your_move":
        g = call("/move", {"game": g["game"], "move": pick(g["position"], g["legal_moves"])})
