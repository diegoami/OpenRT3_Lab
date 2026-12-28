import sys,subprocess,math; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from rt3game import *
g=RT3(7302,92); g.run(5)
T={'Trieste':(244.9,37.9),'Venice':(182.8,18.3),'Milan':(46.9,21.5),'Bergamo':(67.6,39),'Trento':(129,70.2),'Bolzano':(141.3,99.7),'Munich':(150.5,228.7),'Innsbruck':(142.8,160.6),'Rottweil':(28.6,232.2)}
for no,(save,town) in enumerate([('p3-1877','Milan'),('p3-1881','Venice'),('p3-1884','Trento'),('p3-1888','Innsbruck'),('p3-1891','Munich'),('p3-1893','Rottweil')]):
    if g.u32(WORLD): g.menu()
    g.drawing(False); g.start(save+'.gms'); g.speed(0); g.advance(33,1); g.speed(5); g.advance(66,30); best=None
    for t in g.ids(TRAINS):
        c=g.i32(g.get(TRAINS,t)+0x41)
        if c>0:
            d=math.dist(g.cell(g.get(0x62ba84,c)),T[town]); best=min(best or (9e9,),(d,t,c))
    g.drawing(True); g.std(0x482880,1,11); g.speed(2); c=best[2]; pos=lambda: g.cell(g.get(0x62ba84,c)); x,y=pos(); g.look(x,y,-14); g.run(3,33); g.look(x,y,1); g.run(8,33)
    for k in range(60):
        g.look(*pos()); g.cmd('run 2 33'); subprocess.run(f"xwd -silent -root -display :92 | convert xwd:- -crop 1280x984+0+20 +repage -quality 92 bf/{50+no}-{k:03d}.jpg",shell=True)
    print(no,save,town,best,g.date(),flush=True)
