"""Plans a line in a second copy of the game and gives only the drags that worked there.

The first game is saved, the second one loads the save, and there the line is laid in several ways. The cheapest
way that reached its town (or its joint) comes back as a list of drags with the price they cost."""
import math
from rt3game import *

NEAR = 60000
class Planner:
    save = 'plan.gms'; loud = False; reboot = None; hs = None
    def __init__(self, twin, stations, kinds, say=lambda *x: None): self.h, self.stations, self.kinds, self.say = twin, stations, kinds, say
    def load(self, year):
        h = self.h; self.year = year
        try:
            if h.u32(WORLD): h.menu()
        except (Fault, OSError, EOFError):        # the second game has broken down: a fresh one
            if not self.reboot: raise
            self.say('      (the second game is started anew)'); self.reboot(h)
        h.write(h.u32(NEWGAME) + 0x77, struct.pack('<H', year)); h.start(self.save); h._wet = None; h.speed(0); h.drawing(False); h.advance(33, 1)
        h.book(0xd, 2e7)
    def starts(self, w, c, p, reach=12, most=8):
        P = w.pieces(); plain = {i for i, b in w.each(TRACKS, 0x226, 4).items() if b == bytes(4)}
        near = {i: q for i, q in P.items() if math.dist(q[:2], c) < reach and i in plain and all(k in plain for k in q[2] if k != -1)}
        ends = sorted((i for i, q in near.items() if min(q[2][:2]) == -1), key=lambda i: math.dist(near[i][:2], p))
        mid = sorted((i for i, q in near.items() if min(q[2][:2]) != -1 and q[2][2] == -1), key=lambda i: math.dist(near[i][:2], p))
        return ends[:4] + mid[::3][:most]
    def attempt(self, L, S, start_no, guide, worth, strip_no, tunnels, avoid=()):
        """one way of laying the line in the second game: (price, drags, station or None), or a word why not"""
        w = self.h; self.goal = None; w.TUNNELS = tunnels; pts, ends = L['points'], L['ends']
        have = [e[0] == 'station' and e[1] in S or e[0] == 'at' and any(math.dist(q[:2], e[1]) < 9 for q in w.pieces().values()) for e in ends]
        if not have[0]: pts, ends, have = pts[::-1], ends[::-1], have[::-1]
        node = lambda k: w.center(w.u32(w.get(STATIONS, S[k]) + 8)); place = lambda e: node(e[1]) if e[0] == 'station' else e[1]
        far = lambda ps: next((p for p in ps if math.dist(p, ps[0]) > 9), ps[-1])
        begin = self.starts(w, place(ends[0]), far(pts))
        if start_no >= 4:         # from anywhere on the railway round there, the nearest to the other town first
            begin = begin[:4] + [b for b in self.starts(w, place(ends[0]), pts[-1], 30, 24) if b not in begin[:4]]
        if start_no >= len(begin): return 'no such start'
        start = begin[start_no]; goal = None; town = None; tail = []
        body = [p for p in pts[1:-1] if math.dist(p, w.center(start)) > 3]
        if have[1]:
            joints = [i for i in self.starts(w, place(ends[1]), far(pts[::-1])) if i != start]
            if strip_no >= len(joints): return 'no such joint'
            goal = joints[strip_no]; self.goal = w.center(goal)[:2]; self.apart = not w.same_net(start, goal); body = [p for p in body if math.dist(p, w.center(goal)) > 3]; tail = [w.center(goal)]
        else:
            town = ends[1][1] if ends[1][0] == 'station' else min((s for s in self.stations if s['k'] not in S), key=lambda s: math.dist(s['at'], ends[1][1]))['k']
            at = self.stations[town]['at']; body = [p for p in body if math.dist(p, at) > (8, 8, 5, 12)[strip_no % 4]]; f = w.blocked(); q = body[-1] if body else w.center(start)
            r = w.corridor(at, q, half=2.3 if strip_no < 2 else 1.7, reach=4.5 if strip_no < 3 else 7, onward=L.get('onward'))
            if not r: return 'no strip'
            tail = [r[0], r[1]]
        if guide == 'coarse':
            c = [w.center(start)]
            for p in body:
                n = int(math.dist(c[-1], p) / 8.0)
                if n: a = c[-1]; c += [(a[0] + (p[0] - a[0]) * k / n, a[1] + (p[1] - a[1]) * k / n) for k in range(1, n + 1)]
            body = c[1:]
        elif guide == 'direct': body = []
        elif guide == 'gentle':
            if self.hs is None: self.hs = w.heights()
            body = (w.gentle(w.center(start), tail[0], self.hs) or [0, 0])[1:-1]
        drags = []; lay = w.lay
        def noted(s, x, y, **kw):
            r = lay(s, x, y, **kw)
            if r and math.dist(w.center(r[0]), w.center(s)) > 0.2 or r and r[0] != s: drags.append((s, x, y, r[0], w.center(r[0])))
            return r
        def again():             # after a lost piece: the game anew, and the drags so far
            old = drags[:]; drags.clear(); w.lay = lay; self.load(self.year); mine = {}
            for s, x, y, piece, end in old:
                s = mine.get(s, s); r = lay(s, x, y)
                if not r: raise Fault('a drag does not repeat')
                mine[piece] = r[0]; drags.append((s, x, y, r[0], w.center(r[0])))
            w.lay = noted; return drags[-1][3] if drags else start
        w.restore = again; w.lay = noted
        try: here, spent, off = w.lay_along(body + tail, start, goal, None, worth, avoid)
        finally: del w.lay; w.restore = None
        self.last = [d[4] for d in drags]; self.short = off
        if goal: return (spent, drags, None) if here != start and w.same_net(here, goal) and off < 2.5 else f'joint missed by {off:.1f}'
        kind = self.kinds[self.stations[town]['size']]; before = w.cash(); r = w.station_on_track(kind, *at, reach=6)
        if not r: return f'no station, {off:.1f} short'
        return spent + before - w.cash() + NEAR * r[2], drags, (town, r)
    def repeat(self, r, how, L):
        """the same drags without previews. Where one lands a little aside, that landing is what the plan says from then on"""
        h = self.h; h.TUNNELS = how[4]; mine = {}; drags = []; before = h.cash()
        for s, x, y, piece, end in r[1]:
            s = mine.get(s, s); q = h.valid(s, TRACKS) and h.lay(s, x, y)
            if not q or math.dist(h.center(q[0]), end) > 3: return None
            mine[piece] = q[0]; drags.append((s, x, y, q[0], h.center(q[0])))
        if not drags: return None
        st = r[2]; extra = 0
        if st:
            q = h.station_on_track(self.kinds[self.stations[st[0]]['size']], *self.stations[st[0]]['at'], reach=7)
            if not q: return None
            st = (st[0], q); extra = NEAR * q[2]
        elif not h.same_net(drags[-1][3], drags[0][0]) or not self.met(drags, L): return None
        return before - h.cash() + extra, drags, st
    def met(self, drags, L):          # a line between two old places: is its last piece linked on both sides?
        h = self.h; P = h.pieces(); near = [i for i, q in P.items() if math.dist(q[:2], self.goal) < 1.2]
        if self.apart: return any(h.same_net(i, drags[0][0]) for i in near if math.dist(P[i][:2], self.goal) < 0.05)
        return min(h.links(drags[-1][3])[:2]) != -1 or any(i in P[drags[-1][3]][2] for i in near)
    def plan(self, L, S, year, hint=None, tries=60):
        """the cheapest way found: (price, drags, station, how)"""
        ways = [(s, g, v, t, u) for u in (0, 1, 3) for t in (0, 1, 2, 3) for v in (26000, 60000, 100000) for g in ('dense', 'coarse', 'direct', 'gentle') for s in (0, 1, 2, 3, 4, 6, 8, 11, 14, 18) if s < 4 or g == 'direct' and t < 2]
        # plain and cheap first; tunnels go with a high price for each cell won
        ways = [c for c in ways if (c[4] > 0) == (c[2] > 26000)]
        ways.sort(key=lambda c: min(c[0], 4) * 0.55 + max(0, c[0] - 4) * 0.1 + c[3] * 0.8 + {26000: 0, 60000: 0.9, 100000: 1.6}[c[2]] + (c[4] == 1) * 0.3 + {'dense': 0, 'coarse': 0.7, 'gentle': 0.1, 'direct': 1.4}[c[1]] - (1.0 if L.get('own') and c[1] == 'gentle' else 0))
        if hint: ways.remove(hint); ways.insert(0, hint)
        best = None; why = {}; near = []; bad = {}; n = 0
        def one(how):
            nonlocal best, n
            n += 1; self.load(year); self.last, self.short = [], 999
            try: r = self.attempt(L, S, *how, avoid=bad.get(how, ()))
            except Fault as e: r = 'a piece was lost, ' + str(e)[:160]
            if not isinstance(r, str) and (not best or r[0] < best[0]):      # again without the previews, which can leave traces
                last, short = self.last, self.short; self.load(year)
                old = r[0]; r = self.repeat(r, how, L) or f'does not repeat ({old:.0f})'
                self.last, self.short = last, short
            if self.loud: self.say('     ', how, r if isinstance(r, str) else round(r[0]))
            if isinstance(r, str):
                why[r.split(' missed')[0].split(',')[0]] = r
                if self.last and len(bad.get(how, ())) < 14: near.append((self.short, how))
                if self.last: bad.setdefault(how, []).append(self.last[-1])
            elif not best or r[0] < best[0]: best = (*r, how)
        enough = lambda: best and (best[0] < L['track'] * 1.1 + (200000 if best[2] else 0) or n > 8 and best[0] < L['track'] * 1.2 + (200000 if best[2] else 0) or n > 20)
        for how in ways[:32]:
            one(how)
            if enough() or hint and how == hint and best: break
        # nothing came through: on with those that came nearest, past the places where they stuck
        dear = lambda: best and best[0] > L['track'] * 1.25 + (200000 if best[2] else 0)
        while near and n < tries and (not best or dear() and n < 40 and min(near)[0] < 4):
            near.sort(key=lambda c: c[0]); short, how = near.pop(0); one(how)
        self.say(f'   plan after {n} tries:', f'{best[0]:.0f} by {best[3]}' if best else why); return best
def carry_out(g, plan, say=lambda *x: None):
    """the same drags in the first game; True if they came out alike"""
    g.TUNNELS = plan[3][4]; mine = {}          # a piece may get another number here than it had in the plan
    for s, x, y, piece, end in plan[1]:
        s = mine.get(s, s)
        if not g.valid(s, TRACKS): say('      piece', s, 'is not there'); return False
        r = g.lay(s, x, y)
        if not r or math.dist(g.center(r[0]), end) > 0.4: say('      from', s, 'to', (round(x, 1), round(y, 1)), 'planned', end, 'came', r and g.center(r[0])); return False
        mine[piece] = r[0]
    return True
