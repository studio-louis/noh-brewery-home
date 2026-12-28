"""シェア用の画像（1200×630）を、全国と47都道府県の分つくる。"""
import os,json,hashlib,glob
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__))
P=json.load(open(os.path.join(HERE,'params.json'),encoding='utf-8'))
SERIF='/usr/share/fonts/opentype/noto/NotoSerifCJK-SemiBold.ttc'; SANS='/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc'; SANSB='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def F(path,size): return ImageFont.truetype(path,size,index=0)
BG=(247,244,236); INK=(31,42,31); SUB=(92,97,87); FOREST=(44,95,45); HAIR=(215,210,195)
RAMP=[(148,183,102),(112,161,73),(78,135,57),(52,105,47),(32,75,36)]
def tracked(d,xy,text,font,fill,track):
    x,y=xy
    for ch in text:
        d.text((x,y),ch,font=font,fill=fill); x+=d.textlength(ch,font=font)+track
    return x
def make(title_lines,sub,out):
    im=Image.new('RGB',(1200,630),BG); d=ImageDraw.Draw(im)
    d.rectangle([0,0,1200,14],fill=FOREST)
    tracked(d,(80,74),'HIROSHIMA NOH BREWERY の特別企画',F(SANS,26),SUB,3)
    y=150 if len(title_lines)==1 else 128
    size=104 if len(title_lines)==1 else 82
    for ln in title_lines:
        tracked(d,(76,y),ln,F(SERIF,size),INK,6); y+=int(size*1.3)
    y+=10
    tracked(d,(80,y),sub,F(SANS,32),INK,1.5)
    # 1週間の棒（数字は入れない。形だけ）
    hs=[0.36,0.44,0.40,0.52,0.74,1.0,0.90]; lv=[0,1,1,2,3,4,4]; x0=80; base=548; w=44; gap=22
    for i,(h,l) in enumerate(zip(hs,lv)):
        hh=int(118*h); x=x0+i*(w+gap)
        d.rounded_rectangle([x,base-hh,x+w,base+6],radius=4,fill=RAMP[l]); d.rectangle([x,base-4,x+w,base+6],fill=RAMP[l])
        d.text((x+w/2,base+24),'月火水木金土日'[i],font=F(SANS,22),fill=SUB,anchor='ma')
    d.rectangle([80,base+6,80+7*(w+gap)-gap,base+8],fill=HAIR)
    d.text((1120,560),'hiroshima-noh-brewery.com/beer-forecast/',font=F(SANS,24),fill=SUB,anchor='ra')
    tracked(d,(1120-d.textlength('HIROSHIMA NOH BREWERY',font=F(SANSB,26))-21*4,512),'HIROSHIMA NOH BREWERY',F(SANSB,26),INK,4)
    im.save(out,'JPEG',quality=86,optimize=True,progressive=True)
os.makedirs(os.path.join(HERE,'og'),exist_ok=True)
for f in glob.glob(os.path.join(HERE,'og','*')): os.remove(f)
tmp=os.path.join(HERE,'og','_tmp.jpg')
def emit(slug,lines,sub):
    make(lines,sub,tmp); h=hashlib.sha256(open(tmp,'rb').read()).hexdigest()[:8]
    os.rename(tmp,os.path.join(HERE,'og',f'{slug}-{h}.jpg'))
emit('index',['クラフトビール予報'],'天気と暦でよむ、47都道府県のクラフトビール指数')
for p in P['prefs']:
    emit(p['slug'],[p['name']+'の','クラフトビール予報'],f'{p["cap"]}の天気と暦でよむ、クラフトビール指数')
fs=sorted(os.listdir(os.path.join(HERE,'og'))); print(len(fs),fs[:2],sum(os.path.getsize(os.path.join(HERE,'og',f)) for f in fs))
