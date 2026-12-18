import hashlib,os,stat,sys
orig,test,oa,ta=sys.argv[1:5]; paths=sys.argv[5:]
def skip(p):return any(p==q or p.startswith(q+'/') for q in paths)
def readattrs(f,d):
 out=set(); root=os.path.abspath(d)
 for l in open(f,encoding='ascii'):
  k,p,a,b=l.rstrip('\n').split(' ')
  kpath=os.path.relpath(os.fsdecode(bytes.fromhex(p)),root)
  assert kpath!='..' and not kpath.startswith('../')
  if not skip(kpath) or d==test:out.add((k,kpath,a,b))
 return out
def tree(d):
 d=os.path.abspath(d)
 out={}
 def visit(p='.'):
  f=os.path.join(d,p)
  st=os.lstat(f);mode=st.st_mode
  if stat.S_ISREG(mode):
   with open(f,'rb') as q:data=hashlib.file_digest(q,'sha256').hexdigest()
  elif stat.S_ISLNK(mode):data=os.readlink(f)
  elif stat.S_ISDIR(mode):
   for n in sorted(os.listdir(f)):
    np=os.path.normpath(os.path.join(p,n))
    if d==os.path.abspath(test) or not skip(np):visit(np)
   data=''
  else:raise RuntimeError('unexpected inode type '+p)
  out[p]=(mode,data)
 visit()
 return out
a,b=tree(orig),tree(test)
x,y=readattrs(oa,orig),readattrs(ta,test)
if a!=b or x!=y:
 print('only source', sorted(set(a)-set(b))[:30])
 print('only output',sorted(set(b)-set(a))[:30])
 print('metadata or file delta',[(p,a[p],b[p]) for p in a.keys()&b.keys() if a[p]!=b[p]][:20])
 print('xattr/ownership delta',sorted(x-y)[:10],sorted(y-x)[:10])
 raise SystemExit(1)
print('verified',len(a),'paths and',len(x),'ownership and xattr records')
