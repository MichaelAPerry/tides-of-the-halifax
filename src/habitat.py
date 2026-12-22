"""Game palettes and bottom cross-sections for the lower Halifax."""
from PIL import ImageColor
from ctypes import c_float
from bed import contour

# Upper water, deep water, ambient, edge and depth of the central flat in game pixels.
WATER = {
    "harbour": ("859e81","293e34","779584","b0b590",236),
    "dunlawton": ("90a581","30493b","869a76","bfca9d",215),
    "creek": ("a18b5c","4f3723","987848","c6ae77",180),
    "lighthouse": ("7cb5aa","214e52","659d99","b8d8bd",256),
    "jetty": ("6db9ba","17465b","6698ae","a6d6ce",280),
    "island": ("9ac7ac","467873","88b69b","e2dcaf",162),
}
LIGHT = {"day":(1,1,1),"dawn":(1.08,.89,.75),"dusk":(.91,.69,.76),"night":(.31,.43,.61)}

def tone(hexcode,time):
    return tuple(min(255,round(v*factor)) for v,factor in zip(ImageColor.getrgb('#'+hexcode),LIGHT[time]))


def configure(scene,spot,ground):
    _,fog,ambient,edge,depth = WATER[spot.slug]
    for row in scene['paletteColours']:
        target = {'waterfog':fog,'waterambientlight':ambient,'wateredge':edge,
                  'reflection':fog,'surfaceunderglint':ambient}.get(row['name'])
        if not target:
            continue
        for v in row['variants']:
            rgb=tone(target,v['name'])
            gain={'waterfog':.56,'surfaceunderglint':.5,'wateredge':.74}.get(row['name'],1)
            v['colour'].update({k:c_float(min(1.,gain*n/255)).value for k,n in zip('rgb',rgb)})
    # Retain the dock and end slopes. Anchor terrain, wildlife and fish to one profile.
    pts=ground['segments']
    for p in pts:
        x=p['x']
        if 176<=x<=1773:
            dip = min(1.,(x-80)/400)      # shelving in from the bank, then off into deep water at the end
            if spot.slug=='jetty':
                dip += .055*((x//100)%3-1)
            p['y']=373-round(depth*dip)
    return [373-y for y in contour(pts,1965)]


def outline(top):
    """The bed as the closed shape lures and line land on, in sprite units: right to left over the top, then the foot.

    The game takes this from the ground sprite, not from the layer's segments."""
    w,h=len(top),373
    xs=list(range(w-1,-1,-6))
    if xs[-1]:
        xs.append(0)
    points=[(x-w/2,float(h-min(h-1,top[x]))) for x in xs]
    points+=[(-w/2,0.),(w/2-1,0.)]
    return [[dict(x=float(x),y=float(y)) for x,y in points]]
