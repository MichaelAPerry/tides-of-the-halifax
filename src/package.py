"""Build from an isolated Windows Python 3.12 venv with requirements-build.txt."""
from pathlib import Path
import subprocess,sys
from PIL import Image, ImageDraw
from importlib import metadata

EXCLUDED_MODULES=('fmod_toolkit','pyfmodex')
SKIP_NOTICES={'pip','setuptools','pyinstaller','pyinstaller_hooks_contrib',*EXCLUDED_MODULES}

def icon():
    im=Image.new('RGBA',(64,64))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((1,1,62,62),radius=14,fill='#132e3b')
    d.ellipse((9,10,55,56),fill='#f3a664')
    d.polygon([(20,53),(26,22),(38,22),(44,53)],fill='#9c382a')
    d.polygon([(21,51),(26,22),(31,22),(30,51)],fill='#e56543')
    d.rectangle((22,19,42,23),'#132333')
    d.rectangle((26,11,38,18),'#132333')
    d.rectangle((29,12,35,18),'#ffe19c')
    d.polygon([(23,10),(32,4),(41,10)],fill='#132333')
    for y in (28,37,46):d.rectangle((31,y,33,y+4),fill='#172d38')
    for x,y in [(8,47),(18,51),(32,50),(43,47)]:
        d.rectangle((x,y,x+12,55),'#132e3b')
        d.line((x,y,x+10,y),fill='#84d5cc',width=2)
    im.save('tides.ico',sizes=[(16,16),(24,24),(32,32),(48,48),(64,64)])

def sidebar():
    """The installer's side picture: the lighthouse from the title art."""
    Image.open('tides.jpg').convert('RGB').crop((905,40,1224,650)).resize((164,314),Image.Resampling.LANCZOS).save('setup.bmp')

def notices():
    parts=['Third-party notices for Tides of the Halifax']
    for dist in metadata.distributions():
        if dist.name.lower().replace('-','_') in SKIP_NOTICES:continue
        parts.append(f'{dist.name} {dist.version}')
        for p in dist.files or []:
            if p.name.lower().startswith(('license','copying','notice')) and p.suffix not in ('.py','.pyc'):
                parts.append(p.locate().read_text(encoding='utf8',errors='replace'))
    parts.append((Path(sys.base_prefix)/'LICENSE.txt').read_text(encoding='utf8'))
    Path('ThirdParty.txt').write_text('\n\n'.join(parts),encoding='utf8')

if __name__=='__main__':
    icon()
    sidebar()
    notices()
    args=[sys.executable,'-m','PyInstaller','--onefile','--windowed','--noupx','--name','Tides','--icon','tides.ico','--collect-data','UnityPy']
    for module in EXCLUDED_MODULES:
        args.extend(['--exclude-module',module])
    for filename in ['tides.jpg','tides.ico','grid0.jpg','grid1.jpg','snapper.jpg','clouds.jpg','baits.png','dolphins.png','flight.png','lagoon.png','tide.png','jetty.png','wild.png','catches2.png','catches3.png','cycles.png','traffic.png','bridge.png','place-tower.png','place-shore1.png','place-shore2.png','place-marina.png','place-marsh1.png','place-marsh2.png','place-jetty1.png','place-jetty2.png','place-bar.png','place-pier.png','place-condo.png','gator.png','halifax-map.png','halifax-map-portrait.png','catches.png','props1.png','props2.png','ponce.jpg','marsh.jpg','waders.jpg','hammock.jpg','ThirdParty.txt']:
        args.extend(['--add-data',filename+';.'])
    subprocess.run([*args,'tides.py'],check=True)
