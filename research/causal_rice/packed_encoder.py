"""Bitstream-compatible incremental Rice encoder; compare against bench.codec."""
import random, time, tracemalloc, json
import bench

def encode(raw,w,h,context):
    if len(raw)!=w*h*3: raise ValueError("invalid input length")
    out=bytearray(); buf=0; n=0; acc=[16]*12
    for i in range(len(raw)):
        x=i//3%w; y=i//3//w
        a=raw[i-3] if x else 0
        b=raw[i-w*3] if y else 0
        c=raw[i-w*3-3] if x and y else 0
        p=sorted((a,b,a+b-c))[1]
        j=i%3*4+(min(3,(abs(a-c)+abs(b-c))//16) if context else 0)
        k=max(0,min(7,(acc[j]//8).bit_length()-1))
        d=(raw[i]-p+128)%256-128
        v=2*d if d>=0 else -2*d-1
        width=(v>>k)+1+k
        buf=(buf<<width)|(1<<k)|(v&((1<<k)-1))
        n+=width
        while n>=8:
            n-=8
            out.append((buf>>n)&255)
        buf &= (1<<n)-1
        acc[j]=acc[j]-(acc[j]>>3)+v
    if n: out.append(buf<<(8-n))
    return bytes(out)

def measure(fn):
    t=time.perf_counter(); blob=fn(); elapsed=time.perf_counter()-t
    tracemalloc.start()
    try:
        again=fn(); peak=tracemalloc.get_traced_memory()[1]
    finally: tracemalloc.stop()
    assert again==blob
    return blob,elapsed,peak

def main():
    rng=random.Random(20261202); rows=[]
    for w,h in [(1,1),(1,257),(257,1),(64,64),(127,65)]:
        for kind in ('random','flat','ramp'):
            raw=bytes(rng.randrange(256) if kind=='random' else 128 if kind=='flat' else i%256 for i in range(w*h*3))
            for ctx in (0,1):
                a,t1,m1=measure(lambda:bench.codec(raw,w,h,ctx))
                b,t2,m2=measure(lambda:encode(raw,w,h,ctx))
                assert a==b and bench.codec(b,w,h,ctx,True)==raw
                rows.append(dict(w=w,h=h,kind=kind,context=ctx,bytes=len(b)+9,reference_s=t1,incremental_s=t2,reference_python_peak=m1,incremental_python_peak=m2))
    print(json.dumps(rows,indent=2))
if __name__=='__main__': main()
