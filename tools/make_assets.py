"""Builds the solid-colour HDR JPEGs (SDR base + uniform gain map) and the icons.
Every pixel's gain is 2^3, so a display scales the whole tint by its full headroom (up to 8x) with no hue shift."""
import io, struct, json, sys
import numpy as np
from PIL import Image, ImageCms, ImageDraw
OUT=sys.argv[1]
GAIN=3.0 # stops
# ---- colour maths
def prim2xyz(p,w):
    M=np.array([[x/y,1,(1-x-y)/y] for x,y in p]).T
    W=np.array([w[0]/w[1],1,(1-w[0]-w[1])/w[1]])
    return M*np.linalg.solve(M,W)
D65=(.3127,.3290)
P3=prim2xyz([(.68,.32),(.265,.69),(.15,.06)],D65); SR=prim2xyz([(.64,.33),(.3,.6),(.15,.06)],D65)
enc=lambda c:np.where(c<=.0031308,12.92*c,1.055*np.clip(c,0,None)**(1/2.4)-.055)
dec=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def daylight(T):
    x=(-4.6070e9/T**3+2.9678e6/T**2+.09911e3/T+.244063) if T<=7000 else (-2.0064e9/T**3+1.9018e6/T**2+.24748e3/T+.237040)
    y=-3*x*x+2.87*x-.275
    rgb=np.linalg.solve(P3,np.array([x/y,1,(1-x-y)/y])); return enc(rgb/rgb.max())
whites=[('Warm',4000),('Soft',5000),('White',6500),('Cool',8000),('Cold',10000)]
tints=[('Pink',(1,.36,.62)),('Amber',(1,.58,.12)),('Red',(1,.12,.08)),('Violet',(.6,.2,1)),('Blue',(.1,.26,1)),('Aqua',(.12,.9,.98))]
cols=[(n,np.array([1,1,1.]) if T==6500 else daylight(T),T) for n,T in whites]+[(n,np.array(c,float),None) for n,c in tints]
# ---- Display P3 ICC profile
s15=lambda v:struct.pack('>i',round(v*65536))
xyz=lambda v:b'XYZ \0\0\0\0'+b''.join(map(s15,v))
def mluc(t): b=t.encode('utf-16-be'); return b'mluc\0\0\0\0'+struct.pack('>II',1,12)+b'enUS'+struct.pack('>II',len(b),28)+b
def icc():
    para=b'para\0\0\0\0'+struct.pack('>HH',3,0)+b''.join(map(s15,(2.4,1/1.055,.055/1.055,1/12.92,.04045)))
    chad=np.array([[1.047886,.022919,-.050216],[.029582,.990484,-.017079],[-.009252,.015073,.751678]]); m=chad@P3
    tags=[(b'desc',mluc('Display P3')),(b'cprt',mluc('CC0')),(b'wtpt',xyz((.9642,1,.8249))),(b'rXYZ',xyz(m[:,0])),(b'gXYZ',xyz(m[:,1])),(b'bXYZ',xyz(m[:,2])),
          (b'rTRC',para),(b'gTRC',para),(b'bTRC',para),(b'chad',b'sf32\0\0\0\0'+b''.join(map(s15,chad.flatten())))]
    off=128+4+12*len(tags); table=struct.pack('>I',len(tags)); data=b''; seen={}
    for k,v in tags:
        if v not in seen: seen[v]=off+len(data); data+=v+b'\0'*(-len(v)%4)
        table+=k+struct.pack('>II',seen[v],len(v))
    h=struct.pack('>I4sI4s4s4s',off+len(data),b'\0\0\0\0',0x04300000,b'mntr',b'RGB ',b'XYZ ')+struct.pack('>6H',2026,1,1,0,0,0)+b'acsp'+b'\0'*28+s15(.9642)+s15(1)+s15(.8249)
    return h.ljust(128,b'\0')+table+data
ICC=icc()
# ---- JPEG container
seg=lambda m,b:bytes([255,m])+struct.pack('>H',len(b)+2)+b
def scan(img):  # JPEG without SOI / JFIF
    b=io.BytesIO(); img.save(b,'JPEG',quality=100,subsampling=0); b=b.getvalue(); assert b[2:4]==b'\xff\xe0'
    return b[4+struct.unpack('>H',b[4:6])[0]:]
