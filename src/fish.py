"""The river's fish, cut from their generated sheets. fish(slug, w, h) returns a w x h picture facing right."""
from functools import cache
from pathlib import Path
from PIL import Image, ImageDraw

ROSTER = {
    'sheepshead': 'Sheepshead',
    'whiting': 'Whiting',
    'bonnethead': 'Bonnethead Shark',
    'sharpnose': 'Sharpnose Shark',
    'blacktip': 'Blacktip Shark',
    'mangrove-snapper': 'Mangrove Snapper',
    'pinfish': 'Pinfish',
    'spadefish': 'Spadefish',
    'lizardfish': 'Lizardfish',
    'hardhead': 'Hardhead Cat',
    'sailcat': 'Sail Cat',
    'flounder': 'Flounder',
    'redfish': 'Redfish',
    'ray': 'Atlantic Stingray',
    'jack-crevalle': 'Jack Crevalle',
    'puffer': 'Puffer',
    'lane-snapper': 'Lane Snapper',
    'grouper': 'Young Gag Grouper',
    'cutlassfish': 'Cutlassfish',
    'black-drum': 'Black Drum',
    'seatrout': 'Spotted Seatrout',
    'snook': 'Snook',
    'tarpon': 'Tarpon',
    'croaker': 'Croaker',
    'bull-shark': 'Young Bull Shark',
    'cownose-ray': 'Cownose Ray',
    'sea-robin': 'Sea Robin',
    'toadfish': 'Oyster Toadfish',
}

SHEETS = (
    ('bonnethead','sharpnose','blacktip','lizardfish','whiting','redfish'),
    ('sheepshead','pinfish','spadefish','flounder','hardhead','sailcat','ray','mullet'),
)

# ElevenLabs catches.png: transparent, 2 columns x 3 rows in this order, all facing right.
CATCHES = ('jack-crevalle','puffer','lane-snapper','grouper','cutlassfish','black-drum')
CATCH_SHEET = Path(__file__).with_name('catches.png')
MORE = ('seatrout','snook','tarpon','croaker','bull-shark','cownose-ray')
MORE_SHEET = Path(__file__).with_name('catches2.png')
# catches3.png: sea robin (wings out, wings folded), toadfish (mouth shut, open), and two not used yet.
BUCKET = {'sea-robin':0,'toadfish':2}
BUCKET_SHEET = Path(__file__).with_name('catches3.png')

def catch_cells(path):
    """The six catches.png cells, each cropped to its animal with hard alpha."""
    if not Path(path).is_file():
        raise ValueError('Missing catches sheet: '+str(path))
    with Image.open(path) as source:
        img=source.copy()
    if img.mode not in ('RGBA','LA','PA') and 'transparency' not in img.info:
        raise ValueError('catches.png must be transparent')
    img=img.convert('RGBA')
    width,height=img.width//2,img.height//3
    if width<8 or height<8:
        raise ValueError('catches.png is too small for 2 x 3 cells')
    cells=[]
    for index in range(len(CATCHES)):
        x,y=index%2*width,index//2*height
        tile=img.crop((x,y,x+width,y+height))
        tile.putalpha(tile.getchannel('A').point(lambda a: 255 if a>=115 else 0))
        box=tile.getbbox()
        if not box:
            raise ValueError('Empty catches cell: '+CATCHES[index])
        if min(box[0],box[1],width-box[2],height-box[3])<1:
            raise ValueError('Sprite crosses grid boundary: '+CATCHES[index])
        cells.append(tile.crop(box))
    return cells

@cache
def sprite_source(slug):
    if slug=='mangrove-snapper':
        return snapper()
    if slug in CATCHES:
        return catch_cells(CATCH_SHEET)[CATCHES.index(slug)]
    if slug in MORE:
        return catch_cells(MORE_SHEET)[MORE.index(slug)]
    if slug in BUCKET:
        return catch_cells(BUCKET_SHEET)[BUCKET[slug]]
    sheet,=[i for i,group in enumerate(SHEETS) if slug in group]
    group=SHEETS[sheet]
    index=group.index(slug)
    img=Image.open(Path(__file__).with_name(f'grid{sheet}.jpg')).convert('RGB')
    width,height=img.width//2,img.height//(len(group)//2)
    x,y=index%2*width,index//2*height
    tile=img.crop((x,y,x+width,y+height)).convert('RGBA')
    tile.putdata([(0,0,0,0) if g>max(r,b)+24 else (r,min(g,max(r,b)+3),b,255)
                 for r,g,b,a in tile.get_flattened_data()])
    box=tile.getbbox()
    if not box or min(box[0],box[1],width-box[2],height-box[3])<1:
        raise ValueError('Sprite crosses grid boundary: '+slug)
    return tile.crop(box)

@cache
def snapper():
    img=Image.open(Path(__file__).with_name('snapper.jpg')).convert('RGBA')
    img.putdata([(0,0,0,0) if g>max(r,b)+24 else (r,min(g,max(r,b)+3),b,255)
                 for r,g,b,a in img.get_flattened_data()])
    return img.crop(img.getbbox())

def fish(slug, w, h):
    """One animal, fitted to a transparent w x h image with hard edges."""
    if slug not in ROSTER:
        raise ValueError('Unknown fish: '+str(slug))
    if w < 8 or h < 8:
        raise ValueError('Fish need at least 8 x 8 pixels')
    tile=Image.new('RGBA',(w,h))
    src=sprite_source(slug).copy()
    src.thumbnail((w,h),Image.Resampling.LANCZOS)
    src.putalpha(src.getchannel('A').point(lambda a: 255 if a>=115 else 0))
    if slug=='ray' and src.width<=48:
        # Preserve one pixel of the thin whip at small sprite sizes.
        ImageDraw.Draw(src).line([(0,src.height//2-1),(src.width//4,src.height//2),
                                 (src.width//2,src.height//2)],(104,77,57,255))
    tile.paste(src,((w-src.width)//2,(h-src.height)//2))
    return tile
