"""Exploratory reversible adaptive Rice coding; run python bench.py."""
import io, struct, time, json
from PIL import Image
from skimage import data
import numpy as np

def codec(raw,w,h,context,decode=False):
    out=bytearray(w*h*3) if decode else raw
    bits=[]; pos=0; acc=[16]*12
    for i in range(w*h*3):
        x=i//3%w; y=i//3//w
        a=out[i-3] if x else 0
        b=out[i-w*3] if y else 0
        c=out[i-w*3-3] if x and y else 0
        p=sorted((a,b,a+b-c))[1]
        j=i%3*4+(min(3,(abs(a-c)+abs(b-c))//16) if context else 0)
        k=max(0,min(7,(acc[j]//8).bit_length()-1))
        if decode:
            q=0
            while not ((raw[pos//8]>>(7-pos%8))&1):
                q+=1; pos+=1
            pos+=1; v=q<<k
            for t in range(k):
                v|=((raw[pos//8]>>(7-pos%8))&1)<<(k-1-t); pos+=1
            out[i]=(p+(v//2 if v%2==0 else -(v//2)-1))%256
        else:
            d=(out[i]-p+128)%256-128
            v=2*d if d>=0 else -2*d-1
            bits.extend([0]*(v>>k)+[1]+[(v>>t)&1 for t in range(k-1,-1,-1)])
        acc[j]=acc[j]-(acc[j]>>3)+v
    if decode: return bytes(out)
    bits.extend([0]*((-len(bits))%8))
    return bytes(sum(bits[i+t]<<(7-t) for t in range(8)) for i in range(0,len(bits),8))

def main():
    rows=[]
    for split,names in [('dev',['astronaut','coffee','chelsea']),('test',['rocket','hubble_deep_field','immunohistochemistry'])]:
        for name in names:
            im=Image.fromarray(getattr(data,name)()).convert('RGB').resize((96,96),Image.Resampling.LANCZOS)
            raw=im.tobytes()
            for mode in [0,1]:
                t=time.perf_counter()
                blob=struct.pack('>4sHHB',b'BRC1',96,96,mode)+codec(raw,96,96,mode)
                enc=time.perf_counter()-t
                t=time.perf_counter()
                magic,w,h,m=struct.unpack('>4sHHB',blob[:9])
                assert magic==b'BRC1' and codec(blob[9:],w,h,m,True)==raw
                rows.append(dict(split=split,image=name,codec='rice'+str(mode),bytes=len(blob),encode_s=enc,decode_s=time.perf_counter()-t))
            for fmt,opts in [('PNG',dict(compress_level=9)),('WEBP',dict(lossless=True,method=6))]:
                t=time.perf_counter(); f=io.BytesIO(); im.save(f,format=fmt,**opts); enc=time.perf_counter()-t
                t=time.perf_counter(); assert Image.open(io.BytesIO(f.getvalue())).convert('RGB').tobytes()==raw
                rows.append(dict(split=split,image=name,codec=fmt,bytes=len(f.getvalue()),encode_s=enc,decode_s=time.perf_counter()-t))
    print(json.dumps(rows,indent=2))
if __name__=='__main__': main()
