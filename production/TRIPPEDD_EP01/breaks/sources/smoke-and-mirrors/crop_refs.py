"""The Smoke & Mirrors reference images were saved as phone screenshots of the app that made them.
This cuts out just the picture: the rows between the app's chrome (y 800..2150 on a 1080x2400 grab)
where more than half the pixels are lit (the black letterbox and the
lone UI buttons/pills never are)."""
import glob,os,numpy as np
from PIL import Image
H=os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(f'{H}/0*.png')):
    im=Image.open(f).convert('RGB');a=np.asarray(im).astype(float)
    if im.size!=(1080,2400): im.save(f'{H}/cropped/{os.path.basename(f)}');print('kept',os.path.basename(f),im.size);continue
    lit=a.max(axis=2)>18;rows=lit.mean(axis=1);band=np.where(rows[800:2150]>0.5)[0]+800
    y0,y1=band.min(),band.max()+1;x0,x1=0,1080  # every picture spans the full phone width
    im.crop((x0,y0,x1,y1)).save(f'{H}/cropped/{os.path.basename(f)}');print('crop',os.path.basename(f),(x0,y0,x1,y1))
