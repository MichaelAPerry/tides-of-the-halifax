"""Key and separate downloaded ElevenLabs sheets. No synthetic sprite fallback."""
from PIL import Image, ImageFilter
from pathlib import Path


def cut(path, cols, rows):
    img=Image.open(path).convert("RGBA")
    mask=Image.new("L",img.size)
    mask.putdata([0 if min(r,b)>g+49 and r>118 and b>114 else a
                  for r,g,b,a in img.get_flattened_data()])
    img.putalpha(mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)))
    def edges(im,n):
        w=im.width
        hist=[sum(im.crop((x,0,x+1,im.height)).get_flattened_data()) for x in range(w)]
        return [0]+[min(range(round(w*(i-.34)/n),round(w*(i+.34)/n)),
                   key=lambda x:(hist[x],abs(x-i*w/n))) for i in range(1,n)]+[w]
    ys=edges(img.getchannel("A").transpose(Image.Transpose.TRANSPOSE),rows)
    for a,b in zip(ys,ys[1:]):
        row=img.crop((0,a,img.width,b))
        xs=edges(row.getchannel('A'),cols)
        for x,u in zip(xs,xs[1:]):
            tile=row.crop((x,0,u,row.height))
            if not tile.getbbox():raise ValueError("blank sprite")
            tile=tile.crop(tile.getbbox())
            tile.putdata([(min(r,g+28),g,min(b,g+28),a) if min(r,b)>g+26 else (r,g,b,a)
                          for r,g,b,a in tile.get_flattened_data()])
            yield tile


def fine(path, cols, rows, straw=(4,5)):
    """For thin stalks and spray: an even grid, keyed pixel by pixel, with the backdrop's tint taken out.
    straw: cells of dry grass, whose thin edges would otherwise stay pink."""
    img=Image.open(path).convert("RGB")
    w,h=img.width//cols,img.height//rows
    for n in range(cols*rows):
        x,y=n%cols*w,n//cols*h
        tile=img.crop((x,y,x+w,y+h)).convert("RGBA")
        out=[]
        for r,g,b,_ in tile.get_flattened_data():
            spill=min(r,b)-g
            if spill>95:
                out.append((0,0,0,0))
            else:
                spill=max(0,spill-4)
                r,b=r-spill,b-spill
                if n in straw and r>g:
                    g=max(g,round(r*.84))
                    b=min(b,round(r*.62))
                out.append((r,g,b,255))
        tile.putdata(out)
        yield tile.crop(tile.getbbox())


def pack(pics,cols,rows,dest):
    assert len(pics)==cols*rows
    w=max(p.width for p in pics)+8
    h=max(p.height for p in pics)+8
    out=Image.new('RGBA',(w*cols,h*rows))
    for i,p in enumerate(pics):
        out.paste(p,(i%cols*w+(w-p.width)//2,i//cols*h+(h-p.height)//2))
    out.save(dest)


if __name__=="__main__":
    import sys
    key=fine if "--fine" in sys.argv else cut
    sys.argv=[a for a in sys.argv if a!="--fine"]
    src,name=sys.argv[1:3]
    cols,rows=(2,3) if name=="catches" else (4,4)
    pics=list(key(src,cols,rows))
    for i in sys.argv[3:]:
        pics[int(i)]=pics[int(i)].transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    pack(pics,cols,rows,Path(name+'.png'))
