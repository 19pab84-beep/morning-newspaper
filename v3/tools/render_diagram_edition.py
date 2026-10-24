import json,re,math,itertools
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.utils import ImageReader
from PIL import Image,ImageOps,ImageDraw
import fitz
import argparse,datetime
parser=argparse.ArgumentParser(description='Render a three-page diagram-led newspaper recipe; content stays outside code.')
parser.add_argument('--root',type=Path,required=True)
ROOT=parser.parse_args().root.resolve()
I=ROOT/'input';O=ROOT/'output';O.mkdir(exist_ok=True)
D=json.loads((O/'REKOPIS.json').read_text());S={x['story_id'].split('-',1)[1]:x for x in D['stories']}
recipe=json.loads((ROOT/'recipe.json').read_text())
number=f"{D['issue_no']:03d}"; date=datetime.date.fromisoformat(D['date']); date_short=date.strftime('%d.%m.%Y')
pdf_name='PRZESWIT_NR'+number+'.pdf'
pdfmetrics.registerFont(TTFont('Headline',str(I/'headline.ttf')))
for name,file in [('Body','LiberationSerif-Regular.ttf'),('Bold','LiberationSerif-Bold.ttf'),('Italic','LiberationSerif-Italic.ttf')]:pdfmetrics.registerFont(TTFont(name,'/opt/codex/runtimes/codex-primary-runtime/dependencies/native/libreoffice-headless/libreoffice/share/fonts/truetype/'+file))
W,H=595.2756,841.8898;M=26;CW=W-2*M
c=canvas.Canvas(str(O/pdf_name),pagesize=(W,H));c.setTitle(f'PRZEŚWIT • nr{number} • {date_short}');c.setAuthor('Redakcja Prześwitu')
boxes=[];fontuses=[]
def line(x,y,w):c.setLineWidth(.45);c.line(x,H-y,x+w,H-y)
def text(t,x,y,size=9,font='Body'):
 c.setFillColorRGB(0,0,0);c.setFont(font,size);c.drawString(x,H-y-size*.82,t)
from fontTools.ttLib import TTFont as FontTT
from fontTools.pens.boundsPen import BoundsPen
ft=FontTT(str(I/'headline.ttf'));gs=ft.getGlyphSet();cm=ft.getBestCmap();upm=ft['head'].unitsPerEm

def center(t,x,y,w,size,font='Headline'):
 if font!='Headline':
  tw=pdfmetrics.stringWidth(t,font,size);text(t,x+(w-tw)/2,y,size,font);return
 at=0;lo=1e9;hi=-1e9
 for ch in t:
  g=cm.get(ord(ch),'.notdef');p=BoundsPen(gs);gs[g].draw(p)
  if p.bounds:lo=min(lo,at+p.bounds[0]*size/upm);hi=max(hi,at+p.bounds[2]*size/upm)
  at+=ft['hmtx'].metrics[g][0]*size/upm-.012*size
 if hi<lo:lo=0;hi=at
 obj=c.beginText(x+(w-hi+lo)/2-lo,H-y-size*.82);obj.setFont(font,size);obj.setCharSpace(-.012*size);obj.textOut(t);c.drawText(obj)
def label(t,x,y,w):
 c.setFillColorRGB(0,0,0);c.rect(x,H-y-11,w,11,fill=1,stroke=0);size=min(7,7*w/max(1,pdfmetrics.stringWidth(t,'Bold',7)));c.setFillColorRGB(1,1,1);c.setFont('Bold',size);c.drawString(x+4,H-y-8,t);c.setFillColorRGB(0,0,0)
 return y+19

def title(st,x,y,w,major=True):
 y=label(st['rubric'],x,y,w)
 s=min(42 if major else 26,(w-4)*42/max(1,pdfmetrics.stringWidth(st['headline'].upper(),'Headline',42)))
 center(st['headline'].upper(),x,y,w,s);fontuses.append((st['story_id'],s));y+=s*1.05+3
 if st.get('subheadline'):
  s2=min(21 if major else 13,(w-4)*21/max(1,pdfmetrics.stringWidth(st['subheadline'],'Headline',21)))
  center(st['subheadline'],x,y,w,s2);y+=s2*1.1+5
 text(st['byline'].upper(),x,y,6.5,'Bold');return y+14

def para(t,w,size=10.1):
 return Paragraph(t,ParagraphStyle('p',fontName='Body',fontSize=size,leading=size*1.18,spaceAfter=5,alignment=TA_JUSTIFY,splitLongWords=False,allowWidows=0,allowOrphans=0))

