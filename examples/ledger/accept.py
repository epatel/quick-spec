import subprocess,sys,os,tempfile,random
from concurrent.futures import ThreadPoolExecutor
bins=dict(a.split("=") for a in sys.argv[1:])
def run(b,f,*a):
    p=subprocess.run([b,"--file",f,*a],capture_output=True,timeout=10)
    return p.returncode,p.stdout.decode(),p.stderr.decode()
def suite(b):
    n=bad=0
    d=tempfile.mkdtemp(); f=d+"/l.txt"
    def t(args,code,out=None,err=None):
        nonlocal n,bad; n+=1
        before=open(f,"rb").read() if os.path.exists(f) else None
        r=run(b,f,*args)
        ok=r[0]==code and (out is None or r[1]==out) and (err is None or r[2].strip()==err)
        if code==2: ok=ok and r[2].startswith("usage:")
        if code: ok=ok and r[1]=="" and (open(f,"rb").read() if os.path.exists(f) else None)==before
        if not ok: bad+=1; print("  FAIL",args,"want",code,repr(out),err,"got",r)
    t(["balance"],0,""); n+=1
    if os.path.exists(f): bad+=1; print("  FAIL read created file")
    t(["open","cash"],0,""); t(["open","bank","--floor","-100"],0,""); t(["open","zero","--floor","0"],0,"")
    t(["open","cash"],1,err="error exists: Account cash already exists")
    for x in ["","Cash","a b","x"*21,"å"]: t(["open",x],2)
    t(["open","x"*20],0)
    for x in ["1","-1000000000.01","12.5","+0","--5",""]: t(["open","q","--floor",x],2)
    t(["open","q","--floor"],2); t(["open"],2); t([],2); t(["nope"],2); t(["balance","a","b"],2)
    t(["transfer","bank","cash","100","2026-02-28","first note"],0,"")
    t(["transfer","bank","cash","0.01","2026-02-28"],1,err="error too_low: Not enough money in bank")
    t(["transfer","cash","bank","12.50","2026-01-05"],0)
    t(["transfer","bank","cash","12.50","2024-02-29","  spaced  å "],0)
    t(["transfer","cash","cash","1","2026-01-01"],1,err="error same_account: Cannot transfer to the same account")
    t(["transfer","no1","no2","1","2026-01-01"],1,err="error unknown_account: No account named no1")
    t(["transfer","cash","no2","1","2026-01-01"],1,err="error unknown_account: No account named no2")
    t(["transfer","nope","nope","1","2026-01-01"],1,err="error unknown_account: No account named nope")
    t(["transfer","no1","no2","1.5","2026-01-01"],2)
    for x in ["0","0.00","-1","1.234","1,000","1.","",".50"," 1","1000000000.01","99999999999999999999999","9"*5000]: t(["transfer","cash","bank",x,"2026-01-01"],2)
    for x in ["2025-02-29","1900-02-29","2100-02-29","2026-04-31","2026-13-01","2026-00-10","2026-01-00","1899-12-31","2101-01-01","2026-1-1","20260101","2026-01-01x"]: t(["transfer","cash","bank","1",x],2)
    t(["transfer","cash","bank","1","2000-02-29","å"*60],0)
    t(["transfer","cash","bank","1","2026-01-01","å"*61],2); t(["transfer","cash","bank","1","2026-01-01","a\nb"],2); t(["transfer","cash","bank","1","2026-01-01",""],2)
    t(["transfer","cash","bank","1","2026-01-01","a","b"],2); t(["transfer","cash","bank","1","2026-01-01",b"\xff"],2)
    t(["balance","cash"],0,"99.00\n"); t(["balance","bank"],0,"-99.00\n"); t(["balance","none"],1,err="error unknown_account: No account named none")
    w=20
    t(["balance"],0,"".join(f"{a:<20} {v:>6}\n" for a,v in [("bank","-99.00"),("cash","99.00"),("x"*20,"0.00"),("zero","0.00")]))
    t(["log","cash"],0,"2000-02-29 bank -1.00 -1.00\n2024-02-29 bank 12.50 11.50\n2026-01-05 bank -12.50 -1.00\n2026-02-28 bank 100.00 99.00\n")
    t(["log","zero"],0,""); t(["log","none"],1); t(["log"],2)
    n+=1
    want="account cash\nlimited bank -100.00\nlimited zero 0.00\naccount "+"x"*20+"\ntransfer 2026-02-28 bank cash 100.00 first note\ntransfer 2026-01-05 cash bank 12.50\ntransfer 2024-02-29 bank cash 12.50   spaced  å \ntransfer 2000-02-29 cash bank 1.00 "+"å"*60+"\n"
    got=open(f,encoding="utf8").read()
    if got!=want: bad+=1; print("  FAIL file",repr(got))
    for c,l in [("account a\naccount a\n",2),("bogus\n",1),("account a\naccount b\ntransfer 2026-01-01 a a 1.00\n",3),("limited a -1.00\naccount b\ntransfer 2026-01-01 a b 1.01\n",3),("account a\ntransfer 2026-01-01 a z 1.00\n",2),("account a\naccount b\ntransfer 2026-02-30 a b 1.00\n",3),("account A\n",1),("account a\naccount b\ntransfer 2026-01-01 a b 0.00\n",3),("limited a 5.00\n",1),("account a\n\naccount b\n",2)]:
        open(f,"w").write(c)
        for cmd in (["balance"],["open","new"]): t(cmd,3,err=f"error bad_file: line {l}")
    open(f,"wb").write(b"account a\naccount b\ntransfer 2026-01-01 a b 1.00 x\0y\n"); t(["balance"],3,err="error bad_file: line 3")
    for x in (b"1.00 \xff",b"9"*5000): open(f,"wb").write(b"account a\naccount b\ntransfer 2026-01-01 a b "+x+b"\n"); t(["balance"],3,err="error bad_file: line 3")
    open(f,"w").write("limited a -5\naccount b\ntransfer 2026-01-01 a b 5\n"); t(["balance","a"],0,"-5.00\n"); t(["open","c"],0)
    n+=1
    if open(f).read()!="limited a -5.00\naccount b\ntransfer 2026-01-01 a b 5.00\naccount c\n": bad+=1; print("  FAIL whole money",open(f).read())
    # arguments count by position, leading zeros are fine, and only \n, \r and NUL are refused in a note
    open(f,"w").write("account a\naccount b\n")
    t(["open","--floor"],0,""); t(["open","--floor","5"],2); t(["open","--file","--floor","-0"],0,"")
    t(["transfer","a","b","007","2026-01-01","--file"],0,""); t(["transfer","a","b","00.01","2026-01-01","v\vf\fn\u0085l\u2028p\u2029"],0,"")
    t(["transfer","a","b","1","2026-01-01","a\rb"],2); t(["balance","--floor"],0,"0.00\n"); t(["balance","b"],0,"7.01\n"); n+=1
    want="account a\naccount b\naccount --floor\nlimited --file 0.00\ntransfer 2026-01-01 a b 7.00 --file\ntransfer 2026-01-01 a b 0.01 v\vf\fn\u0085l\u2028p\u2029\n"
    if open(f,"rb").read()!=want.encode(): bad+=1; print("  FAIL position, zeros, notes",open(f,"rb").read())
    # rules hold after every line: a dip below the floor is refused, also when a later line makes up for it
    open(f,"w").write("limited a -1.00\naccount b\ntransfer 2026-02-01 a b 1.01\ntransfer 2026-01-01 b a 5.00\n")
    for cmd in (["balance"],["open","new"]): t(cmd,3,err="error bad_file: line 3")
    open(f,"w").write("limited a -1.00\naccount b\ntransfer 2026-02-01 b a 5.00\ntransfer 2026-01-01 a b 6.00\n"); t(["balance","a"],0,"-1.00\n")
    # a file that may be written, in a folder where no new file can be made
    os.chmod(d,0o555); t(["open","d"],4); t(["transfer","b","a","1","2026-01-01"],4); t(["balance","a"],0,"-1.00\n"); os.chmod(d,0o755)
    open(f,"w").write("limited a -5.00\naccount b\ntransfer 2026-01-01 a b 5.00\n")
    os.chmod(f,0o444); t(["open","d"],4); t(["balance","a"],0,"-5.00\n"); os.chmod(f,0o644)
    for path,cmd in [(d,["balance"]),(d+"/missing/l.txt",["open","a"])]:
        n+=1; r=run(b,path,*cmd)
        if r[0]!=4 or r[1] or not r[2].startswith("error io: "): bad+=1; print("  FAIL io",path,cmd,r)
    open(f,"w").write("account a\n")
    rd,broken=os.pipe(); os.close(rd)
    for what,out in [("broken pipe",broken),("read-only output",os.open(os.devnull,os.O_RDONLY))]:
        n+=1; p=subprocess.run([b,"--file",f,"balance"],stdout=out,stderr=subprocess.PIPE); os.close(out)
        if p.returncode!=4 or not p.stderr.startswith(b"error io: "): bad+=1; print("  FAIL",what,p)
    left=[x for x in os.listdir(d) if x!="l.txt"]; n+=1
    if left: bad+=1; print("  FAIL leftovers",left)
    n+=1
    r=subprocess.run([b,"open","dflt"],cwd=d,capture_output=True)
    if r.returncode or not os.path.exists(d+"/ledger.txt"): bad+=1; print("  FAIL default file",r)
    return n,bad
