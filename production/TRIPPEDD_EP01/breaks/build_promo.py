"""Cut a network promo for one of our shows from material already in our repos.

  python3 build_promo.py promos/<show>.json      -> out/<id>-promo.mp4 + out/<id>-promo-sheet.png

Every shot is rendered to its own 1280x720 30fps clip, then concatenated, then the
TRIPPEDD bug is laid over the whole thing and the audio bed is mixed under it.

Shot kinds (paths are relative to the repo root):
  {"src": video, "t": start_s, "d": dur_s, "crop": "w:h:x:y"?, "speed": 1.0?, "fit": "fill"|"pad"? (pad keeps a square face whole), "push": [z0, z1]?}
  {"img": still, "d": dur_s, "zoom": [z0, z1]?, "focus": [fx, fy]? (0..1 of the image)}
  {"flip": [still, still, ...], "d": dur_s, "hold": frames_per_drawing (3 = on twos at 30fps), "bg": "white"?}
  {"card": "LINE ONE", "sub": "line two", "d": dur_s}   # black/white network card, mid-promo
Every shot may also carry "flash": true (two white frames at its head: a lightning cut).
Audio: "music": {"src": audio-or-video, "t": start, "vol"}  and/or  "bed": "storm" | "drone" (made here, no licence)
"credit": a licence line for any CC-BY music, copied into CREDITS.md by gate_promos.py
The end card (title / tag / TRIPPEDD) is always added.  Rules live in PROMO-STANDARD.md; gate_promos.py enforces them.
"""
import json,os,subprocess,sys,tempfile,hashlib
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.abspath(os.path.join(HERE,'../../..'))
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf';W,H,FPS=1280,720,30
def P(p): return p if os.path.isabs(p) else os.path.join(ROOT,p)
def esc(s): return s.replace('\\','\\\\').replace(':','\\:').replace("'","\u2019").replace('%','\\%')
def ff(*a): subprocess.run(['ffmpeg','-y','-v','error',*a],check=True)
FIT=f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
def card_vf(a,b,size=96): return (f"drawtext=fontfile={FONT}:text='{esc(a)}':fontcolor=white:fontsize={size}:x=(w-tw)/2:y=h/2-110,"
                                  f"drawtext=fontfile={FONT}:text='{esc(b)}':fontcolor=white:fontsize=40:x=(w-tw)/2:y=h/2+30")
def still(path,cache={}):
    # some of our art is a JPEG saved with a .png name; decode by content, hand ffmpeg a real PNG
    if path not in cache:
        from PIL import Image
        t=tempfile.mktemp(suffix='.png');Image.open(P(path)).convert('RGB').save(t);cache[path]=t
    return cache[path]
