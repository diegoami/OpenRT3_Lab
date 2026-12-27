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
    def lay(self, start, x1, y1, kind=1, radius=1.0, bridge=0):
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
    def lay_path(self, points, start, end=None, step=5.0, log=None):
        """track along a line of points (cells) from the piece `start` to the piece `end`; (reached, spent)"""
        goal = self.center(end) if end else points[-1]; todo = []; run = 0.0; last = points[0]
        for p in points[1:-1]:
            # long straight stretches are cut too
            d = math.dist(last, p); n = max(1, int(d / step))
            for k in range(1, n + 1):
                q = (last[0] + (p[0] - last[0]) * k / n, last[1] + (p[1] - last[1]) * k / n); run += d / n
                if run >= step * 0.8: todo.append(q); run = 0.0
            last = p
        while todo and math.dist(todo[-1], goal) < step * 0.6: todo.pop()
        here, spent, cash = start, 0.0, self.cash()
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
