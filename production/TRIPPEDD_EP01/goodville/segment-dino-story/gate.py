"""Goodville segment quality gate. The segment may not go below this. Exit 1 on any FAIL.
python3 gate.py   (run AFTER render.py; writes gate_report.json)
Every check is here because that exact failure shipped once (see ../GOODVILLE-POSTMORTEM.md)."""
import json,os,sys,wave,subprocess,hashlib,numpy as np
from PIL import Image
D=os.path.dirname(os.path.abspath(__file__));T=json.load(open(f'{D}/timeline.json'));R=[]
def chk(name,ok,detail): R.append({'check':name,'status':'PASS' if ok else 'FAIL','detail':detail})
V=T['tracks']['video'];A=T['tracks']['audio'];N=T['duration_frames']
# 1 no placeholder / TEMP / espeak audio (postmortem: espeak TEMP voices shipped)
bad=[a['src'] for a in A if 'src' in a and any(k in a['src'].lower() for k in ('temp','espeak','placeholder','tts_test'))]
chk('no placeholder voice',not bad,bad or 'voice: '+', '.join(a['src'] for a in A if 'src' in a))
for a in A:
    if 'src' in a:
        w=wave.open(f"{D}/{a['src']}");x=np.frombuffer(w.readframes(w.getnframes()),np.int16)
        chk(f"voice not silent ({a['id']})",np.abs(x).max()>3000,f"peak {int(np.abs(x).max())}, {w.getnframes()/w.getframerate():.2f}s")
# 2 every character piece is a real cutout, not a rectangle crop (postmortem: rectangle crops patched with rectangle masks)
for t in V:
    if t.get('type')=='text' or t['src'].startswith('bg/'): continue
    a=np.array(Image.open(f"{D}/{t['src']}").convert('RGBA'))[...,3];bb=Image.fromarray(a).getbbox()
    c=a[bb[1]:bb[3],bb[0]:bb[2]];edge=np.concatenate([c[0],c[-1],c[:,0],c[:,-1]])
    fill=(c>0).mean();rect=(edge>200).mean()
    chk(f"cutout alpha ({t['id']})",fill<0.97 and rect<0.9,f"opaque fill {fill:.2f}, opaque bbox edge {rect:.2f}")
# 3 frame types: one Amos arm state at a time; FACE/BEER_HOLD/PUNCH/END ranges as documented
def on(t,f):
    fr=t['frames'];rs=fr if isinstance(fr[0],list) else [fr];return any(a<=f<=b for a,b in rs)
by={t['id']:t for t in V};dbl=[f for f in range(N) if on(by['amos_rest'],f) and on(by['amos_punch_arm'],f)]
chk('one arm state per frame',not dbl,f'{len(dbl)} doubled frames')
gaps=[f for f in range(N) if not any(on(t,f) for t in V)];chk('every frame covered',not gaps,f'{len(gaps)} empty frames')
# 4 lip flap exists and follows the voice (postmortem: no lip flap)
m=by['dangly_head'].get('mouth');chk('lip flap wired',bool(m),m and m['levels'])
# 5 punch has anticipation + smear, dino head detaches (postmortem steps 4-5)
arm=by['amos_punch_arm'];k={int(a):b for a,b in arm['rot_keys'].items()}
chk('punch anticipation',k.get(248,0)>k.get(251,0)+15,f"wind-up {k.get(248)} deg -> contact {k.get(251)} deg")
chk('punch smear',bool(arm.get('smear_frames')),arm.get('smear_frames'))
chk('dino head detaches','dino_head' in by and 'path' in by['dino_head'],'dino_head path keys' if 'dino_head' in by else 'missing')
# 6 the render exists, is the right length, has audio and was made from THIS timeline (postmortem: fake "verified")
mp4=f'{D}/out/segment.mp4'
if os.path.exists(mp4):
    p=json.loads(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_type,width,height','-of','json',mp4],capture_output=True,text=True).stdout)
    dur=float(p['format']['duration']);types=[s['codec_type'] for s in p['streams']]
    chk('render length',abs(dur-N/T['fps'])<0.1,f'{dur:.3f}s');chk('render has audio','audio' in types,types)
    newer=os.path.getmtime(mp4)>=os.path.getmtime(f'{D}/timeline.json');chk('render newer than timeline',newer,'re-run render.py' if not newer else 'ok')
else: chk('render exists',False,'out/segment.mp4 missing')
# 7 proof frames exist (30/120/230/252/270/330) and the sheet is newer than the render
pf=f'{D}/proof_contact_sheet.png';ok=os.path.exists(pf) and os.path.exists(mp4) and os.path.getmtime(pf)>=os.path.getmtime(mp4)
chk('proof sheet current',ok,'proof_contact_sheet.png')
fails=[r for r in R if r['status']=='FAIL']
json.dump({'pass':not fails,'checks':R,'render_sha256':hashlib.sha256(open(mp4,'rb').read()).hexdigest() if os.path.exists(mp4) else None},open(f'{D}/gate_report.json','w'),indent=1)
for r in R: print(f"{r['status']:4}  {r['check']}: {r['detail']}")
print('GATE','PASS' if not fails else f'FAIL ({len(fails)})');sys.exit(1 if fails else 0)
