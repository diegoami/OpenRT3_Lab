"""sym.py off... : names of code offsets in rt3re.dll"""
import os, subprocess,sys,bisect,re
d=os.environ['LAB']+'/ort3/out/rt3re.dll'; o=subprocess.run(['llvm-nm','-C',d],capture_output=True,text=True).stdout
b=int(re.search(r'ImageBase\s+([0-9A-Fa-f]+)',subprocess.run(['llvm-objdump','-p',d],capture_output=True,text=True).stdout)[1],16)
S=sorted((int(l.split()[0],16)-b,l.split(' ',2)[2]) for l in o.splitlines() if len(l.split(' ',2))==3 and l.split()[1] in 'tT'); K=[s[0] for s in S]
def nm(x): i=bisect.bisect_right(K,x)-1; return f'{S[i][1][:60]}+{x-S[i][0]:x}'
if __name__=='__main__':
    for a in sys.argv[1:]: print(a,nm(int(a.strip('+'),16)))
