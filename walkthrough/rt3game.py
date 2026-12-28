"""The game's lists and actions by name, over rt3.py. Addresses are places in RT3.exe 1.05 / 1.06 (one layout)."""
from rt3 import *
import math
BUILDINGS, BTYPES, CITIES, COMPANIES, PLAYERS, STATIONS, TRACKS, TRAINS, CARGO = 0x62b26c, 0x62b2fc, 0x62bae0, 0x62be10, 0x6ceb9c, 0x6cec20, 0x6cfca8, 0x6cfcbc, 0x62ba8c
APP, WORLD, NEWGAME, CAMERA = 0x6cec74, 0x6cec78, 0x6cec7c, 0x62be68

class Lost(Fault): pass      # a preview of the original can delete the real piece it began from

class RT3(Game):
    restore = None
    def seed(self, n):
        self.cmd('ms 1000000'); self.write(self.u32(APP) + 0x2c7, b'\0')      # (the loading picture: never drawn twice, whatever was shown last)
        self.w32(0x62431c, n * 0x9E3779B1 + 0x13572468); self.w32(0x624324, n * 0x85EBCA6B + 0x2468ace0); self.std(0x5a299e, 0x1357 + n)
    def start(self, scenario, seed=1):
        """A new game of a map, or a save, as from the menu; both random generators set."""
        ng = self.u32(NEWGAME); new = '.gmp' in scenario; self.w32(ng + 1, 3 if new else 5); self.write(ng + 0x97, bytes([new])); self.write(ng + 0x11, scenario.encode('latin-1').ljust(0x32, b'\0'))
        self.seed(seed); self.fast(0x482ec0, self.u32(APP), 0, 1, 0)
    def date(self):
        b = self.read(self.u32(WORLD) + 0xd, 6); return b[0] | b[1] << 8, b[2], b[4]
    def cell(self, o): return self.flt(0x455800, o), self.flt(0x455810, o)
    def text(self, a, n=48): return self.read(a, n).split(b'\0')[0].decode('latin-1')
    def new_scenario(self, name, seed=1, tries=400):
        """From the main menu: picks the map as the New Scenario page does (its start year and terms) and starts it."""
        app = self.u32(APP); setup = self.u32(app + 0xc); self.w32(app + 0x6c, 1)  # the page's folder is maps; the save keeps the map's bare file name
        self.fast(0x502220, setup, 0, f'{name}.gmp', name, 1)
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
        all = self.pieces(); near = sorted((math.dist(p[:2], (x, y)), i) for i, p in all.items())
        for d, i in near:
            if d > reach: break
            cx, cy, k = all[i]
            if -1 in k[:2]: continue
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
    def each(self, coll, *ranges):
        """number -> bytes of every object of a list, in one go"""
        r = self.cmd(f'each {coll:x} ' + ' '.join(f'{v:x}' for v in ranges)); return {int(p[0], 16): bytes.fromhex(p[1]) for p in (q.split(':') for q in r.split())}
    def pieces(self):
        """every track piece: number -> (middle x, middle y, its links)"""
        out = {}
        for i, b in self.each(TRACKS, 0x14, 48, 0x206, 12, 0x22e, 1).items():
            if b[60] != self.co: continue          # a rival's
            c = struct.unpack_from('<12f', b, 0); out[i] = ((c[0] + c[3] + c[6] + c[9]) / 368, (c[2] + c[5] + c[8] + c[11]) / 368, struct.unpack_from('<3i', b, 48))
        return out
    def center(self, i):
        c = struct.unpack('<12f', self.read(self.get(TRACKS, i) + 0x14, 48)); return (c[0] + c[3] + c[6] + c[9]) / 368, (c[2] + c[5] + c[8] + c[11]) / 368
    WOOD, STONE, STEEL = 3, 1, 0
    TUNNELS, BRIDGES = 0, 2     # how readily the tool takes one: 0 never, 1 rare, 2 average, 3 common; the player sets both
    VIEW = 150.0            # the point of view a drag is given: this high above its target, in units
    def lay(self, start, x1, y1, kind=1, radius=1.0, bridge=WOOD):
        """track from the piece `start` to a point, as one drag of the tool does; the last piece and its price, or None"""
        x0, y0 = self.center(start); a = lambda v: struct.pack('<f', v)
        m = bytearray(0x4c); m[0:4] = struct.pack('<i', self.me); m[4] = self.co; m[5] = kind; m[6:10] = struct.pack('<i', 1)
        m[0xa:0xe] = a(x0); m[0xe:0x12] = a(y0); m[0x12:0x16] = struct.pack('<i', start); m[0x16:0x1a] = a(radius)
        m[0x1a:0x1e] = a(x1); m[0x1e:0x22] = a(y1); m[0x22:0x2e] = struct.pack('<3f', x1 * 92, self.VIEW, y1 * 92)
        app = self.u32(APP); m[0x46] = self.TUNNELS; m[0x47] = self.BRIDGES; m[0x48] = bridge; m[0x49] = self.u32(app + 0x144) & 255; m[0x4a] = 0
        T = self.u32(TRACKS); self.write(T + 0x118, bytes(5)); self.write(T + 0x125, b'\xff' * 16); self.w32(T + 0x169, 0xbf800000)     # the tool let go of, or the last drag still counts
        ok = self.regs(0x46f0a0, eax=0, ecx=self.buf(bytes(m)))
        if not ok: return None
        cost = self.f32(0x6ce998)
        return self.i32(self.u32(TRACKS) + 0x125), cost
    def links(self, i): return struct.unpack('<3i', self.read(self.get(TRACKS, i) + 0x206, 12))
    def free_ends(self): return [i for i, p in self.pieces().items() if min(p[2][:2]) == -1]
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
    def buy_access(self, t, price): self.fast(0x424030, self.company(), 0, t, 1); self.book(0xd, -int(price))
    def industries(self):
        """every industry that nobody owns and that earned something last year: kind, cell, earnings, price"""
        out = []; tn = getattr(self, '_bt', None)
        if tn is None: tn = self._bt = {i: self.text(self.get(BTYPES, i) + 4) for i in self.ids(BTYPES)}
        for i, r in self.each(BUILDINGS, 0x276, 4, 0x314, 4, 0x33c, 4, 0x364, 4, 0x3cc, 4).items():
            own, a, b, c, t = struct.unpack('<ifffI', r); k = tn.get(t, '?')
            if own == 0 and a - b - c > 0 and any(w in k for w in self.INDUSTRY):
                o = self.get(BUILDINGS, i); x, y = self.cell(o); out.append(dict(id=i, kind=k, x=x, y=y, owner=0, last=a - b - c, price=self.flt(0x40d540, o, 0, self.co)))
        return out
    def buy_industry(self, id, price): self.fast(0x4269b0, self.company(), 0, id, float(price))
    def sell_industry(self, id, price): self.fast(0x426a10, self.company(), 0, id, float(price))
    def own(self): return sum(b[0] == self.co for b in self.each(TRACKS, 0x22e, 1).values())
    def hang_together(self, stations):
        """True if one railway leads to all of these stations of ours"""
        at = [self.u32(self.get(STATIONS, k) + 8) for k in stations if self.valid(k, STATIONS)]
        return len(at) == len(stations) and all(self.valid(n, TRACKS) for n in at) and all(self.same_net(at[0], n) for n in at[1:])
    def stops_of(self, train):
        o = self.get(TRAINS, train); n = self.i32(o + 4); q = self.u32(o); return [struct.unpack('<H', self.read(q + 0x33 * j + 0x29, 2))[0] for j in range(n)]
    def stray(self):
        """our trains whose stops do not hang together: number -> stops"""
        return {t: v for t in self.ids(TRAINS) for v in [self.stops_of(t)] if v and not self.hang_together(sorted(set(v)))}
    def apart(self, towns):
        """the goal's towns by the railway they lie on: one group if all are joined; a town without a station stands alone"""
        at = {self.text(self.get(STATIONS, k) + 0x46b): self.u32(self.get(STATIONS, k) + 8) for k in self.ids(STATIONS)}; out = []
        for t in towns:
            q = next((q for q in out if t in at and q[0] in at and self.same_net(at[q[0]], at[t])), None)
            if q: q.append(t)
            else: out.append([t])
        return out
    def value(self, i): return self.flt(0x424fd0, self.get(COMPANIES, i), 0, 0, 0)
    def offer(self, target, price):
        """asks the shareholders of another company: the game's own vote; True if it is ours afterwards"""
        self.write(0x6d10cc, struct.pack('<H', price)); self.write(0x6d10d0, struct.pack('<i', target)); self.write(0x6d10d4, struct.pack('<i', self.co))
        self.said = []; n0 = [0]; done = []
        def line():
            a = self.f.readline().strip()
            if not a: raise OSError('the game is gone')
            return a
        self.s.sendall(b'call 4ebd10 f i\n')          # its result window opens inside the call: that is answered while the call runs
        for _ in range(60):
            for c in ('run 2 33', 'post 100 d 1', 'run 1 33', 'post 101 d c0000001', 'run 1 33'):
                self.s.sendall((c + '\n').encode()); a = line()
                if not a.startswith('ok'): done.append(a); a = line()
            if done: break
            if not self.said: self.said = self.texts() or [[]]
        return not self.valid(target, COMPANIES) or self.i32(self.get(COMPANIES, target) + 0x3f) == 0
    def chairman(self): return self.get(PLAYERS, self.me)
    def can_buy_shares(self, n): return self.fast(0x476ff0, self.chairman(), 0, self.co, 0, n) & 255 != 0
    def buy_shares(self, n): self.fast(0x477110, self.chairman(), 0, self.co, n, 0, 0)
    def held(self): return self.i32(self.chairman() + 0x15d + self.co * 4), self.i32(self.company() + 0x47)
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
            self.key(0x1b if any('Upgrade selected trains:' in x for w in self.texts() or [] for x in w) else 0xd); self.cmd(f'run 4 33')
        raise RuntimeError('a dialog stays open')
    # ---- where track can lie
    def blocked(self):
        """the ground that something stands on, in quarter cells: a function (x, y) -> bool"""
        m = self.u32(0x62c120); w, h = self.i32(m + 0x215d), self.i32(m + 0x2161); p = self.u32(m + 0x2139); n = w * h // 8 + 1; b = b''.join(self.read(p + k, min(0x8000, n - k)) for k in range(0, n, 0x8000))
        def f(x, y):
            i, j = int(x * 4), int(y * 4)
            if not (0 <= i < w and 0 <= j < h): return True
            k = w * j + i; return b[k >> 3] >> (k & 7) & 1
        return f
    def corridor(self, town, q, half=2.3, reach=4.5, onward=None):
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
                on = 0.0
                if onward:          # where the next line will go from here
                    v = (onward[0] - e[0], onward[1] - e[1]); L = math.hypot(*v) or 1; on = math.acos(max(-1, min(1, (v[0] * ux + v[1] * uy) / L)))
                out.append((abs(o) / 4 + turn * 1.2 + on * 2.0, s, e, (cx, cy), abs(o) / 4))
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
    def lay_along_old(self, points, start, end=None, log=None):
        """track from the piece `start` by way of the points (cells), round whatever stands there; ends at the piece `end` if given.
        (last piece, spent, how near it came to the last point)"""
        here, cash = start, self.cash(); goal = self.center(end) if end else points[-1]; f = self.blocked(); wet = self.water()
        dry = lambda p: not any((int(p[0]) + a, int(p[1]) + b) in wet for a in range(-2, 3) for b in range(-2, 3))
        via = [p for p in points[:-1] if dry(p) or math.dist(p, goal) < 9] + [goal]      # no drag ends beside water: a bridge's ramp cannot be built on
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
                for x in [x for x in at if dry(x)] + [x for x in at if not dry(x) and math.dist(x, goal) < 9]:
                    r = self.lay(here, *x)
                    if r and math.dist(self.center(r[0]), c) > 0.2: here = r[0]; moved = True; break
                if end and self.same_net(here, end) and here != start: 
                    if math.dist(self.center(here), goal) < 2: return here, cash - self.cash(), 0.0
                if not moved:
                    h = heading(); r = h and here != start and dry((c[0] + h[0], c[1] + h[1])) and self.lay(here, c[0] + h[0] * 1.0, c[1] + h[1] * 1.0)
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
    _redraw = None
    def drawing(self, on):
        """off: the game computes and does not paint, many times faster"""
        a = 0x482160
        if self._redraw is None:
            b = self.read(a, 5)
            if b[0] == 0xe9: a = (a + 5 + struct.unpack('<i', b[1:])[0]) & 0xffffffff; b = self.read(a, 1)      # OpenRT3 has its own function in place of the game's
            elif b[0] == 0xc3: b = b'\x56'           # another program had switched it off
            self._redraw = (a, b[:1])
        a, b = self._redraw; self.write(a, b if on else b'\xc3')
    def picture(self, path):
        """a picture, also while the game does not paint"""
        off = self._redraw is not None and self.read(0x482160, 1) == b'\xc3'
        if off: self.drawing(True)
        self.run(3, 1); self.shot(path, False)
        if off: self.drawing(False)
    # ---- the tool's own preview, as a player sees it while dragging
    def preview(self, start, x1, y1, kind=1, bridge=3):
        """what a drag from the piece `start` to a point would give: (where it ends, its price), or None. Nothing is laid."""
        T = self.u32(TRACKS); app = self.u32(APP); x0, y0 = self.center(start); a = lambda v: struct.pack('<f', v)
        self.fast(0x495480, T); self.w32(app + 0x138, bridge); self.w32(app + 0x13c, self.BRIDGES); self.w32(app + 0x140, self.TUNNELS)
        self.write(T + 0x9c, bytes(4)); self.write(T + 0x1d1, bytes(4)); self.write(T + 0x118, struct.pack('<i', 1) + b'\0' + a(x0) + a(y0) + struct.pack('<iii', start, -1, -1))
        self.fast(0x495580, T, 0, self.get(TRACKS, start))
        n = self.count(TRACKS); r = self.fast(0x4a04c0, T, 0, float(x1), float(y1), 0, self.co, kind, 1.0, 0); cost = self.f32(T + 0x1d1); r -= (r >> 31) << 32
        end = self.center(r) if r != -1 and self.valid(r, TRACKS) else None; plain = end and self.u32(self.get(TRACKS, r) + 0x226) == 0; made = self.count(TRACKS) - n
        self.std(0x50dab0)
        if self.u32(T + 0x125) == start: self.w32(T + 0x125, 0xffffffff)      # the piece it began from is real track: not to be cleared with the preview
        try: self.fast(0x4a00b0, T)
        except Fault: raise Lost('the preview broke')
        if not self.valid(start, TRACKS): raise Lost(f'{x1:.1f} {y1:.1f}')
        return (end, cost, made, plain) if end else None
    def lay_along(self, points, start, end=None, log=None, worth=26000.0, avoid=(), sides=0):
        """track from the piece `start` by way of the points (cells) to the last of them, or to the piece `end`: at each step the
        drag that the tool's own preview shows to bring most for its price. (last piece, spent, how near it came)"""
        here, cash, f, wet = start, self.cash(), self.blocked(), self.water(); goal = self.center(end)[:2] if end else points[-1]
        dry = lambda p: not any((int(p[0]) + a, int(p[1]) + b) in wet for a in range(-2, 3) for b in range(-2, 3))
        g = [self.center(here)]; pts = list(points[:-1]) + [goal]
        n = [k for k in self.links(here)[:2] if k != -1]
        if len(n) == 1:            # a free end points somewhere: out of it in a curve towards the line
            c = g[0]; q = self.center(n[0]); h = math.atan2(c[1] - q[1], c[0] - q[0]); to = next((p for p in pts if math.dist(p, c) > 6), pts[-1])
            turn = (math.atan2(to[1] - c[1], to[0] - c[0]) - h + math.pi) % (2 * math.pi) - math.pi
            if abs(turn) > 0.6:
                arcs = []
                for side in (1, -1):
                    for R in (2.6, 3.6, 5.0):
                        x, y, a, out, hit = c[0], c[1], h, [], 0
                        for k in range(60):
                            x += 0.6 * math.cos(a); y += 0.6 * math.sin(a); a += side * 0.6 / R; hit += bool(f(x, y)); out.append((x, y))
                            d = (math.atan2(to[1] - y, to[0] - x) - a + math.pi) % (2 * math.pi) - math.pi
                            if abs(d) < 0.12: break
                        arcs.append((hit * 6 + len(out) * 0.6 + math.dist((x, y), to), out))
                out = min(arcs)[1]; g += out[1::2]; pts = [p for p in pts[:-1] if math.dist(p, c) > math.dist(out[-1], c)] + [goal]
        for p in pts:
            if math.dist(p, g[-1]) < 0.3: continue
            w = self.way(f, g[-1], p) or self.way(f, g[-1], p, air=1) or [g[-1], p]; g += w[1:]
        arc = [0.0]
        for a, b in zip(g, g[1:]): arc.append(arc[-1] + math.dist(a, b))
        def at(t):
            t = max(0.0, min(arc[-1], t)); k = next(k for k in range(1, len(arc)) if arc[k] >= t - 1e-9); u = (t - arc[k - 1]) / ((arc[k] - arc[k - 1]) or 1); a, b = g[k - 1], g[k]
            L = math.dist(a, b) or 1; return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        def where(p, frm):          # how far along the guide a place is, looking a little back and ahead
            best = min((math.dist(at(t / 2)[:2], p), t / 2) for t in range(max(0, int(frm * 2) - 8), int(min(arc[-1], frm + 24) * 2) + 2)); return best[1], best[0]
        t, bad, poison = 0.0, 0, []
        for _ in range(90):
            c = self.center(here)
            if math.dist(c, goal) < 0.4 or end and here != start and self.same_net(here, end) and math.dist(c, goal) < 2: break        # there
            best = None; left = arc[-1] - t
            for d in (17, 14, 11, 9, 7, 5.5, 4, 3, 2, 1.2):
                if d > left + 0.5 and d > 1.3 and d - left > 1.5: continue
                for o in (0, .8, -.8, 1.8, -1.8, 3.5, -3.5, 6, -6):
                    if abs(o) > d * 0.7: continue
                    x, y, nx, ny = at(t + d); q = (x + nx * o, y + ny * o)
                    if d >= left: q = goal
                    turn = math.atan2(q[1] - c[1], q[0] - c[0])
                    if any(math.dist(c, b) < 0.3 and abs((turn - a + math.pi) % (2 * math.pi) - math.pi) < 0.22 for b, a in poison): continue
                    try: r = self.preview(here, *q)
                    except Lost:
                        if not self.restore or len(poison) > 60: raise
                        poison.append((c, turn)); here = self.restore(); continue        # nothing more in that direction from here
                    if not r or r[2] < 2: continue
                    e, cost = r[0], r[1]; near = math.dist(e, goal)
                    if any(math.dist(e, b) < 0.9 for b in avoid): continue       # it led nowhere before
                    if near > 0.6 and not r[3]: continue                         # the foot of a bridge cannot be built on from
                    if math.dist(e, q) > 0.6 and near > 0.6: 
                        if math.dist(e, c) < 2.5: continue
                        cost += 40000                                  # it stopped short: something stands there
                    u, off = where(e, t); v = (u - t) * worth - cost - off * 9000
                    if best is None or v > best[0]: best = (v, q, u, cost)
                if best and best[0] > 0 and d <= 9: break
            if not best or best[0] < -150000: bad += 1
            if not best and sides < 3 and (end is None or here != end):       # stuck: a side step to where the way is open, and on from there
                side = None
                for d in (3, 5, 8, 12):
                    for a in range(0, 360, 20):
                        turn = math.radians(a); q = (c[0] + d * math.cos(turn), c[1] + d * math.sin(turn))
                        if any(math.dist(c, b) < 0.3 and abs((turn - z + math.pi) % (2 * math.pi) - math.pi) < 0.22 for b, z in poison): continue
                        try: r = self.preview(here, *q)
                        except Lost:
                            if not self.restore or len(poison) > 60: raise
                            poison.append((c, turn)); here = self.restore(); continue
                        if not r or r[2] < 2 or not r[3] or math.dist(r[0], c) < 2.2 or any(math.dist(r[0], b) < 0.9 for b in avoid): continue
                        v = -math.dist(r[0], goal) * 9000 - r[1] - (30000 if math.dist(r[0], q) > 0.6 else 0)
                        if side is None or v > side[0]: side = (v, q, r[1])
                if side and self.cash() > side[2]:
                    r = self.lay(here, *side[1])
                    if r and math.dist(self.center(r[0]), c) > 1:
                        here = r[0]; c = self.center(here); rest = [p for p in points[:-1] if math.dist(p, goal) < math.dist(c, goal) - 2]
                        end2, _, off = self.lay_along(rest + [points[-1]], here, end, log, worth, avoid, sides + 1); return end2, cash - self.cash(), off
            if not best: break
            if self.cash() < best[3]: break                            # a player's tool would refuse it
            r = self.lay(here, *best[1])
            if not r or math.dist(self.center(r[0]), c) < 0.3: break
            here, t = r[0], best[2]
            if log: log([round(x, 1) for x in best[1]], [round(x, 1) for x in self.center(here)], round(t, 1), 'of', round(arc[-1], 1), round(cash - self.cash()))
        return here, cash - self.cash(), math.dist(self.center(here), goal)
    def texts(self):
        """the words in the open windows, the top window first"""
        out = []; m = self.u32(0x6d401c); w = self.u32(m + 4); k = 0
        while w and k < 20:
            c = self.u32(w + 0x74); line = []; n = 0
            while c and n < 200:
                kind = struct.unpack('<H', self.read(c + 6, 2))[0]
                p = self.u32(c + 0xba) if kind == 2 else (self.u32(c + 0xce) or self.u32(c + 0xb2)) if kind == 1 else 0
                if p > 0x10000:
                    try: t = self.text(p, 1200)
                    except Fault: t = ''
                    if len(t) > 2: line.append(t)
                c = self.u32(c + 0x8a); n += 1
            if line: out.append(line)
            w = self.u32(w + 0x54); k += 1
        return out
    def heights(self):
        """the ground's height in the middle of every cell, a list of columns"""
        m = self.u32(0x62c120); w, h = self.i32(m + 0x2155), self.i32(m + 0x2159); return [[self.flt(0x448bd0, m, 0, x + 0.5, y + 0.5) for y in range(h)] for x in range(w)]
    def gentle(self, p, q, hs, margin=30):
        """a way from p to q over the gentlest ground, a point every few cells"""
        import heapq
        wet = self.water(); s, e = (int(p[0]), int(p[1])), (int(q[0]), int(q[1])); X, Y = len(hs), len(hs[0]); f = self.blocked()
        x0, x1, y0, y1 = max(1, min(s[0], e[0]) - margin), min(X - 2, max(s[0], e[0]) + margin), max(1, min(s[1], e[1]) - margin), min(Y - 2, max(s[1], e[1]) + margin)
        best = {s: 0.0}; came = {}; heap = [(0.0, s)]; done = set()
        while heap:
            _, c = heapq.heappop(heap)
            if c in done: continue
            done.add(c)
            if c == e: break
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    n = (c[0] + a, c[1] + b)
                    if (a, b) == (0, 0) or not (x0 <= n[0] <= x1 and y0 <= n[1] <= y1): continue
                    d = math.hypot(a, b); sl = abs(hs[n[0]][n[1]] - hs[c[0]][c[1]]) / (92 * d)
                    if sl > 0.75: continue
                    v = best[c] + d * (1 + (sl / 0.18) ** 2) + (2.5 if n in wet else 0) + (1.5 if f(n[0] + .5, n[1] + .5) else 0)
                    if v < best.get(n, 1e9): best[n] = v; came[n] = c; heapq.heappush(heap, (v + math.dist(n, e), n))
        if e not in came: return None
        way = [e]
        while way[-1] in came: way.append(came[way[-1]])
        way.reverse(); return [p] + [(x + .5, y + .5) for x, y in way[2:-2:3]] + [q]
