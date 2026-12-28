import csv,sys,random
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import HexColor as H
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
src,out=sys.argv[1:3]
rows=list(csv.DictReader(open(src)))
D={s:[abs(float(r['error_counts'])) for r in rows if r['set']==s] for s in('in_range','out_of_range')}
W,Ht=letter; L=50; R=W-50
ink,mut,blue,org,line,pale=H('#1b2430'),H('#5b6675'),H('#1f6f8b'),H('#c8501e'),H('#cfd6de'),H('#f3f6f8')
c=canvas.Canvas(out,pagesize=letter,invariant=1)
c.setTitle('UQAIS in one page'); c.setAuthor('Vishnu Vettrivel')
def P(t,x,top,w,size=10.5,lead=14.5,col=ink,bold=False):
    p=Paragraph(t,ParagraphStyle('a',fontName='Helvetica-Bold' if bold else 'Helvetica',fontSize=size,leading=lead,textColor=col,linkUnderline=1))
    _,h=p.wrap(w,900); p.drawOn(c,x,top-h); return top-h
y=P('When can you trust the surrogate, and when should you run CFD?',L,Ht-44,R-L,19,23,bold=True)
y=P('UQAIS is an open method for making that call with evidence. The engineer sets the limits. Solver runs decide what passes.',L,y-7,R-L,11,15,mut)
# flow
y=P('How it works',L,y-18,300,12.5,16,bold=True)
bx=y-10; bh=62; bw=118
def box(x,yt,w,h,t,s,col):
    c.setFillColor(pale); c.setStrokeColor(col); c.setLineWidth(1.2); c.roundRect(x,yt-h,w,h,5,fill=1,stroke=1)
    a=P(t,x+8,yt-7,w-16,10,12.5,col,True); P(s,x+8,a-2,w-16,8.7,11,ink)
def arrow(x1,y1,x2,y2):
    import math
    c.setStrokeColor(mut); c.setFillColor(mut); c.setLineWidth(1.2); c.line(x1,y1,x2,y2)
    a=math.atan2(y2-y1,x2-x1); p=c.beginPath(); p.moveTo(x2,y2)
    for d in(2.65,-2.65): p.lineTo(x2+6*math.cos(a+d),y2+6*math.sin(a+d))
    p.close(); c.drawPath(p,fill=1,stroke=0)
top=bx-16
box(L,top,132,bh,'1. Set the limit','The engineer picks the error limit and the range of use.',ink)
box(L+162,top,150,bh,'2. Test each region','Solver runs it never saw check the surrogate, region by region.',ink)
rx=L+352; rw=R-rx
box(rx,bx,rw,44,'Region passes','The surrogate answers.',blue)
box(rx,bx-52,rw,44,'Anything else','The request goes back to CFD.',org)
m=top-bh/2
arrow(L+132,m,L+160,m); arrow(L+312,m,rx-2,bx-22); arrow(L+312,m,rx-2,bx-74)
y=bx-52-44-10
y=P('<b>What passing means:</b> with 95% confidence, at least 90% of requests like the ones tested stay within the limit. For one region that takes at least 29 independent test cases with no misses.',L,y,R-L,10,14)
# chart
y=P('Why the average is not enough',L,y-18,R-L,12.5,16,bold=True)
mi,mo=[sum(D[k])/len(D[k]) for k in('in_range','out_of_range')]
ni,no=[sum(v>10 for v in D[k]) for k in('in_range','out_of_range')]
y=P(f'We trained a DoMINO drag surrogate on 339 DrivAerML cars and tested it on {len(rows)} it had never seen. The average error looks fine in both groups. The misses do not.',L,y-4,R-L,10,14)
x0=L+138; x1=R-8; mx=42; X=lambda v:x0+(x1-x0)*v/mx
ct=y-26; rh=58; cb=ct-2*rh
c.setFillColor(H('#fbf1ec')); c.rect(X(10),cb,x1-X(10),2*rh,fill=1,stroke=0)
c.setFont('Helvetica',8.5)
for v in(0,10,20,30,40):
    c.setStrokeColor(line); c.setLineWidth(.6); c.line(X(v),cb,X(v),ct); c.setFillColor(mut); c.drawCentredString(X(v),cb-12,str(v))
c.setStrokeColor(org); c.setLineWidth(1.2); c.line(X(10),cb,X(10),ct+4)
c.setFillColor(org); c.setFont('Helvetica-Bold',8.7); c.drawString(X(10)+4,ct+5,'Over 10 drag counts')
c.setFillColor(mut); c.setFont('Helvetica',8.5); c.drawCentredString((x0+x1)/2,cb-24,'Drag error per car, in drag counts (1 count = 0.001 Cd). Each dot is one car.')
random.seed(1)
for i,(k,n,av,t) in enumerate((('in_range',ni,mi,'Like the training cars'),('out_of_range',no,mo,'Unlike the training cars'))):
    cy=ct-rh*i-rh/2
    a=P(t,L,cy+25,130,9.6,12,ink,True); P(f'Average error {av:.1f} counts<br/><font color="#c8501e"><b>{n} of {len(D[k])} cars over 10</b></font>',L,a-1,132,9,12,mut)
    for v in D[k]:
        c.setFillColor(org if v>10 else blue); c.setFillAlpha(.72); c.circle(X(v),cy+random.uniform(-19,19),2.7,fill=1,stroke=0)
    c.setFillAlpha(1)
    if i==0: c.setStrokeColor(line); c.line(L,ct-rh,x1,ct-rh)
# limits
y=cb-42
col=(R-L-24)/2
a=P('What it does not do yet',L,y,col,12.5,16,bold=True)
for t in('At a 10-count limit there were too few test cars to clear any region here, so every car would go back to CFD.','Designs picked by an optimizer are not covered. The proof is for requests like the ones tested.','Errors are measured against CFD, not against the real world.'):
    c.setFillColor(mut); c.circle(L+3,a-11,1.6,fill=1,stroke=0); a=P(t,L+12,a-4,col-12,9.6,13)
x=L+col+24
b=P('What I would like to learn',x,y,col,12.5,16,bold=True)
for t in('Would this be useful on a surrogate you built yourself?','If not, what is missing?','What evidence would you want before trusting a design an optimizer found?'):
    c.setFillColor(mut); c.circle(x+3,b-11,1.6,fill=1,stroke=0); b=P(t,x+12,b-4,col-12,9.6,13)
c.setStrokeColor(line); c.setLineWidth(.6); c.line(L,62,R,62)
P('Vishnu Vettrivel, vishnu@uofa.net. Code and full results: <link href="https://github.com/cloudronin/uqais" color="#1f6f8b">github.com/cloudronin/uqais</link>.<br/>Data: DrivAerML, Ashton et al. 2024, <link href="https://arxiv.org/abs/2408.11969" color="#1f6f8b">arXiv 2408.11969</link>. The two groups are the dataset authors\' geometry split. Per-car errors: studies/drivaerml/fullrun-results/per_car.csv.',L,57,R-L,8.3,11,mut)
print(min(a,b),mi,mo,ni,no); c.save()
