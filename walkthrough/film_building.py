"""build.py <pickle> <out> <line:save> ... : lays the lines of a finished game again before the camera, drag by drag"""
import sys,os,pickle,subprocess,math; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from rt3game import *
g=RT3(7302,92); g.run(5); bt={g.text(g.get(BTYPES,i)+4):i for i in g.ids(BTYPES)} if g.u32(WORLD) else None
todo,lines,stations,S,*_=pickle.load(open(sys.argv[1],'rb')); out=sys.argv[2]; os.makedirs(out,exist_ok=True)
SIZE={'small':'TudorStationSml','medium':'TudorStationMed','large':'TudorStationLrg'}
def shot(n,k): subprocess.run(f"xwd -silent -root -display :92 | convert xwd:- -crop 1280x984+0+20 +repage -quality 92 {out}/{n:02d}-{k:03d}.jpg",shell=True)
def DAY():          # the game's own setting: a fixed hour of the day
    g.std(0x482880,1,11)
for a in sys.argv[3:]:
    n,save=a.split(':'); n=int(n); L=lines[n]; plan=L['plan']; k=0
    if g.u32(WORLD): g.menu()
    g.drawing(False); g.start(save+'.gms'); g.speed(0); g.advance(33,1); g.speed(1); g.advance(33,20); bt={g.text(g.get(BTYPES,i)+4):i for i in g.ids(BTYPES)}
    g.drawing(True); g.speed(1); g.TUNNELS=plan[3][4]; mine={}; ok=True
    x,y=g.center(plan[1][0][0]); g.look(x,y,-14); g.run(3,33)
    zoom=float(os.environ.get('ZOOM','4')); g.look(x,y,int(zoom)); g.run(4,33)
    DAY(); g.speed(1)
    for q in range(6): g.look(x,y,0); g.cmd('run 2 33'); shot(n,k); k+=1
    for s,x,y,piece,end in plan[1]:
        s=mine.get(s,s); r=g.valid(s,TRACKS) and g.lay(s,x,y)
        if not r: print(n,'drag refused',s,x,y); ok=False; break
        off=math.dist(g.center(r[0]),end); mine[piece]=r[0]
        if off>0.4: print(n,'lands elsewhere by',round(off,2))
        a0=g.center(s); b0=g.center(r[0]); m=max(3,int(math.dist(a0,b0)/1.6))
        for q in range(m): g.look(a0[0]+(b0[0]-a0[0])*(q+1)/m,a0[1]+(b0[1]-a0[1])*(q+1)/m); g.cmd('run 2 33'); shot(n,k); k+=1
    st=plan[2]
    if ok and st:
        r=g.station_on_track(bt[SIZE[stations[st[0]]['size']]],*stations[st[0]]['at'],reach=7); print(n,'station',bool(r))
        x,y=stations[st[0]]['at']
        for q in range(16): g.look(x,y); g.cmd('run 2 33'); shot(n,k); k+=1
    if n==13:                    # the last line: the game goes on by itself to the medal
        g.speed(3); w=0
        for q in range(170):
            t=[x for w_ in g.texts() or [] for x in w_]; shot(n,k); k+=1
            if any('GOLD!' in x for x in t):
                for z in range(40): shot(n,k); k+=1
                break
            g.cmd('run 6 33')
            if g.modal() or any('Zurich connected' in x for x in t):
                for z in range(18): shot(n,k); k+=1
                g.key(0xd)
    print(n,save,g.date(),'drags',len(plan[1]),'frames',k,ok,flush=True)
