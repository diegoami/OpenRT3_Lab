"""mirror.py: carries the orders of another program out in the running game, in a player's words, and answers each.

  mirror.py <port:display[:port:display of a second copy, where drags are tried]> start <Scenario> <seed> <save.gms>          a new game, a company, its first day saved
  mirror.py <port:display> turn <save.gms> <orders.jsonl> <answers.jsonl> <next.gms> [picture.png]
  mirror.py <port:display> loop <folder> <first turn> <turns> <the asking command>   turn after turn in one running game

The remote control calls the game's own functions. Several of them do what they are told: what a player may do is looked at
only behind the button. So every order here first makes the button's own checks (money, rights, place, date, limits), at the
game's own price, and is refused where the button would refuse."""
import sys, json, math, struct, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rt3game import *
import planner
from planner import Planner

CELL = 92.0
WHY = ('money', 'water', 'ground', 'building', 'edge', 'track', 'rights', 'not-there', 'not-yet', 'limit', 'adapter', 'other')
BOOKS = dict(express=1, freight=2, industry=3, misc_in=4, track=5, stations=6, trains=7, fuel=8, interest=9, overhead=0xa, salaries=0xb, misc=0xc, cash=0xd,
             loads=0x16, loads_express=0x18, loads_freight=0x1a, book=0x1d, miles=0x25, speed=0x26, profit=0x2b)

def bare(t): return t.replace(' ', '').lower()

class Refused(Exception):
    def __init__(self, why, said=''): super().__init__(why); self.why, self.said = why, said

