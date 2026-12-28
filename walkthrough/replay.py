"""Plays a recording of rt3engine's bot in the original program, adapting where the game differs.

    replay.py <recording folder> <port> <display> <out folder> [--first <line>] [--seed n] [--until year]

What is kept: the lines and their way, the order of things, the locomotives, the stops, the kinds of industry.
What is adapted: a line waits until it can join the company's track (a rule of some maps); a station takes the
nearest free place; an industry is the best of the same kind that stands here; and whatever costs money waits
until there is enough of it, in the order of the recording."""
import sys, json, collections, os, time, pickle
from rt3game import *
from planner import Planner, carry_out
a = sys.argv; rec, port, disp, out = a[1], int(a[2]), a[3], a[4]; opt = dict(zip(a[5::2], a[6::2]))
os.makedirs(out, exist_ok=True); seed = int(opt.get('--seed', 1)); first = int(opt.get('--first', 0)); until = int(opt.get('--until', 1901))
Y0 = int(opt.get('--start', 1875)); C = 92.0; log = open(f'{out}/log.txt', 'w')
def say(*x):
    s = ' '.join(str(v) for v in x); print(s, flush=True); log.write(s + '\n'); log.flush()

# ---- the recording, without what was tried and taken back
raw = [json.loads(l) for l in open(f'{rec}/orders.jsonl')][1:]; dec = {d['seq'] - 1: d for d in json.load(open(f'{rec}/decisions.json')) if d.get('seq')}; kept = []
meant = {}   # what each order meant (dump of our own replay): kind of industry, price
for l in open(opt['--meant']) if '--meant' in opt else []:
    d = json.loads(l)
    if 'n' in d: meant[d['n']] = d
for n, o in enumerate(raw):
    (k, v), = o['order'].items()
    if k == 'remove-last-build': kept.pop()
    else: kept.append(dict(n=n, tick=o['at_tick'], kind=k, v=v, cash=dec[n]['cash_before'], after=dec[n]['cash_after']))
stations, paths, lines, items = [], [], [], []
# what a railway bought in the recording brings with it: its stations by town, and its track. The name tells which one it is here
RIVALS = {'Britain': {3: ('Birmingham & Northampton', [('Northampton', (200.0, 145.4)), ('Birmingham', (178.2, 155.9))], 1, 2), 2: ('Liverpool & Manchester', [], 0, 5)}}.get(opt.get('--map'), {})
for o in kept:
    k, v = o['kind'], o['v']
    if k == 'build-trackside-station':
        stations.append(dict(k=len(stations), at=(v['at'][0] / C, v['at'][1] / C), heading=v['heading'], size=v.get('size', 'small'), cost=o['cash'] - o['after'])); paths.append(('station', len(stations) - 1))
    elif k == 'build-track-path':
        ends = []
        for j, p in zip(v['joins'], (v['points'][0], v['points'][-1])):
            (w, e), = j.items(); t = paths[e['path']]
            ends.append(('station', t[1]) if t[0] == 'station' else ('at', (p[0] / C, p[1] / C)))
        L = dict(k=len(lines), ends=ends, points=[(x / C, y / C) for x, y in v['points']], tick=o['tick'], done=False)
        L['cost'] = o['cash'] - o['after'] + sum(stations[e[1]]['cost'] for e in ends if e[0] == 'station' and not any(('station', e[1]) in M['ends'] for M in lines))
        L['track'] = o['cash'] - o['after']; lines.append(L); paths.append(('line', L['k'])); items.append(dict(o, kind='line', line=L))
    else:
        if k == 'offer-merger' and v['company'] in RIVALS:
            _, towns, tracks, _ = RIVALS[v['company']]; paths += [('place', p) for _, p in towns] + [('place', None)] * tracks
        if k == 'build-service': o['at'] = (v['at'][0] / C, v['at'][1] / C)
        items.append(o)