def flow(st,x,y,w,n=1,size=10.1):
 gap=12;col=(w-gap*(n-1))/n
 units=[]
 for par in st['paragraphs']:
  sentences=re.split(r'(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ„])',par)
  for i,t in enumerate(sentences):units.append(t+('<br/>' if i==len(sentences)-1 else ' '))
 if n==1:groups=[units]
 else:
  lengths=[len(re.sub('<[^>]+>','',a))for a in units];total=sum(lengths);cuts=[]
  for i in range(1,n):
   target=total*i/n;at=min(range(1,len(units)),key=lambda k:abs(sum(lengths[:k])-target));cuts.append(at)
  opts=[]
  ranges=[range(max(1,v-2),min(len(units),v+3))for v in cuts]
  for cs in itertools.product(*ranges):
   if list(cs)!=sorted(set(cs)):continue
   edges=(0,)+cs+(len(units),);gs=[units[edges[i]:edges[i+1]]for i in range(n)]
   hs=[para(''.join(g),col,size).wrap(col,2000)[1]for g in gs];opts.append((max(hs)-min(hs),max(hs),gs))
  groups=min(opts,key=lambda a:a[:2])[2]
 bottoms=[]
 for i,g in enumerate(groups):
  xx=x+i*(col+gap);p=para(''.join(g),col,size);_,h=p.wrap(col,2000);p.drawOn(c,xx,H-y-h);boxes.append((c.getPageNumber(),st['story_id'],xx,y,col,h));bottoms.append(y+h+5)
 return max(bottoms)

def pic(path,x,y,w,h,caption):
 im=Image.open(path).convert('L');im=ImageOps.pad(im,(int(w*4),int(h*4)),color='white')
 c.drawImage(ImageReader(im),x,H-y-h,w,h);text(caption,x,y+h+4,6.5,'Italic');return y+h+18

def folio(page):
 text(f'NR {number}  ·  ROCZNIK I  ·  3 STRONY',M,19,6.5,'Bold')
 date_label=recipe['date_label']
 c.setFont('Body',6.5);c.drawRightString(W-M,H-24,date_label);line(M,31,CW)
 if page>1:text('PRZEŚWIT',M,37,7,'Bold');text(['','', 'MUZYKA · SPORT · LISTY','KRONIKA · ROZRYWKA · OGŁOSZENIA'][page] if page>1 else '',M+100,37,6.5);line(M,49,CW)
 line(M,807,CW);text('PRZEŚWIT  /  NIEZALEŻNY DZIENNIK OSOBLIWOŚCI',M,816,5.5);c.setFont('Body',6);c.drawRightString(W-M,H-822,f'NR {number}  /  {page}')

def arrow(x1,y1,x2,y2):
 c.setLineWidth(.8);c.line(x1,H-y1,x2,H-y2);a=math.atan2(y2-y1,x2-x1)
 for d in [-.45,.45]:c.line(x2,H-y2,x2-6*math.cos(a+d),H-(y2-6*math.sin(a+d)))
def schematic(y):
 for i,(h,ang,sub) in enumerate([('1 / RUCH',-.16,'Jedna krawędź w górę, druga w dół.'),('2 / OPŁYW',.16,'Ruch zmienia działające siły.'),('3 / SPRZĘŻENIE',-.23,'Wiatr może zasilać rosnące wychylenia.')]):
  x=M+i*CW/3;w=CW/3-12;center(h,x,y,w,16)
  cy=y+55;cx=x+w*.58
  arrow(x+3,cy-16,x+45,cy-16);arrow(x+3,cy,x+45,cy);arrow(x+3,cy+16,x+45,cy+16)
  c.saveState();c.translate(cx,H-cy);c.rotate(ang*180/math.pi);c.setLineWidth(2.2);c.line(-43,0,43,0);c.setLineWidth(.6);c.line(-43,-4,43,-4);c.restoreState()
  c.circle(cx,H-cy,2,stroke=1,fill=1)
  arrow(cx+43,cy+22,cx+43,cy-22)
  text(sub,x,y+96,7)
 text('Schemat poglądowy przekroju: bez skali, nie rekonstrukcja mostu Tacoma. / Rys. redakcja',M,y+114,6.7,'Italic')

