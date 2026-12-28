"""alike.py <port:disp> <twin port:disp> <folder> <save of the first turn> <turns>: the same orders again, month by month beside what the first game had"""
import sys; from mirror import *
p,d=sys.argv[1].split(':'); tp,td=sys.argv[2].split(':'); F,save,N=sys.argv[3],sys.argv[4],int(sys.argv[5])
g=RT3(int(p),d); g.run(5); tw=RT3(int(tp),td); tw.run(5); open_save(g,save); m=Mirror(g,tw); O=lambda n:[json.loads(l) for l in open(f'{F}/turn-{n:03d}.orders.jsonl')]
for n in range(1,N+1):
    q=O(n); A=m.do(q[1:]); m.run_to(q[0]['until']); was=O(n+1)[0]['cash']; c=round(m.cash()); print(n,g.date(),'cash',c,'first game',was,'difference',c-was,'|',' '.join(o['do']+':'+a['answer'] for o,a in zip(q[1:],A)),flush=True)