buys = 0; skipped = []
for i in items:
    if i['kind'] == 'buy-train': buys += 1; i['train'] = buys
    if i['kind'] == 'offer-merger' and i['v']['company'] in RIVALS: buys += RIVALS[i['v']['company']][3]
for k in [int(k) for k in opt.get('--skip', '').split(',') if k]:       # lines that the goal does not need
    skipped += [i for i in items if i['kind'] == 'line' and i['line']['k'] == k]; items = [i for i in items if not (i['kind'] == 'line' and i['line']['k'] == k)]
for a in [a.split(':') for a in opt.get('--from', '').split(',') if a]:       # line 13:12 starts at station 12 and goes straight to its town
    L = lines[int(a[0])]; t = next(e for e in L['ends'] if e[0] == 'station' and e[1] >= 0 and all(('station', e[1]) not in M['ends'] or M is L for M in lines[:L['k']])); f = ('station', int(a[1]))
    L['own'] = True; L['ends'] = [f, t]; L['points'] = [stations[f[1]]['at'], stations[t[1]]['at']]
sched = collections.defaultdict(list)
for i in items:
    if i['kind'] == 'assign-schedule': sched[i['v']['train']].append(i)

g = RT3(port, disp); g.run(5)
if g.u32(WORLD): g.menu()
g.new_scenario('Crossing the Alps' if '--map' not in opt else opt['--map'], seed); g.advance(33, 60); g.found_company(100000, 1000000, 'The Bot'); g.speed(5); g.drawing(False)
E = {n: i for i, n in g.engines().items()}
def engine(name):
    w = name.replace(' Loco', '').replace('motive', '').split()[0].rstrip('0123456789').lower()
    return next(i for n, i in E.items() if n.lower().startswith(w))
SIZE = {'small': 'TudorStationSml', 'medium': 'TudorStationMed', 'large': 'TudorStationLrg'}
KIND = {'FarmSheep': 'Farm Sheep', 'FarmDairy': 'Farm Dairy', 'Farm Orchard': 'Farm Orchard', 'FarmGrain': 'Farm Grain', 'FarmCattle': 'Farm Cattle', 'Iron Mine': 'IronMine', 'Logging Camp': 'LoggingCamp', 'Lumber Mill': 'LumberMill', 'PaperMill': 'PaperMill', 'Toy Factory': 'Toy Factory'}
bt = {g.text(g.get(BTYPES, i) + 4): i for i in g.ids(BTYPES)}
S = {}       # recorded station -> the game's number
T = {}       # recorded train -> the game's number
owned = {}   # recorded works -> building

def net_piece(p, reach):
    """the piece of the railway nearest to a place that can take another link"""
    best = sorted((math.dist(q[:2], p) + (0 if min(q[2][:2]) == -1 else 1.0), i) for i, q in g.pieces().items() if -1 in q[2])
    return best[0][1] if best and best[0][0] <= reach else None
def node_of(k): return g.u32(g.get(STATIONS, S[k]) + 8)
twin = RT3(int(opt['--twin'].split(':')[0]), opt['--twin'].split(':')[1]); twin.run(5)
planner = Planner(twin, stations, {k: bt[v] for k, v in SIZE.items()}, say)
planner.loud = "--loud" in opt
def reboot(h):
    import subprocess
    if '--reboot' not in opt: raise RuntimeError('the second game is gone')
    subprocess.run(opt['--reboot'].split(), capture_output=True); port, disp = opt['--twin'].split(':'); new = RT3(int(port), disp); new.run(20)
    lay, back = h.__dict__.get('lay'), h.__dict__.get('restore'); h.__dict__.clear(); h.__dict__.update(new.__dict__)
    if lay: h.lay = lay
    if back: h.restore = back
planner.reboot = reboot
def first_station(L):
    s = stations[L['ends'][0][1]]; r = g.place_near(bt[SIZE[s['size']]], *s['at'], s['heading'], reach=5, turns=(0, math.pi / 4, -math.pi / 4, math.pi / 2))
    if not r: say('   no room for station', s['k']); return False
    S[s['k']] = g.station_id(r[0]); say('   station', s['k'], g.text(g.get(STATIONS, S[s['k']]) + 0x46b), 'beside its place by', round(r[4], 2)); return True
