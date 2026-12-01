"""Color ablation, using the existing Rice codec. Run from this directory."""
import bench
import io, json, struct, time, hashlib
from PIL import Image
from skimage import data
import numpy as np

def transform(raw, mode, inverse=False):
    a=np.frombuffer(raw,dtype=np.uint8).reshape(-1,3).copy()
    r,g,b=a.T.copy()
    if mode==1:
        a[:,0]=r+g if inverse else r-g
        a[:,2]=b+g if inverse else b-g
    elif mode==2:
        if inverse:
            a[:,1]=g+r
            a[:,2]=b+a[:,1]
        else:
            a[:,1]=g-r
            a[:,2]=b-g
    return a.tobytes()

def main():
    rows=[]
    for split,names in [('dev',['astronaut','coffee','chelsea']),('regression',['rocket','hubble_deep_field','immunohistochemistry'])]:
        for name in names:
            im=Image.fromarray(getattr(data,name)()).convert('RGB').resize((96,96),Image.Resampling.LANCZOS)
            raw=im.tobytes()
            for mode in range(3):
                for ctx in range(2):
                    t=time.perf_counter()
                    blob=struct.pack('>4sHHB',b'BRC2',96,96,mode*2+ctx)+bench.codec(transform(raw,mode),96,96,ctx)
                    enc=time.perf_counter()-t
                    t=time.perf_counter()
                    magic,w,h,flag=struct.unpack('>4sHHB',blob[:9])
                    assert magic==b'BRC2'
                    assert transform(bench.codec(blob[9:],w,h,flag%2,True),flag//2,True)==raw
                    rows.append(dict(split=split,image=name,codec=f'rice-{mode}-{ctx}',bytes=len(blob),encode_s=enc,decode_s=time.perf_counter()-t,sha256=hashlib.sha256(raw).hexdigest()))
            for fmt,opts in [('PNG',dict(compress_level=9)),('WEBP',dict(lossless=True,method=6))]:
                t=time.perf_counter(); f=io.BytesIO(); im.save(f,format=fmt,**opts); enc=time.perf_counter()-t
                t=time.perf_counter(); assert Image.open(io.BytesIO(f.getvalue())).convert('RGB').tobytes()==raw
                rows.append(dict(split=split,image=name,codec=fmt,bytes=len(f.getvalue()),encode_s=enc,decode_s=time.perf_counter()-t))
    print(json.dumps(rows,indent=2))
if __name__=='__main__': main()
