import sys
from rt3game import *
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