def plan_line(L):
    # the town it goes to, and where the next line of the recording leaves from there
    e = next((e for e in L['ends'] if not (e[0] == 'station' and e[1] in S or e[0] == 'at' and net_piece(e[1], 9))), None); L['onward'] = None
    if e:
        k = e[1] if e[0] == 'station' else min((s for s in stations if s['k'] not in S), key=lambda s: math.dist(s['at'], e[1]))['k']
        for M in sorted(lines, key=lambda M: M['tick']):
            if M is L or M['done']: continue
            for j in (0, 1):
                if M['ends'][j] == ('station', k): ps = M['points'] if j == 0 else M['points'][::-1]; L['onward'] = L['onward'] or next((p for p in ps if math.dist(p, ps[0]) > 7), ps[-1])
    g.save('plan.gms'); L['plan'] = planner.plan(L, S, g.date()[0], L.get('how')); L['how'] = L['plan'][3] if L['plan'] else None
    return L['plan']
def lay_line(L):
    """what the plan says, in this game"""
    c = g.cash()
    if not carry_out(g, L['plan'], say): return 'went otherwise than planned'
    st = L['plan'][2]
    if st:
        r = g.station_on_track(bt[SIZE[stations[st[0]]['size']]], *stations[st[0]]['at'], reach=7)
        if not r: return 'no station'
        S[st[0]] = g.station_id(r[0]); say('   station', st[0], g.text(g.get(STATIONS, S[st[0]]) + 0x46b), 'cells from its place', r[2])
    say(f'   paid {c - g.cash():.0f}, planned {L["plan"][0]:.0f}, recorded {L["cost"]:.0f}'); return 'ok'

def buy_works(i):
    m = meant[i['n']]['about']; want = KIND.get(m['kind'], m['kind']); cash = g.cash() - 20000
    have = [w for w in g.industries() if w['owner'] == 0 and g.has_access(g.region(w['x'], w['y'])) and w['price'] <= min(max(cash, 0), m['price'] * 1.35) and w['last'] > 0]
    pay = lambda w: w['last'] / w['price']; same = [w for w in have if w['kind'].replace(' ', '').lower() == want.replace(' ', '').lower()]
    aim = m['last'] / m['price']; w = max(same, key=pay, default=None)
    if not w or pay(w) < aim * 0.6: w = max(have, key=pay, default=w)
    if not w or pay(w) < max(0.08, aim * 0.55): return False
    g.buy_industry(w['id'], w['price']); owned[i['v']['works']] = w['id']
    say('   bought', w['kind'], 'at', round(w['x']), round(w['y']), 'for', round(w['price']), 'earned', round(w['last']), '| recorded', m['label'], round(m['price']), round(m['last'])); return True

def price(i):
    k = i['kind']
    if k == 'line': return 1
    if k == 'buy-industry': return min(meant[i['n']]['about']['price'], 10**7) * 0.8
    if k == 'buy-train': return i['cash'] - i['after'] + 5000
    if k == 'build-service': return i['cash'] - i['after'] + 5000
    if k == 'repay-bond': return 510000 + 150000
    if k == 'buy-access': return i['cash'] - i['after']
    return 0
def joins(L):
    if '--free' in opt and all(e[0] == 'station' for e in L['ends']): return True          # maps where a new line may begin anywhere
    return g.own() == 0 and L['k'] == first or g.own() > 0 and any(e[0] == 'at' and net_piece(e[1], 9) or e[0] == 'station' and e[1] in S for e in L['ends'])
