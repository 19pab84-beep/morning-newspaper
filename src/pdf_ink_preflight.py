"""Check visible PDF text bounds using glyph ink rather than font ascent boxes.

This is a technical diagnostic only, not an editorial approval or fixed-page gate.
Run: python src/pdf_ink_preflight.py FILE.pdf --font FONT.ttf
"""
import argparse,json
import fitz
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('pdf',type=Path);ap.add_argument('--font',required=True,type=Path);ap.add_argument('--margin',type=float,default=24);args=ap.parse_args()
f=TTFont(args.font);gs=f.getGlyphSet();cm=f.getBestCmap();u=f['head'].unitsPerEm
# Actual glyph ink avoids false overlap from font ascent boxes.
def ink(x):
 if 'RobotoSerif'not in x['font']:return fitz.Rect(x['bbox'])
 k=x['size']/u;ox,oy=x['origin'];pos=0;rr=[]
 for ch in x['text']:
  a=gs[cm.get(ord(ch),'space')];p=BoundsPen(gs);a.draw(p)
  if p.bounds:
   l,b,ri,t=p.bounds;rr.append(fitz.Rect(ox+(pos+l)*k,oy-t*k,ox+(pos+ri)*k,oy-b*k))
  pos+=a.width-.012*u
 return fitz.Rect(min(z.x0 for z in rr),min(z.y0 for z in rr),max(z.x1 for z in rr),max(z.y1 for z in rr))if rr else fitz.Rect(x['bbox'])

d=fitz.open(args.pdf);errors=[]
if d.is_repaired:errors.append('PDF needed repair')
for page in d:
 spans=[(ink(x),x['text'])for b in page.get_text('dict')['blocks']if 'lines'in b for l in b['lines']for x in l['spans']if x['text'].strip()]
 for box,text in spans:
  if box.x0<args.margin or box.x1>page.rect.width-args.margin or box.y0<0 or box.y1>page.rect.height:errors.append(dict(page=page.number+1,kind='bounds',text=text))
 for k,(box,text)in enumerate(spans):
  for other,label in spans[k+1:]:
   overlap=box&other
   if overlap.width>3 and overlap.height>3:errors.append(dict(page=page.number+1,kind='text_overlap',texts=[text,label]))
print(json.dumps(dict(pages=len(d),technical_status='FAIL'if errors else'PASS',errors=errors),ensure_ascii=False))
raise SystemExit(bool(errors))
