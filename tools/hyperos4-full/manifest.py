import os,sys,json,stat,hashlib
root,attrs=sys.argv[1:3]
for dp,dirs,files in os.walk(root):
 for name in sorted(dirs+files+(['.'] if dp==root else [])):
  fn=os.path.join(dp,name); p=os.path.relpath(fn,root); s=os.lstat(fn); v=''
  if stat.S_ISLNK(s.st_mode): v=os.readlink(fn)
  if stat.S_ISREG(s.st_mode):
   with open(fn,'rb') as stream: v=hashlib.file_digest(stream,'sha256').hexdigest()
  print(json.dumps(['F',p,s.st_mode,s.st_nlink if stat.S_ISREG(s.st_mode) else 0,v]))
for line in open(attrs,encoding='ascii'):
 k,p,a,b=line.rstrip('\n').split(' '); print(json.dumps([k,os.path.relpath(os.fsdecode(bytes.fromhex(p)),root),a,b]))