def borrow_early(need):
    """the recording's next bond, taken now if it closes the gap to a line that waits"""
    i = next((i for i in todo if i['kind'] == 'issue-bond' and not i.get('early')), None)
    if not i or not 0 < need - g.cash() < 480000 or not g.can_borrow(): return False
    g.bond(); i['early'] = True; book_order(i, 'given', 'brought forward', g.cash()); return g.cash() >= need
def idle(need):
    """the wait for a line would be long: the bot's next works are bought now, so that the money earns"""
    past = [c for c in month_cash[-9:]]; pace = max(5000, (g.cash() - past[0]) / max(1, len(past) - 1)) if len(past) > 5 else 20000
    if (need - g.cash()) / pace < 14: return
    i = next((i for i in todo if i['kind'] == 'buy-industry' and not i.get('early')), None)
    if not i or g.cash() < 250000: return
    c = g.cash()
    if buy_works(i): i['early'] = True; month_cash.clear(); say(f'{g.date()} works bought early, for the line is {need - c:.0f} away'); book_order(i, 'given', 'brought forward while a line waits', c)
def book_order(i, what, why, before):
    """one line for each order: number, order, month in the recording, month here, what became of it, money there and here"""
    t = i['tick']; y, m, d = g.date()
    orders.write(f"{i['n']}\t{i['kind']}\t{Y0 + t // 360}-{t % 360 // 30 + 1:02d}\t{f'{y}-{m:02d}' if what == 'given' else '-'}\t{what}\t{why}\t{i['cash'] - i['after']:.0f}\t{before - g.cash():.0f}\n"); orders.flush()
def act(i):
    global left
    if i.get('early'): return True
    left = ''; before = g.cash(); r = do(i)
    if r is True: book_order(i, 'left out' if left else 'given', left, before)
    return r
GOAL = {'Britain': ['London', 'Edinburgh'], 'Crossing the Alps': ['Milan', 'Zurich', 'Munich', 'Venice']}.get(opt.get('--map', 'Crossing the Alps'), [])
waits_for = set()
def joined(ks):
    ok = g.hang_together([S[k] for k in sorted(set(ks))]); q = tuple(sorted(set(ks)))
    if not ok and q not in waits_for: waits_for.add(q); say(f'{g.date()} no railway joins', ' and '.join(g.text(g.get(STATIONS, S[k]) + 0x46b) for k in q), 'yet: no train is sent there')
    return ok
