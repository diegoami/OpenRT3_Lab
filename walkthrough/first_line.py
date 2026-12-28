"""first_line.py <port:disp> <twin port:disp> <001|002> <seed> : B's first line of Italy in the original, five years, its books by the year"""
import sys,json,math,os; from first_line_talk import *
HERE=os.environ.get('FIRST_LINE','.')
from planner import Planner, carry_out
p,d=sys.argv[1].split(':'); tp,td=sys.argv[2].split(':'); game,seed=sys.argv[3],int(sys.argv[4]); tag=f'it{game}-{seed}'; out=open(f'{HERE}/{tag}.txt','w')
def say(*x): s=' '.join(str(v) for v in x); print(s,flush=True); out.write(s+'\n'); out.flush()
O=[json.loads(l).get('order') for l in open(f'{HERE}/orders/italy-{game}.orders.jsonl')][1:]; O=[o for o in O if o]
st=[o['build-trackside-station'] for o in O if 'build-trackside-station' in o]; pts=[(x/92,y/92) for x,y in next(o['build-track-path']['points'] for o in O if 'build-track-path' in o)]; sv=[o['build-service'] for o in O if 'build-service' in o]
g=RT3(int(p),d); g.run(5); g.new_scenario('Italy',seed); g.cmd('run 20 33')
while g.modal(): g.key(0xd); g.cmd('run 6 33')
found(g,lambda n:0xd); g.speed(0); g.drawing(False); g.run(3); say(tag,g.date(),'cash',round(g.cash()),'share',g.value(g.co),'buildings',g.count(BUILDINGS))
bt={g.text(g.get(BTYPES,i)+4):i for i in g.ids(BTYPES)}; S={}
SML=next(k for k in ('TudorStationSml',) if k in bt); stations=[]
for k,s in enumerate(st):
    if k==1: stations.append(dict(k=1,at=(s['at'][0]/92,s['at'][1]/92),heading=s['heading'],size='small')); continue
    c=g.cash(); at=(s['at'][0]/92,s['at'][1]/92); kept=f'{HERE}/plan-{game}.json'; K=json.load(open(kept)) if os.path.exists(kept) else None
    r=g.place_near(bt[SML],*(K['rome'] if K else (170.52,239.73)),s['heading'],reach=5); S[k]=g.station_id(r[0]); stations.append(dict(k=k,at=(r[1],r[2]),heading=s['heading'],size='small'))
    say('station',g.text(g.get(STATIONS,S[k])+0x46b),'wanted',tuple(round(v,2) for v in at),'here',tuple(round(v,2) for v in r[1:4]),'cost',round(c-g.cash()))
twin=RT3(int(tp),td); twin.run(5); pl=Planner(twin,stations,{'small':bt[SML],'medium':bt['TudorStationMed'],'large':bt['TudorStationLrg']},say)
if game=='002': pts=[(169.8,240.3),(167.3,236.6),(168.2,234.2),(171,232.3),(174.5,231.3)]+[p for p in pts if p[0]>178.4]
L=dict(ends=[('station',0),('station',1)],points=pts,track={'001':468649,'002':360090}[game],own=True); g.save('plan.gms'); c=g.cash(); pl.loud=True; plan=None
if K:
    ok=carry_out(g,K['plan'],say); say('the same drags again',ok)
    if ok: plan=K['plan']
    else: g.start('plan.gms'); g.speed(0); g.drawing(False); g.run(2)
if not plan:
    ok=None; plan=pl.plan(L,S,1946)
    if plan and plan[0]<L['track']*1.3+60000: json.dump(dict(rome=stations[0]['at'],plan=plan),open(kept,'w'))
if not plan: say('NO WAY'); sys.exit(1)
ok=ok or carry_out(g,plan,say); q=g.station_on_track(bt[SML],*stations[1]['at'],reach=7); say('second station',q and [round(v,2) for v in q[:3]]); S[1]=g.station_id(q[0]); cs=50000; say('line laid',ok,'cost',round(c-g.cash()-cs),'here without the station; B paid',L['track'],'pieces',len(g.pieces()),'joined',g.hang_together([S[0],S[1]]),'miles',round(g.flt(0x42a5d0,g.company(),0,0x25,1946),1))
c=g.cash(); eng=next(i for i,n in g.engines().items() if n.startswith('Kriegslok')); t=g.buy_train(eng,[S[0],S[1]],4); say('train',t,'cost',round(c-g.cash()))
for s in sv:
    c=g.cash(); at=(s['at'][0]/92,s['at'][1]/92); r=g.station_on_track(bt['ServiceTower' if s['serves']=='tower' else 'Maintenance'],*at,reach=15); say(s['serves'],'taken' if r else 'REFUSED',r and round(r[2],1),'cells off, cost',round(c-g.cash()))
say('begins with cash',round(g.cash())); g.save(f'{tag}.gms')
N=dict(express=1,freight=2,industry=3,misc_in=4,track=5,stations=6,trains=7,fuel=8,interest=9,overhead=0xa,salaries=0xb,misc=0xc,cash=0xd,loads=0x16,loads_ex=0x18,loads_fr=0x1a,miles_loads=0x17,breakdowns=0x13,profit=0x2b,speed=0x26)
def note(g):
    for w in (g.texts() or [])[-1:]: say('   ',g.date(),' / '.join(w).replace('\n',' ')[:260])
g.speed(5); done=1946; first=None
while g.date()[0]<1951:
    if g.i32(g.u32(WORLD)+0x19)!=5: g.speed(5)
    g.advance(66,10,note); y=g.date()[0]
    if y>done:
        c=g.company(); say('YEAR',done,json.dumps({k:round(g.flt(0x42a5d0,c,0,n,done),2) for k,n in N.items()})); done=y
say('END',g.date(),'cash',round(g.cash()),'trains',g.count(TRAINS)); g.save(f'{tag}-end.gms')
