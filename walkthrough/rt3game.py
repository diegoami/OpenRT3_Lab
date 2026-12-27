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
    def place(self, kind, x, y, angle=0.0, text=False):
        """a building of the company's; -1 if the game refuses it"""
        m = self.buf(struct.pack('<3f4i', x, y, angle, self.co, kind, 0, 0))
        r = self.regs(0x46ef40, 0, esi=m); return r - (1 << 32) if r >> 31 else r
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