JFIF=seg(0xE0,b'JFIF\0\x01\x01\0\0\x01\0\x01\0\0'); XNS=b'http://ns.adobe.com/xap/1.0/\0'; ISO=b'urn:iso:std:iso:ts:21496:-1\0'
xmp=lambda inner:seg(0xE1,XNS+f'<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">{inner}</rdf:RDF></x:xmpmeta>'.encode())
def gainmap():
    x=xmp(f'<rdf:Description rdf:about="" xmlns:hdrgm="http://ns.adobe.com/hdr-gain-map/1.0/" hdrgm:Version="1.0" hdrgm:BaseRenditionIsHDR="False" hdrgm:GainMapMin="0" hdrgm:GainMapMax="{GAIN}" hdrgm:Gamma="1" hdrgm:OffsetSDR="0" hdrgm:OffsetHDR="0" hdrgm:HDRCapacityMin="0" hdrgm:HDRCapacityMax="{GAIN}"/>')
    D=1000000; n=lambda v:struct.pack('>iI',round(v*D),D)
    iso=struct.pack('>HHB',0,0,0x40)+n(0)+n(GAIN)+n(0)+n(GAIN)+n(1)+n(0)+n(0)
    return b'\xff\xd8'+JFIF+x+seg(0xE2,ISO+iso)+scan(Image.new('L',(64,64),255))
GM=gainmap()
def ultra(rgb8):
    x=xmp(f'<rdf:Description rdf:about="" xmlns:Container="http://ns.google.com/photos/1.0/container/" xmlns:Item="http://ns.google.com/photos/1.0/container/item/" xmlns:hdrgm="http://ns.adobe.com/hdr-gain-map/1.0/" hdrgm:Version="1.0"><Container:Directory><rdf:Seq><rdf:li rdf:parseType="Resource"><Container:Item Item:Semantic="Primary" Item:Mime="image/jpeg"/></rdf:li><rdf:li rdf:parseType="Resource"><Container:Item Item:Semantic="GainMap" Item:Mime="image/jpeg" Item:Length="{len(GM)}"/></rdf:li></rdf:Seq></Container:Directory></rdf:Description>')
    head=b'\xff\xd8'+JFIF+x+seg(0xE2,ISO+b'\0\0\0\0')+seg(0xE2,b'ICC_PROFILE\0\x01\x01'+ICC)
    body=scan(Image.new('RGB',(64,64),tuple(rgb8)))
    total=len(head)+4+4+82+len(body); base=len(head)+8
    mpf=b'MM\0*\0\0\0\x08'+struct.pack('>H',3)+struct.pack('>HHI4s',0xB000,7,4,b'0100')+struct.pack('>HHII',0xB001,4,1,2)+struct.pack('>HHII',0xB002,7,32,50)+b'\0\0\0\0'
    mpf+=struct.pack('>IIIHH',0x030000,total,0,0,0)+struct.pack('>IIIHH',0,len(GM),total-base,0,0); assert len(mpf)==82
    out=head+seg(0xE2,b'MPF\0'+mpf)+body; assert len(out)==total
    return out+GM
res=[]
for n,c,T in cols:
    p8=np.round(np.clip(c,0,1)*255).astype(int); s=enc(np.clip(np.linalg.solve(SR,P3@dec(p8/255)),0,1)); s8=np.round(s*255).astype(int)
    lum=float((SR@dec(s8/255))[1]); ink='#000' if (lum+.05)/.05>=1.05/(lum+.05) else '#fff'
    b=ultra(p8); open(f'{OUT}/hdr/{n.lower()}.jpg','wb').write(b)
    res.append(dict(id=n.lower(),name=n,k=T,hex='#%02x%02x%02x'%tuple(s8),p3='color(display-p3 %s)'%' '.join('%.3f'%(v/255) for v in p8),ink=ink,bytes=len(b)))
    # check the base decodes to the intended sRGB colour
    im=Image.open(io.BytesIO(b)); conv=ImageCms.profileToProfile(im.convert('RGB'),ImageCms.ImageCmsProfile(io.BytesIO(im.info['icc_profile'])),ImageCms.createProfile('sRGB'))
    print(res[-1], 'decoded P3',im.convert('RGB').getpixel((9,9)),'->sRGB',conv.getpixel((9,9)),'mpo frames',getattr(im,'n_frames',1))
json.dump(res,open('cols.json','w'))
# ---- icons: the app's own colour chart
def icon(sz,pad=0):
    im=Image.new('RGB',(sz,sz),res[2]['hex']); d=ImageDraw.Draw(im); split=round(sz*.6); e=lambda i,n,L:round(i*L/n)
    for i in range(5): d.rectangle([0,e(i,5,split),sz,e(i+1,5,split)-1],fill=res[i]['hex'])
    for i in range(6): d.rectangle([e(i,6,sz),split,e(i+1,6,sz)-1,sz],fill=res[5+i]['hex'])
    return im
for n,s in (('icon-512',512),('icon-192',192),('apple-touch-icon',180)): icon(s).save(f'{OUT}/icons/{n}.png')