class Mirror:
    STRICT = bool(os.environ.get('MIRROR_STRICT'))      # no help at all: a station stands where it was ordered or is refused, a line is dragged once, after its stations are paid
    STYLE = 'ClpbrdStation'
    def __init__(self, g, twin=None, say=lambda *x: print(*x, flush=True)): self.g, self.twin, self.say = g, twin, say; self.events = []; self.at_station = {}; self.paid = {}; self.bought = {}; self.own = f'mirror-{g.s.getpeername()[1]}'      # the names of its working saves: several games may share the folder
    # ---- what the buttons look at
    def cash(self): return self.g.flt(0x42a5d0, self.g.company(), 0, 0xd, 0x2329)          # the live value the buttons read
    def pay(self, price):
        if price > self.cash(): raise Refused('money', f'costs {price:,.0f}, there is {self.cash():,.0f}')
    def rights(self, x, y):
        g = self.g; t = g.get(g.TERRITORIES, g.region(x, y)); r = g.i32(t) if g.i32(t + 0x31) else g.i32(t + 0x35)
        if not g.has_access(r): raise Refused('rights', g.text(g.get(g.TERRITORIES, r) + 4))
    def date(self): y, m, d = self.g.date(); return dict(year=y, month=m, day=d)
    def at(self, o): x, y = self.g.cell(o); return [round(x * CELL, 1), round(y * CELL, 1)]
    def building(self, at, reach=1.5):
        """the building nearest to a place, within a cell and a half"""
        g = self.g; x, y = at[0] / CELL, at[1] / CELL; best = None
        for i in g.ids(BUILDINGS):
            o = g.get(BUILDINGS, i); cx, cy = g.cell(o); d = math.hypot(cx - x, cy - y)
            if d <= reach and (best is None or d < best[0]): best = (d, i, o)
        if not best: raise Refused('not-there', f'nothing within {reach} cells')
        return best[1], best[2]
    # ---- the orders
    def buy_industry(self, q):
        g = self.g; i, o = self.building(q['industry']['at']); kind = g.typename(g.fast(g.u32(g.u32(o) + 0x80), o))
        if bare(kind) not in (bare(q['industry'].get('kind', '')), bare(q['industry'].get('file', ''))): raise Refused('not-there', f'there stands {kind}')
        if g.i32(o + 0x276): raise Refused('other', f'it belongs to company {g.i32(o + 0x276)}')
        self.rights(*g.cell(o)); price = g.flt(0x40d540, o, 0, g.co); self.pay(price)
        g.buy_industry(i, price)
        if g.i32(o + 0x276) != g.co: raise Refused('other', 'it did not become ours')
        return dict(industry=dict(at=self.at(o), kind=kind))
    def sell_industry(self, q):
        g = self.g; i, o = self.building(q['industry']['at'])
        if g.i32(o + 0x276) != g.co: raise Refused('not-there', 'it is not ours')
        g.sell_industry(i, g.f32(o + 0x27a) / 2)                                             # the button gives half of what was paid
        return dict(industry=dict(at=self.at(o)))
    def issue_bond(self, q):
        g = self.g; c = g.company()
        if g.i32(c + 0x5b) >= 20: raise Refused('limit', 'twenty bonds')
        if not g.can_borrow(): raise Refused('money', 'no credit')
        n = g.i32(c + 0x5b); rate = g.bond(500000, 30)
        if g.i32(c + 0x5b) != n + 1: raise Refused('other', 'no bond came')
        return dict(bond=dict(rate=round(rate, 4)))
    def repay_bond(self, q):
        g = self.g; want = q['bond']; have = g.bonds()
        k = next((k for k, b in enumerate(have) if abs(b[2] * (100 if b[2] < 1 else 1) - want['rate']) < 0.6 and b[1] == want.get('due', b[1])), None)
        if k is None: raise Refused('not-there', str(have))
        self.pay(have[k][0]); g.repay(k); return None
    # ---- lines
    def kind(self, size): return self.g.btype(self.STYLE + dict(small='Sml', medium='Med', large='Lrg')[size])
    def building_price(self, k, x, y):
        """what the button asks for a building of type k there, by the game's own figures; refused where the window would not offer it or the cash does not do"""
        g = self.g; e = g.get(BTYPES, k); t = g.get(self.KINDS, g.u32(e + 0x173)); size = g.read(t + 0x32, 1)[0]
        if not g.fast(0x413dd0, e) or g.i32(e + 0xe3) or size != 1 and not g.i32(t + 0x3b): raise Refused('not-yet', g.text(e + 4) + ' is not offered')
        v = float(g.u32(t + 0x22)); v *= g.flt(0x436590, g.u32(WORLD), 0, 0x3b if size == 1 else 0x3c, g.co, g.me, g.region(x, y)); v += g.flt(0x5084a0, g.u32(t + 0xe4), 0, v)
        if v > self.cash() + 500: raise Refused('money', f'costs {v:,.0f}, there is {self.cash():,.0f}')
        return v
    KINDS = 0x62b268
    def spot(self, q): x, y = q['station']['at']; return x / CELL, y / CELL
    def described(self, g, b, name=None):
        o = g.get(BUILDINGS, b); n = g.station_id(b); s = g.get(STATIONS, n); x, y = g.center(g.u32(s + 8))
        return dict(at=self.at(o) if g is self.g else None, stop=[round(x * CELL, 1), round(y * CELL, 1)], heading=round(self.turn(g, o), 5), name=g.text(s + 0x46b))
    def turn(self, g, o): p = g.alloc(16); g.fast(0x52e880, o, 0, p, p + 4, p + 8); return struct.unpack('<f', g.read(p + 4, 4))[0]
    def station(self, g, q):
        """the nearest spot the game takes, turned as ordered: within a cell, or within two if there is none (`landed` tells); the building's number"""
        x, y = self.spot(q); k = self.kind(q['size'])
        if self.STRICT:
            b = g.place(k, x, y, q['heading']) if g.can_place(k, x, y, q['heading'])[0] else -1; return b if b != -1 else None
        r = g.place_near(k, x, y, q['heading'], reach=1.0) or g.place_near(k, x, y, q['heading'], reach=2.0)
        return r[0] if r else None
    def build_station(self, q):
        g = self.g; x, y = self.spot(q); self.building_price(self.kind(q['size']), x, y)
        if 'on_track' in q:
            ox, oy = (v / CELL for v in q['on_track']); r = g.station_on_track(self.kind(q['size']), ox, oy, reach=2.0); b = r and r[0]
        else: b = self.station(g, q)
        if not b: ok, said = g.can_place(self.kind(q['size']), x, y, q.get('heading', 0.0)); raise Refused(self.reason(said), said)
        self.at_station[tuple(q['station']['at'])] = b; return dict(station=self.described(g, b))
    def reason(self, said):
        t = said.lower()
        for w, k in (('cash', 'money'), ('afford', 'money'), ('water', 'water'), ('steep', 'ground'), ('uneven', 'ground'), ('slope', 'ground'), ('territor', 'rights'), ('access', 'rights'), ('edge', 'edge'), ('track', 'track'), ('build', 'building')):
            if w in t: return k
        return 'other'
    def find_station(self, w):
        """a station of ours by its place"""
        g = self.g; b = self.at_station.get(tuple(w['at']))
        if b: return b
        best = min(((math.dist(self.at(g.get(BUILDINGS, g.i32(g.get(STATIONS, n) + 4))), w['at']), g.i32(g.get(STATIONS, n) + 4)) for n in g.ids(STATIONS) if g.i32(g.get(BUILDINGS, g.i32(g.get(STATIONS, n) + 4)) + 0x276) == g.co), default=None)
        if not best or best[0] > 4 * CELL: raise Refused('not-there', w.get('name', ''))
        return best[1]
    # the drags are tried in a second copy of the game first, as a player looks at the preview before letting go
    def twin_at(self, save):
        h = self.twin
        if h.u32(WORLD): h.menu()
        h.start(save); h._wet = None; h.speed(0); h.drawing(False); h.run(2); h.book(0xd, 2e7); return h
    def corners(self, pts, off):
        """the points without those that lie within `off` cells of the straight between their neighbours"""
        if len(pts) < 3: return pts
        (ax, ay), (bx, by) = pts[0], pts[-1]; L = math.dist(pts[0], pts[-1]) or 1e-9
        d = [abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / L for x, y in pts]; k = max(range(len(pts)), key=lambda i: d[i])
        return pts[:1] + pts[-1:] if d[k] <= off else self.corners(pts[:k + 1], off)[:-1] + self.corners(pts[k:], off)
    def in_time(self, pl, L, S, year, most=90):
        """the planner, for a minute and a half at most: then the best it has"""
        import time; t = time.time(); one = pl.attempt
        def attempt(*a, **k):
            if time.time() - t > most: return 'no time left'
            return one(*a, **k)
        pl.attempt = attempt; return pl.plan(L, S, year, tries=8)
    def as_ordered(self, h, pts, a, b, worth):
        """the bot's own points, dragged one after another from station a's track to station b's; (price, drags) or a word"""
        why = []; best = None
        # as they are first; then with fewer points, and with room for the last bend before each station
        there_and_back = [(off, room, back) for off, room in ((0.15, 1.5), (0.4, 1.5), (0.8, 1.5), (0.4, 5), (0.8, 5), (1.5, 5), (0.8, 9), (1.5, 9), (2.5, 9), (2.5, 14)) for back in ((False, True) if b else (False,))]
        there_and_back.sort(key=lambda v: v[2] and v[0] > 0.15); pts0, a0, b0 = pts, a, b                # from the other end as well: a drag that cannot leave a line may yet run into it
        for off, room, back in there_and_back:
            pts, a, b = (pts0[::-1], b0, a0) if back else (pts0, a0, b0)
            self.twin_at(self.own + '-both.gms'); P = h.pieces(); node = lambda n: h.u32(h.get(STATIONS, n) + 8)
            def ends(n):
                if isinstance(n, int): return [i for i, q in P.items() if math.dist(q[:2], P[node(n)][:2]) < 4 and min(q[2][:2]) == -1] or [i for i, q in P.items() if math.dist(q[:2], P[node(n)][:2]) < 4 and q[2][2] == -1]
                return sorted((i for i, q in P.items() if -1 in q[2]), key=lambda i: math.dist(P[i][:2], n))[:1]        # a place on our line: the nearest piece that takes a branch
            start = min(ends(a), key=lambda i: math.dist(P[i][:2], pts[0])); goal = b and min(ends(b), key=lambda i: math.dist(P[i][:2], pts[-1])); end = h.center(goal)[:2] if goal else pts[-1]; begin = h.center(start)[:2]
            there = lambda here: h.same_net(start, goal) if goal else math.dist(h.center(here), end) < 1.5          # a line to a free end is there when it comes to its last point
            way = [q for q in self.corners(pts, off)[1:-1] if math.dist(q, begin) > room and math.dist(q, end) > room] + [end]; here = start; drags = []; before = h.cash(); missed = 0
            for x, y in way:
                if here != start and (x, y) != end and math.dist((x, y), h.center(here)) < 1.0: continue
                r = h.lay(here, x, y)
                if not r or r[0] in (here, goal) and not (goal and h.same_net(start, goal)): missed += 1; drags.append((here, x, y, None, None)); continue       # refused: on to the next point; kept, for a refused drag turns the end of the track a little
                drags.append((here, x, y, r[0], h.center(r[0]))); here = r[0]
            price = before - h.cash()
            if not any(d[3] for d in drags) or not there(here): why.append(f'{off}/{room}{" back" if back else ""}: {math.dist(h.center(here), end):.1f} cells short'); continue
            if not best or price < best[0]: best = (price, drags, None, ('as ordered' + (' from the other end' if back else ''), off, room, missed, 0))
            if price <= worth * 1.1 + 10000: break
        return best if best and best[0] <= worth * 1.35 + 20000 else '; '.join(why) + (f'; {best[0]:,.0f}' if best else '')
    def drag_once(self, q):
        """the ordered points dragged one after another in the game itself, each drag only if its preview costs no more than the cash"""
        g = self.g; pts = [(x / CELL, y / CELL) for x, y in q['points']]; P = g.pieces(); fits = []
        if q['ends'][0] == 'free': q['ends'] = q['ends'][::-1]; pts = pts[::-1]
        for e, p in zip(q['ends'], (pts[0], pts[-1])):
            if e == 'free' and fits: fits.append(None); continue
            if not isinstance(e, dict) or not ('station' in e or 'track' in e): raise Refused('track', 'only between stations and our own line so far')
            if 'station' in e: c = g.center(g.u32(g.get(STATIONS, g.station_id(self.find_station(e['station']))) + 8))[:2]; near = [i for i, v in P.items() if math.dist(v[:2], c) < 4 and min(v[2][:2]) == -1] or [i for i, v in P.items() if math.dist(v[:2], c) < 4 and v[2][2] == -1]
            else: c = tuple(v / CELL for v in e['track']); near = sorted((i for i, v in P.items() if -1 in v[2]), key=lambda i: math.dist(P[i][:2], c))[:1]
            if not near: raise Refused('track', 'no free end there')
            fits.append(min(near, key=lambda i: math.dist(P[i][:2], p)))
        start, goal = fits; end = g.center(goal)[:2] if goal else pts[-1]; here = start; before = self.cash(); way = []; said = ''
        for x, y in [p for p in self.corners(pts, 0.15)[1:-1] if math.dist(p, g.center(start)) > 1.5 and math.dist(p, end) > 1.5] + [end]:
            if here != start and (x, y) != end and math.dist((x, y), g.center(here)) < 1.0: continue
            seen = g.preview(here, x, y); price = seen[1] if seen else 0
            if price > self.cash(): said = f'a drag costs {price:,.0f}, there is {self.cash():,.0f}'; break
            r = g.lay(here, x, y)
            if r and r[0] not in (here, goal): here = r[0]; way.append([round(v * CELL, 1) for v in g.center(here)[:2]])
        q['_landed'] = dict(points=way, pieces=g.own(), how='once', track_cost=round(before - self.cash()))
        if g.same_net(start, goal) if goal else math.dist(g.center(here), end) < 1.5: return q['_landed']
        if before - self.cash() < 1: raise Refused('money' if said else 'track', said or 'no drag was taken')
        raise Refused('part', said or f'{math.dist(g.center(here), end):.1f} cells short')
    def joined(self, stations, places):
        g = self.g
        if not places: return g.hang_together(stations)
        P = g.pieces(); near = [min(P, key=lambda i: math.dist(P[i][:2], p)) for p in places]; return g.same_net(g.u32(g.get(STATIONS, stations[0]) + 8) if stations else near[1], near[0])
    def lay_track(self, q):
        """one line with the stations at its ends, if they are to be built: looked at in the second game, then done here"""
        if self.STRICT: return self.drag_once(q)
        if not self.twin: raise Refused('adapter', 'no second game to look at the drags')
        g, h = self.g, self.twin; pts = [(x / CELL, y / CELL) for x, y in q['points']]; new = q['_stations']; g.save(self.own + '-0.gms'); E = q['ends']
        free = [i for i, e in enumerate(E) if e == 'free']
        if len(free) == 2 or any(e != 'free' and not ('station' in e or 'track' in e) for e in E): raise Refused('track', 'one end at least has to be at a station or on our own line')
        if free == [0]: E = q['ends'] = E[::-1]; q['points'] = q['points'][::-1]; pts = pts[::-1]; free = [1]
        on_line = [i for i, e in enumerate(E) if e != 'free' and 'track' in e]; place = lambda e: tuple(v / CELL for v in e['track'])
        key = [('free',) + tuple(q['points'][-1]) if e == 'free' else tuple(e['station']['at']) if 'station' in e else ('track',) + tuple(e['track']) for e in E]; order = {tuple(o['station']['at']): o for o in new}; old = {k: self.find_station(e['station']) for k, e in zip(key, E) if k not in order and e != 'free' and 'station' in e}
        def ready(which, name):
            self.twin_at(self.own + '-0.gms'); S = {}
            for i, k in enumerate(key):
                if i in on_line: S[i] = place(E[i]); continue
                if i in free: S[i] = None; continue
                b = old.get(k) or (self.station(h, order[k]) if i in which else None)
                if k in old or i in which:
                    if not b: return None
                    S[i] = h.station_id(b)
            h.save(name); return S
        plan = None; both = ready((0, 1), self.own + '-both.gms')
        if not both: self.say('   the stations are not both accepted where they were ordered')
        if both:
            r = self.as_ordered(h, pts, both[0], both[1], q['cost'])
            if isinstance(r, str): self.say('   as ordered:', r)
            else: plan = r; places = (0, 1)
        L = dict(ends=[('at', place(E[i])) if i in on_line else ('at', pts[-1]) if i in free else ('station', i) for i in (0, 1)], points=pts, track=q['cost'], own=True); year = g.date()[0]
        st = [dict(k=i, at=tuple(v / CELL for v in k[-2:]), heading=order.get(k, {}).get('heading', 0.0), size=order.get(k, {}).get('size', 'small')) for i, k in enumerate(key)]
        for which in ((0, 1), (0,), (1,)):
            if plan or free or on_line and len(which) == 1: break
            if len(which) == 1 and key[1 - which[0]] not in order: continue
            S = ready(which, self.own + '-plan.gms')
            if S is None: continue
            S = {i: v for i, v in S.items() if i not in on_line}
            pl = Planner(h, st, {s: self.kind(s) for s in ('small', 'medium', 'large')}, self.say); pl.save = self.own + '-plan.gms'; planner.NEAR = 4000; r = self.in_time(pl, L, S, year)
            if r: plan = r; places = which
        if not plan: raise Refused('track', 'no way found')
        # the price as a whole, before anything stands
        need = plan[0] + sum(self.building_price(self.kind(order[key[i]]['size']), *self.spot(order[key[i]])) for i in places if key[i] in order); self.pay(need)      # (a station put on the track's end is in the plan's price already)
        done = []; before = self.cash()
        for i in places:
            if key[i] in order:
                o = order[key[i]]; self.building_price(self.kind(o['size']), *self.spot(o)); c = self.cash(); b = self.station(g, o)
                if not b: raise Refused('building', f'the station of order {o["order"]}')
                self.at_station[key[i]] = b; done.append((o, b)); self.paid[b] = round(c - self.cash())
        g.TUNNELS = plan[3][4]; mine = {}; laid = 0; said = ''
        for s, x, y, piece, end in plan[1]:
            s = mine.get(s, s); left = plan[0] - laid
            if left > self.cash() and laid == 0: said = f'the line costs {plan[0]:,.0f}, there is {self.cash():,.0f}'; break
            c = self.cash(); r = g.lay(s, x, y) if g.valid(s, TRACKS) else None
            if piece is None: laid += c - self.cash(); continue
            if not r or math.dist(g.center(r[0]), end) > 0.6: said = 'a drag came out otherwise than in the second game'; break
            if self.cash() < 0: said = 'the cash went below nothing'; break
            laid += c - self.cash(); mine[piece] = r[0]
        for i in (0, 1):
            if i not in places and not said:
                o = order[key[i]]; c = self.cash(); r = g.station_on_track(self.kind(o['size']), *st[i]['at'], reach=7)
                if not r: said = f'no place for the station of order {o["order"]} on the track'
                else: self.at_station[key[i]] = r[0]; done.append((o, r[0])); self.paid[r[0]] = round(c - self.cash())
        way = [list(round(v * CELL, 1) for v in d[4]) for d in plan[1] if d[3]]; q['_done'] = done; joined = not said and self.joined([g.station_id(self.at_station[k] if k in self.at_station else old[k]) for i, k in enumerate(key) if i not in on_line and i not in free], [place(E[i]) for i in on_line] + [tuple(v / CELL for v in way[-1]) for i in free])
        self.say(f'   the line by {plan[3]}: {laid:,.0f} here, {q["cost"]:,} there, joined {joined}')
        q['_landed'] = dict(points=way, pieces=g.own(), how=str(plan[3][0]), track_cost=round(laid))
        if said and not laid: raise Refused('money' if 'costs' in said or 'cash' in said else 'track', said)
        if not joined: raise Refused('part', said or 'the stations do not hang together')
        return q['_landed']
    # ---- trains
    CAR_TYPES = 0x62ba88
    def on_sale(self, e):
        """as the list of the Buy window: some engine of this type may be bought today by this company"""
        g = self.g; tab = getattr(self, '_ct', None)
        if tab is None:
            tab = self._ct = {}
            for i in g.ids(self.CAR_TYPES):
                o = g.get(self.CAR_TYPES, i)
                if g.i32(o + 0x41) in (2, 3): tab.setdefault(g.i32(o + 0x126), []).append(o)
        return any(g.fast(0x41d550, o, 0, g.co, g.me) for o in tab.get(e, []))
    def buy_train(self, q):
        g = self.g; want = q['locomotive']['name']; e = next((i for i, n in g.engines().items() if n.strip() == want or n.startswith(want)), None)
        if e is None: raise Refused('not-there', want)
        if not self.on_sale(e): raise Refused('not-yet', want)
        price = round(g.flt(0x4619c0, g.get(g.ENGINES, e), 0, g.co, g.me))
        if price > self.cash() + 500: raise Refused('money', f'costs {price:,}, there is {self.cash():,.0f}')
        S = [g.station_id(self.find_station(s)) for s in q['stops']]
        if not g.hang_together(S): raise Refused('track', 'its stops do not hang together')
        n = g.buy_train(e, S, q['cars'])
        if not g.valid(n, TRAINS): raise Refused('other', 'no train came')
        self.bought[q['order']] = n
        for w in q.get('takes', []): self.takes(n, w['station'], w['takes'])
        return dict(train=dict(number=n, price=price))
    CARGOES = 0x62ba8c
    def takes(self, t, at, what):
        """sets what a train loads at one stop, or at all (None), in the field that the stop's list of cargoes sets"""
        g = self.g; o = g.get(TRAINS, t); first, n = g.u32(o), g.i32(o + 4); want = at and g.station_id(self.find_station(at)); hit = 0
        if isinstance(what, str): code = dict(any=900, goods=901, express=902)[what]
        else:
            if len(what) != 1: raise Refused('other', 'several cargoes for one stop are not made yet')
            code = next((i for i in g.ids(self.CARGOES) if g.text(g.get(self.CARGOES, i) + 4) == what[0]), None)
            if code is None: raise Refused('not-there', what[0])
        for k in range(n):
            e = first + 0x33 * k
            if want is None or struct.unpack('<H', g.read(e + 0x29, 2))[0] == want: g.write(e + 0x28, bytes([g.read(e + 0x28, 1)[0] & 0xbf])); g.w32(e + 0x24, code); hit += 1
        if not hit: raise Refused('not-there', 'the train does not stop there')
    def train_takes(self, q):
        w = q['train']; t = self.bought.get(w['made_by']) if 'made_by' in w else self.find_train(w)
        if t is None: raise Refused('not-there', str(w))
        self.takes(t, q.get('station'), q['takes']); return dict(train=dict(number=t))
    def find_train(self, w):
        """the k-th of the company's trains, as the save has them, and of the right locomotive"""
        g = self.g; own = [t for t in g.ids(TRAINS) if g.i32(g.get(TRAINS, t) + 0x51) == g.co]; k = w.get('number', 0)
        if not 1 <= k <= len(own): raise Refused('not-there', f'train {k} of {len(own)}')
        return own[k - 1]
    def send_train(self, q):
        g = self.g; t = self.find_train(q['train']); S = [g.station_id(self.find_station(s)) for s in q['stops']]
        if not g.hang_together(S): raise Refused('track', 'its stops do not hang together')
        g.route(t, S); return dict(train=dict(number=t))
    def retire_train(self, q):
        g = self.g; t = self.find_train(q['train']); g.retire(t); g.run(2)
        if g.valid(t, TRAINS): raise Refused('other', 'it is still there')
        return None
    # ---- beside the line
    def build_service(self, q):
        g = self.g; k = g.btype(dict(tower='ServiceTower', shed='Maintenance')[q['what']]); x, y = (v / CELL for v in q['on_track']); r = None; self.building_price(k, x, y)
        for reach in (1.0, 3.0, 6.0):                  # the nearest piece of the line where the game takes it
            r = g.station_on_track(k, x, y, reach=reach)
            if r: break
        if not r: raise Refused('building', 'no place beside the line within six cells')
        return dict(service=dict(what=q['what'], at=self.at(g.get(BUILDINGS, r[0])), off=round(r[2] * CELL, 1)))
    # ---- rights and shares
    def set_dividend(self, q):
        g = self.g; c = g.company(); v = q['cents'] / 100; cap = max(g.flt(0x426260, c), g.f32(c + 0x4b))
        if v > cap + 0.001: raise Refused('limit', f'at most {cap:.2f}')
        g.fast(0x4c6990, struct.pack('<2if', g.me, g.co, v)); return None
    def buy_shares(self, q):
        """the player's own money; the game's own test of what they may buy, with credit on their shares as the button gives"""
        g = self.g; me = g.chairman(); co = g.co if q['of'] == 'own' else q['of']['id']; n = q['shares']; o = g.get(COMPANIES, co); free = g.i32(o + 0x47) - sum(g.i32(g.get(PLAYERS, p) + 0x15d + 4 * co) for p in g.ids(PLAYERS))
        if n > max(free, 0): raise Refused('limit', f'{free} free shares')
        if not g.fast(0x476ff0, me, 0, co, 1, n) & 255: raise Refused('money', 'the player has not the credit')
        purse = lambda: struct.unpack('<d', g.read(me + 0x154, 8))[0]; had, held = purse(), g.i32(me + 0x15d + 4 * co); g.fast(0x477110, me, 0, co, n, 1, 0)
        if g.i32(me + 0x15d + 4 * co) != held + n: raise Refused('other', 'no shares came')
        self.private = round(had - purse()); return dict(shares=held + n, player_cash=round(purse()))
    def buy_back_shares(self, q):
        """one lot, as large as the button makes it"""
        g = self.g; c = g.company(); all = g.i32(c + 0x47); free = all - sum(g.i32(g.get(PLAYERS, p) + 0x15d + 4 * g.co) for p in g.ids(PLAYERS)); price = lambda n: int(g.flt(0x424fd0, c, 0, int(n * 0.7), 0))
        n = all // 20 // 1000 * 1000; n = min(n, int(self.cash() / max(price(n) * 1.2, 1.0)) // 1000 * 1000); n = min(max(n, 1000), free)
        if n <= 0: raise Refused('limit', 'no free shares')
        if n >= all: raise Refused('limit', f'all shares are {all}')
        p = price(n)
        while n > 1000 and p * n * 1.02 > self.cash(): n -= 1000
        if p * n * 1.02 > self.cash(): raise Refused('money', f'{n} shares at {p}')
        g.fast(0x4c6910, struct.pack('<3i', g.me, g.co, n)); now = g.i32(c + 0x47)
        if now != all - n: raise Refused('other', f'{all} shares before, {now} after')
        return dict(shares=now, bought=n)
    # ---- industry
    def build_industry(self, q):
        g = self.g; x, y = (v / CELL for v in q['at']); want = [bare(v) for v in (q['kind'], q.get('file', '')) if v]
        k = next((i for i in g.ids(BTYPES) if bare(g.typename(g.get(BTYPES, i))) in want or bare(g.text(g.get(BTYPES, i) + 4)) in want), None)
        if k is None: raise Refused('not-there', q['kind'])
        self.building_price(k, x, y); h = q.get('heading', 0.0); r = g.place_near(k, x, y, h, reach=1.0) or g.place_near(k, x, y, h, reach=2.0)
        if not r: ok, said = g.can_place(k, x, y, h); raise Refused(self.reason(said), said)
        return dict(industry=dict(at=self.at(g.get(BUILDINGS, r[0])), kind=q['kind']))
    def buy_access(self, q):
        g = self.g; t = next((i for i, n in g.territories().items() if n == q['territory']['name']), None)
        if t is None: raise Refused('not-there', q['territory']['name'])
        if g.has_access(t): raise Refused('other', 'it is ours already')
        if not g.fast(0x426be0, g.company(), 0, t): raise Refused('rights', 'not for sale')
        price = g.access_price(t); self.pay(price); g.buy_access(t, price); return None
    # ----
    def do(self, orders):
        out = []; state = {}; line_of = {}; self.bought = {}
        for q in orders:                       # new stations at a line's ends are built with their line
            if q['do'] == 'lay-track' and not self.STRICT:
                ends = [tuple(e['station']['at']) for e in q['ends'] if isinstance(e, dict) and 'station' in e]
                q['_stations'] = [o for o in orders if o['do'] == 'build-station' and 'on_track' not in o and tuple(o['station']['at']) in ends and o['order'] not in line_of]
                for o in q['_stations']: line_of[o['order']] = q['order']
        for q in orders:
            if q['order'] in line_of: continue
            if 'date' in q: self.run_to(q['date'])          # the orders are thought out for the first of the month, when what the month brings is paid
            for o in q.get('_stations', []): state[o['order']] = 'done'
            n = q['order']; bad = [k for k in q.get('needs', []) if state.get(k) != 'done']
            if bad: state[n] = 'skipped'; out.append(dict(order=n, answer='skipped')); continue
            f = getattr(self, q['do'].replace('-', '_'), None); before = self.cash(); a = dict(order=n)
            try:
                if not f: raise Refused('adapter', f'{q["do"]} is not made yet')
                landed = f(q); a['answer'] = 'done'
                if landed: a['landed'] = landed
            except Refused as e:
                a.update(answer='part', why='track', landed=q['_landed']) if e.why == 'part' else a.update(answer='refused', why=e.why)
                if e.said: a['said'] = e.said
            stood = {o['order']: b for o, b in q.get('_done', [])}; after = self.cash()
            for o in q.get('_stations', []):
                if o['order'] in stood:
                    price = self.paid[stood[o['order']]]; before -= price; state[o['order']] = 'done'
                    out.append(dict(order=o['order'], answer='done', cost=price, cash=round(before), landed=dict(station=self.described(self.g, stood[o['order']])), date=self.date()))
                else: state[o['order']] = 'skipped'; out.append(dict(order=o['order'], answer='skipped', said='its line could not be laid, so it was left'))
            if hasattr(self, 'private'): before += self.private; del self.private
            a.update(cost=round(before - after), cash=round(after), date=self.date()); state[n] = a['answer']; out.append(a)
        return out
    def note(self, g):
        words = ' / '.join((g.texts() or [[]])[-1]).replace('\n', ' ')[:300]
        self.events.append(dict(order=0, event='question' if '?' in words else 'window', question=words, answered=1, date=self.date()))
    def run_to(self, until):
        g = self.g; goal = (until['year'], until['month'], until['day'])
        if tuple(g.date()) >= goal: return
        far = lambda d: (goal[0] - d[0]) * 372 + (goal[1] - d[1]) * 31 + goal[2] - d[2]
        g.speed(5); g.drawing(False)
        while far(g.date()) > 0:
            left = far(g.date()); want = 5 if left > 6 else 2
            if g.i32(g.u32(WORLD) + 0x19) != want: g.speed(want)
            g.advance(33, 10 if left > 6 else 2, self.note)
        g.speed(0); g.run(2)
    def books(self, year):
        g = self.g; c = g.company(); return dict(year=year, **{k: round(g.flt(0x42a5d0, c, 0, n, year), 2) for k, n in BOOKS.items()})

