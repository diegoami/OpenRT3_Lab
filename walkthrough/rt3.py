"""The outside half of rt3drv.dll: reads and calls the running game (see rt3drv.c)."""
import socket, struct, subprocess, time

def fbits(x): return struct.unpack('<I', struct.pack('<f', x))[0]

class Fault(Exception): pass

class Game:
    def __init__(self, port=7300, display=None, wait=120):
        t = time.time()
        while True:
            try: self.s = socket.create_connection(('127.0.0.1', port), 5); break
            except OSError:
                if time.time() - t > wait: raise
                time.sleep(0.5)
        self.s.settimeout(600); self.f = self.s.makefile('r'); self.display = display; self._scratch = None
    def cmd(self, line, strict=True):
        self.s.sendall((line + '\n').encode()); a = self.f.readline()
        if not a: raise EOFError('the game is gone')
        a = a.rstrip('\n')
        if a.startswith('!') and strict: raise Fault(line[:200] + ' -> ' + a)
        return a
    def read(self, a, n): return bytes.fromhex(self.cmd(f'r {a:x} {n}'))
    def u32(self, a): return struct.unpack('<I', self.read(a, 4))[0]
    def i32(self, a): return struct.unpack('<i', self.read(a, 4))[0]
    def f32(self, a): return struct.unpack('<f', self.read(a, 4))[0]
    def write(self, a, b): self.cmd(f'w {a:x} {b.hex()}')
    def w32(self, a, v): self.write(a, struct.pack('<I', v & 0xffffffff))
    def alloc(self, n): return int(self.cmd(f'alloc {n}'), 16)
    def buf(self, b):
        """bytes put where the game can read them (a ring of scratch memory)"""
        if self._scratch is None: self._scratch = self.alloc(1 << 20); self._at = 0
        if self._at + len(b) + 16 > 1 << 20: self._at = 0
        a = self._scratch + self._at; self.write(a, b); self._at += (len(b) + 31) & ~15; return a
    def words(self, args):
        out = []
        for x in args:
            if isinstance(x, float): out.append('%x' % fbits(x))
            elif isinstance(x, (bytes, bytearray)): out.append('%x' % self.buf(bytes(x)))
            elif isinstance(x, str): out.append('%x' % self.buf(x.encode('latin-1') + b'\0'))
            else: out.append('%x' % (x & 0xffffffff))
        return ' '.join(out)
    def fast(self, fn, *args): return int(self.cmd(f'call {fn:x} f i {self.words(args)}'), 16)
    def std(self, fn, *args): return int(self.cmd(f'call {fn:x} s i {self.words(args)}'), 16)
    def flt(self, fn, *args): return float(self.cmd(f'call {fn:x} f f {self.words(args)}'))
    def regs(self, fn, *stack, eax=0, ecx=0, edx=0, esi=0, edi=0, ebx=0):
        r = self.words((eax, ecx, edx, esi, edi, ebx)); return int(self.cmd(f'calle {fn:x} {r} {self.words(stack)}'), 16)
    def run(self, n=1, ms=33): return self.cmd(f'run {n} {ms}')
    # the game's lists: the pointer to one is at a fixed place
    def count(self, coll): c = self.u32(coll); return self.fast(0x517cf0, c) if c else 0
    def ids(self, coll):
        c = self.u32(coll); return [self.fast(0x518380, c, 0, i, 0) for i in range(self.fast(0x517cf0, c))] if c else []
    def get(self, coll, id): return self.fast(0x518140, self.u32(coll), 0, id)
    # mouse and keys
    def mouse(self, x, y): self.cmd(f'mouse {x} {y}'); self.cmd(f'post 200 0 {(y << 16) | x:x}')
    def click(self, x, y, up=3):
        p = (y << 16) | x; self.mouse(x, y); self.run(2); self.cmd(f'post 201 1 {p:x}'); self.run(up); self.cmd(f'post 202 0 {p:x}'); self.run(3)
    def key(self, vk): self.cmd(f'post 100 {vk:x} 1'); self.run(1); self.cmd(f'post 101 {vk:x} c0000001'); self.run(1)
    def shot(self, path, now=True):
        """the screen as a picture; with now=False a raw one (<path>.xwd), made in a tenth of the time, to be turned into PNG later"""
        if now: subprocess.run(['import', '-display', f':{self.display}', '-window', 'root', path], check=True)
        else: subprocess.run(['xwd', '-silent', '-root', '-display', f':{self.display}', '-out', path + '.xwd'], check=True)
