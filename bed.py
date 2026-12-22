"""Original tidal bottom, drawn from the top of each scene's stock ground art."""
from random import Random
from math import sin
from PIL import ImageChops, Image, ImageDraw, ImageOps

def contour(segments, width):
    heights = [0]*width
    for a,b in zip(segments,segments[1:]):
        for x in range(a['x'],min(width,b['x']+1)):
            heights[x]=round(a['y']+(x-a['x'])*(b['y']-a['y'])/(b['x']-a['x']))
    heights[-1]=segments[-1]['y']
    return heights


def surface(stock):
    """Top of the stock ground art in each column: fish swim down to it, not to the collision line."""
    A=stock.getchannel('A')
    w,h=stock.size
    px=A.load()
    return [next((y for y in range(h) if px[x,y]),h) for x in range(w)]


def bottom(spot, top, time):
    w,h=1965,373
    a=Image.new('RGBA',(w,h))
    d=ImageDraw.Draw(a)
    r=Random(457+spot.index)
    muddy=spot.slug in ("creek","dunlawton","harbour")
    flat=spot.slug in ('island','jetty','lighthouse')
    sand,light,shade,deep=(
        ('#958066','#c2ae87','#736758','#433e39') if muddy else
        ('#e4bf83','#fff1bc','#bb935d','#665745') if flat else
        ('#b79a72','#ebd0a0','#947a55','#51443c'))
    top=list(top)
    for x,y in enumerate(top):
        for start,color in [(0,light),(2,sand),(12,shade),(29,deep)]:
            z=y+start+(r.randrange(3) if start else 0)
            if z<h:d.line((x,z,x,h-1),color)
    # Interrupted bands of compacted sediment underneath the loose surface.
    for x,y in enumerate(top):
        for depth,col in ((32,deep),(44,shade),(52,deep),(67,"#29363a"),(84,"#1c2c33")):
            z=y+depth+round(3*sin(x/13+depth)+6*sin(x/49))+r.randrange(3)
            if z<h:d.line((x,z,x,h-1),col)
    for _ in range(3600):
        x=r.randrange(w)
        y=top[x]+r.randrange(2,38)
        n,col=r.randrange(1,8),r.choice([shade,light,sand,deep])
        for xx in range(x,min(w,x+n+1)):
            if y>=top[xx]+2:d.point((xx,y),col)
    from lagoon import decorate
    decorate(a, spot, top, r)
    if time!='day':
        shadow,hi,mix={'night':('#172335','#99a7b3',.7),'dawn':('#394256','#ffd49a',.32),
                       'dusk':('#42354b','#ffb480',.44)}[time]
        toned=ImageOps.colorize(a.convert('L'),shadow,hi).convert('RGBA')
        toned.putalpha(a.getchannel('A'))
        a=Image.blend(a,toned,mix)
    return a


def water(time, slug="harbour"):
    from habitat import WATER, tone
    top,base=[tone(col,time) for col in WATER[slug][:2]]
    w,h=1965,373
    # Stochastic rounding gives adjacent depths a gradual transition even at night.
    # Keep the same pattern through lighting changes to avoid flicker.
    noise=Image.frombytes("L",(w,h),Random(572).randbytes(w*h))
    start=12**.72
    progress=[((y+12)**.72-start)/((h+11)**.72-start) for y in range(h)]
    channels=[]
    for a,b in zip(top,base):
        levels=[a+(b-a)*t for t in progress]
        rows=Image.new("L",(1,h))
        rows.putdata([int(v) for v in levels])
        threshold=Image.new("L",(1,h))
        threshold.putdata([round(255*(v-int(v))) for v in levels])
        extra=ImageChops.subtract(threshold.resize((w,h)),noise).point(lambda v:int(v>0))
        channels.append(ImageChops.add(rows.resize((w,h)),extra))
    im=Image.merge("RGB",channels).convert("RGBA")
    shafts=Image.new('L',(w,h),0)
    d=ImageDraw.Draw(shafts)
    r=Random(381)
    for _ in range(26):
        x=r.randrange(-100,w)
        lean,width,depth=r.randint(55,70),r.randint(8,26),r.randint(140,280)
        d.polygon([(x,0),(x+width,0),(x+width+lean,depth),(x+lean,depth)],fill=r.randint(7,13))
    fade=Image.linear_gradient('L').resize((w,h)).point(lambda v:255-v)
    shafts=Image.composite(shafts,Image.new('L',(w,h),0),fade)
    light=Image.new('RGBA',(w,h),{'night':(150,170,200,255)}.get(time,(235,240,220,255)))
    light.putalpha(shafts)
    im.alpha_composite(light)
    return im


BAND, FADE = 26, 22      # px of solid water under the surface, then px over which it thins out


def surface_band(time, slug="harbour"):
    """Water just under the surface, for the near depths.

    With the camera under water, far things sit lower on screen than near ones. The main water is far back, so
    without this the sky showed between the boat and the water. Thinned with a pixel pattern, not transparency."""
    w,h=1965,373
    im=Image.new("RGBA",(w,h))
    # The same colours, row by row, as the main water (its last columns are clear of the light shafts).
    rows=water(time,slug).crop((1935,0,w,BAND+FADE)).resize((1,BAND+FADE),Image.Resampling.BOX).resize((w,BAND+FADE))
    im.paste(rows.crop((0,0,w,BAND)),(0,0))
    noise=Image.frombytes("L",(w,FADE),Random(91).randbytes(w*FADE))
    for y in range(FADE):
        keep=255*(1-(y+1)/(FADE+1))
        row=noise.crop((0,y,w,y+1)).point(lambda v,k=keep:255 if v<k else 0)
        im.paste(rows.crop((0,BAND+y,w,BAND+y+1)),(0,BAND+y),row)
    return im
