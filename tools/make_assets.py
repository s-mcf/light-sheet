"""Builds every colour as HDR media (HEVC video, PNG and AVIF, all PQ at 1000 nits) plus the icons.
Usage: python3 tools/make_assets.py .      Needs NumPy, Pillow and ffmpeg with libx265 and libaom."""
import json, struct, subprocess, sys, zlib
import numpy as np
from PIL import Image, ImageDraw
OUT=sys.argv[1]
NITS=1000 # how bright the strongest channel asks to be; normal white is 203
def prim2xyz(p,w=(.3127,.3290)):
    M=np.array([[x/y,1,(1-x-y)/y] for x,y in p]).T
    return M*np.linalg.solve(M,np.array([w[0]/w[1],1,(1-w[0]-w[1])/w[1]]))
P3=prim2xyz([(.68,.32),(.265,.69),(.15,.06)]); SR=prim2xyz([(.64,.33),(.3,.6),(.15,.06)]); BT2020=prim2xyz([(.708,.292),(.17,.797),(.131,.046)])
enc=lambda c:np.where(c<=.0031308,12.92*c,1.055*np.clip(c,0,None)**(1/2.4)-.055)
dec=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def pq(nits):
    y=(np.clip(nits,0,None)/10000)**(2610/16384); return ((3424/4096+2413/128*y)/(1+2392/128*y))**(2523/32)
def daylight(T):
    x=(-4.6070e9/T**3+2.9678e6/T**2+.09911e3/T+.244063) if T<=7000 else (-2.0064e9/T**3+1.9018e6/T**2+.24748e3/T+.237040)
    y=-3*x*x+2.87*x-.275
    rgb=np.linalg.solve(P3,np.array([x/y,1,(1-x-y)/y])); return enc(rgb/rgb.max())
whites=[('Warm',4000),('Soft',5000),('White',6500),('Cool',8000),('Cold',10000)]
tints=[('Pink',(1,.36,.62)),('Amber',(1,.58,.12)),('Red',(1,.12,.08)),('Violet',(.6,.2,1)),('Blue',(.1,.26,1)),('Aqua',(.12,.9,.98))] # Display P3
cols=[(n,np.array([1,1,1.]) if T==6500 else daylight(T),T) for n,T in whites]+[(n,np.array(c,float),None) for n,c in tints]

def png(path,lin): # 16-bit, Display P3 primaries, PQ, labelled with a cICP chunk
    v=np.round(pq(lin*NITS)*65535).astype('>u2'); n=64
    ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',n,n,16,2,0,0,0))+ch(b'cICP',bytes([12,16,0,1]))
        +ch(b'cLLI',struct.pack('>II',NITS*10000,NITS*10000))+ch(b'IDAT',zlib.compress((b'\0'+v.tobytes()*n)*n,9))+ch(b'IEND',b''))
def yuv(lin,n): # one 10-bit 4:2:0 BT.2020 PQ frame
    r,g,b=pq(np.linalg.solve(BT2020,P3@lin)*NITS); y=.2627*r+.678*g+.0593*b
    px=lambda v,k:np.full(k,round(float(v)),'<u2').tobytes()
    return px(64+876*y,n*n)+px(512+896*(b-y)/1.8814,n*n//4)+px(512+896*(r-y)/1.4746,n*n//4)
TAGS='-color_primaries bt2020 -color_trc smpte2084 -colorspace bt2020nc -color_range tv'.split()
def ff(path,frame,n,count,*args):
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','yuv420p10le','-s',f'{n}x{n}','-r','24',*TAGS,'-i','-',*args,*TAGS,path],input=frame*count,check=True)
def video(path,lin):
    ff(path,yuv(lin,256),256,240,'-c:v','libx265','-preset','medium','-crf','12','-tag:v','hvc1','-movflags','+faststart','-x265-params',
       f'log-level=error:keyint=48:hdr10=1:repeat-headers=1:colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc:master-display=G(13250,34500)B(7500,3000)R(34000,16000)WP(15635,16450)L({NITS*10000},1):max-cll={NITS},{NITS}')
def avif(path,lin): ff(path,yuv(lin,256),256,1,'-c:v','libaom-av1','-still-picture','1','-crf','8','-cpu-used','6')

res=[]
for n,c,T in cols:
    p8=np.round(np.clip(c,0,1)*255).astype(int); lin=dec(p8/255); f=f'{OUT}/hdr/{n.lower()}'
    png(f+'.png',lin); video(f+'.mp4',lin); avif(f+'.avif',lin)
    s8=np.round(enc(np.clip(np.linalg.solve(SR,P3@lin),0,1))*255).astype(int); lum=float((SR@dec(s8/255))[1])
    res.append(dict(id=n.lower(),name=n,k=T,hex='#%02x%02x%02x'%tuple(s8),p3='color(display-p3 %s)'%' '.join('%.3f'%(v/255) for v in p8),ink='#000' if lum>.179 else '#fff'))
json.dump(res,open(f'{OUT}/cols.json','w'),indent=1)

def icon(sz):
    im=Image.new('RGB',(sz,sz)); d=ImageDraw.Draw(im); split=round(sz*.6); e=lambda i,n,L:round(i*L/n)
    for i in range(5): d.rectangle([0,e(i,5,split),sz,e(i+1,5,split)-1],fill=res[i]['hex'])
    for i in range(6): d.rectangle([e(i,6,sz),split,e(i+1,6,sz)-1,sz],fill=res[5+i]['hex'])
    return im
for n,s in (('icon-512',512),('icon-192',192),('apple-touch-icon',180)): icon(s).save(f'{OUT}/icons/{n}.png')
