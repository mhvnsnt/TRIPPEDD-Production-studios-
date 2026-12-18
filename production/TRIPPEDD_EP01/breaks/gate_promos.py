"""Promo gate. Every promo spec in promos/ must pass every check, or this exits 1.
   python3 gate_promos.py [promos/x.json ...]      -> gate_report.json, CREDITS.md
Raising the bar only ever ADDS checks here (PROMO-STANDARD.md)."""
import json,os,re,subprocess,sys,glob,hashlib
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.abspath(os.path.join(HERE,'../../..'))
FORBIDDEN=['western heart','alisa','tekken','concrete dragon']   # owner: never on screen; Concrete Dragon slot went to Cape Jones
BAD_AUDIO=re.compile(r'temp|espeak|placeholder|scratch|tts',re.I)
CC_BY=re.compile(r'ross-bugden',re.I)
def P(p): return p if os.path.isabs(p) else os.path.join(ROOT,p)
def probe(f,*q): return subprocess.run(['ffprobe','-v','error',*q,'-of','csv=p=0',f],capture_output=True,text=True).stdout.strip()
def gate(spec):
    S=json.load(open(spec));out=f"{HERE}/out/{S['id']}-promo.mp4";sheet=out.replace('.mp4','-sheet.png');R=[]
    def ck(name,ok,detail=''): R.append({'check':name,'pass':bool(ok),'detail':str(detail)})
    srcs=[s.get('src') or s.get('img') for s in S['shots'] if s.get('src') or s.get('img')]+[x for s in S['shots'] for x in s.get('flip',[])]
    miss=[s for s in srcs if not os.path.exists(P(s))]
    ck('every source is in the repo',not miss,miss)
    ck('sources live in our repos, not /tmp or scratch',all(not os.path.isabs(s) for s in srcs))
    text=' '.join([S['title'],S['tag']]+[s.get('card','')+' '+s.get('sub','') for s in S['shots']]).lower()
    bad=[w for w in FORBIDDEN+[w.lower() for w in S.get('never_on_screen',[])] if w in text]
    ck('no forbidden name on screen',not bad,bad)
    m=S.get('music',{}).get('src','')
    ck('no TEMP / TTS / placeholder audio',not BAD_AUDIO.search(os.path.basename(m)),m)
    ck('CC-BY music carries its credit',not CC_BY.search(m) or 'credit' in S,S.get('credit',''))
    ck('has an audio bed',bool(m) or S.get('bed') in ('storm','drone'))
    if not os.path.exists(out): ck('render exists',False,out);return S,R
    H=lambda f:hashlib.sha256(open(f,'rb').read()).hexdigest()
    rec=out.replace('.mp4','.build.json');B=json.load(open(rec)) if os.path.exists(rec) else {}
    ck('render built from this spec and builder (sha256)',B.get('spec_sha256')==H(spec) and B.get('builder_sha256')==H(f'{HERE}/build_promo.py') and B.get('render_sha256')==H(out),rec)
    dur=float(probe(out,'-show_entries','format=duration'));ck('length 12-20 s',12<=dur<=20,f'{dur:.2f}')
    v=probe(out,'-select_streams','v','-show_entries','stream=width,height,r_frame_rate');ck('1280x720 at 30 fps',v=='1280,720,30/1',v)
    ck('has audio',probe(out,'-select_streams','a','-show_entries','stream=codec_name')=='aac')
    e=subprocess.run(['ffmpeg','-i',out,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
    I=float(re.findall(r'I:\s+(-?[\d.]+) LUFS',e)[-1]);pk=float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS',e)[-1])
    ck('loudness -24 LUFS +/-2 (ATSC A/85)',abs(I+24)<=2,I);ck('true peak <= -1 dBTP',pk<=-1,pk)
    card=S.get('card_s',3)
    fz=subprocess.run(['ffmpeg','-i',out,'-vf','freezedetect=n=0.001:d=1.0','-an','-f','null','-'],capture_output=True,text=True).stderr
    starts=[float(x) for x in re.findall(r'freeze_start: ([\d.]+)',fz)];early=[x for x in starts if x<dur-card-0.2]
    ck('nothing frozen over 1 s before the end card',not early,early)
    lum=subprocess.run(['ffmpeg','-ss',f'{dur-card/2:.2f}','-i',out,'-frames:v','1','-vf','signalstats,metadata=print:key=lavfi.signalstats.YAVG','-f','null','-'],capture_output=True,text=True).stderr
    ya=float(re.findall(r'YAVG=([\d.]+)',lum)[-1]);ck('ends on the black network card',ya<40,ya)
    ck('proof sheet is the one made from this render (sha256)',os.path.exists(sheet) and B.get('sheet_sha256')==H(sheet))
    return S,R
if __name__=='__main__':
    specs=sys.argv[1:] or sorted(glob.glob(f'{HERE}/promos/*.json'));rep={};fails=0;credits=[]
    for sp in specs:
        S,R=gate(sp);n=sum(not r['pass'] for r in R);fails+=n;rep[S['id']]={'pass':n==0,'checks':R}
        print(f"{'PASS' if n==0 else 'FAIL'}  {S['id']:<28} {len(R)-n}/{len(R)}");[print('   x',r['check'],r['detail']) for r in R if not r['pass']]
        if 'credit' in S: credits.append(f"- **{S['show']} promo** — {S['credit']}")
    if len(sys.argv)==1:
        json.dump(rep,open(f'{HERE}/gate_report.json','w'),indent=1)
        open(f'{HERE}/CREDITS.md','w').write('# Promo credits\n\nWritten by gate_promos.py from the specs. Any CC-BY music must appear here and on air.\n\n'+'\n'.join(credits)+'\n')
    print('GATE','PASS' if fails==0 else f'FAIL ({fails})');sys.exit(1 if fails else 0)