month_cash = []; refused = [0]       # after a refused offer the game allows none for a year
def stops_of(i): return [s - 1000000 for s in i['v']['stops']]
def do(i):
    """True: done or dropped. False: not yet, and nothing after it that costs money. None: not yet, the rest may go on"""
    k, v = i['kind'], i['v']
    global left
    if k == 'answer-choice': left = 'the game asks this itself, the first answer is taken'; return True
    if k == 'offer-merger':
        name, towns, *_ = RIVALS[v['company']]; t = next((c for c in g.ids(COMPANIES) if g.text(g.get(COMPANIES, c) + 4) == name), None)
        if t is None:            # another rival opened in this start: whoever is there and is not named in the recording
            t = next((c for c in g.ids(COMPANIES) if c != g.co and g.i32(g.get(COMPANIES, c) + 0x3f) and g.text(g.get(COMPANIES, c) + 4) not in [q[0] for q in RIVALS.values()]), None); towns = []
        if t is None:
            left = 'no other company is left'; return True if not any(c != g.co and g.i32(g.get(COMPANIES, c) + 0x3f) for c in g.ids(COMPANIES)) else None
        if not g.valid(t, COMPANIES): left = 'that company is gone'; return True
        n = g.i32(g.get(COMPANIES, t) + 0x47); val = g.value(t); split = n / 20000; bid = math.ceil(max(v['price'] / split, val + 1)) if 'more' not in i else math.ceil(val * i['more']); need = bid * n
        if month() < max(i.get('again', 0), refused[0]): return None
        while g.cash() < need + 20000 <= g.cash() + 980000 and g.can_borrow():
            g.bond(); say(f'{g.date()} a bond for the offer, cash {g.cash():.0f} of {need}')
        if g.cash() < need + 20000: i['again'] = month() + 1; return False if need < g.cash() * 1.4 else None
        won = g.offer(t, bid); say(f'{g.date()} offer for company {t}: {bid} a share, worth {val:.0f}, {n} shares:', 'ACCEPTED' if won else 'refused', 'cash', round(g.cash()), g.said)
        if won:
            for n, (town, _) in enumerate(towns):
                k = next((k for k in g.ids(STATIONS) if g.text(g.get(STATIONS, k) + 0x46b) == town), None)
                if k is not None: S[v['company'] * 1000000 + n] = k
            say('   it brings', [g.text(g.get(STATIONS, k) + 0x46b) for k in g.ids(STATIONS)]); return True
        i['again'] = refused[0] = month() + 12; i['more'] = i.get('more', 1.0) + 0.3; return None
    if k == 'buy-shares':       # the chairman's own money
        n = v['shares']
        if g.can_buy_shares(n): g.buy_shares(n); say(f'{g.date()} the chairman buys {n} shares'); return True
        i['late'] = i.get('late', 0) + 1; left = 'the chairman could not pay for them within a year'; return True if i['late'] > 12 else None
    if k == 'double-track': left = 'not done by this script'; return True
    if k == 'line':
        L = i['line']
        if not joins(L): return None
        if g.own() == 0 or '--free' in opt and not (net_piece(L['ends'][0][1], 9) if L['ends'][0][0] == 'at' else L['ends'][0][1] in S) and not (net_piece(L['ends'][1][1], 9) if L['ends'][1][0] == 'at' else L['ends'][1][1] in S):
            if g.cash() < L['cost'] * 1.1: return False
            if not first_station(L): return None
        # the right to enter the countries it goes through
        lands = {g.region(*q) for q in L['points'] + [stations[e[1]]['at'] for e in L['ends'] if e[0] == 'station']}
        lack = [t for t in lands if not g.has_access(t)]; fee = sum(g.access_price(t) for t in lack)
        if lack:
            if g.cash() < fee + L['track'] * 1.2: return False
            for t in lack: say(f"{g.date()} access to {g.territories()[t]} for {g.access_price(t):.0f}"); g.buy_access(t, g.access_price(t))
        need = L['need'] if 'need' in L else L['track'] * 0.7
        again = 'need' in L and month() - L['tried'] >= 6 and g.cash() > L['track'] * 0.9
        if g.cash() < need and borrow_early(need): say(f"{g.date()} the next bond is brought forward for line {L['k']}")
        if again: L['how'] = None
        elif g.cash() < need: idle(need); return False
        if 'tried' in L and month() - L['tried'] < 12 and not L.get('plan'): return None
        say(f"{g.date()} line {L['k']} cash {g.cash():.0f} recorded cost {L['cost']:.0f} recorded {Y0 + L['tick'] // 360}"); L['tried'] = month()
        if not plan_line(L): say('   no way found'); return None
        keepback = 0 if sum(M['done'] for M in lines) < 5 else 40000
        if L['plan'][0] * 1.005 + 3000 + keepback > g.cash():
            L['need'] = L['plan'][0] * 1.01 + 5000 + keepback; say(f"   waits for {L['need']:.0f}")
            if not borrow_early(L['need']): return False
            say(f"{g.date()} the next bond is brought forward for line {L['k']}")
        r = lay_line(L); L['done'] = r == 'ok'; say('  ', r, 'cash', round(g.cash()))
        if g.cash() < 0: say('   OVERDRAWN: a player could not have laid this')
        x, y = g.center(max(g.ids(TRACKS))); g.look(x, y); g.picture(f"{out}/line-{L['k']:02d}.png"); return True if r == 'ok' else None
    if k == 'buy-train':
        if i['train'] in gone: left = 'its train was retired before'; return True
        s = sched[i['train']][0]
        if not all(x in S for x in stops_of(s)): return None
        if not joined(stops_of(s)): return None          # no railway leads there yet: the train waits, its money stays
    if k in ('assign-schedule', 'retire-train', 'choose-cargo'):
        if k == 'assign-schedule' and i is sched[v['train']][0]: return True
        if v['train'] in T and not g.valid(T[v['train']], TRAINS): say('   train', v['train'], 'is gone'); del T[v['train']]; gone.add(v['train'])
        if v['train'] not in T:
            if k == 'retire-train': gone.add(v['train']); left = 'its train was never bought'; return True
            if k == 'assign-schedule' and v['train'] not in gone: return None
            left = 'its train is not there'; return True
        if k == 'assign-schedule' and not all(x in S for x in stops_of(i)): return None
        if k == 'assign-schedule' and not joined(stops_of(i)): return None          # it keeps the stops it has
    if k == 'build-service' and (g.own() == 0 or net_piece(i['at'], 6) is None): return None
    if price(i) > g.cash(): return False if k != 'buy-train' else None
    if k == 'buy-industry':
        r = buy_works(i); i['tries'] = i.get('tries', 0) + 1; left = '' if r else 'nothing like it for sale'; return r or (True if i['tries'] > 12 else None)
    if k == 'sell-industry':
        if v['works'] in owned and g.valid(owned[v['works']]): b = owned[v['works']]; g.sell_industry(b, g.f32(g.get(BUILDINGS, b) + 0x27a) / 2); say('   sold', b)
        return True
    if k == 'issue-bond':
        if not g.can_borrow(): i['late'] = i.get('late', 0) + 1; left = 'the bank refused for three years'; return None if i['late'] < 36 else True
        say(f'{g.date()} bond at {g.bond():.3f}'); return True
    if k == 'repay-bond':
        b = g.bonds()
        if not b: left = 'no bond open'; return True
        g.repay(max(range(len(b)), key=lambda q: b[q][2])); say(f'{g.date()} repaid'); return True
    if k == 'buy-access' and g.has_access(v['territory']): return True
    if k == 'buy-access': p = g.access_price(v['territory']); say(f"{g.date()} access to {g.territories()[v['territory']]} for {p:.0f}"); g.buy_access(v['territory'], p); return True
    if k == 'buy-train':
        t = g.buy_train(engine(v['locomotive']), [S[x] for x in stops_of(sched[i['train']][0])], min(8, len(v['cars'])))
        T[i['train']] = t; return True
    if k == 'assign-schedule': g.route(T[v['train']], [S[x] for x in stops_of(i)]); return True
    if k == 'retire-train': g.retire(T.pop(v['train'])); gone.add(v['train']); return True
    if k == 'choose-cargo':
        t = T[v['train']]; o = g.get(TRAINS, t); n = g.i32(o + 4); q = g.u32(o); st = v['station'] - 1000000
        cid = [c for c in g.ids(CARGO) if g.text(g.get(CARGO, c) + 4) in v['cargo']]
        for j in range(n):
            e = bytearray(g.read(q + 0x33 * j, 0x33))
            if st in S and struct.unpack_from('<H', e, 0x29)[0] == S[st]: g.write(q + 0x33 * j, g.stop(S[st], e[0x23], cid))
        return True
    if k == 'build-service':
        r = g.station_on_track(bt['ServiceTower' if v['serves'] == 'tower' else 'Maintenance'], *i['at'], reach=6); return True
    say('   what is', k); return True
