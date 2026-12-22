"""Contact sheet for original art only. Sky and water are illustrative."""
from PIL import Image,ImageDraw
from shore import shore,TIMES
import random

def render():
    a=Image.new('RGB',(540,4*112))
    d=ImageDraw.Draw(a)
    for j,(time,sky,water) in enumerate(zip(TIMES,
        ['#bc96a0','#62b9d1','#844870','#101c39'],
        ['#567484','#276c78','#753f58','#101934'])):
        r=random.Random(442)
        y=112*j
        glow=TIMES[time].split()[4 if j!=3 else 2]
        for i in range(80):
            color=tuple(round(p+(q-p)*(i/80)**1.6) for p,q in zip(bytes.fromhex(sky[1:]),bytes.fromhex(glow)))
            d.line((0,y+i,539,y+i),color)
        if j!=1:
            x=[386,0,148,422][j]
            d.ellipse((x,y+11,x+14,y+25),fill=['#ffdfaa',None,'#ffcb80','#bad1cf'][j])
        if j==3:
            for _ in range(75): d.point((r.randrange(540),y+r.randrange(42)),fill='#88a6bc')
        img=shore(time).crop((193,230,733,310))
        a.paste(img,(0,y),img)
        d.rectangle((0,y+80,539,y+111),water)
        for i in range(32):
            for _ in range(45):
                x=r.randrange(540)
                k=r.choice([0,1,2,3 if i<10 else 2])
                d.line((x,y+80+i,x+r.randrange(1,10),y+80+i),'#'+TIMES[time].split()[k])
    return a.resize((1080,896),Image.Resampling.NEAREST)

if __name__=='__main__':
    render().save('Harbour Village.png')
