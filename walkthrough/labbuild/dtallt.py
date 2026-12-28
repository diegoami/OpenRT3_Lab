import re,glob,subprocess,os,sys
G=os.environ['LAB']+'/g106t'; os.environ['WINEPREFIX']=os.environ['LAB']+'/prefix-g106t'
order=None; res={}; skip=[]
def run(names):
    try: os.remove(G+'/difftest.log')
    except OSError: pass
    try: subprocess.run([os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','start.sh'),G,'7304','94','rt3re_test.dll','--test']+(['--filter='+','.join(names)] if names else []),capture_output=True,timeout=40)
    except subprocess.TimeoutExpired: subprocess.run([os.environ['LAB']+'/stop.sh','g106t'],capture_output=True); return open(G+'/difftest.log',errors='replace').read()+'\nTIMEOUT'
    return open(G+'/difftest.log',errors='replace').read()
all_=[]
for f in sorted(glob.glob(os.environ['LAB']+'/ort3/tests/test_*.cpp')): all_+=re.findall(r'^DIFFTEST\((\w+)\)',open(f,errors='replace').read(),re.M)
out=open(os.environ['LAB']+'/dtall.txt','w')
def go(part):
    if not part: return
    t=run(part); done=set()
    for m in re.finditer(r'^(\w+) +(ok|FAIL\w*|CRASH.*)$',t,re.M):
        if m[1] in part and m[1] not in done: done.add(m[1]); res[m[1]]=m[2]; out.write(f'{m[1]}\t{m[2][:150]}\n')
    out.flush(); rest=[x for x in part if x not in done]
    if len(part)==1 and rest: out.write(f'{part[0]}\tHANGS\n'); out.flush(); return
    if rest: h=max(1,len(rest)//2); go(rest[:h]); go(rest[h:])
names=[x for x in all_ if not x.startswith('engine_Ui')]
for i in range(0,len(names),10): go(names[i:i+10])
print(len(all_),sum(v=='ok' for v in res.values()))
