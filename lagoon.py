"""Habitat-specific placement of original ElevenLabs sprites."""
from functools import cache
from pathlib import Path
from math import sin
from PIL import Image
from river import pixel_art

@cache
def cells(name):
    with Image.open(Path(__file__).with_name(name+'.png')) as img:
        w,h=img.width//4,img.height//4
        tiles=[]
        for y in range(4):
            for x in range(4):
                a=img.crop((x*w,y*h,(x+1)*w,(y+1)*h))
                if not a.getbbox():raise ValueError('Empty cell in '+name)
                tiles.append(a.crop(a.getbbox()))
        return tiles

@cache
def sprite(index,width,name="lagoon"):
    a=cells(name)[index]
    return pixel_art(a.resize((width,max(2,round(width*a.height/a.width))),
                              Image.Resampling.LANCZOS),18)


def decorate(img,spot,top,r):
    # Use full submerged piling bases only along the developed banks.
    choices={
        'harbour':(11,11,8), 'dunlawton':(8,8,8,11), 'creek':(11,11,11,8),
        'jetty':(9,9,8), 'island':(11,), 'lighthouse':(11,8,11),
    }[spot.slug]
    count={'island':9,'jetty':46,'dunlawton':39}.get(spot.slug,22)
    for _ in range(count):
        x=r.randrange(170,1790)
        i=r.choice(choices)
        a=sprite(i,r.choice([21,28,35]))
        img.alpha_composite(a,(x-a.width//2,max(top[x-a.width//2:x-a.width//2+a.width])-min(13,a.height//2)))
    if spot.slug in ('harbour','dunlawton'):
        for x in (268,335,748,804,1620):
            a=sprite(10,24)
            img.alpha_composite(a,(x-12,max(top[x-12:x+12])-min(16,a.height-2)))


def pass_by(tools,label,title,index,width,depth,y,speed,delay):
    """A swimmer crossing one way, then back. speed: px a second."""
    from life import track
    from motion import both,beat,cycle,fly
    if index==6:
        # The manatee's tail goes up and down once in about two seconds.
        pics,order,ms=cycle('manatee',width),(0,1,2,3,2,1),330
    elif index==5:
        # Bay anchovies are a few inches long: many tiny ones, not four big ones.
        from fauna import school
        pics,order,ms=[school(('lagoon',5),16,9,(width,24),n) for n in (5,)],(0,),500
    else:
        pics,order,ms=[sprite(index,width)],(0,),500
    count=len(pics)
    pics=both(pics)
    high=pics[0].height
    def where(way):
        def at(t):
            z=2*sin(t*.9)
            if index==6:  # up for a breath now and then
                z=1.5*sin(t*.7)+(-y-high/2+1)*max(0,sin(t/11))**8
            return way*(-960+speed*t),z
        return at
    span=1920/speed
    return track(*tools,title,label,(0,y,depth),pics,[
        ("start",[(None,0,0,delay)],[["out"]],1),
        ("out",fly(where(1),span,beat(order,ms)),[["away"]],1),
        ("away",[(None,0,0,delay*2)],[["back"]],1),
        ("back",fly(where(-1),span,beat(order,ms,count)),[["start"]],1)])


def residents(spot,bank,tools):
    from life import track
    out=[pass_by(tools,'bait','Anchovies',5,66,5,-32,46,3600)]
    if spot.slug in ('harbour','dunlawton','island'):
        out.append(pass_by(tools,'manatee','Manatee',6,64,4,-28,13,28000))
    if spot.slug=='creek':
        out.append(pass_by(tools,'terrapin','Terrapin',7,13,3,-7,18,7500))
    perches={'dunlawton':[(15,300,4,8),(15,316,4,7)],
             'jetty':[(12,356,9,9),(12,772,29,9)],
             'lighthouse':[(12,345,3,8)],
             'island':[(12,386,2,7),(12,402,2,7),(14,435,2,8),(14,454,2,8),(12,418,3,6)]}
    for i,(index,x,y,w) in enumerate(perches.get(spot.slug,[])):
        a=sprite(index,w)
        rest=2800+i*571
        seq=[(0,0,0,rest),(0,-1,0,330),(0,-2,0,rest),(0,-1,0,310)]
        pics,seqs=[a],[("start",seq,[["start"]],1)]
        if spot.slug!='jetty':
            # They stand on ground that only the low tide bares.
            from tide import LOW
            seqs=[("start",[(None,0,0,900+i*400)],[["rest"],["gone"]],1),("gone",[(None,0,0,2500)],[["rest"],["gone"]],1),
                  ("rest",seq,[["rest"],["gone"]],1,LOW)]
        out.append(track(*tools,'Sandbar bird '+str(i),
                         'edge'+str(i),(x-540,y+a.height/2,34),pics,seqs))
    out.extend(pelicans(spot,tools))
    return out


def pelicans(spot,tools):
    from life import track
    poses=[sprite(i,w,"flight") for i,w in enumerate((30,30,14,14))]
    out=[]
    if spot.slug in ("dunlawton","harbour"):
        columns = [507,528] if spot.slug=="harbour" else [398,414,722]
        for i,x in enumerate(columns):
            y=24 if spot.slug=="harbour" else 11
            out.append(track(*tools,"Perched pelican "+str(i),"pelican-post"+str(i),
                             (x-540,y+poses[3].height/2,34),[poses[3]],
                             [("start",[(0,0,0,6000+i*520),(0,0,-1,600)],[["start"]],1)]))
    if spot.slug in ("lighthouse","jetty","dunlawton"):
        out.append(diver(tools))
    return out


def diver(tools):
    """A brown pelican working the river: beats and glides, folds up, drops, sits a moment, then labours off again."""
    from life import track
    from motion import TICK,cycle,flap_and_glide,beat,fly
    flight=cycle('pelican',21)
    dive,sit,plop=sprite(2,14,"flight"),sprite(3,13,"flight"),sprite(13,17,"tide")
    pics=flight+[dive,sit,plop]
    n=len(flight)
    order=(0,1,2,3,4,5,6)
    speed,root=40,38                                   # px a second, height it cruises at
    cruise=fly(lambda t:(-600+speed*t,4*sin(t/2.2)),15.5,flap_and_glide(order,72,3,2.2,2))
    x,y=cruise[-1][1:3]
    drop=[]
    for k in range(20):                                # folded, faster and faster
        t=k/19
        drop.append((n,x+16*t,y+(-root+dive.height/2-y)*t*t,TICK))
    x+=16
    water=-root
    seat=[(n+2,x,water+plop.height/2,150)]+[(n+1,x,water+sit.height/2+(k%2),700) for k in range(8)]
    # Heavy take-off: fast beats along the water, then the climb.
    low=water+pics[0].height/2-4
    def climb(t):
        return x+22*t+3*t*t if t<3 else x+93+speed*(t-3), low+(0-low)*min(1,max(0,(t-.9)/5))**1.4
    away=fly(climb,17,lambda t:beat(order,58)(t) if t<6 else flap_and_glide(order,72,3,2.2,2)(t-6))
    return track(*tools,"Diving pelican","diving-pelican",(0,root,22),pics,
                 [("start",[(None,0,0,21000)],[["cross"]],1),("cross",cruise+drop+seat+away,[["rest"]],1),
                  ("rest",[(None,0,0,34000)],[["cross"]],1)])