for k,b in bins.items():
    n,bad=suite(b); print(f"{k}: {n-bad}/{n} passed")
def compare(seed):
    """Run the same random commands on every program; report where one differs from the first."""
    rnd=random.Random(seed); d=tempfile.mkdtemp(); names=list(bins); files=[f"{d}/{k}" for k in names]; steps=0
    nm=lambda: rnd.choice(["a","b","c","dd","long-name","E"])
    mo=lambda: rnd.choice(["1","12.50","0","300","-5","7.1","999999999.99","1000000000","0.01"])
    rd=lambda p: open(p,"rb").read() if os.path.exists(p) else None
    for i in range(40):
        dt=f"{rnd.choice([1900,2000,2024,2026,2100])}-{rnd.randint(1,13):02}-{rnd.randint(1,31):02}"
        c=rnd.choice([["open",nm()],["open",nm(),"--floor",rnd.choice(["-50","0","-300.00","3"])],["transfer",nm(),nm(),mo(),dt]+rnd.choice([[],["x"],[" y  z "],[""]]),["transfer",nm(),nm(),mo(),dt],["balance"],["balance",nm()],["log",nm()]])
        rs=[run(bins[k],f,*c) for k,f in zip(names,files)]
        if all(r[0]==2 for r in rs): rs=[(2,)]*len(rs)  # the wording of usage is open
        steps+=1
        bad=[k for k,r,f in zip(names,rs,files) if r!=rs[0] or rd(f)!=rd(files[0])]
        if bad: return steps,[(names[0],bad,c,rs)]
        files=files[1:]+files[:1]  # each program continues on another one's file
    return steps,[]
if len(bins)>1:
    with ThreadPoolExecutor(4) as pool: res=list(pool.map(compare,range(40)))
    diffs=[x for _,ds in res for x in ds]
    for x in diffs: print("  DIFF",*x)
    print(f"differential: {sum(n for n,_ in res)} random commands on {len(bins)} programs, {len(diffs)} differences")