folio(1)
im=Image.open(I/'logo.png');lw=470;lh=lw*im.height/im.width
c.drawImage(ImageReader(im),M+(CW-lw)/2,H-39-lh,lw,lh,mask='auto')
y=39+lh+8;line(M,y,CW);text('CODZIENNIE. TROCHĘ JAŚNIEJ. TROCHĘ DZIWNIEJ.',M,y+4,6.5,'Bold');c.setFont('Body',6);c.drawRightString(W-M,H-y-9,'NIEZALEŻNY DZIENNIK OSOBLIWOŚCI');y+=23
y=title(S['bridge'],M,y,CW)
schematic(y+5);y+=146
y=flow(S['bridge'],M,y,CW,n=3,size=9.8);print('cover',y)
assert y<750
line(M,757,CW)
for i,(head,sub,page)in enumerate(recipe['teasers']):
 xx=M+i*CW/3;center(head,xx,768,CW/3-8,18);text(sub,xx+3,791,7);c.setFont('Bold',6);c.drawRightString(xx+CW/3-10,H-799,f'STR. {page}')
c.showPage()
folio(2);gap=16;left=330;right=CW-left-gap;x2=M+left+gap
y=title(S['music'],M,61,left);y=flow(S['music'],M,y,left,n=2,size=9.9);print('music',y)
line(M,y+8,left);yy=label('WŁASNE ĆWICZENIE / NIE PARTYTURA REICHA',M,y+19,left)
start=M+53;step=39
for j in range(6):text(str(j+1),start+j*step-2,yy,8,'Bold')
for r,beats in enumerate([[1,1,0,1,0,0],[1,0,1,0,0,1]]):
 text('STAŁA'if r==0 else 'SKOK',M,yy+22+r*29,7,'Bold')
 for j,b in enumerate(beats):c.circle(start+j*step,H-yy-26-r*29,5,stroke=1,fill=b)
text('● = klaśnięcie; puste kółko = cisza. Wszystkie pola trwają tyle samo.',M,yy+83,7)
text('Po czterech obiegach drugi wykonawca przechodzi z góry na dół.',M,yy+96,7)
by=title(S['sport'],x2,61,right,False);by=flow(S['sport'],x2,by,right,size=9.9);print('sport',by)
# A compact newspaper score table, separate from body text.
sy=by+13;sy=label(recipe['score_label'],x2,sy,right)
text(recipe['score_names'],x2,sy,9,'Bold')
text(recipe['score_line'],x2,sy+18,11,'Bold');text(recipe['score_result'],x2,sy+36,8)
end=max(yy+113,sy+54);print('page2 top',end)
y=title(S['letter'],M,end+18,CW,False);y=flow(S['letter'],M,y,CW,n=2,size=9.9);print('letter',y)
assert y<766
text(recipe['music_source_label'],M,784,6.5,'Italic')
c.linkURL(recipe['music_source_url'],(M,H-798,W-M,H-780),relative=0)
c.showPage()
folio(3);y=title(S['wapienna'],M,61,CW);y=flow(S['wapienna'],M,y,CW,n=3,size=9.8);print('serial',y)
start=y+42;col=(CW-16)/2
for i,key in enumerate(['puzzle','ads']):
 xx=M+i*(col+16);yy=title(S[key],xx,start,col,False);yy=flow(S[key],xx,yy,col,size=10)
 print(key,yy);assert yy<769
 if key=='puzzle':
  gy=yy+12;gw=col/3
  for j,h in enumerate(['OSOBA','DZIEŃ','FILM']):text(h,xx+j*gw+3,gy,7,'Bold')
  for r,n in enumerate(recipe['puzzle_row_labels']):
   text(n,xx+3,gy+21+r*20,9);line(xx,gy+35+r*20,col)
  assert gy+76<786
text(recipe['main_source_label'],M,790,6,'Italic')
c.linkURL(recipe['main_source_url'],(M,H-800,W-M,H-785),relative=0)
c.save()
doc=fitz.open(O/pdf_name)
for i,p in enumerate(doc):
 p.get_pixmap(matrix=fitz.Matrix(300/72,300/72),colorspace=fitz.csGRAY).save(O/f'STRONA_{i+1}.png')
 p.get_pixmap(matrix=fitz.Matrix(1.3,1.3)).save(O/f'page-{i+1}.jpg')
 p.get_pixmap(matrix=fitz.Matrix(.6,.6)).save(O/('cover.jpg'if i==0 else f'thumb-{i+1}.jpg'))
preview=Image.new('RGB',(1080,510),'#ddd')
for i in range(3):preview.paste(ImageOps.contain(Image.open(O/f'STRONA_{i+1}.png').convert('RGB'),(350,495)),(i*360,6))
preview.save(O/'PODGLAD.jpg',quality=92)
(O/'layout-checks.json').write_text(json.dumps(dict(boxes=boxes,font_uses=fontuses),ensure_ascii=False))
