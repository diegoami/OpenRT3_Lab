"""dtall.py <out.txt>: every test, ten at a time, halved where one gives no answer. leaves_all needs LAB_LEAVES=from-to in lots of 40 (1203 in all)"""
import re,glob,subprocess,os,sys
H=os.path.dirname(os.path.abspath(__file__)); L=os.environ['LAB']; all_=[]; out=open(sys.argv[1],'w'); ok=0
for f in sorted(glob.glob(L+'/ort3/tests/test_*.cpp')): all_+=re.findall(r'^DIFFTEST\((\w+)\)',open(f,errors='replace').read(),re.M)
def go(part):
    global ok
    if not part: return
    t=subprocess.run([H+'/dt.sh',','.join(part)],capture_output=True,text=True,errors='replace').stdout; done=set()
    for m in re.finditer(r'^(\w+) +(ok|FAIL\w*|CRASH.*)$',t,re.M):
        if m[1] in part and m[1] not in done: done.add(m[1]); ok+=m[2]=='ok'; out.write(f'{m[1]}\t{m[2][:150]}\n')
    out.flush(); rest=[x for x in part if x not in done]
    if len(part)==1 and rest: out.write(f'{part[0]}\tNO ANSWER\n'); return
    if rest: h=max(1,len(rest)//2); go(rest[:h]); go(rest[h:])
names=[x for x in all_ if x!='leaves_all']
for i in range(0,len(names),10): go(names[i:i+10])
print(ok,'of',len(names),'agree')
