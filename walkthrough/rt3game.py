"""The game's lists and actions by name, over rt3.py. Addresses are places in RT3.exe 1.05 / 1.06 (one layout)."""
from rt3 import *
import math
BUILDINGS, BTYPES, CITIES, COMPANIES, PLAYERS, STATIONS, TRACKS, TRAINS, CARGO = 0x62b26c, 0x62b2fc, 0x62bae0, 0x62be10, 0x6ceb9c, 0x6cec20, 0x6cfca8, 0x6cfcbc, 0x62ba8c
APP, WORLD, NEWGAME, CAMERA = 0x6cec74, 0x6cec78, 0x6cec7c, 0x62be68

class RT3(Game):
    def seed(self, n):
        self.cmd('ms 1000000')
        self.w32(0x62431c, n * 0x9E3779B1 + 0x13572468); self.w32(0x624324, n * 0x85EBCA6B + 0x2468ace0); self.std(0x5a299e, 0x1357 + n)
    def start(self, scenario, seed=1):
        """A new game of a map, or a save, as from the menu; both random generators set."""
        ng = self.u32(NEWGAME); self.w32(ng + 1, 3); self.write(ng + 0x11, scenario.encode('latin-1').ljust(0x32, b'\0'))
        self.seed(seed); self.fast(0x482ec0, self.u32(APP), 0, 1, 0)
    def date(self):
        b = self.read(self.u32(WORLD) + 0xd, 6); return b[0] | b[1] << 8, b[2], b[4]
    def cell(self, o): return self.flt(0x455800, o), self.flt(0x455810, o)
    def text(self, a, n=48): return self.read(a, n).split(b'\0')[0].decode('latin-1')
    def new_scenario(self, name, seed=1, tries=400):
        """From the main menu: picks the map as the New Scenario page does (its start year and terms) and starts it."""
        setup = self.u32(self.u32(APP) + 0xc); self.fast(0x502220, setup, 0, f'..\\maps\\{name}.gmp', name, 1)
        ng = self.u32(NEWGAME); self.w32(ng + 1, 3); self.seed(seed); self.fast(0x482ec0, self.u32(APP), 0, 1, 0)
    def modal(self): return ' inmodal 1' in self.cmd('info')
    def settle(self, n=4):
        """answers the open dialogs with Enter until frames run again"""
        for _ in range(60):
            if ' modal 1' not in self.run(n): return
            self.key(0xd)
        raise RuntimeError('a dialog stays open')
    def buildings(self):
        """id, type name, cell of every building; the kind word tells an industry from a house"""
        out = []
        for i in self.ids(BUILDINGS):
            o = self.get(BUILDINGS, i); r = self.read(o, 0x290); t = self.fast(self.u32(struct.unpack_from('<I', r, 0)[0] + 0x80), o)
            x, y = struct.unpack_from('<ff', r, 0x12) if 0 else self.cell(o)
            out.append(dict(id=i, at=o, type=self.typename(t), x=round(x, 2), y=round(y, 2), owner=struct.unpack_from('<i', r, 0x276)[0], value=struct.unpack_from('<f', r, 0x27a)[0]))
        return out
    _tn = None
    def typename(self, t):
        self._tn = self._tn or {}
        if t not in self._tn: self._tn[t] = self.text(t + 0x4f if self.read(t + 0x4f, 1) != b'\0' else t + 4)
        return self._tn[t]
    def menu(self):
        self.fast(0x482ec0, self.u32(APP), 0, 2, 1); self.run(5)
    # ---- the things a player does, each by the routine that a network message would reach ----
    @property
    def me(self): return self.i32(self.u32(WORLD) + 0x25)
    @property
    def co(self): return self.i32(self.u32(WORLD) + 0x21)
    def company(self): return self.get(COMPANIES, self.co)
    def stat(self, n, year=0): return self.flt(0x42a5d0, self.company(), 0, n, year)
    def cash(self): return self.stat(0xd)
    def book(self, n, v): self.fast(0x42a040, self.company(), 0, n, float(v))
    def found_company(self, own, others, name='Our Line', logo=0):
        self.fast(0x47d320, struct.pack('<4i', self.me, logo, own, others) + name.encode().ljust(0x40, b'\0'))
    def btype(self, name):
        for i in self.ids(BTYPES):
            if self.text(self.get(BTYPES, i) + 4) == name: return i
        raise KeyError(name)
    def place(self, kind, x, y, angle=0.0, on_track=0):
        """a building of the company's; -1 if the game refuses it"""
        m = self.buf(struct.pack('<3f4i', x, y, angle, self.co, kind, on_track, 0))
        r = self.regs(0x46ef40, 0, esi=m); return r if r < 1 << 31 and self.valid(r) else -1
    def station_on_track(self, kind, x, y, reach=4.0):
        """a station beside track that lies there, as near to a place as the game takes it; (building, piece, distance) or None"""
        out = self.alloc(64) if not getattr(self, '_out', 0) else self._out; self._out = out; types = self.u32(BTYPES)
        near = sorted((math.dist(self.center(i), (x, y)), i) for i in self.ids(TRACKS))
        for d, i in near:
            if d > reach: break
            cx, cy = self.center(i); a, b = self.links(i)[:2]
            if -1 in (a, b): continue
            for t in range(16):
                ang = t * math.pi / 8
                self.write(out, bytes(16)); self.fast(0x417840, types, 0, kind, out, out + 4, float(ang)); ox, oy = struct.unpack('<ff', self.read(out, 8))
                if not self.fast(0x417b40, types, 0, 0xffffffff, kind, float(cx + ox), float(cy - oy), float(ang), out, out + 4, out + 8, 1, out + 12): continue
                sx, sy, sa, node = struct.unpack('<fffi', self.read(out, 16)); n = self.place(kind, sx, sy, sa, 1)
                if n != -1: return n, node, round(d, 2)
        return None
    def station_id(self, building): return self.i32(self.get(BUILDINGS, building) + 0x2a8)
    def can_place(self, kind, x, y, angle=0.0, on_track=0, track=-1, snap=0):
        t = self.buf(b'\0' * 600); ok = self.fast(0x4197e0, self.u32(BTYPES), 0, kind, float(x), float(y), float(angle), self.co, 0, t, 0, on_track, track, snap)
        return (ok != 0, self.text(t, 300))
    def place_near(self, kind, x, y, angle=0.0, reach=3.0, step=0.25, turns=(0.0,), **kw):
        """the nearest spot the game accepts; (id, x, y, angle, distance), or None"""
        spots = [(math.hypot(i, j) * step + 0.3 * abs(t), i * step, j * step, t) for i in range(-int(reach / step), int(reach / step) + 1)
                 for j in range(-int(reach / step), int(reach / step) + 1) for t in turns if math.hypot(i, j) * step <= reach]
        for d, i, j, t in sorted(spots):
            if self.can_place(kind, x + i, y + j, angle + t, **kw)[0]:
                b = self.place(kind, x + i, y + j, angle + t)
                if b != -1: return b, x + i, y + j, angle + t, math.hypot(i, j)
        return None
    def look(self, x, y, zoom=0):
        self.fast(0x43d0c0, self.u32(CAMERA), 0, float(x), float(y))
        if zoom: self.fast(0x43cc30, self.u32(CAMERA), 0, zoom)
    def track_ends(self, i):
        c = struct.unpack('<12f', self.read(self.get(TRACKS, i) + 0x14, 48)); return [(round(c[k] / 92, 3), round(c[k + 1] / 92, 3), round(c[k + 2] / 92, 3)) for k in (0, 3, 6, 9)]
    def center(self, i):
        e = self.track_ends(i); return sum(p[0] for p in e) / 4, sum(p[2] for p in e) / 4
    WOOD, STONE, STEEL = 3, 1, 0
    def lay(self, start, x1, y1, kind=1, radius=1.0, bridge=WOOD):
        """track from the piece `start` to a point, as one drag of the tool does; the last piece and its price, or None"""
        x0, y0 = self.center(start); a = lambda v: struct.pack('<f', v)
        m = bytearray(0x4c); m[0:4] = struct.pack('<i', self.me); m[4] = self.co; m[5] = kind; m[6:10] = struct.pack('<i', 1)
        m[0xa:0xe] = a(x0); m[0xe:0x12] = a(y0); m[0x12:0x16] = struct.pack('<i', start); m[0x16:0x1a] = a(radius)
        m[0x1a:0x1e] = a(x1); m[0x1e:0x22] = a(y1); m[0x22:0x2e] = struct.pack('<3f', x1 * 92, 150.0, y1 * 92)
        app = self.u32(APP); m[0x46] = self.u32(app + 0x140) & 255; m[0x47] = self.u32(app + 0x13c) & 255; m[0x48] = bridge; m[0x49] = 0; m[0x4a] = 0
        ok = self.regs(0x46f0a0, eax=0, ecx=self.buf(bytes(m)))
        if not ok: return None
        cost = self.f32(0x6ce998)
        return self.i32(self.u32(TRACKS) + 0x125), cost
    def links(self, i): return struct.unpack('<3i', self.read(self.get(TRACKS, i) + 0x206, 12))
    def free_ends(self): return [i for i in self.ids(TRACKS) if min(self.links(i)[:2]) == -1]
    def lay_path(self, points, start, end=None, step=5.0, log=None, hard=()):
        """track along a line of points (cells) from the piece `start` to the piece `end`; (reached, spent)"""
        goal = self.center(end) if end else hard[0] if hard else points[-1]; todo = []; run = 0.0; last = points[0]
        for p in points[1:-1]:
            # long straight stretches are cut too
            d = math.dist(last, p); n = max(1, int(d / step))
            for k in range(1, n + 1):
                q = (last[0] + (p[0] - last[0]) * k / n, last[1] + (p[1] - last[1]) * k / n); run += d / n
                if run >= step * 0.8: todo.append(q); run = 0.0
            last = p
        while todo and math.dist(todo[-1], goal) < step * 0.6: todo.pop()
        here, spent, cash = start, 0.0, self.cash()
        todo += list(hard)[:-1]; goal = hard[-1] if hard else goal
        for i, q in enumerate(todo + [goal]):
            r = self.lay(here, *q)
            if not r and i < len(todo): continue          # this point cannot be reached: the next one
            if not r: break
            here = r[0]
            if log: log(i, [round(v, 1) for v in q], [round(v, 1) for v in self.center(here)], round(r[1]), self.links(here))
        return here, cash - self.cash()
    def valid(self, id, coll=BUILDINGS): return id != -1 and self.fast(0x517d40, self.u32(coll), 0, id) != 0
    ENGINES = 0x6ada84
    def engines(self):
        """id -> name of every engine type"""
        out = {}
        for i in self.ids(self.ENGINES):
            o = self.get(self.ENGINES, i); c = self.u32(o + 0x72); out[i] = self.text(self.get(0x62ba88, c) + 0x45) if c else '?'
        return out
    def stop(self, station, cars=8, cargo=None, least=0):
        b = bytearray(0x33); b[0x22] = least; b[0x23] = cars; b[0x24:0x28] = struct.pack('<I', 900); b[0x29:0x2b] = struct.pack('<H', station); b[0x2f:0x33] = struct.pack('<I', 0x3e395810)
        if cargo: b[0x28] |= 0x40; b[0] = len(cargo); b[1:1 + 4 * len(cargo)] = struct.pack(f'<{len(cargo)}i', *cargo)
        return bytes(b)
    def buy_train(self, engine, stations, cars=8):
        """a train between stations (their numbers); its number"""
        orders = self.buf(bytes(0x28)); self.fast(0x4b2ba0, orders)
        for n, s in enumerate(stations): self.fast(0x4b3160, orders, 0, n, self.stop(s, cars) if isinstance(s, int) else s)
        return self.fast(0x4b2140, engine, orders, 1, self.co)
    def speed(self, n): self.fast(0x434680, self.u32(WORLD), 0, n, 0, 0)
    # ---- industries, land, money
    TERRITORIES = 0x6cfc9c
    INDUSTRY = ('Farm', 'Mine', 'Mill', 'Plant', 'Factory', 'Brewery', 'Distillery', 'Bakery', 'LoggingCamp', 'Processor', 'Oil Well', 'OilRefinery', 'Tool and Die')
    def region(self, x, y): return self.fast(0x44e270, self.u32(0x62c120), 0, float(x), float(y))
    def has_access(self, t): return self.fast(0x424010, self.company(), 0, t) != 0
    def territories(self): return {i: self.text(self.get(self.TERRITORIES, i) + 4) for i in self.ids(self.TERRITORIES)}
    def access_price(self, t): return self.flt(0x4879f0, self.get(self.TERRITORIES, t), 0, self.co)
    def buy_access(self, t, price): self.fast(0x4c6a00, struct.pack('<4i', self.me, self.co, t, int(price)))
    def industries(self):
        """every industry: its kind, cell, owner, what it earned last year, and its price"""
        out = []; tn = getattr(self, '_bt', None)
        if tn is None: tn = self._bt = {i: self.text(self.get(BTYPES, i) + 4) for i in self.ids(BTYPES)}
        for i in self.ids(BUILDINGS):
            o = self.get(BUILDINGS, i); r = self.read(o, 0x3d4); k = tn.get(struct.unpack_from('<I', r, 0x3cc)[0], '?')
            if not any(w in k for w in self.INDUSTRY) or 'z' == k[0]: continue
            f = lambda a: struct.unpack_from('<f', r, a)[0]
            x, y = self.cell(o); out.append(dict(id=i, kind=k, x=x, y=y, owner=struct.unpack_from('<i', r, 0x276)[0], last=f(0x314) - f(0x33c) - f(0x364), price=self.flt(0x40d540, o, 0, self.co)))
        return out
    def buy_industry(self, id, price): self.fast(0x4269b0, self.company(), 0, id, float(price))
    def sell_industry(self, id, price): self.fast(0x426a10, self.company(), 0, id, float(price))
    def can_borrow(self): return self.fast(0x427590, self.company()) != 0
    def bond(self, amount=500000, years=30):
        rate = self.flt(0x425880, self.company()); self.fast(0x4c6760, struct.pack('<4if', self.me, self.co, amount, years, rate)); return rate
    def bonds(self):
        c = self.company(); n = self.i32(c + 0x5b); r = self.read(c + 0x5f, 12 * n) if n else b''; return [struct.unpack_from('<iif', r, 12 * k) for k in range(n)]
    def repay(self, k): self.fast(0x4c67d0, struct.pack('<3i', self.me, self.co, k))
    def retire(self, train): self.fast(0x513050, struct.pack('<2i', -1, train))
    def same_net(self, a, b): return self.fast(0x48e3c0, self.get(TRACKS, a), 0, b) != 0
    def route(self, train, stops):
        """new stops for a train that runs"""
        t = self.get(TRAINS, train); n = self.i32(t + 4)
        for k, s in enumerate(stops): self.fast(0x4b3160, t, 0, n + k, s if isinstance(s, bytes) else self.stop(s))
        for _ in range(n): self.fast(0x4b3000, t, 0, 0)
    def save(self, name): self.fast(0x444dd0, self.u32(WORLD), 0, name, 2)
    def advance(self, ms=132, frames=20, note=None):
        """lets time run a little; a dialog that opens is noted and answered with Enter"""
        r = self.cmd(f'run {frames} {ms}')
        for _ in range(40):
            if not self.modal(): return
            if note: note(self)
            self.key(0xd); self.cmd(f'run 4 33')
        raise RuntimeError('a dialog stays open')
    # ---- where track can lie
    def blocked(self):
        """the ground that something stands on, in quarter cells: a function (x, y) -> bool"""
        m = self.u32(0x62c120); w, h = self.i32(m + 0x215d), self.i32(m + 0x2161); p = self.u32(m + 0x2139); b = self.read(p, w * h // 8)
        def f(x, y):
            i, j = int(x * 4), int(y * 4)
            if not (0 <= i < w and 0 <= j < h): return True
            k = w * j + i; return b[k >> 3] >> (k & 7) & 1
        return f
    def corridor(self, town, q, side=1.0, half=2.3, reach=4.5):
        """a free straight strip through or beside a town, met from the point q: (start, end, distance), nearest first"""
        f = self.blocked(); out = []
        def clear(ax, ay, bx, by, wid):
            n = max(2, int(math.hypot(bx - ax, by - ay) / 0.12)); L = math.hypot(bx - ax, by - ay) or 1; nx, ny = -(by - ay) / L, (bx - ax) / L
            return not any(f(ax + (bx - ax) * t / n + nx * o, ay + (by - ay) * t / n + ny * o) for t in range(n + 1) for o in ((-wid, 0, wid) if wid < 0.6 else [k * 0.2 for k in range(int(-wid / 0.2), int(wid / 0.2) + 1)]))
        for a in range(24):
            th = a * math.pi / 12; ux, uy = math.cos(th), math.sin(th)
            for o in range(-int(reach * 4), int(reach * 4) + 1):
                cx, cy = town[0] - uy * o / 4, town[1] + ux * o / 4; s = (cx - ux * half, cy - uy * half); e = (cx + ux * half, cy + uy * half)
                v = (s[0] - q[0], s[1] - q[1]); L = math.hypot(*v) or 1; turn = math.acos(max(-1, min(1, (v[0] * ux + v[1] * uy) / L)))
                if turn > 1.0: continue
                out.append((abs(o) / 4 + turn * 1.2, s, e, (cx, cy), abs(o) / 4))
        for sc, s, e, c, d in sorted(out):
            ux, uy = (e[0] - s[0]) / (2 * half), (e[1] - s[1]) / (2 * half)
            if not clear(*s, *e, 0.3): continue
            if any(clear(c[0] - ux * 1.2 - uy * z, c[1] - uy * 1.2 + ux * z, c[0] + ux * 1.2 - uy * z, c[1] + uy * 1.2 + ux * z, 0.3) for z in (0.8, -0.8)): return s, e, d
        return None
    def way(self, f, p, q, margin=7.0, air=2):
        """points from p to q round what stands in the way (f from blocked()), `air` quarter cells of air on each side"""
        import heapq
        ring = [(a, b) for a in range(-air, air + 1) for b in range(-air, air + 1) if math.hypot(a, b) <= air + 0.3]
        free = lambda i, j: not any(f((i + a) / 4, (j + b) / 4) for a, b in ring)
        near = lambda i, j: any(math.hypot(i / 4 - c[0], j / 4 - c[1]) < 0.8 for c in (p, q)) and not f(i / 4, j / 4)
        ok = {}
        def go(i, j):
            if (i, j) not in ok: ok[i, j] = near(i, j) or free(i, j)
            return ok[i, j]
        def sight(a, b):
            n = max(1, int(math.dist(a, b) * 2)); return all(go(round(a[0] + (b[0] - a[0]) * t / n), round(a[1] + (b[1] - a[1]) * t / n)) for t in range(n + 1))
        s, e = (round(p[0] * 4), round(p[1] * 4)), (round(q[0] * 4), round(q[1] * 4))
        if sight(s, e): return [p, q]
        x0, x1, y0, y1 = min(s[0], e[0]) - margin * 4, max(s[0], e[0]) + margin * 4, min(s[1], e[1]) - margin * 4, max(s[1], e[1]) + margin * 4
        D = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]; best = {(s, -1): 0.0}; came = {}; heap = [(math.dist(s, e), s, -1)]; end = None
        while heap:
            _, c, d = heapq.heappop(heap); g0 = best[c, d]
            if c == e: end = (c, d); break
            for k, (a, b) in enumerate(D):
                t = 0 if d < 0 else min((k - d) % 8, (d - k) % 8)
                if t > 1: continue
                n = (c[0] + a, c[1] + b)
                if not (x0 <= n[0] <= x1 and y0 <= n[1] <= y1) or not go(*n): continue
                v = g0 + math.hypot(a, b) + 1.5 * t
                if v < best.get((n, k), 1e9): best[n, k] = v; came[n, k] = (c, d); heapq.heappush(heap, (v + math.dist(n, e), n, k))
        if not end: return None
        path = [end[0]]
        while end in came: end = came[end]; path.append(end[0])
        path.reverse(); out = [path[0]]; i = 0
        while i < len(path) - 1:
            j = len(path) - 1
            while j > i + 1 and not sight(path[i], path[j]): j -= 1
            out.append(path[j]); i = j
        return [p] + [(a / 4, b / 4) for a, b in out[1:-1]] + [q]
    def lay_along(self, points, start, end=None, log=None):
        """track from the piece `start` by way of the points (cells), round whatever stands there; ends at the piece `end` if given.
        (last piece, spent, how near it came to the last point)"""
        here, cash = start, self.cash(); goal = self.center(end) if end else points[-1]; f = self.blocked(); wet = self.water()
        dry = lambda p: not any((int(p[0]) + a, int(p[1]) + b) in wet for a in range(-2, 3) for b in range(-2, 3))
        via = [p for p in points[:-1] if dry(p) or math.dist(p, goal) < 6] + [goal]      # no drag ends beside water: a bridge's ramp cannot be built on
        def heading():
            c = self.center(here); n = [k for k in self.links(here)[:2] if k != -1]
            if len(n) != 1: return None
            q = self.center(n[0]); d = math.dist(c, q) or 1; return (c[0] - q[0]) / d, (c[1] - q[1]) / d
        for no, v in enumerate(via):
            last = no == len(via) - 1; tries = 0
            while tries < 12:
                c = self.center(here); left = math.dist(c, v)
                if left < (0.15 if last else 1.5): break
                w = self.way(f, c, v) or self.way(f, c, v, air=1) or [c, v]; q = w[1]; d = math.dist(c, q); moved = False
                at = [(c[0] + (q[0] - c[0]) * t / d, c[1] + (q[1] - c[1]) * t / d) for t in (d, 14, 11.5, 9.5, 8, 6.5, 5, 3.5, 2.4, 1.3) if t <= d and t <= 16]
                for x in [x for x in at if dry(x)] + [x for x in at if not dry(x)]:
                    r = self.lay(here, *x)
                    if r and math.dist(self.center(r[0]), c) > 0.2: here = r[0]; moved = True; break
                if end and self.same_net(here, end) and here != start: 
                    if math.dist(self.center(here), goal) < 2: return here, cash - self.cash(), 0.0
                if not moved:
                    h = heading(); r = h and self.lay(here, c[0] + h[0] * 1.0, c[1] + h[1] * 1.0)
                    if not r or math.dist(self.center(r[0]), c) < 0.2: break
                    here = r[0]
                tries += 1
            if log: log(no, [round(x, 1) for x in v], [round(x, 1) for x in self.center(here)], round(cash - self.cash()))
        return here, cash - self.cash(), math.dist(self.center(here), goal)
    _wet = None
    def water(self):
        """the cells with water in or beside them"""
        if self._wet is None:
            m = self.u32(0x62c120); w, h, st = self.i32(m + 0x2155), self.i32(m + 0x2159), self.i32(m + 0x15dd); p = self.u32(m + 0x165d); b = b''
            while len(b) < st * h * 3: b += self.read(p + len(b), min(200000, st * h * 3 - len(b)))
            here = {(x, y) for y in range(h) for x in range(w) if b[(st * y + x) * 3] & 7}
            self._wet = {(x + i, y + j) for x, y in here for i in (-1, 0, 1) for j in (-1, 0, 1)}
        return self._wet
