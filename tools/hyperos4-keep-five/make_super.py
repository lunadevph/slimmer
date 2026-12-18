import argparse, hashlib, os, struct, shutil, sys
from inspect_super import Sparse, metadata
I=struct.unpack_from
P=struct.pack
H=lambda x:hashlib.sha256(x).digest()
M=2**20
BS=4096
LIMIT=5120*M
MAXGROUP=LIMIT-4*M
p=argparse.ArgumentParser()
p.add_argument('mode',choices=['plan','build'])
p.add_argument('replacements',nargs='*')
a=p.parse_args()
native=dict(x.split('=',1) for x in a.replacements)
with open('layout-metadata-only.sparse','rb') as f:
 source=Sparse(f)
 geom=source.read(4096,52)
 mg,gl,_,maxs,slots,logical=I('<II32sIII',geom)
 assert (mg,gl,maxs,slots,logical)==(0x616c4467,52,65536,3,BS)
 backup=source.read(8192,52)
 assert geom==backup and H(geom[:8]+bytes(32)+geom[40:])==geom[8:40]
 atmeta=12288
 proto=source.read(atmeta,256)
 mg,major,minor,hs=I('<IHHI',proto)
 assert (mg,major,minor,hs)==(0x414c5030,10,2,256)
 tt=I('<I',proto,44)[0]
 original=source.read(atmeta+hs,tt)
 assert H(original)==proto[48:80] and H(proto[:12]+bytes(32)+proto[44:])==proto[12:44]
 for i in range(2*slots):
  assert source.read(atmeta+i*maxs,hs+tt)==proto+original
 def tab(k,fmt):
  start,count,step=I('<III',proto,80+12*k)
  assert step==struct.calcsize(fmt) and start+count*step<=len(original)
  return [I(fmt,original,start+i*step) for i in range(count)]
 src_parts=tab(0,'<36s4I')
 src_ext=tab(1,'<QIQI')
 src_groups=tab(2,'<36sIQ')
 dev,=tab(3,'<QIIQ36sI')
 assert dev==(2048,M,0,10200547328,b'super'.ljust(36,b'\0'),0)
 assert I('<I',proto,128)==(1,)
 cursor=M; ext=[]; parts=[]; imagefiles=[]; groups_usage=[0]*len(src_groups)
 used=set()
 for n,attr,j,num,group in src_parts:
  name=n.rstrip(b'\0').decode('ascii')
  assert name.isascii() and name.replace('_','').isalnum()
  assert attr==1 and num in (0,1)
  ni=len(ext)
  if num:
   assert src_ext[j][1]==0 and src_ext[j][3]==0 and name.endswith('_a')
   fn=native.get(name,'parts/'+name+'.img')
   size=os.path.getsize(fn);assert size>0 and size%BS==0
   if name in native:used.add(name)
   else:assert size==src_ext[j][0]*512
   cursor=(cursor+M-1)//M*M
   ext.append(P('<QIQI',size//512,0,cursor//512,0))
   imagefiles.append((name,cursor,fn,size))
   cursor+=size;groups_usage[group]+=size
  parts.append(P('<36s4I',n,attr,ni,num,group))
 assert used==native.keys()
 print('total_payload_bytes',sum(groups_usage))
 print('last_byte_exclusive',cursor,'bytes_remaining',LIMIT-cursor)
 for name,off,fn,size in imagefiles:print(name,off,size,fn)
 if a.mode=='plan':sys.exit(0 if cursor<=LIMIT and all(x<=MAXGROUP for x in groups_usage) else 2)
 if cursor>LIMIT or any(x>MAXGROUP for x in groups_usage):sys.exit('Over budget; no image written')
 groups=[P('<36sIQ',n,f,MAXGROUP if z else 0) for n,f,z in src_groups]
 device=[P('<QIIQ36sI',*dev[:3],LIMIT,*dev[4:])]
 blob=bytearray(); hdr=bytearray(proto)
 for i,(entries,step) in enumerate(zip([parts,ext,groups,device],[52,24,48,64])):
  struct.pack_into('<III',hdr,80+12*i,len(blob),len(entries),step)
  for e in entries:assert len(e)==step;blob+=e
 struct.pack_into('<I',hdr,44,len(blob));hdr[48:80]=H(blob);hdr[12:44]=bytes(32);hdr[12:44]=H(hdr)
 assert len(hdr)+len(blob)<=maxs
 head=bytearray(M);head[4096:4096+len(geom)]=geom;head[8192:8192+len(geom)]=geom
 for i in range(2*slots):
  j=atmeta+i*maxs;head[j:j+len(hdr)+len(blob)]=hdr+blob
 chunks=[(0xcac1,0,len(head),None)]
 pos=len(head)
 for name,off,fn,size in imagefiles:
  if off>pos:chunks.append((0xcac3,pos,off-pos,None))
  chunks.append((0xcac1,off,size,fn));pos=off+size
 if pos<LIMIT:chunks.append((0xcac3,pos,LIMIT-pos,None))
 output='lite/HyperOS4-serenity-Lite-5120MiB.super.sparse.img'
 with open(output+'.partial','wb') as o:
  o.write(P('<I4H4I',0xed26ff3a,1,0,28,12,BS,LIMIT//BS,len(chunks),0))
  for typ,off,n,fn in chunks:
   assert n>0 and n%BS==0
   o.write(P('<HHII',typ,0,n//BS,12+(n if typ==0xcac1 else 0)))
   if fn:
    with open(fn,'rb') as u:shutil.copyfileobj(u,o,8*M)
   elif typ==0xcac1:o.write(head)
 with open(output+'.partial','rb') as inf:
  s=Sparse(inf)
  slots_out=metadata(s)
  assert s.n*s.b==LIMIT
  for i in range(2*slots):
   j=atmeta+i*maxs
   assert s.read(j,len(hdr)+len(blob))==hdr+blob
  assert slots_out[0]==slots_out[1]==slots_out[2]
  for name,off,fn,n in imagefiles:
   secs,typ,first,block=slots_out[0][name][0]
   assert (secs,typ,first,block)==(n//512,0,off//512,0)
   with open(fn,'rb') as src:
    for i in range(0,n,8*M):
     val=s.read(off+i,min(n-i,8*M))
     assert val==src.read(len(val)),name
 os.rename(output+'.partial',output)
 print(output)