def shot(s,out):
    d=s['d'];enc=['-an','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-r',str(FPS),'-t',f'{d:.3f}',out]
    flash=",drawbox=c=white:t=fill:enable='lt(t,0.067)'" if s.get('flash') else ''
    if 'src' in s:
        sp=s.get('speed',1.0);fit=FIT if s.get('fit','fill')=='fill' else f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={s.get('bg','black')},setsar=1"
        push=''
        if 'push' in s:  # slow camera push on a held storyboard panel, so a still panel still moves
            z0,z1=s['push'];n=int(round(d*FPS));push=f",zoompan=z='{z0}+({z1}-{z0})*on/{max(n-1,1)}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s={W}x{H}:fps={FPS}"
        vf=(f"crop={s['crop']}," if 'crop' in s else '')+f"setpts=PTS/{sp},fps={FPS},{fit}{push}{flash}"
        ff('-ss',str(s['t']),'-t',f"{d*sp:.3f}",'-i',P(s['src']),'-vf',vf,*enc)
    elif 'img' in s:
        z0,z1=s.get('zoom',[1.0,1.08]);fx,fy=s.get('focus',[0.5,0.5]);n=int(round(d*FPS))
        # pad to 16:9 at 2x, then a slow push toward the focus point
        vf=(f"scale={W*2}:{H*2}:force_original_aspect_ratio=decrease,pad={W*2}:{H*2}:(ow-iw)/2:(oh-ih)/2:color={s.get('bg','black')},"
            f"zoompan=z='{z0}+({z1}-{z0})*on/{max(n-1,1)}':x='(iw-iw/zoom)*{fx}':y='(ih-ih/zoom)*{fy}':d={n}:s={W}x{H}:fps={FPS},setsar=1{flash}")
        ff('-loop','1','-i',still(s['img']),'-vf',vf,'-frames:v',str(n),*enc)
    elif 'flip' in s:
        hold=s.get('hold',3);tmp=tempfile.mkdtemp();n=int(round(d*FPS));k=0
        for i in range(n):  # handmade flipbook: each drawing held `hold` frames, cycling
            src=still(s['flip'][(i//hold)%len(s['flip'])]);os.symlink(src,f'{tmp}/{i:05d}.png')
        vf=f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color={s.get('bg','white')},setsar=1{flash}"
        ff('-framerate',str(FPS),'-i',f'{tmp}/%05d.png','-vf',vf,*enc)
    elif 'card' in s:
        ff('-f','lavfi','-i',f'color=c=black:s={W}x{H}:r={FPS}:d={d}','-vf',card_vf(s['card'],s.get('sub',''),s.get('size',96))+flash,*enc)
    else: raise SystemExit(f'unknown shot kind: {s}')
def build(spec_path):
    S=json.load(open(spec_path));os.makedirs(f'{HERE}/out',exist_ok=True);tmp=tempfile.mkdtemp()
    out=f"{HERE}/out/{S['id']}-promo.mp4";card=S.get('card_s',3);parts=[]
    for i,s in enumerate(S['shots']): p=f'{tmp}/s{i:02d}.mp4';shot(s,p);parts.append(p)
    p=f'{tmp}/end.mp4';parts.append(p)
    ff('-f','lavfi','-i',f'color=c=black:s={W}x{H}:r={FPS}:d={card}','-vf',card_vf(S['title'],S['tag'])+
       f",drawtext=fontfile={FONT}:text='TRIPPEDD':fontcolor=0xFFD400:fontsize=34:x=(w-tw)/2:y=h-120",
       '-an','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-t',str(card),p)
    open(f'{tmp}/list.txt','w').write(''.join(f"file '{x}'\n" for x in parts))
    total=sum(s['d'] for s in S['shots'])+card
    args=['-f','concat','-safe','0','-i',f'{tmp}/list.txt'];fc=[f"[0:v]drawtext=fontfile={FONT}:text='TRIPPEDD':fontcolor=white@0.75:fontsize=26:x=w-tw-28:y=h-th-24[v]"];mix=[]
    if 'music' in S:
        m=S['music'];args+=['-ss',str(m.get('t',0)),'-t',f'{total:.3f}','-i',P(m['src'])]
        fc.append(f"[{len(mix)+1}:a]aresample=48000,aformat=channel_layouts=stereo,volume={m.get('vol',0.8)}[m{len(mix)}]");mix.append(f'[m{len(mix)}]')
    if S.get('bed')=='storm':  # rain = pink noise band, thunder = brown noise swells on every flash
        args+=['-f','lavfi','-t',f'{total:.3f}','-i','anoisesrc=c=pink:r=48000:a=0.25','-f','lavfi','-t',f'{total:.3f}','-i','anoisesrc=c=brown:r=48000:a=0.9']
        a,b=len(mix)+1,len(mix)+2;flashes=[];t=0
        for s in S['shots']:
            if s.get('flash'): flashes.append(t)
            t+=s['d']
        env='+'.join(f"between(t,{x},{x+1.6})*exp(-(t-{x})*2.2)" for x in flashes) or '0'
        fc.append(f"[{a}:a]highpass=f=900,lowpass=f=7000,volume=0.5,aformat=channel_layouts=stereo[rain]")
        fc.append(f"[{b}:a]lowpass=f=140,volume='{env}':eval=frame,volume=3,aformat=channel_layouts=stereo[thun]")
        fc.append("[rain][thun]amix=inputs=2:normalize=0[storm]");mix.append('[storm]')
    if S.get('bed')=='drone':  # low two-note drone + air: made here, no licence question
        args+=['-f','lavfi','-t',f'{total:.3f}','-i','sine=f=55:r=48000','-f','lavfi','-t',f'{total:.3f}','-i','sine=f=82.4:r=48000',
               '-f','lavfi','-t',f'{total:.3f}','-i','anoisesrc=c=brown:r=48000:a=0.4']
        a=len(mix)+1
        fc.append(f"[{a}:a][{a+1}:a][{a+2}:a]amix=inputs=3:normalize=0,lowpass=f=600,tremolo=f=0.25:d=0.5,volume=0.55,aformat=channel_layouts=stereo[drone]");mix.append('[drone]')
    if not mix: args+=['-f','lavfi','-t',f'{total:.3f}','-i','anullsrc=r=48000:cl=stereo'];mix=['[1:a]']
    fc.append(''.join(mix)+(f"amix=inputs={len(mix)}:normalize=0," if len(mix)>1 else 'anull,')+
              f"afade=t=in:d=0.25,afade=t=out:st={total-1.2:.2f}:d=1.2,loudnorm=I=-24:TP=-2:LRA=11,aformat=channel_layouts=stereo[a]")
    ff(*args,'-filter_complex',';'.join(fc),'-map','[v]','-map','[a]','-c:v','libx264','-preset','medium','-crf','19',
       '-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','48000','-t',f'{total:.3f}','-movflags','+faststart',out)
    ts=[sum(s['d'] for s in S['shots'][:i])+S['shots'][i]['d']/2 for i in range(len(S['shots']))]+[total-card/2]
    sheet=out.replace('.mp4','-sheet.png');tmpf=[]
    for i,t in enumerate(ts):
        f=f'{tmp}/f{i:02d}.png';ff('-ss',f'{t:.3f}','-i',out,'-frames:v','1','-vf','scale=320:180',f);tmpf.append(f)
    cols=min(len(tmpf),6);ff(*sum((['-i',f] for f in tmpf),[]),'-filter_complex',
       ''.join(f'[{i}:v]' for i in range(len(tmpf)))+f"xstack=inputs={len(tmpf)}:layout="+'|'.join(f'{(i%cols)*320}_{(i//cols)*180}' for i in range(len(tmpf)))+f":fill=black",sheet)
    SHA=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()
    # provenance record: the gate checks these hashes, not file times (git checkout rewrites mtimes)
    json.dump({'spec':os.path.relpath(os.path.abspath(spec_path),ROOT),'spec_sha256':SHA(spec_path),'builder_sha256':SHA(__file__),
               'render_sha256':SHA(out),'sheet_sha256':SHA(sheet)},open(out.replace('.mp4','.build.json'),'w'),indent=1)
    print('ok',os.path.relpath(out,ROOT),f'{total:.1f}s',SHA(out)[:12])
if __name__=='__main__':
    for p in sys.argv[1:]: build(p)
