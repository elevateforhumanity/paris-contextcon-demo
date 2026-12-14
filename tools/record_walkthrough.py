"""Render a captioned video of real command output and saved live Meko evidence.

This is an evidence walkthrough, not a claimed screen capture or new live run.
Requires Pillow and ffmpeg. Run from the repository root.
"""
import json,subprocess,sys,tempfile,textwrap,hashlib
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'walkthrough'
OUT.mkdir(exist_ok=True)
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'
SANS='/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf'


def execute(args):
    completed=subprocess.run(args,cwd=ROOT,capture_output=True,text=True)
    result=completed.stdout+completed.stderr
    result=result.replace(str(ROOT),'<demo>')
    if completed.returncode:raise RuntimeError('Recording command failed: '+args[0])
    return {'command':' '.join(args).replace(sys.executable,'python'),'exit_code':completed.returncode,'output':result}

commands=[execute([sys.executable,'-m','unittest','discover','-s','tests','-v']),
          execute([sys.executable,'-m','paris_demo.inspect','evidence/live-meko-001'])]
report=json.loads((ROOT/'evidence/live-meko-001/report.json').read_text())
trace=json.loads((ROOT/'evidence/live-meko-001/shared-trace.json').read_text())
first=[r for r in trace if r['ticket']=='SYN-001']
repeat=[r for r in trace if r['ticket']=='SYN-007']
verdict=next(r for r in first if r['event']=='behavioral-verdict')
handoff=next(r for r in repeat if r['event']=='handoff')
check=next(r for r in repeat if r['event']=='context-search')
scenes=[
 (12,'PARIS: Never Solve It Twice',
  ['ContextCon / Agentic support','One tested repair becomes the next agent\'s context.','','36 fictional tickets. Six recurring problems.','Real Meko context; deterministic support workers.'],
  'Captioned evidence walkthrough. Recorded command output plus saved live-run traces.'),
 (18,'A shared memory with separate responsibilities',
  ['ELLIE   searches context and checks the current state','PARIS   diagnoses and applies an allowlisted repair','LIZZY   produces a resolution artifact','ZORA    tests behavior and unchanged records','','Only successful outcomes become repair memories.'],
  'Role ownership mirrors the inspected PARIS architecture. No production source is included.'),
 (20,'First workbook ticket: verify before learning',
  ['Saved live Meko trace: SYN-001','PARIS: save_endpoint legacy -> v2','LIZZY: creates the synthetic state artifact',
   'ZORA behavioral pass: '+str(verdict['details']['pass']),
   'Unrelated state preserved: '+str(verdict['details']['preserved_other_state']),
   'Proof SHA-256: '+verdict['hash'][:24]+'...',
   'PARIS: stores this verified outcome in Meko'],
  'This scene replays the completed authenticated run; it is not a new live repair.'),
 (20,'Next workbook ticket: Ellie remembers',
  ['Saved live Meko trace: SYN-007','Meko retrieval accepted: '+str(check['details']['accepted']),
   'Memory writer: '+handoff['details']['memory_writer'],
   'Source ticket: '+handoff['details']['source_ticket'],
   'Handoff: ELLIE -> PARIS','One precondition probe, then repair and reverification.'],
  'A different role reuses the first repair. The new outcome must still pass Zora.'),
 (20,'The comparison preserves outcome quality',
  ['Identical 36-ticket workload in both arms.','Resolved: baseline 36/36; Meko 36/36','Diagnostic probes: 126 -> 51 (59.52% fewer)',
   '30 cross-agent reuses; five in every issue family.','192 successful Meko tool receipts.','Independent readback: 36 messages per role.'],
  'Fewer diagnostic probes does not mean 59.52% fewer total calls or tokens.'),
 (20,'Honest measurements include the overhead',
  ['Meko mean: first-time 32.831 s; repeat 21.111 s.','The in-process no-memory baseline averaged 0.152 ms.',
   'Remote Meko was slower overall in this small workload.','Cold/repeat times include initial conversation setup.','Support-model tokens and cost were not measured.',
   'The optional model executor has no verified live run.'],
  'Demonstrated benefit: shared verified reuse. No overall speed or model-cost claim.'),
 (15,'Fresh tests and evidence inspection',
  [commands[0]['command'],*commands[0]['output'].strip().splitlines()[-4:],'',*commands[1]['output'].strip().splitlines()[:5]],
  'These commands were executed successfully while building this recording; full output is included.'),
 (15,'Reproduce and inspect the source',
  ['github.com/elevateforhumanity/paris-contextcon-demo','Install requirements in a private virtual environment.','Run: python -m unittest discover -s tests -v',
   'Run the local demo, or use your dedicated Meko datapack.','Never put credentials or production data in the repo.','Live Meko verified. Model-backed inference unverified.'],
  'Source, README, 36 tickets, baseline, live traces and walkthrough script are included.')]

with tempfile.TemporaryDirectory() as tmp:
    temporary=Path(tmp)
    concat=[]
    for i,(seconds,title,body,caption) in enumerate(scenes):
        im=Image.new('RGB',(1280,720),'#0d1b30');d=ImageDraw.Draw(im)
        titlefont=ImageFont.truetype(SANS,36);bodyfont=ImageFont.truetype(FONT,22);small=ImageFont.truetype(SANS,20)
        d.rectangle((0,0,1280,10),fill='#df3d4e')
        d.text((48,35),'PARIS / CONTEXTCON',font=small,fill='#8dbaff')
        d.text((48,82),title,font=titlefont,fill='white')
        y=164
        for line in body:
            for wrapped in textwrap.wrap(line,88) or ['']:
                d.text((48,y),wrapped,font=bodyfont,fill='#e0e9f8');y+=33
        assert y<610,(title,y)
        d.rectangle((32,610,1248,686),fill='#1e3554')
        for j,line in enumerate(textwrap.wrap(caption,111)):
            d.text((48,621+27*j),line,font=small,fill='#b9d4ff')
        d.text((1190,35),f'{i+1}/8',font=small,fill='#b9d4ff')
        path=temporary/f'{i:02}.png';im.save(path)
        if i in (0,3,6):im.save(OUT/f'preview-{i+1}.png')
        concat.extend([f"file '{path}'",f'duration {seconds}'])
    concat.append(f"file '{temporary / '07.png'}'")
    (temporary/'frames.txt').write_text('\n'.join(concat)+'\n')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',str(temporary/'frames.txt'),
                    '-r','10','-c:v','libx264','-crf','22','-pix_fmt','yuv420p','-movflags','+faststart','-t','140',str(OUT/'PARIS-walkthrough.mp4')],check=True)

(OUT/'recording-transcript.json').write_text(json.dumps({'format':'captioned evidence walkthrough; no audio','duration_seconds':140,'new_live_meko_run':False,'model_inference_verified':False,'commands':commands,'scenes':[{'seconds':s,'title':t,'body':b,'caption':c} for s,t,b,c in scenes]},indent=2)+'\n')
video=OUT/'PARIS-walkthrough.mp4'
(OUT/'video-manifest.json').write_text(json.dumps({'sha256':hashlib.sha256(video.read_bytes()).hexdigest(),'duration_seconds':140,'source':'actual executed command outputs and saved authenticated Meko evidence','screen_capture':False,'audio':False,'model_inference_verified':False},indent=2)+'\n')
print(json.dumps({'file':str(video),'bytes':video.stat().st_size,'seconds':140}))
