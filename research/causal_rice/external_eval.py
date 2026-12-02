"""Frozen full-resolution external-corpus evaluation. Python 3, Pillow, numpy, scikit-image.
Usage: python external_eval.py /path/to/heldout_pngs > external.json
Use a previously unseen corpus (e.g. Kodak); do not tune on these results.
"""
import hashlib, io, json, pathlib, struct, sys, time, platform
from PIL import Image, __version__ as pillow_version
from packed_encoder import encode
from color_ablation import transform
from bench import codec

def evaluate(path):
    im=Image.open(path).convert("RGB")
    w,h=im.size
    raw=im.tobytes()
    digest=hashlib.sha256(raw).hexdigest()
    rows=[]
    # Frozen development winner from earlier ablation; no per-image selection.
    for mode,ctx in [(0,0),(1,1)]:
        t=time.perf_counter()
        blob=struct.pack(">4sHHB",b"BRC2",w,h,mode*2+ctx)+encode(transform(raw,mode),w,h,ctx)
        enc=time.perf_counter()-t
        t=time.perf_counter()
        magic,dw,dh,flag=struct.unpack(">4sHHB",blob[:9])
        assert magic==b"BRC2" and (dw,dh)==(w,h)
        assert transform(codec(blob[9:],dw,dh,flag%2,True),flag//2,True)==raw
        rows.append(dict(codec=f"rice-{mode}-{ctx}",bytes=len(blob),encode_s=enc,decode_s=time.perf_counter()-t))
    for fmt,opts in [("PNG",dict(compress_level=9)),("WEBP",dict(lossless=True,method=6))]:
        t=time.perf_counter()
        f=io.BytesIO(); im.save(f,format=fmt,**opts); blob=f.getvalue()
        enc=time.perf_counter()-t
        t=time.perf_counter()
        assert Image.open(io.BytesIO(blob)).convert("RGB").tobytes()==raw
        rows.append(dict(codec=fmt,bytes=len(blob),encode_s=enc,decode_s=time.perf_counter()-t))
    return dict(image=path.name,width=w,height=h,pixel_sha256=digest,source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),rows=rows)

def main():
    paths=sorted(pathlib.Path(sys.argv[1]).glob("*.png"))
    if not paths: raise SystemExit("No PNG input files")
    results=[evaluate(p) for p in paths]
    assert len({r["pixel_sha256"] for r in results})==len(results), "Duplicate pixels"
    print(json.dumps(dict(python=sys.version,platform=platform.platform(),pillow=pillow_version,results=results),indent=2))
if __name__=="__main__": main()
