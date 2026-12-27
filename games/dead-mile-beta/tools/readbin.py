import json,struct,numpy as np,sys
def read(fn):
    b=open(fn,'rb').read();hl=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+hl]);o=4+hl;n=h['v']
    def tk(dt,c):
        nonlocal o;a=np.frombuffer(b,dt,c,o);o+=((c*np.dtype(dt).itemsize+3)//4)*4;return a
    pos=tk('<i2',n*4).reshape(n,4)[:,:3]/32767*1.3+[0,1,0];nr=tk('i1',n*4).reshape(n,4)[:,:3]/127;uv=tk('<u2',n*2).reshape(n,2)/65535
    sk=tk('u1',n*4).reshape(n,4);wt=tk('u1',n*4).reshape(n,4)/255;zo=tk('u1',n*4).reshape(n,4);i0=tk('<u2',h['i0']);i1=tk('<u2',h['i1'])
    return h,pos,nr,uv,sk,wt,zo,i0,i1
if __name__=='__main__':
    h,pos,nr,uv,sk,wt,zo,i0,i1=read(sys.argv[1])
    print('bbox',pos.min(0),pos.max(0))
    for bi in [13,4,7]:
        m=(sk[:,0]==bi)&(wt[:,0]>.8);print(bi,'n',m.sum(),pos[m].min(0).round(3),pos[m].max(0).round(3))
    print('zones',np.unique(zo[:,0],return_counts=True));print('tint',np.unique(zo[:,2]))