def lines(path, rows):
    with open(path, 'w') as f:
        for r in rows: f.write(json.dumps(r) + '\n')

def show(g, id, path):
    """a picture of a building with its own window open"""
    g.drawing(True); g.std(0x482880, 1, id); g.run(12); g.shot(path); g.drawing(False)

def open_save(g, save, head=None):
    if g.u32(WORLD) and g.i32(g.u32(WORLD)): g.menu()
    g.start(save); g.speed(0); g.run(3)

def loop(g, twin, folder, first, turns, ask):
    """`ask` is a command with {save} {memory} {answers} in it that prints the orders; the saves lie in the game's own folder"""
    import subprocess, shlex, shutil, time
    if shutil.disk_usage(os.environ['SAVES']).free < 3e9: raise SystemExit('less than 3 GB of room for the saves')
    saves = os.environ['SAVES']; name = os.path.basename(folder.rstrip('/')); F = lambda n, what: f'{folder}/turn-{n:03d}.{what}'; S = lambda n: f'{name}-{n:03d}.gms'
    open_save(g, S(first)); m = Mirror(g, twin)
    for n in range(first, first + turns):
        t = time.time(); m.events = []; c = ask.format(save=shlex.quote(f'{saves}/{S(n)}'), memory=shlex.quote(folder + '/bot.json'), answers=f'--answers {shlex.quote(F(n - 1, "answers.jsonl"))}' if os.path.exists(F(n - 1, 'answers.jsonl')) else '')
        if os.path.exists(folder + '/bot.json'): shutil.copy(folder + '/bot.json', folder + '/bot-before.json')
        r = subprocess.run(c, shell=True, capture_output=True, text=True)
        if r.returncode: print('turn', n, 'the asking stopped:', r.stderr.strip()[:300]); return
        open(F(n, 'orders.jsonl'), 'w').write(r.stdout); O = [json.loads(l) for l in r.stdout.splitlines() if l.strip()]; t1 = time.time()
        was = tuple(O[0]['date'][k] for k in ('year', 'month', 'day'))
        if g.date() != was: print('turn', n, 'another day here:', g.date(), was); return
        A = m.do(O[1:]); t2 = time.time(); year = g.date()[0]; m.run_to(O[0]['until']); lines(F(n, 'answers.jsonl'), A + m.events); g.save(S(n + 1))
        if n > first and n % 12 != 1 and not any(a.get('answer') in ('refused', 'part') for a in A): os.remove(f'{saves}/{S(n)}')           # one save a year is kept, and the last
        print(f'turn {n} {was} cash {m.cash():,.0f} expected {O[0]["expects"]["cash"]:,} | asking {t1 - t:.0f}s orders {t2 - t1:.0f}s month {time.time() - t2:.0f}s |', '; '.join(f'{q["do"]}: {a["answer"]} {a.get("why", "")} {a.get("said", "")}'.strip() for q, a in zip(O[1:], A)), '| ' + ' ; '.join(e['question'][:80] for e in m.events) if m.events else '', flush=True)
        if g.date()[0] > year:
            with open(folder + '/books.jsonl', 'a') as f: f.write(json.dumps(m.books(year)) + '\n')

