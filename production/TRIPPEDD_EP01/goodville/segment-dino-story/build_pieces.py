"""Derive the extra cutout pieces from the EXISTING layers (never regenerate art).
python3 build_pieces.py  -> layers/dangly/{oldhead_mouthless,cigarette,mouth_*}.png, layers/dino/{dino_head,dino_body}.png
Deterministic: same inputs give the same bytes. Re-run only if a source piece changes."""
import os,json,numpy as np,cv2
from PIL import Image
D=os.path.dirname(os.path.abspath(__file__));K=f'{D}/../kits/old-head'
def rgba(p): return np.array(Image.open(p).convert('RGBA'))
def save(a,p): Image.fromarray(a).save(f'{D}/{p}');print('wrote',p,a.shape[1],'x',a.shape[0])
meta={}
# ---- Dangly: jaw split. Mouth line + cigarette sit in head px box (66..134, 130..158)
h=rgba(f'{D}/layers/dangly/oldhead_head.png');x0,y0,x1,y1=66,130,134,158
box=h[y0:y1,x0:x1,:3].astype(int)
skin=np.median(h[118:128,70:120,:3].reshape(-1,3),0)
diff=np.abs(box-skin).sum(2)
m=np.zeros(h.shape[:2],np.uint8);m[y0:y1,x0:x1]=(diff>70).astype(np.uint8)*255
m=cv2.dilate(m,np.ones((3,3),np.uint8),iterations=2)
bgr=cv2.cvtColor(h[:,:,:3],cv2.COLOR_RGB2BGR);inp=cv2.inpaint(bgr,m,4,cv2.INPAINT_TELEA)
out=h.copy();out[:,:,:3]=cv2.cvtColor(inp,cv2.COLOR_BGR2RGB);save(out,'layers/dangly/oldhead_mouthless.png')
# cigarette = the brown/white stick right of x=98 inside the box (the painted mouth line is left of it)
cig=np.zeros_like(h);cm=np.zeros(h.shape[:2],bool);cm[y0:y1,98:x1]=diff[:,98-x0:]>70
# keep only pixels on the stick itself (within 3.5 px of its centre line), so the jacket edge is not taken
A,B=np.array([98.,137.]),np.array([128.,150.]);yy,xx=np.mgrid[0:h.shape[0],0:h.shape[1]]
P=np.stack([xx,yy],-1)-A;t=np.clip((P@(B-A))/((B-A)@(B-A)),0,1);dist=np.linalg.norm(P-t[...,None]*(B-A),axis=-1)
cm&=dist<3.5
cig[cm]=h[cm];ys,xs=np.nonzero(cm);cb=(int(xs.min()),int(ys.min()),int(xs.max())+1,int(ys.max())+1)
save(cig[cb[1]:cb[3],cb[0]:cb[2]],'layers/dangly/cigarette.png');meta['cigarette_at']=cb[:2]
# kit mouths scaled to this head (kit = 3.57x key art, head = 195/145 = 1.345x key art) and centred on the mouth line
sc=1.345/3.57*1.15;meta['mouth_centre']=[95,141];meta['mouths']={}
for n in ['ooh','open','yell']:
    k=Image.open(f'{K}/mouth_{n}.png').convert('RGBA');k=k.crop(k.getbbox())
    k=k.resize((max(1,round(k.width*sc)),max(1,round(k.height*sc))),Image.LANCZOS);k.save(f'{D}/layers/dangly/mouth_{n}.png')
    meta['mouths'][n]=list(k.size);print('wrote mouth',n,k.size)
# ---- Dino: tail re-attached behind the body, head cut at the neck line for the pop-off
d=rgba(f'{D}/layers/dino/dino_full.png');H,W=d.shape[:2];NECK=118;TAILX=165;PAD=50
body=d.copy();body[:,TAILX:]=0;tail=d[:,TAILX:].copy();tail=tail[:,::-1]
ty=np.nonzero(tail[:,:,3].max(1))[0];tx=np.nonzero(tail[:,:,3].max(0))[0]
tail=tail[ty.min():ty.max()+1,tx.min():tx.max()+1]
canvas=np.zeros((H,W+PAD,4),np.uint8);tw=tail.shape[1]
TY=ty.min()-22;bdx=np.nonzero(body[TY:TY+len(ty)-1,:,3].max(0))[0];tip=PAD+int(bdx.min())+12;tl=np.zeros_like(canvas);tl[TY:TY+tail.shape[0],tip-tw:tip][tail[:,:,3]>0]=tail[tail[:,:,3]>0]  # base against his back, raised onto the torso
bd=np.zeros_like(canvas);bm=body[:,:,3]>0;bd[:,PAD:PAD+W][bm]=body[bm]
head=bd.copy();head[NECK:]=0
torso=tl.copy();lo=bd.copy();lo[:NECK]=0;om=lo[:,:,3]>0;torso[om]=lo[om]   # tail behind, rides with the body
save(head,'layers/dino/dino_head.png');save(torso,'layers/dino/dino_body.png');meta['dino']={'neck_y':NECK,'pad_left':PAD}
json.dump(meta,open(f'{D}/layers/pieces_meta.json','w'),indent=1);print(meta)
