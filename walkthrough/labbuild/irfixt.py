"""irfix.py: hides the callee of every call whose calling convention is not the function's own, which the optimiser would take for 'never reached'"""
import os, re,glob
nm=r'@(?:"([^"]+)"|([\w.$@?]+))'; CC={}; F=glob.glob(os.environ['LAB']+'/ort3/out/irt/*.ll'); n=0; asmcalls=0
for f in F:
    for l in open(f,errors='surrogateescape'):
        if l.startswith(('define','declare')):
            m=re.search(nm+r'\(',l)
            if m: CC[m[1] or m[2]]=(re.search(r'x86_\w+',l) or [''])[0]
for f in F:
    out=[]; fences=0
    for l in open(f,errors='surrogateescape'):
        if l.startswith('define dso_local '): l=l.replace('define dso_local ','define ',1)          # may be replaced by another at run time: nothing of its inside is to be assumed at a call
        if l.startswith('!llvm.module.flags = !{'): l=l.replace('!{','!{!9999990, ',1); out.append('!9999990 = !{i32 1, !"SemanticInterposition", i32 1}\n')
        m=re.search(r'\b(?:call|invoke) (.*?)('+nm+r')\(',l) if '@' in l and ('call' in l or 'invoke' in l) else None
        if m:
            t=m[3] or m[4]; c=(re.search(r'x86_\w+',m[1]) or [''])[0]
            if t in CC and CC[t]!=c and not t.startswith('llvm.'):
                n+=1; out.append(f'  %ccfix{n} = call ptr asm "", "=r,0"(ptr {m[2]})\n'); l=l[:m.start(2)]+f'%ccfix{n}'+l[m.end(2):]
        if ' asm ' in l and 'inteldialect' in l:
            m=re.search(r'inteldialect (?:unwind )?"((?:[^"\\]|\\.)*)", "([^"]*)"',l)
            if m and re.search(r'call |\\09f[a-z]|^f[a-z]',m[1]) and '~{st' not in m[2] and '{st}' not in m[2]:      # it may need all eight places of the x87: nothing is to be kept there meanwhile
                l=l[:m.end(2)]+(',' if m[2] else '')+'~{st},~{st(1)},~{st(2)},~{st(3)},~{st(4)},~{st(5)},~{st(6)},~{st(7)}'+l[m.end(2):]; m=re.search(r'inteldialect (?:unwind )?"((?:[^"\\]|\\.)*)", "([^"]*)"',l)
            if m and re.search(r'call ',m[1]):
                have=m[2]; add=''.join(',~{'+r+'}' for r in ('eax','ecx','edx') if '~{'+r+'}' not in have and '={'+r+'}' not in have)
                if '={eax}' in have or '=A' in have: add=add.replace(',~{eax}','')
                if '=A' in have or '={edx}' in have: add=add.replace(',~{edx}','')
                asmcalls+=1; early=have.replace('={eax}','=&{eax}').replace('=A','=&A'); l=l[:m.start(2)]+early+(add if have else add[1:])+l[m.end(2):]
        m=re.match(r'(\s*%\S+ = )fpto[su]i (float|double) (\S+) to i(32|16|8)\b(.*)$',l)      # Microsoft's _ftol: 64 bits, of which the lower are taken
        if m: fences+=1; out.append(f'  %whole{fences} = fptosi {m[2]} {m[3]} to i64\n'); l=f'{m[1]}trunc i64 %whole{fences} to i{m[4]}{m[5]}\n'; out.append(l); continue
        m=re.match(r'(\s*%\S+ = )([su]itofp (?:nneg )?i\d+ \S+) to float(.*)$',l)
        if m: fences+=1; out.append(f'  %wide{fences} = {m[2]} to double\n  %fence{fences} = call double @llvm.arithmetic.fence.f64(double %wide{fences})\n'); l=f'{m[1]}fptrunc double %fence{fences} to float{m[3]}\n'; out.append(l); continue
        m=re.match(r'(\s*%\S+ = fptrunc )double (%\S+) to float(.*)$',l)
        if m: fences+=1; out.append(f'  %fence{fences} = call double @llvm.arithmetic.fence.f64(double {m[2]})\n'); l=f'{m[1]}double %fence{fences} to float{m[3]}\n'
        out.append(l)
    if fences and '@llvm.arithmetic.fence.f64(double)' not in ''.join(out): out.append('\ndeclare double @llvm.arithmetic.fence.f64(double)\n')
    open(f,'w',errors='surrogateescape').write(''.join(out))
print(n,'calls',asmcalls,'pieces of machine code with a call')