def month(): y, m, d = g.date(); return y * 12 + m
gone = set(); shots = 0; hauls = []
def note(g):
    global shots, until
    shots += 1
    t = g.texts()
    if t and any('fired from chairmanship' in x for w in t for x in w): say(f'{g.date()} LOST: the shareholders have thrown the chairman out'); ledger.close(); os._exit(3)
    if t and any('GOLD!' in x or 'the GOLD you shall' in x for w in t for x in w): until = min(until, g.date()[0] + 1)
    t and t[-1] != ['Exit'] and say(f'{g.date()} the game says:', ' / '.join(x.replace(chr(10), ' ')[:300] for x in (t[-1] if t else [])))
    if shots < int(opt.get('--dialogs', 60)) or t and any('GOLD' in x or 'linked' in x or 'onnected' in x for w in t for x in w):
        g.drawing(True); g.cmd('run 12 33'); g.shot(f'{out}/dialog-{g.date()[0]}-{g.date()[1]:02d}-{shots:02d}.png', False); g.drawing(False)
# a train is due as long after its two stations stand as it was in the recording
first_seen = {}; born = {}
for L in lines:
    for e in L['ends']:
        if e[0] == 'station': first_seen.setdefault(e[1], L['tick'])
def due(i):
    st = stops_of(sched[i['train']][0])
    if not all(x in born for x in st): return i['tick']
    return max(born[x] for x in st) + max(0, i['tick'] - max(first_seen.get(x, i['tick']) for x in st))
