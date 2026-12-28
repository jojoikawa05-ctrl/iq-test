import sys,cv2,numpy as np,subprocess,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from living import *
from PIL import Image,ImageDraw,ImageFont
def mk(n,**k): return Shot(cv2.imread(n+'_x.png')[:,:,::-1],np.load(n+'_d.npy'),**k)
F=os.path.dirname(os.path.abspath(__file__))+'/../../assets/fonts/Montserrat-Black.otf'
S=dict(
 giant=lambda:mk('giant',**GI,zoom=(1.18,1.04),pan=(.5,.6),para=26,soft=34,dust=30,shake=.5),
 giant2=lambda:mk('giant',**GI,zoom=(1.3,1.5),focus=GF,pan=(-.8,0),para=22,soft=34,dust=30,shake=.3),
 arena=lambda:mk('arena',eyes=((456,257,38,39),(572,257,38,39)),pupils=((471,259,12.5),(555,259,12.5)),blinks=(.9,2.6),sway=(512,190,190,160,512,340,1.6),breathe=(515,430,110,120,2.2),zoom=(1.04,1.24),focus=(512,270),para=60,confetti=70,beams=.5,glance=((0,0,0),(1.3,-9,3),(2.0,9,2),(2.7,0,0))),
 hero=lambda:mk('hero',eyes=((461,213,36,39),(555,213,35,39)),pupils=((482,220,8),(532,220,8)),blinks=(.7,3.0),sway=(508,190,150,150,508,320,1.8),breathe=(505,390,90,80,2),zoom=(1.34,1.06),focus=(508,250),pan=(.5,0),para=70,dust=60,glance=((0,0,0),(1.2,2,9),(2.4,8,0),(3.3,0,0))),
 face=lambda:mk('face',eyes=((423,294,60,62),(632,294,60,62)),pupils=((452,290,20),(601,290,20)),blinks=(.5,2.2),sway=(530,240,330,280,530,540,1.2),breathe=(560,540,220,70,3),zoom=(1.05,1.14),focus=(530,290),para=50,dust=45,glance=((0,0,0),(.8,-24,4),(1.7,0,0))))
GI=dict(eyes=(),); GF=(512,200)
if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gi.py')): exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gi.py')).read())
E=[('giant',0,3.01),('giant2',3.01,8.61),('arena',8.61,12.),('hero',12.,16.45),('face',16.45,19.61)]
def title(o,t):
    im=Image.fromarray(o); d=ImageDraw.Draw(im)
    for i,(s,t0,sz,c) in enumerate((('+1 INCH',.15,112,'#FAC83E'),('EVERY LIE',1.5,112,'#FFFFFF'))):
        if t<t0: continue
        q=min(1,(t-t0)/.22); k=1+2.4*(q-1)**3+1.4*(q-1)**2; f=ImageFont.truetype(F,max(8,int(sz*k))); d.text((600+i*690,985),s,font=f,fill=c,anchor='mm',stroke_width=int(14*k),stroke_fill='#1B1320')
    return np.array(im)
if sys.argv[1]=='still':
    n,t=sys.argv[2],float(sys.argv[3]); a,b=[(x[1],x[2]) for x in E if x[0]==n][0]; o=S[n]().frame(t,b-a); Image.fromarray(title(o,t) if n=='face' else o).save(f'st_{n}_{t}.png')
else:
    i=int(sys.argv[2]); n,a,b=E[i]; s=S[n](); N=round(b*24)-round(a*24); cv2.setNumThreads(1)
    p=subprocess.Popen(f'ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 24 -i - -c:v libx264 -preset veryfast -crf 17 -threads 1 -pix_fmt yuv420p d{i}.mp4'.split(),stdin=subprocess.PIPE)
    for f in range(N):
        o=s.frame(f/24,N/24); o=title(o,f/24) if n=='face' else o; p.stdin.write(o.tobytes())
    p.stdin.close(); p.wait(); print('done',n)
