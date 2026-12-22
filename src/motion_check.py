"""Developer motion review of original sprites only, without starting the game."""
import subprocess
import sys
from unittest.mock import patch
from PIL import Image
import bed, dolphin, habitat, life
from region import SPOTS

def review(spot):
    frames = []
    def capture(*args):
        name, _, root, pics, seqs = args[-5:]
        frames.append((name,root,pics,dict((key,steps) for key,steps,*_ in seqs)))
    from tests import original
    import halifax as h
    _,_,_,scene=h.parse(original(h.BUNDLE))
    ground=next(l for l in scene['layers'] if 'physics' in l['tags'])
    top=habitat.configure(scene,spot,ground)
    with patch.object(life,'track',capture):
        life.tracks(spot,{'pos':dict(x=0,z=38)},top,())
    land=spot.far('day').copy()
    land.alpha_composite(spot.art('day'))
    base=Image.new("RGBA",(1080,700),"#a0cad3")
    base.alpha_composite(land)
    base.alpha_composite(bed.water("day",spot.slug),(-380,310))
    base.alpha_composite(bed.bottom(spot,top,"day"),(-380,310))
    cut=dolphin.frames()
    pod=dolphin.PODS[0]
    atlas,rects=dolphin.atlas(cut,pod["length"])
    pics=[atlas.crop((x,y,x+w,y+h)) for x,y,w,h in rects]
    paths=[dolphin.path(pod,i) for i in range(3)]
    centre=min(range(len(paths[0])), key=lambda k:abs(paths[0][k][1]))
    for k in range(120):
        im=base.copy()
        for name,(x,y,z),poses,actions in frames:
            key=next((v for v in ('out','go','peck','cross','right','start') if v in actions),'start')
            steps=actions[key]
            span=sum(t[-1] for t in steps)
            t=(k*50+max(0,span//2-3000))%span
            for pose,dx,dy,dur in steps:
                if t<dur:break
                t-=dur
            if pose is None:continue
            a=poses[pose]
            im.alpha_composite(a,(round(540+x+dx-a.width/2),round(310-y-dy-a.height/2)))
        for path in paths:
            p,x,y,wet=path[centre-60+k]
            a=pics[p]
            im.alpha_composite(a,(round(540+x-a.width/2),round(310-y-a.height/2)))
            if wet:
                i,sx,sy=wet
                b=pics[i]
                im.alpha_composite(b,(round(540+sx-b.width/2),round(310-sy-b.height/2)))
        yield im.crop((180,178,900,618)).convert('RGB')

FLAGS=dict(dawn=1,day=2,dusk=4,night=8)

def playing(seqs, hour, ms):
    """What a track shows at ms milliseconds: the first group whose hours fit, its first action, as in the game."""
    table={name:(steps,nxt,hours) for name,steps,nxt,_,*hours in seqs}
    name,t='start',0
    fits=lambda n:not table[n][2] or table[n][2][0]&FLAGS[hour]
    while True:
        steps,nxt,_=table[name]
        for frame in steps:
            t+=frame[3]
            if t>ms:return frame
        name=next((g[0] for g in nxt if fits(g[0])),name)

def weather(spot, hour, seconds, fps=10, begin=0):
    """The bank with its real track timing at one hour: wind, tide and shore life."""
    import tide
    shown=[]
    with patch.object(life,'track',lambda *a:shown.append(a[-5:])):
        life.tracks(spot,{'pos':dict(x=0,z=38)},[200]*1965,())
    shown.sort(key=lambda a:-a[2][2])
    sky=Image.new("RGBA",(1080,310),{'day':'#8fd0e0','dusk':'#9a9ab8','dawn':'#d9b6ae','night':'#141d38'}[hour])
    for k in range(int(seconds*fps)):
        im=sky.copy()
        layers=[(60,spot.far(hour)),(38,spot.art(hour)),(35,tide.flats(spot,hour))]
        for name,(x,y,z),pics,seqs in ((a[0],a[2],a[3],a[4]) for a in shown):
            while layers and layers[0][0]>=z:im.alpha_composite(layers.pop(0)[1])
            i,dx,dy,_=playing(seqs,hour,begin*1000+k*1000/fps)
            if i is None or y+dy<-20:continue
            a=pics[i]
            left,up=round(540+x+dx-a.width/2),round(310-y-dy-a.height/2)
            if left>=1080 or left+a.width<=0 or up>=310:continue
            im.alpha_composite(a,(max(0,left),max(0,up)),(max(0,-left),max(0,-up)))
        for _,l in layers:im.alpha_composite(l)
        yield im.convert('RGB')

if __name__=='__main__':
    with subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','720x440',
                            '-pix_fmt','rgb24','-r','20','-i','-','-vf','scale=1440:880:flags=neighbor',
                            '-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',sys.argv[1]],
                          stdin=subprocess.PIPE) as p:
        for spot in SPOTS:
            for im in review(spot):
                p.stdin.write(im.tobytes())
        p.stdin.close()
        if p.wait():raise RuntimeError('Motion review failed')