if '--bench' in opt:          # only the laying, with plenty of money and no time
    g.book(0xd, 6e7); [g.buy_access(t, g.access_price(t)) for t in (1, 2, 4)]; left = list(lines); t0 = time.time(); first_station(lines[first]); g.speed(0)
    while time.time() - t0 < float(opt['--bench']):
        L = next((L for L in left if joins(L) and not L.get('failed')), None)
        if not L: break
        say(f"line {L['k']} recorded {L['cost']:.0f}"); r = lay_line(L) if plan_line(L) else 'no way found'; say('  ', r, round(time.time() - t0, 1), 's')
        if r == 'ok': L['done'] = True; left.remove(L); x, y = g.center(max(g.ids(TRACKS))); g.look(x, y); g.picture(f"{out}/bench-{L['k']:02d}.png")
        else: L['failed'] = True
    say('left', [L['k'] for L in left]); sys.exit()
orders = open(f'{out}/orders.tsv', 'a' if '--resume' in opt else 'w'); left = ''; [book_order(i, 'left out', 'the goal does not need this line', g.cash()) for i in skipped]
todo = list(items); last = None; ledger = open(f'{out}/ledger.tsv', 'w'); rec_cash = [(i['tick'], i['cash']) for i in items]; t0 = time.time()
def keep(name):          # the game and what this script knows, to go on from
    g.save(f'{name}.gms'); pickle.dump((todo, lines, stations, S, T, owned, born, gone, hauls, sched, items), open(f'{out}/{name}.pickle', 'wb'))
if '--resume' in opt:
    g.menu(); todo, lines, stations, S, T, owned, born, gone, hauls, sched, items = pickle.load(open(opt['--resume'] + '.pickle', 'rb')); planner.stations = stations
    for a in [a.split(':') for a in opt.get('--from', '').split(',') if a]:
        L = lines[int(a[0])]; L['ends'][0] = ('station', int(a[1])); L['own'] = True; L['points'] = [stations[e[1]]['at'] for e in L['ends']]
        for i in items:
            if i['kind'] == 'line' and i['line']['k'] == L['k']: assert i['line'] is L
    g.start(os.path.basename(opt['--resume']) + '.gms'); g.speed(0); g.drawing(False); g.advance(33, 1); g.speed(5); say('goes on from', g.date(), 'cash', round(g.cash()))
