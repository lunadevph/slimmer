import os,sys,tarfile,base64,urllib.parse
rt=os.path.abspath(sys.argv[1]); owners={};attrs={};skip=[s.strip('/') for s in sys.argv[3:]]
for line in open(sys.argv[2],encoding='ascii'):
 fields=line.rstrip('\n').split(' ')
 tag, hexpath, a,b=fields
 p=os.fsdecode(bytes.fromhex(hexpath))
 name=os.path.relpath(p,rt)
 if name=='..' or name.startswith('../'):raise ValueError(p)
 if tag=='O':owners[name]=(int(a),int(b))
 elif tag=='X':attrs.setdefault(name,{})["LIBARCHIVE.xattr."+urllib.parse.quote_from_bytes(bytes.fromhex(a),safe="._-")]=base64.b64encode(bytes.fromhex(b)).decode().rstrip('=')
def filt(t):
 n=os.path.normpath(t.name)
 if any(n==x or n.startswith(x+'/') for x in skip):return None
 if n not in owners and t.islnk() and os.path.normpath(t.linkname) in owners:
  uid,gid=owners[os.path.normpath(t.linkname)]
 elif n in owners:uid,gid=owners[n]
 else:raise KeyError(n)
 t.uid,t.gid,t.uname,t.gname=uid,gid,'',''
 t.pax_headers.update(attrs.get(n,{}))
 return t
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|',format=tarfile.PAX_FORMAT) as t:
 t.add(rt,arcname='.',filter=filt)
