# 1920x1080 30fps 화이트보드풍 애니메이션 렌더러. PIL + ffmpeg만 사용(설치 없음).
# 사용: python3 -I render.py out.mp4 [시작초 끝초]
import sys, math, subprocess, os
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenes import SCENES

W,H,FPS,SS = 1920,1080,30,2
FONT='/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf'   # 나눔스퀘어라운드 Bold (OFL-1.1, apt: fonts-nanum)
LOGO=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','logo-공간산업개발.png')
INK=(34,34,40); BLUE=(40,130,220); LBLUE=(190,225,250); WATER=(120,190,240)
GRAY=(190,194,200); DGRAY=(120,124,132); SKIN=(252,232,216); GREEN=(120,190,90)
RED=(214,60,60); YEL=(240,190,60); WHITE=(255,255,255)
_f={}
def font(s):
    if s not in _f: _f[s]=ImageFont.truetype(FONT,int(s*SS))
    return _f[s]
def ease(x): x=max(0,min(1,x)); return x*x*(3-2*x)
def prog(t,a,d): return ease((t-a)/d)

class G:
    def __init__(s):
        s.im=Image.new('RGB',(W*SS,H*SS),WHITE); s.d=ImageDraw.Draw(s.im)
    def p(s,pts): return [(x*SS,y*SS) for x,y in pts]
    def rect(s,x0,y0,x1,y1,fill=None,line=INK,w=4,r=0):
        b=[x0*SS,y0*SS,x1*SS,y1*SS]
        if r: s.d.rounded_rectangle(b,r*SS,fill=fill,outline=line,width=w*SS if line else 0)
        else: s.d.rectangle(b,fill=fill,outline=line,width=w*SS if line else 0)
    def ell(s,x0,y0,x1,y1,fill=None,line=INK,w=4):
        s.d.ellipse([x0*SS,y0*SS,x1*SS,y1*SS],fill=fill,outline=line,width=w*SS if line else 0)
    def circ(s,x,y,r,**k): s.ell(x-r,y-r,x+r,y+r,**k)
    def line(s,pts,col=INK,w=4):
        s.d.line(s.p(pts),fill=col,width=int(w*SS),joint='curve')
        for x,y in pts[:1]+pts[-1:]: s.circ(x,y,w/2,fill=col,line=None)
    def poly(s,pts,fill=None,line=INK,w=4):
        s.d.polygon(s.p(pts),fill=fill)
        if line: s.line(list(pts)+[pts[0]],line,w)
    def text(s,x,y,t,size=40,col=INK,anchor='la'):
        if '\n' in t:   # 여러 줄은 줄 간격 1.25배로 직접 그린다(글꼴별 줄 간격 차이 방지)
            for k,ln in enumerate(t.split('\n')): s.text(x,y+k*size*1.25,ln,size,col,anchor)
            return
        s.d.text((x*SS,y*SS),t,font=font(size),fill=col,anchor=anchor)
    def dashrect(s,x0,y0,x1,y1,col=DGRAY,w=3,dash=18):
        for (ax,ay,bx,by) in [(x0,y0,x1,y0),(x1,y0,x1,y1),(x1,y1,x0,y1),(x0,y1,x0,y0)]:
            L=math.hypot(bx-ax,by-ay); n=int(L//dash)
            for i in range(0,n,2):
                a=i/n; b=min(1,(i+1)/n)
                s.line([(ax+(bx-ax)*a,ay+(by-ay)*a),(ax+(bx-ax)*b,ay+(by-ay)*b)],col,w)
    def out(s): return s.im.resize((W,H),Image.LANCZOS)

def title(g,t,txt,x=None,y=70,size=84,t0=0.2,speed=7):
    n=int(max(0,(t-t0))*speed); s=txt[:n]
    if x is None: g.text(W/2,y,s,size,anchor='ma') if False else g.text((W-font(size).getlength(txt)/SS)/2,y,s,size)
    else: g.text(x,y,s,size)
def subtitle(g,t,caps):
    for a,b,c in caps:
        if a<=t<=b:
            w=font(38).getlength(c)/SS+60
            g.rect(W/2-w/2,950,W/2+w/2,1018,fill=WHITE,line=DGRAY,w=2,r=12)
            g.text(W/2,984,c,38,anchor='mm'); return
def badge(g,x,y,n):
    g.circ(x,y,30,fill=RED,line=INK,w=3); g.text(x,y,str(n),36,WHITE,'mm')

def person(g,x,y,h,t=0,kind='swim',pose='stand',flip=1):
    """발 위치 (x,y), 키 h. flip=-1이면 좌우 반전."""
    u=h/10; f=flip
    def X(v): return x+v*u*f
    skin=SKIN
    # 다리
    g.line([(X(-.7),y-4*u),(X(-.8),y)],INK,4); g.line([(X(.7),y-4*u),(X(.8),y)],INK,4)
    # 하의/상의
    if kind=='swim':
        g.rect(min(X(-1.5),X(1.5)),y-6*u,max(X(-1.5),X(1.5)),y-3.8*u,fill=(30,60,140),r=6)
        g.rect(min(X(-1.5),X(1.5)),y-8.2*u,max(X(-1.5),X(1.5)),y-6*u,fill=skin,r=6)
    else:
        g.rect(min(X(-1.6),X(1.6)),y-8.2*u,max(X(-1.6),X(1.6)),y-3.8*u,fill=GREEN,r=6)
    # 팔
    a=math.sin(t*5)*0.5 if pose=='wave' else 0
    g.line([(X(-1.5),y-7.8*u),(X(-2.3),y-5.2*u)],INK,4)
    if pose=='think': g.line([(X(1.5),y-7.8*u),(X(2.2),y-9.4*u)],INK,4)
    else: g.line([(X(1.5),y-7.8*u),(X(2.3),y-5.2*u+a*u)],INK,4)
    # 머리
    hc=(X(0),y-9.3*u); g.circ(hc[0],hc[1],1.3*u,fill=skin,w=4)
    if kind=='swim':
        g.d.pieslice([ (hc[0]-1.35*u)*SS,(hc[1]-1.4*u)*SS,(hc[0]+1.35*u)*SS,(hc[1]+1.3*u)*SS],180,360,fill=(40,100,220),outline=INK,width=4*SS)
        g.rect(hc[0]-1.0*u,hc[1]-.15*u,hc[0]+1.0*u,hc[1]+.25*u,fill=(60,90,170),line=INK,w=2,r=3)
    else:
        g.d.pieslice([(hc[0]-1.4*u)*SS,(hc[1]-1.5*u)*SS,(hc[0]+1.4*u)*SS,(hc[1]+1.2*u)*SS],180,360,fill=WHITE,outline=INK,width=4*SS)
        g.line([(hc[0]-1.6*u,hc[1]-.2*u),(hc[0]+1.6*u,hc[1]-.2*u)],INK,4)
    g.circ(hc[0]-.4*u,hc[1]+.4*u,max(2,.07*u),fill=INK,line=None); g.circ(hc[0]+.4*u,hc[1]+.4*u,max(2,.07*u),fill=INK,line=None)
    g.line([(hc[0]-.25*u,hc[1]+.8*u),(hc[0]+.25*u,hc[1]+.8*u)],INK,2)

def swimmer_side(g,x,y,t,s=1.0,facing=-1,moving=True):
    """수면 위 옆모습 수영 캐릭터. facing=-1이면 왼쪽을 본다."""
    f=facing
    bob=math.sin(t*6)*4*s
    g.line([(x-f*60*s,y+bob),(x+f*10*s,y+bob)],INK,5)          # 몸
    g.ell(x-f*60*s-20*s,y-14*s+bob,x-f*60*s+20*s,y+14*s+bob,fill=(30,60,140)) if False else None
    g.circ(x+f*34*s,y-6*s+bob,24*s,fill=SKIN)
    g.d.pieslice([(x+f*34*s-25*s)*SS,(y-6*s+bob-26*s)*SS,(x+f*34*s+25*s)*SS,(y-6*s+bob+20*s)*SS],180,360,fill=(40,100,220),outline=INK,width=4*SS)
    g.circ(x+f*44*s,y-6*s+bob,4*s,fill=INK,line=None)
    a=t*6
    g.line([(x+f*5*s,y+bob),(x+f*(5+50*math.cos(a))*s,y+bob-50*abs(math.sin(a))*s)],INK,5)
    g.line([(x-f*55*s,y+bob),(x-f*(80+12*math.sin(a))*s,y+bob+10*s)],INK,5)

def wave(g,x0,x1,y,t,amp=6,col=WATER,bottom=None,k=0.03,sp=3):
    pts=[(x,y+amp*math.sin(x*k+t*sp)) for x in range(int(x0),int(x1)+1,8)]
    g.poly(pts+[(x1,bottom),(x0,bottom)],fill=col,line=None)
    g.line(pts,INK,3)

def arrows(g,x0,y0,x1,y1,t,n=4,size=26,col=BLUE,w=6,speed=0.8):
    dx,dy=x1-x0,y1-y0; L=math.hypot(dx,dy); ux,uy=dx/L,dy/L
    for i in range(n):
        q=((i/n)+t*speed)%1
        a=min(1,q*5,(1-q)*5)
        if a<0.2: continue
        cx,cy=x0+dx*q,y0+dy*q
        g.line([(cx-ux*size-uy*size*.6,cy-uy*size-(-ux)*size*.6),(cx,cy),(cx-ux*size+uy*size*.6,cy-uy*size-ux*size*.6)],col,w)
        g.line([(cx-ux*size*1.6,cy-uy*size*1.6),(cx,cy)],col,w)

def placeholder(g,x0,y0,x1,y1,label,t=0):
    g.rect(x0,y0,x1,y1,fill=(246,247,249),line=None)
    g.dashrect(x0,y0,x1,y1)
    g.line([(x0,y0),(x1,y1)],(225,227,231),2); g.line([(x0,y1),(x1,y0)],(225,227,231),2)
    cx,cy=(x0+x1)/2,(y0+y1)/2
    w=min(x1-x0-20,font(30).getlength('[자료 필요] '+label)/SS+40)
    g.rect(cx-w/2,cy-34,cx+w/2,cy+34,fill=WHITE,line=DGRAY,w=2,r=8)
    g.text(cx,cy-12,'[자료 필요]',24,RED,'mm'); g.text(cx,cy+14,label,24,INK,'mm')


SECTION_NOTE="※ 손그림 개념도입니다. 실제 시공 사진이 아니며, 제품 실제 구조·치수가 아닙니다"
def callout(g,x,y,txt,tx,ty,col=BLUE,size=28):
    w=font(size).getlength(txt)/SS+30
    g.line([(x,y),(tx,ty)],col,3)
    g.rect(x-w/2,y-24,x+w/2,y+24,fill=WHITE,line=col,w=3,r=8); g.text(x,y,txt,size,col,'mm')
def section(g,t,x,wy0,wy1,th,kind,wl=200,t0=0.0,water_top=None,pool_r=390,floor=True):
    """벽면 매입 단면 손그림. x=벽 왼쪽, 벽 두께 wl, 마감층 두께 th. kind='tile'이면 줄눈을 그린다.
    실제 제품 구조·치수가 아닌 개념 표현."""
    fx=x+wl; sx=fx+th; wt=water_top or wy0+80
    fl=wy1-30                      # 바닥 슬래브 윗면
    # 벽체와 바닥
    g.rect(x,wy0,fx,wy1,fill=GRAY); g.rect(x,fl,sx+pool_r,wy1,fill=GRAY)
    # 물
    wave(g,sx+2,sx+pool_r,wt,t,4,WATER,fl-th)
    # 마감층(벽면+바닥면)
    mcol=(225,238,248) if kind=='tile' else (60,170,150)
    g.rect(fx,wy0,sx,fl,fill=mcol,w=3 if kind=='tile' else 2)
    g.rect(fx,fl-th,sx+pool_r,fl,fill=mcol,w=3 if kind=='tile' else 2)
    if kind=='tile':
        yy=wy0+60
        while yy<fl-th: g.line([(fx,yy),(sx,yy)],INK,2); yy+=60
        xx=fx+th+60
        while xx<sx+pool_r-10: g.line([(xx,fl-th),(xx,fl)],INK,2); xx+=60
    # 매입 공간(마감층까지 열림)
    py0,py1=wt+120,wt+260
    g.rect(x+30,py0,sx,py1,fill=(235,236,240),w=4)
    g.rect(x+45,py0+20,x+45+wl-70,py1-20,fill=DGRAY,w=4,r=8)
    g.text(x+45+(wl-70)/2,(py0+py1)/2,"커런트\n머신" if False else "머신",26,WHITE,'mm')
    g.line([(x+45+wl-70,(py0+py1)/2),(sx-14,(py0+py1)/2)],INK,3)
    g.rect(sx-14,py0+8,sx,py1-8,fill=BLUE,w=3)       # 벽면과 같은 면의 토출구
    return py0,py1,sx,fl

def pop(g,t,t0):  # 0..1 팝 크기
    return prog(t,t0,.4)

# ---------------- 장면 ----------------
def s1(g,t):
    # 건물 단면
    bx0,by0,bx1,by1=200,110,620,900
    g.line([(100,900),(700,900)],INK,6)
    g.rect(bx0,by0,bx1,by1,fill=(214,222,232))
    for r in range(8):
        for c in range(4):
            if r==3 or r==4: continue
            if r==7 and c in (1,2): continue   # 출입문 자리
            x=bx0+30+c*98; y=by0+30+r*93
            g.rect(x,y,x+62,y+64,fill=LBLUE,w=3)
    pool=(bx0+30,by0+3*93+20,bx1-30,by0+3*93+190)
    g.rect(*pool,fill=(232,244,252),w=4); wave(g,pool[0]+2,pool[2]-2,pool[1]+90,t,4,WATER,pool[3]-2)
    g.rect(bx0+130,by1-90,bx0+290,by1,fill=LBLUE,w=4)
    person(g,860,900,320,t,'swim','think')
    for i,(qx,qy) in enumerate([(790,520),(950,470)]):
        if t>1.2+i*.5: g.text(qx,qy+math.sin(t*4+i)*8,'?',64,YEL,'mm')
    title(g,t,"우리 건물 안에\n수영장이\n있다고??",1080,300,92,t0=0.8,speed=6)
def s2(g,t):
    x0,x1,y0,y1=300,1300,380,820
    g.rect(x0,y0-60,x1,y1,fill=(214,222,232)); g.rect(x0+30,y0-60,x1-30,y1-30,fill=(232,244,252),w=3)
    wave(g,x0+32,x1-32,y0+10,t,5,WATER,y1-32)
    # 캐릭터: 오른쪽으로 두 번 젓고 벽에 닿고 되돌아감
    q=ease(min(1,t/4.0)) if t<6 else 1-ease((t-6)/2.5)*0.0
    x=x0+140+q*(x1-30-60-(x0+140))
    swimmer_side(g,x,y0+30,t,1.0,facing=1)
    if 4<t<6: 
        g.text(x1-70,y0-110,'앗!',54,RED,'mm')
    labs=["공간 한계","약한 물살","잦은 고장","관리 불편"]
    for i,l in enumerate(labs):
        t0=6.0+i*1.3
        if t>=t0:
            k=pop(g,t,t0); yy=290+i*130
            g.rect(1400,yy,1800,yy+96,fill=WHITE,line=INK,w=4,r=16)
            g.text(1440,yy+48,l,46,INK,'lm')
            g.line([(1740,yy+30),(1776,yy+66)],RED,7); g.line([(1740,yy+66),(1776,yy+30)],RED,7)
    title(g,t,"작은 수영장, 이런 점이 아쉽습니다",None,70,70)
def wall_section(g,x,y0,y1,t,flush=True):
    pass
def s3(g,t):
    wx0,wx1,y0,y1=300,640,300,860
    g.rect(wx0,y0,wx1,y1,fill=GRAY)
    # 매입 공간
    cx0,cx1,cy0,cy1=wx0+70,wx1,520,700
    g.rect(cx0,cy0,cx1,cy1,fill=(235,236,240),w=4)
    g.rect(cx0+25,cy0+25,cx0+190,cy1-25,fill=DGRAY,w=4,r=8)
    ang=t*9
    cx,cy=cx0+110,(cy0+cy1)/2
    for k in range(3):
        a=ang+k*2.094; g.line([(cx,cy),(cx+50*math.cos(a),cy+50*math.sin(a))],WHITE,8)
    g.circ(cx,cy,10,fill=INK)
    g.line([(cx0+190,cy),(cx1,cy)],INK,3)
    g.rect(wx1-10,cy0+30,wx1+10,cy1-30,fill=BLUE,w=3)
    # 물
    wave(g,wx1+10,1750,380,t,5,WATER,y1)
    g.line([(wx1+10,380),(wx1+10,y1)],INK,5); g.line([(wx1+10,y1),(1750,y1)],INK,5)
    g.line([(wx0,y0),(wx1+10,y0)],INK,5)
    if t>1.5:
        for dy in (-60,0,60): arrows(g,wx1+30,cy+dy,1250,cy+dy,t,4,24,BLUE,7,0.5)
    swimmer_side(g,1300+math.sin(t*3)*6,440+0,t,1.2,facing=-1)
    for (txt,px,py,tx,ty,t0) in [("벽체 내부 매입",330,230,420,500,3),("토출구",780,800,wx1+10,640,5)]:
        if t>=t0:
            if txt=="토출구":
                g.line([(px-30,py),(tx,ty)],BLUE,4)
                g.rect(px-30,py-34,px+130,py+34,fill=WHITE,line=BLUE,w=3,r=10); g.text(px+50,py,txt,46,BLUE,'mm')
            else:
                g.text(px,py,txt,46,BLUE,'lm'); g.line([(px+40,py+30),(tx,ty)],BLUE,4)
    title(g,t,"해답은 벽 안에 있습니다",None,60,72)
def s4(g,t):
    for i,(lab,flush) in enumerate([("돌출형",False),("매입형",True)]):
        x=140+i*500
        g.rect(x,380,x+120,860,fill=GRAY)
        if flush: g.rect(x+60,560,x+120,680,fill=(235,236,240),w=3); g.rect(x+112,580,x+128,660,fill=BLUE,w=3)
        else: g.rect(x+120,560,x+200,690,fill=DGRAY,w=4)
        wave(g,x+122 if flush else x+202,x+420,450,t,4,WATER,860)
        g.text(x+210,300,lab,56,INK,'mm')
        if t>3+i*2:
            if not flush:
                g.line([(x+240,590),(x+290,640)],RED,9); g.line([(x+290,590),(x+240,640)],RED,9); g.text(x+270,540,"부딪힘!",32,RED,'mm')
            else:
                g.text(x+270,615,"OK",50,(40,160,80),'mm')
    # 오른쪽: 벽면 일체형 토출구와 마감 단면(손그림 개념도)
    px=1180
    g.text(1500,266,"벽면 일체형 토출구 단면",40,INK,'mm')
    if t>0.5:
        py0,py1,sx,fl=section(g,t,px,350,850,30,'tile',wl=200,water_top=430,pool_r=390)
        if t>2.0: arrows(g,sx+30,(py0+py1)/2,sx+370,(py0+py1)/2,t,3,22,BLUE,6,0.6)
        if t>3.0:
            g.text(px+100,326,"벽체",30,INK,'mm'); g.text(px+215,326,"마감",30,INK,'mm')
            g.line([(px+215,336),(px+215,352)],INK,3)
        if t>4.0: callout(g,1640,505,"토출구",sx-6,(py0+py1)/2-30)
        if t>5.5:
            callout(g,1610,735,"벽면과 같은 면",sx,py1+14)
    g.text(W-60,908,SECTION_NOTE,24,DGRAY,'ra')
    title(g,t,"매입형 설계, 돌출부 최소화",None,60,72)
def s5(g,t):
    # 리모컨
    g.rect(120,180,280,420,fill=(30,60,140),r=40); 
    press=1 if (int(t*2)%2==0 and t<4) else 0
    g.circ(200,260+press*4,34,fill=(220,200,140) if not press else YEL); g.text(200,260,"+",44,INK,'mm')
    g.circ(200,350,34,fill=(220,200,140)); g.text(200,350,"-",44,INK,'mm')
    g.text(200,470,"버튼 하나",40,INK,'mm')
    groups=[(1,3,"어린이·물놀이",(150,205,245),'kid'),(4,6,"일반 수영·유산소",(60,150,230),'adult'),(7,9,"상급자·선수 훈련",(20,70,170),'pro')]
    base=840; x0=420; bw=100
    for k in range(9):
        t0=1.0+k*0.35; h=60+k*60
        hh=h*prog(t,t0,.5)
        gi=k//3; col=groups[gi][3]
        g.rect(x0+k*(bw+20),base-hh,x0+k*(bw+20)+bw,base,fill=col,w=3,r=6)
        if hh>20: g.text(x0+k*(bw+20)+bw/2,base+30,str(k+1),38,INK,'mm')
    g.line([(x0-20,base),(x0+9*(bw+20),base)],INK,5)
    for gi,(a,b,lab,col,kind) in enumerate(groups):
        t0=4.2+gi*4.0
        if t>=t0:
            cx=x0+(gi*3+1)*(bw+20)+bw/2
            g.text(cx,110,lab,42,INK,'mm')
            g.line([(x0+gi*3*(bw+20),145),(x0+(gi*3+3)*(bw+20)-20,145)],col,8)
            hgt={'kid':170,'adult':260,'pro':260}[kind]
            person(g,cx,285,{'kid':85,'adult':110,'pro':110}[kind],t,'swim','stand')
    title(g,t,"버튼 하나로 9단계 수류 조절",None,40,60) if t<4 else None
    g.text(W-60,908,"※ 단계 비교는 상대적 크기이며 실제 유속 수치가 아닙니다",24,DGRAY,'ra')
def shield(g,cx,cy,s):
    pts=[(cx-s,cy-s),(cx,cy-s*1.2),(cx+s,cy-s),(cx+s,cy+s*.2),(cx,cy+s*1.3),(cx-s,cy+s*.2)]
    g.poly(pts,fill=LBLUE,w=6)
def s6(g,t):
    k=pop(g,t,.5)
    if k>0.02: shield(g,560,520,230*k)
    if t>1.3:
        q=prog(t,1.3,.6); g.line([(470,520),(540,590),(540+0,590)],BLUE,1) if False else None
        p=[(470,520),(540,590),(680,430)]
        n=q*2
        if n<1: g.line([p[0],(p[0][0]+(p[1][0]-p[0][0])*n,p[0][1]+(p[1][1]-p[0][1])*n)],(40,160,80),22)
        else:
            m=n-1; g.line([p[0],p[1]],(40,160,80),22); g.line([p[1],(p[1][0]+(p[2][0]-p[1][0])*m,p[1][1]+(p[2][1]-p[1][1])*m)],(40,160,80),22)
    for i,l in enumerate(["내구성","유지관리"]):
        if t>2.5+i*1.2:
            y=380+i*200
            g.rect(1000,y,1700,y+150,fill=WHITE,w=4,r=18); g.text(1040,y+50,l,52,INK,'lm')
            g.text(1040,y+110,"[자료 필요] 근거 문구(재질·보증 등)",26,RED,'lm')
            g.line([(1620,y+75),(1650,y+105),(1690,y+45)],(40,160,80),10) if False else None
    title(g,t,"내구성과 유지관리",None,60,76)
def s7(g,t):
    for i,lab in enumerate(["멤브레인 마감","타일 마감"]):
        x=180+i*860; k=pop(g,t,.6+i*.8)
        g.rect(x,240,x+760,880,fill=WHITE,w=4,r=14)
        g.text(x+380,300,lab,56,INK,'mm')
        if k>0.05:
            py0,py1,sx,fl=section(g,t,x+60,350,850,8 if i==0 else 30,'membrane' if i==0 else 'tile',wl=200,water_top=440,pool_r=700-(200+(8 if i==0 else 30)+0)-0 if False else 400)
            if t>2.0+i*0.8: arrows(g,sx+30,(py0+py1)/2,sx+330,(py0+py1)/2,t,3,20,BLUE,6,0.6)
            if t>2.5+i*0.8:
                callout(g,sx+260,py0-40,"토출구",sx-4,(py0+py1)/2-30,BLUE,26)
                nm="마감(멤브레인)" if i==0 else "마감(타일)"
                callout(g,sx+250,fl-95,nm,sx+120,fl-(8 if i==0 else 30)/2,INK,26)
            if t>2.5+i*0.8: g.text(x+60+100,396,"벽체",26,INK,'mm')
    g.text(W-60,908,SECTION_NOTE,24,DGRAY,'ra')
    title(g,t,"다양한 마감재",None,60,76)
def s8(g,t):
    names=["조립식","경량 구조","철근콘크리트"]
    for i,nm in enumerate(names):
        x=130+i*600; k=pop(g,t,.6+i*1.0)
        g.text(x+250,260,nm,52,INK,'mm')
        g.rect(x,320,x+500,820,fill=WHITE,line=None)
        g.rect(x+40,340,x+260,800,fill=GRAY,w=4)
        if i==0:
            for yy in (400,520,640,760): g.line([(x+40,yy),(x+260,yy)],INK,3); g.circ(x+60,yy-10,5,fill=INK)
        if i==1:
            for xx in (80,150,220): g.line([(x+xx,340),(x+xx,800)],DGRAY,6)
        if i==2:
            for yy in range(360,800,40): g.line([(x+40,yy),(x+260,yy+30)],DGRAY,2)
            for xx in (65,130,195,245):
                for yy in range(380,790,60): g.circ(x+xx,yy,5,fill=INK)
        # 매입 공간
        if t>2.0+i*1.0:
            g.rect(x+120,520,x+260,660,fill=WHITE,w=4)
            g.text(x+190,590,"매입\n공간" if False else "매입",34,BLUE,'mm')
        wave(g,x+262,x+480,430,t,4,WATER,800)
    title(g,t,"다양한 구조체",None,50,70)
def s9(g,t):
    # 사진·영상은 쓰지 않기로 함(대표 결정). 이름만 글자로.
    k=prog(t,0.4,0.8)
    if k>0:
        g.text(120,330+(1-k)*30,"STUDIO SOO",120,BLUE)
        g.text(120,480+(1-k)*30,"서울 송파점·위례점",92,INK)
    g.line([(120,620),(120+1000*prog(t,1.2,1.0),620)],BLUE,8)
    # 토출구 확대
    g.circ(1700,380,150,fill=WHITE,w=5)
    g.rect(1610,330,1670,430,fill=DGRAY,w=3); 
    arrows(g,1690,380,1820,380,t,2,20,BLUE,7,0.7) if t>1 else None
    g.text(1700,570,"토출구 확대",34,INK,'mm')
    title(g,t,"실제 시공 사례",None,50,70)
def s10(g,t):
    items=[("매입형 설계","벽면과 일체"),("9단계 수류 조절","버튼 하나로"),("내구성·유지관리","[근거 확인 후 확정]"),("다양한 마감재·벽체 구조","멤브레인·타일 / 조립식·경량·철근콘크리트")]
    for i,(a,b) in enumerate(items):
        k=pop(g,t,.6+i*1.5)
        if k<=0: continue
        cx=520+(i%2)*880; cy=330+(i//2)*320; s=0.8+0.2*k
        g.rect(cx-400*s,cy-130*s,cx+400*s,cy+130*s,fill=WHITE,w=5,r=24)
        badge(g,cx-340*s,cy-80*s,i+1)
        g.text(cx-290*s,cy-60*s,a,50,INK,'lm'); g.text(cx-340*s,cy+40*s,b,32,DGRAY if '확인' not in b else RED,'lm')
    title(g,t,"핵심 장점 4가지",None,40,66)
def s11(g,t):
    wave(g,0,W,720,t,10,WATER,1080,0.012,2)
    swimmer_side(g,960,700,t,1.6,facing=-1)
    arrows(g,1500,800,1150,800,t,3,26,WHITE,7,0.5)
    for i,l in enumerate(["제자리에서 수영한다고?","좁아도 충분히 수영할 수 있습니다.","수영장의 새로운 기준, 매입형 커런트머신"]):
        if t>0.4+i*2.2:
            n=int((t-0.4-i*2.2)*10); g.text((W-font(66 if i<2 else 58).getlength(l)/SS)/2,110+i*130,l[:n],66 if i<2 else 58,BLUE if i==2 else INK)
_logo=[]
def logo_img():
    if not _logo:
        im=Image.open(LOGO).convert('RGB').crop((30,420,1226,810))   # 여백만 잘라냄(비율 유지, 원본 훼손 없음)
        import numpy as np   # 배경의 미세한 회색 잡티(253~254)만 흰색으로 맞춘다. 로고 색·모양은 그대로.
        a=np.array(im).astype(float); wt=np.clip((a.min(axis=2)-244)/8,0,1)[...,None]
        im=Image.fromarray((a*(1-wt)+255*wt).round().astype('uint8'))
        w=880; _logo.append(im.resize((w,round(im.height*w/im.width)),Image.LANCZOS))
    return _logo[0]
def s12(g,t):
    lg=logo_img(); k=prog(t,0.1,0.6)
    if k>0:
        L=lg.resize((lg.width*SS,lg.height*SS),Image.LANCZOS)
        g.im.paste(Image.blend(Image.new('RGB',L.size,WHITE),L,k),(140*SS,130*SS))
    if t>0.5:   # 로고 이미지가 아니라 글자만 쓴다
        cy=130+lg.height/2; kk=prog(t,0.5,0.6)
        g.text(1440,cy,"김소장의 POOL & STAY",54,BLUE if kk>0.5 else LBLUE,'mm')
    L=["수영장 · 풀빌라 · 건축 시공 전문기업","매입형 커런트머신 시공 문의","010-3706-8405"]
    sz=[48,44,76]
    for i,l in enumerate(L):
        if t>0.8+i*1.0:
            g.text(W/2,570+i*110,l,sz[i],BLUE if i==2 else INK,'mm')
    wave(g,0,W,1045,t,8,WATER,1080,0.012,2)

FN=[s1,s2,s3,s4,s5,s6,s7,s8,s9,s10,s11,s12]
STARTS=[]; _a=0
for s in SCENES: STARTS.append(_a); _a+=s['dur']

def frame(i):
    ts=i/FPS
    k=max(j for j in range(12) if STARTS[j]<=ts)
    t=ts-STARTS[k]; g=G()
    FN[k](g,t)
    subtitle(g,t,SCENES[k]['caps'])
    # 장면 전환 페이드(흰색)
    d=SCENES[k]['dur']
    a=max(0,1-t/0.3) if k>0 else 0
    a=max(a,max(0,1-(d-t)/0.2) if k<11 else 0)
    im=g.out()
    if a>0: im=Image.blend(im,Image.new('RGB',(W,H),WHITE),a)
    return im.tobytes()

if __name__=='__main__':
    out=sys.argv[1]; a=float(sys.argv[2]) if len(sys.argv)>2 else 0; b=float(sys.argv[3]) if len(sys.argv)>3 else 120
    i0,i1=int(a*FPS),int(b*FPS)
    ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
        '-c:v','libx264','-pix_fmt','yuv420p','-crf','20',out],stdin=subprocess.PIPE)
    with Pool(4) as p:
        for fr in p.imap(frame,range(i0,i1),chunksize=8): ff.stdin.write(fr)
    ff.stdin.close(); ff.wait()