def talk(g, line, on, most=60):
    """a call that opens windows inside itself: `on(n)` looks at each and gives the key; returns the call's answer"""
    def rd():
        a=g.f.readline().strip()
        if not a: raise OSError('the game is gone')
        return a
    done=[]
    def cmd(c):
        g.s.sendall((c+'\n').encode()); a=rd()
        while not (a.startswith('ok') or a.startswith('frames')) and c.split()[0] in('run','post','info'): done.append(a); a=rd()
        return a
    g.s.sendall((line+'\n').encode())
    for n in range(most):
        cmd('run 6 33')
        if done: return done[0]
        k=on(n)
        if k: cmd(f'post 100 {k:x} 1'); cmd('run 2 33'); 
        if done: return done[0]
        if k: cmd(f'post 101 {k:x} c0000001'); cmd('run 4 33')
        if done: return done[0]
    raise RuntimeError('stays open')
def found(g, on, own=100000, others=1000000, name='First Line'):
    b=g.buf(struct.pack('<4i',g.me,0,own,others)+name.encode().ljust(0x40,b'\0')); return talk(g,f'call 47d320 f i {b:x}',on)

def begin(g, name, seed, save):
    g.run(5); g.new_scenario(name, seed); g.cmd('run 20 33')
    for _ in range(9):
        if not g.modal(): break
        g.key(0xd); g.cmd('run 6 33')
    found(g, lambda n: 0xd, 100000, 1000000, 'Mirror')      # the player's 100,000 and a million from others, as the window offers
    g.speed(0); g.run(3); g.save(save); print(name, seed, g.date(), 'company', g.co, 'cash', round(g.cash()))

