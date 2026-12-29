"""dump_strings.py <port> <screen> <out.tsv>: the texts built into the running original (menu, no game open), with no language file loaded.
What the fork's tools/gen_builtin_strings.py reads. The output holds texts of the game: it stays on the machine."""
import sys,os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from rt3game import *
g=RT3(int(sys.argv[1]),sys.argv[2]); g.run(3); L,A=0x6d3c84,0x6d3c94; l0,a0=g.u32(L),g.u32(A); print('language',l0)
g.w32(A,0); rows=[]; n={}
def raw(p):
    b=b''
    while b'\0' not in b: b+=g.read(p+len(b),64)
    return b.split(b'\0')[0]
for lang in (0,1,2,3,4,8,10):
    g.w32(L,lang)
    for i in range(-3,0x1300):
        p=g.fast(0x5193f0,i&0xffffffff)
        if p!=0x5c87a8: rows.append(f'{lang}\t{i}\t{p:08x}\t{raw(p).hex()}'); n[lang]=n.get(lang,0)+1
g.w32(L,l0); g.w32(A,a0); open(sys.argv[3],'w').write('\n'.join(rows)+'\n'); print(n)
