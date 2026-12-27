"""Draws the maps of the Crossing the Alps guide: our own drawing, from the places of the towns and the lines as laid.
    draw.py <out folder>        writes step-1.svg ... and all.svg"""
import sys, os
T = {'Trieste': (244.9, 37.9), 'Portogruaro': (204.2, 37.8), 'Venice': (182.8, 18.3), 'Verona': (125.4, 17.3), 'Bergamo': (67.6, 39.0), 'Milan': (46.9, 21.5), 'Trento': (129.0, 70.2), 'Belluno': (177.0, 73.8),
     'Sondrio': (77.0, 76.1), 'Klagenfurt': (245.5, 113.3), 'Zurich': (23.3, 171.3), 'Chur': (64.1, 129.8), 'Rottweil': (28.6, 232.2), 'Ulm': (82.3, 250.8), 'Augsburg': (120.4, 246.9), 'Memmingen': (92.3, 218.2),
     'Bolzano': (141.3, 99.7), 'Munich': (150.5, 228.7), 'Innsbruck': (142.8, 160.6), 'Rosenheim': (174.4, 207.1), 'Salzburg': (211.8, 205.0), 'Linz': (249.6, 239.0)}
GOAL = {'Milan', 'Zurich', 'Munich', 'Venice'}
# the six steps of the guide: name, lines
STEPS = [('Bergamo - Milan', [('Bergamo', 'Milan')]), ('East to Verona and Venice', [('Bergamo', 'Verona'), ('Verona', 'Venice')]), ('On to Trieste', [('Venice', 'Portogruaro'), ('Portogruaro', 'Trieste')]),
         ('North to the foot of the pass', [('Verona', 'Trento'), ('Trento', 'Bolzano')]), ('Over the Brenner to Munich', [('Bolzano', 'Innsbruck'), ('Innsbruck', 'Rosenheim'), ('Rosenheim', 'Munich')]),
         ('To Zurich', [('Munich', 'Memmingen'), ('Memmingen', 'Rottweil'), ('Rottweil', 'Zurich')])]
def svg(upto, only=False):
    k = 3.4; W, H = 256 * k, 262 * k; X = lambda p: p[0] * k; Y = lambda p: (258 - p[1]) * k
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" font-family="Georgia, serif"><rect width="100%" height="100%" fill="#f4efe2"/>']
    # the mountains only as a hint: a band of peaks where the passes are
    for i in range(46):
        x = 8 + (i * 53) % 240; y = 84 + (i * 37) % 78
        if min((x - a) ** 2 + (y - b) ** 2 for a, b in T.values()) < 130: continue
        s = 5 + i % 4; o.append(f'<path d="M{(x - s) * k:.0f} {(258 - y) * k:.0f} l{s * k:.0f} {-s * 1.3 * k:.0f} l{s * k:.0f} {s * 1.3 * k:.0f}" fill="#e3dac4" stroke="#b9ab8a" stroke-width="1.5"/>')
    o.append(f'<path d="M{205 * k:.0f} {H:.0f} L{187 * k:.0f} {(258 - 10) * k:.0f} L{196 * k:.0f} {(258 - 22) * k:.0f} L{238 * k:.0f} {(258 - 27) * k:.0f} L{W:.0f} {(258 - 20) * k:.0f} L{W:.0f} {H:.0f} Z" fill="#cfdfe6"/><text x="{222 * k:.0f}" y="{(258 - 8) * k:.0f}" font-size="17" font-style="italic" fill="#54727f">Adriatic</text>')
    for n, (name, lines) in enumerate(STEPS):
        if n > upto: break
        new = n == upto; c = '#b3391f' if new else '#6d6455'
        for a, b in lines:
            o.append(f'<line x1="{X(T[a]):.0f}" y1="{Y(T[a]):.0f}" x2="{X(T[b]):.0f}" y2="{Y(T[b]):.0f}" stroke="{c}" stroke-width="{7 if new else 4}" stroke-linecap="round"/>')
        if new or upto == len(STEPS):
            a, b = lines[len(lines) // 2]; mx, my = (X(T[a]) + X(T[b])) / 2, (Y(T[a]) + Y(T[b])) / 2; my -= 26 if n == 0 else 0
            o.append(f'<circle cx="{mx:.0f}" cy="{my:.0f}" r="15" fill="#fff" stroke="{c}" stroke-width="3"/><text x="{mx:.0f}" y="{my + 6:.0f}" text-anchor="middle" font-size="18" font-weight="bold" fill="{c}">{n + 1}</text>')
    for t, p in T.items():
        g = t in GOAL; o.append(f'<circle cx="{X(p):.0f}" cy="{Y(p):.0f}" r="{8 if g else 5}" fill="{"#d9a520" if g else "#fff"}" stroke="#2c261c" stroke-width="2"/>')
        left = p[0] > 215; dy = 24 if t in ('Trieste', 'Verona', 'Milan', 'Munich') and p[1] < 40 else -9; o.append(f'<text x="{X(p) + (-12 if left else 12):.0f}" y="{Y(p) + dy:.0f}" text-anchor="{"end" if left else "start"}" font-size="{20 if g else 16}" font-weight="{"bold" if g else "normal"}" fill="#2c261c" stroke="#f4efe2" stroke-width="4" paint-order="stroke">{t}</text>')
    o.append('</svg>'); return '\n'.join(o)
if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for n in range(len(STEPS)): open(f'{d}/step-{n + 1}.svg', 'w').write(svg(n))
    open(f'{d}/all.svg', 'w').write(svg(len(STEPS)))
