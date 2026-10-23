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
import argparse
parser=argparse.ArgumentParser(description='Render a three-page craft/culture/chronic edition from external manuscript and assets.');parser.add_argument('--root',type=Path,required=True);ROOT=parser.parse_args().root
I=ROOT/'input';O=ROOT/'output';O.mkdir(exist_ok=True)
D=json.loads((O/'REKOPIS.json').read_text());S={x['story_id'].split('-',1)[1]:x for x in D['stories']}
pdfmetrics.registerFont(TTFont('Headline',str(I/'headline.ttf')))
for name,file in [('Body','LiberationSerif-Regular.ttf'),('Bold','LiberationSerif-Bold.ttf'),('Italic','LiberationSerif-Italic.ttf')]:pdfmetrics.registerFont(TTFont(name,'/opt/codex/runtimes/codex-primary-runtime/dependencies/native/libreoffice-headless/libreoffice/share/fonts/truetype/'+file))
W,H=595.2756,841.8898;M=26;CW=W-2*M
c=canvas.Canvas(str(O/f"PRZESWIT_NR{D['issue_no']:03d}.pdf"),pagesize=(W,H));c.setTitle(f"PRZEŚWIT • nr{D['issue_no']:03d} • {D['date']}");c.setAuthor('Redakcja Prześwitu')
boxes=[];fontuses=[]
def line(x,y,w):c.setLineWidth(.45);c.line(x,H-y,x+w,H-y)
def text(t,x,y,size=9,font='Body'):
 c.setFillColorRGB(0,0,0);c.setFont(font,size);c.drawString(x,H-y-size*.82,t)
def center(t,x,y,w,size,font='Headline'):
 tw=pdfmetrics.stringWidth(t,font,size);text(t,x+(w-tw)/2,y,size,font)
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
 text(f"NR {D['issue_no']:03d}  ·  ROCZNIK I  ·  3 STRONY",M,19,6.5,'Bold')
 date=D.get('display_date',D['date'])
 c.setFont('Body',6.5);c.drawRightString(W-M,H-24,date);line(M,31,CW)
 if page>1:text('PRZEŚWIT',M,37,7,'Bold');text(['','', 'KULTURA · KINO · MIASTO','KRONIKA · WARSZTAT · ROZRYWKA'][page] if page>1 else '',M+100,37,6.5);line(M,49,CW)
 line(M,807,CW);text('PRZEŚWIT  /  NIEZALEŻNY DZIENNIK OSOBLIWOŚCI',M,816,5.5);c.setFont('Body',6);c.drawRightString(W-M,H-822,f"NR {D['issue_no']:03d}  /  {page}")

folio(1)
im=Image.open(I/'logo.png');lw=470;lh=lw*im.height/im.width
c.drawImage(ImageReader(im),M+(CW-lw)/2,H-39-lh,lw,lh,mask='auto')
y=39+lh+8;line(M,y,CW);text('CODZIENNIE. TROCHĘ JAŚNIEJ. TROCHĘ DZIWNIEJ.',M,y+4,6.5,'Bold');c.setFont('Body',6);c.drawRightString(W-M,H-y-9,'NIEZALEŻNY DZIENNIK OSOBLIWOŚCI');y+=23
y=title(S['chair'],M,y,CW)
y=pic(I/'cover.png',M,y,CW,200,D.get('cover_caption',''))
print('body start',y);y=flow(S['chair'],M,y,CW,n=3,size=9.6)
print('cover bottom',y)
if y>754:raise ValueError('Cover overflow')
line(M,757,CW)
for i,(head,sub,page)in enumerate([(S[k]['headline'],S[k]['subheadline'],S[k]['page'])for k in ['kintsugi','horror','wapienna']]):
 xx=M+i*CW/3;center(head,xx,768,CW/3-8,18);text(sub,xx+3,791,7);c.setFont('Bold',6);c.drawRightString(xx+CW/3-10,H-799,f'STR. {page}')
c.showPage()
folio(2);gap=14;left=CW*.64;right=CW-left-gap;x2=M+left+gap
ay=title(S['kintsugi'],M,61,left)
ay=pic(I/'bowl.jpg',M,ay,left,100,D.get('museum_caption',''))
ay=flow(S['kintsugi'],M,ay,left,n=2,size=9.8)
by=title(S['horror'],x2,61,right,False);by=flow(S['horror'],x2,by,right,size=10.1)
end=max(ay,by);print('culture top bottom',end)
y=max(568,end+16);y=title(S['library'],M,y,CW,False);y=flow(S['library'],M,y,CW,n=2,size=9.8);print('culture bottom',y)
text(D.get('museum_credit',''),M,788,6,'Italic')
if y>782:raise ValueError('Culture overflow')
c.showPage()
folio(3);y=title(S['wapienna'],M,61,CW);y=flow(S['wapienna'],M,y,CW,n=3,size=9.6);print('serial bottom',y)
y+=16
col=(CW-14)/2
for i,key in enumerate(['brunon','ads']):
 xx=M+i*(col+14);yy=title(S[key],xx,y,col,False);yy=flow(S[key],xx,yy,col,size=9.8)
 print(key,'bottom',yy)
 # Leave visible, honest space for the returned puzzle solution below.
center('PROGNOZA DLA SZUFLADY',M+col+14,597,col,12);flow(S['humor'],M+col+14,614,col,n=1,size=8)
line(M,660,CW);yy=label(D.get('prior_answer_label','ODPOWIEDŹ / POPRZEDNIA WYKREŚLANKA'),M,670,CW)
key=json.loads((I/'prior_wordsearch.json').read_text())
answers=[]
for word,v in key['placements'].items():
 r,co,dr,dc=v['row'],v['col'],v['dr'],v['dc'];rr=r+(len(word)-1)*dr;cc=co+(len(word)-1)*dc
 assert ''.join(key['grid'][r-1+j*dr][co-1+j*dc] for j in range(len(word)))==word
 answers.append(f'{word}: ({r}, {co}) → ({rr}, {cc})')
text('Współrzędne: (wiersz, kolumna), liczone od lewego górnego rogu, od 1. Strzałka prowadzi do końca hasła.',M,yy,8)
for i,a in enumerate(answers):text(a,M+(i%2)*(CW/2),yy+19+(i//2)*16,9,'Body')
text(D.get('prior_answer_note',''),M,yy+92,7,'Italic')
c.save()
# Raster outputs and contact sheet.
doc=fitz.open(O/f"PRZESWIT_NR{D['issue_no']:03d}.pdf")
for i,p in enumerate(doc):
 p.get_pixmap(matrix=fitz.Matrix(300/72,300/72),colorspace=fitz.csGRAY).save(O/f'STRONA_{i+1}.png')
 p.get_pixmap(matrix=fitz.Matrix(1.3,1.3)).save(O/f'page-{i+1}.jpg')
 p.get_pixmap(matrix=fitz.Matrix(.6,.6)).save(O/('cover.jpg'if i==0 else f'thumb-{i+1}.jpg'))
preview=Image.new('RGB',(1080,510),'#ddd')
for i in range(3):preview.paste(ImageOps.contain(Image.open(O/f'STRONA_{i+1}.png').convert('RGB'),(350,495)),(i*360,6))
preview.save(O/'PODGLAD.jpg',quality=92)
(O/'layout-checks.json').write_text(json.dumps(dict(boxes=boxes,font_uses=fontuses),ensure_ascii=False))
