"""Decode the four magenta-backed wildlife sheets at native sprite resolution."""
from functools import cache
from pathlib import Path
from PIL import Image,ImageOps

@cache
def sheet(name):
    img=Image.open(Path(__file__).with_name(name+'.jpg')).convert('RGBA')
    img.putdata([(0,0,0,0) if min(r,b)>g+43 else (r,g,b,255)
                 for r,g,b,_ in img.get_flattened_data()])
    return img

@cache
def source(name,n):
    a=sheet(name)
    cols=3 if name=='ponce' else 2
    rows=2 if name=='hammock' else 3
    x,y=n%cols,n//cols
    cell=a.crop((x*a.width//cols,y*a.height//rows,(x+1)*a.width//cols,(y+1)*a.height//rows))
    return cell.crop(cell.getbbox())

@cache
def sprite(name,n,height,time='day',flip=False):
    src=source(name,n)
    w=round(src.width*height/src.height)
    art=src.resize((w,height),Image.Resampling.LANCZOS)
    art.putalpha(art.getchannel('A').point(lambda a: 255 if a>98 else 0))
    art=tint(art,time)
    return ImageOps.mirror(art) if flip else art

def tint(art,time):
    """Shoreline art in the light of the hour."""
    if time=='day':return art
    shadow,light,factor={'dawn':('#263448','#ffdda9',.52),'dusk':('#37243d','#ffaf78',.64),'night':('#091832','#7890aa',.92)}[time]
    rgb=art.convert('RGB')
    rgb=Image.blend(rgb,ImageOps.colorize(rgb.convert('L'),shadow,light),factor)
    rgb.putalpha(art.getchannel('A'))
    return rgb

# Trees (all 'hammock' sprites) and grasses are drawn by life.py as swaying tracks. The bank is painted without them.
SHOW={'tree','grass'}
GRASS={('marsh',0),('marsh',1),('marsh',5)}

def kind(name,n):
    return 'tree' if name=='hammock' else 'grass' if (name,n) in GRASS else 'ground'

def tuft(im,time,n,x,y,width):
    """A wind-bent grass clump from the tide sheet: 4 sea oats, 5 cordgrass."""
    if 'grass' not in SHOW:return
    from lagoon import cells
    from river import pixel_art
    art=cells('tide')[n]
    art=art.resize((width,round(width*art.height/art.width)),Image.Resampling.LANCZOS)
    art.putalpha(art.getchannel('A').point(lambda a:min(255,a*3)))  # keep the thin stalks whole
    art=tint(pixel_art(art,14),time)
    im.alpha_composite(art,(max(0,x-art.width//2),im.height-y-art.height))

def place(im,time,name,n,x,y,height,flip=False):
    if kind(name,n) not in SHOW|{'ground'}:return
    art=sprite(name,n,height,time,flip)
    im.alpha_composite(art,(x-art.width//2,im.height-y-height))

def grove(im,time,r,a,b,h,var,y=0):
    x=a
    while x<b:
        height=h+r.randint(1,var+1)
        place(im,time,'hammock',2,x,y-3,height+4,x%2==0)
        x+=max(6,height)

# Birds on the bank, moved by life.py: (sprite, x, y, height, flip). Half the size they were painted,
# which towered over the palms.
BIRDS={
    'creek':[(0,370,6,12,False),(1,472,6,8,False),(2,696,6,10,True),(4,640,5,11,False),(3,418,5,7,False)],
    'harbour':[(0,668,2,12,False),(1,753,2,8,True)],
    'dunlawton':[(1,380,2,11,False),(1,684,3,9,True),(3,402,3,7,False),(3,716,3,7,True)],
    'jetty':[(1,374,6,9,False)],
    'island':[],
    'lighthouse':[(0,420,2,11,False),(3,610,4,7,True)],
}

def details(im,slug,time):
    def put(name,*args):place(im,time,name,*args)
    if slug=='harbour':
        put('marsh',4,670,0,14)
    if slug=='dunlawton':
        put('marsh',3,708,0,8)
    if slug=='island':
        put('marsh',3,402,0,9)
