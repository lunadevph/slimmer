import sys,struct as s,hashlib as h, bisect, os
U=s.unpack_from
class Sparse:
 def __init__(self,f,prefix=False):
  self.f=f
  magic,v,_,fh,ch,self.b,self.n,c,_=s.unpack('<I4H4I',f.read(28))
  assert magic==0xed26ff3a and v==1 and fh>=28 and ch>=12
  self.chunks=[]; self.starts=[]; at=0; f.seek(fh)
  for i in range(c):
   header=f.read(ch)
   if prefix and len(header)!=ch:break
   t,_,n,sz=U('<HHII',header)
   pos=f.tell(); k=n*self.b
   assert t in (0xcac1,0xcac2,0xcac3,0xcac4)
   assert sz-ch==({0xcac1:k,0xcac2:4,0xcac3:0,0xcac4:4}[t])
   if k:
    self.starts.append(at);self.chunks.append((at+k,t,pos));at+=k
   f.seek(pos+sz-ch)
  if not prefix:
   assert at==self.n*self.b and f.tell()==os.fstat(f.fileno()).st_size
 def read(self,a,n):
  out=bytearray()
  while n:
   i=bisect.bisect_right(self.starts,a)-1; assert i>=0
   end,t,pos=self.chunks[i]; base=self.starts[i]; sz=min(n,end-a); assert sz>0
   if t==0xcac1:
    self.f.seek(pos+a-base);d=self.f.read(sz)
   elif t==0xcac2:
    self.f.seek(pos); o=(a-base)%4; d=(self.f.read(4)*((sz+o+3)//4))[o:o+sz]
   else:d=bytes(sz)
   assert len(d)==sz
   out+=d; a+=sz;n-=sz
  return bytes(out)
def metadata(a, first_only=False):
 print('sparse_geometry',a.n*a.b)
 g=a.read(4096,52); magic,sz,digest,maxs,slots,bs=U('<II32sIII',g)
 assert magic==0x616c4467 and sz==52 and h.sha256(g[:8]+bytes(32)+g[40:]).digest()==digest
 print('metadata_max, slots, block_size',maxs,slots,bs)
 allparts=[]
 assert 1 <= slots <= 8 and 4096 <= maxs <= 1024*1024 and bs == 4096
 for slot in range(1 if first_only else slots):
  start=12288+slot*maxs
  x=a.read(start,128);magic,maj,mi,z=U('<IHHI',x)
  assert (magic,maj)==(0x414c5030,10)
  x=a.read(start,z); tt=U('<I',x,44)[0]; tb=a.read(start+z,tt)
  assert h.sha256(x[:12]+bytes(32)+x[44:]).digest()==x[12:44]
  assert h.sha256(tb).digest()==x[48:80]
  def table(index,fmt):
   off,count,step=U('<III',x,80+12*index)
   assert step==s.calcsize(fmt) and off+count*step<=len(tb)
   return [U(fmt,tb,off+j*step) for j in range(count)]
  nm=lambda b:b.rstrip(b'\x00').decode()
  ps=table(0,'<36s4I'); ext=table(1,'<QIQI'); gs=table(2,'<36sIQ'); ds=table(3,'<QIIQ36sI')
  print('slot, version, flags',slot,maj,mi,(U('<I',x,128)[0] if z>=132 else 0))
  print('devices', [(t[:4],nm(t[4]),t[5]) for t in ds]);print('groups',[(nm(a),b,c) for a,b,c in gs])
  parts={}
  for name,attr,first,num,group in ps:
   name=nm(name); ee=ext[first:first+num]; parts[name]=ee
   print(name,nm(gs[group][0]),sum(e[0]*512 for e in ee),ee,attr)
  total=sum(e[0]*512 for ee in parts.values() for e in ee)
  print('total_partition_bytes',total,'over_5gib_bytes',total-5*2**30)
  allparts.append(parts)
 return allparts
if __name__=='__main__':
 fn=sys.argv[1]
 with open(fn,'rb') as f:
  a=Sparse(f,'--prefix' in sys.argv); parts=metadata(a)
  if len(sys.argv)>2 and sys.argv[2]=='--extract':
   os.makedirs('parts',exist_ok=True)
   for name in sys.argv[3:]:
    with open('parts/'+name+'.img','wb') as out:
     for count,typ,beg,dev in parts[0][name]:
      assert typ in (0,1) and dev==0
      for x in range(0,count*512,8*2**20):
       n=min(8*2**20,count*512-x); d=a.read(beg*512+x,n) if typ==0 else bytes(n)
       if d.count(0)==len(d):out.seek(len(d),1)
       else:out.write(d)
     out.truncate()