if __name__ == '__main__':
    p, d, *t = sys.argv[1].split(':'); g = RT3(int(p), d); how = sys.argv[2]; twin = RT3(int(t[0]), t[1]) if t else None
    if twin: twin.run(5)
    if how == 'turn':
        save, orders, answers, after = sys.argv[3:7]; picture = sys.argv[7] if len(sys.argv) > 7 else None
        O = [json.loads(l) for l in open(orders) if l.strip()]; head = O[0]; g.run(5); open_save(g, save); m = Mirror(g, twin)
        if (g.co, g.date()) != (head['company']['id'], tuple(head['date'][k] for k in ('year', 'month', 'day'))): sys.exit(f'another game: company {g.co}, {g.date()}')
        A = m.do(O[1:])
        if picture and A:
            at = next((a['landed'][k]['at'] for a in A if a.get('landed') for k in ('industry', 'station') if k in a['landed']), None)
            if at: show(g, m.building(at)[0], picture)
        year = g.date()[0]; m.run_to(head['until']); g.save(after)
        lines(answers, A + m.events)
        if g.date()[0] > year: print(json.dumps(m.books(year)))
        print('now', g.date(), 'cash', round(m.cash()))
    if how == 'start': begin(g, sys.argv[3], int(sys.argv[4]), sys.argv[5])
    if how == 'loop': g.run(5); loop(g, twin, sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6])