while g.date()[0] < until:
    y, m, d = g.date()
    if (y, m) != last:
        last = (y, m); tick = (y - Y0) * 360 + (m - 1) * 30; rest = []; stuck = False
        # trains for the lines that stand come before saving for the next line
        for x in S: born.setdefault(x, tick)
        for i in [i for i in todo if i['kind'] == 'buy-train' and due(i) <= tick]:
            if act(i): todo.remove(i)
        for n, i in enumerate(todo):
            if i['tick'] > tick: rest += todo[n:]; break
            if stuck and price(i) > 0: rest.append(i); continue
            r = act(i)
            if r is None: rest.append(i)
            elif r is False: rest.append(i); stuck = True
        todo = rest
        # ours: a rival that is still there is bid for, also when the recording has no order left for it
        if RIVALS and tick > 45 * 30 and not any(i['kind'] == 'offer-merger' for i in todo) and any(c != g.co and g.i32(g.get(COMPANIES, c) + 0x3f) for c in g.ids(COMPANIES)):
            todo.append(dict(n=-1, tick=tick, kind='offer-merger', v={'company': 2, 'price': 0}, cash=0, after=0, more=1.3)); say(f'{g.date()} a rival is still there: an offer of ours is added')
        # ours: all lines are ticked off, but are the goal's towns joined?
        if GOAL and not any(i['kind'] == 'line' for i in todo) and len(g.apart(GOAL)) > 1:
            say(f'{g.date()} STOPPED: every line of the plan is laid or left out, but the towns of the goal are not joined:', ' | '.join(' + '.join(q) for q in g.apart(GOAL))); keep(os.path.basename(out) + '-end'); sys.exit(4)
        # ours, not the bot's: after a bad year the chairman buys shares, for the shareholders may throw them out the year after
        if g.i32(g.company() + 0x34b) < -8 and g.held()[0] < 0.5 * g.held()[1] and g.can_buy_shares(1000): g.buy_shares(1000); say(f'{g.date()} guard: the chairman buys 1000 shares, now {g.held()}')
        # a line whose date has come but that cannot join yet: the next one that can join is laid in its place
        # trains that carry only what the goal asks for, once both ends are joined:  --haul 4:8:Weapons:4
        if '--haul' in opt:
            f, t, what, n = opt['--haul'].split(':'); f, t = int(f), int(t)
            if f in S and t in S and len(hauls) < int(n) and g.cash() > 150000 and g.same_net(node_of(f), node_of(t)):
                cid = [c for c in g.ids(CARGO) if g.text(g.get(CARGO, c) + 4) == what]
                hauls.append(g.buy_train(engine('Consolidation Loco'), [g.stop(S[f], 8, cid), g.stop(S[t], 8)])); say(f"{g.date()} a train for {what} only, station {f} to {t}: train {hauls[-1]}")
        nxt = next((i for i in todo if i['kind'] == 'line' and joins(i['line'])), None)
        if nxt and not stuck:
            if nxt['tick'] > tick and (any(i['kind'] == 'line' and i['tick'] <= tick for i in todo) or g.cash() > 1.7 * nxt['line']['track'] + 500000): nxt['tick'] = tick; todo.remove(nxt); todo.insert(0, nxt); say(f"{g.date()} line {nxt['line']['k']} is brought forward")
        rc = [c for t, c in rec_cash if t <= tick][-1]; month_cash.append(g.cash())
        ledger.write(f"{y}-{m:02d}\t{g.cash():.0f}\t{rc:.0f}\t{g.count(TRAINS)}\t{g.count(STATIONS)}\t{sum(L['done'] for L in lines)}\t{len(owned)}\t{sum(i['tick'] <= tick for i in todo)}\n"); ledger.flush()
        if m == 1: say(f'--- {y} cash {g.cash():.0f} (recorded {rc:.0f}) trains {g.count(TRAINS)} stations {len(S)} lines {sum(L["done"] for L in lines)} works {len(owned)} waiting {sum(i["tick"] <= tick for i in todo)} bonds {len(g.bonds())} | {time.time() - t0:.0f} s'); g.picture(f'{out}/year-{y}.png'); keep(f'{os.path.basename(out)}-{y}')
    if g.i32(g.u32(WORLD) + 0x19) != 5: g.speed(5)          # a report at the year's end leaves the game paused
    g.advance(int(opt.get('--ms', 66)), 10, note)
for i in todo:
    if not i.get('early'): book_order(i, 'never given', 'the game ended first', g.cash())
keep(os.path.basename(out) + '-end')
