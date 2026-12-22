"""Build Ponce's sprite-only Unity animation tracks for the native companion states."""
from copy import deepcopy
import struct
import zlib
from PIL import Image
from estuary import source

KEY = 'ponce-pelican'
NAME = 'Ponce'
LAYER = 'Ponce'
# Looping clips hold one still pose: the dog's loops (idle 1.1 s, panting 0.4 s, wagging 0.96 s) swapped
# whole pelican poses several times a second and it jittered. One-off actions keep a few slow poses.
POSES = {
    'Idle':(0,),
    'SitPanting':(0,),
    'SitLooking':(0,0,2,2,4,4,4,2,0,0,0),
    'SitBarking':(0,6,0),
    'SitWagging':(0,),
    'Stand to Turn':(2,3,0),
    'Stand Idle':(0,),
    'Walk':(3,2,0,2),
    'Sit-Run':(0,3,7),
    'Run':(7,8,7,6),
    'Run-Jump':(3,7,8,7,8),
    'Jump-Land':(8,7,3,0),
    'LeanWagging':(3,),
    'LeanBarking':(3,6,3),
    'Pet':(0,2,5,1,0),
    'Spin':(0,),
    'SitLookingExcited':(0,2,2,6,7,8,7,6,0,0),
    'LookFront':(0,),
    'LookFront>LookDown':(2,3,4),
    'LookDown':(4,),
    'LookDown>LookBack':(4,3,2,0),
    'LookBack':(0,),
    'Sit>Snowmobile':(3,7,8,7,0),
    'SnowmobileIdle':(0,),
    'Snowmobile>Stand':(0,7,8,7,3,0),
    'Run>Snowmobile':(7,8,7,0),
    'Stand>LieDown':(0,3,5),
    'LieDownIdle':(5,),
    'LieDownWag':(5,),
    'LieDownBlink':(5,),
    'Sit>Sleep':(0,1,3,5),
    'Sleep':(5,),
    'Sleep>Sit':(5,3,1,0)
}

def frame(i,w=30,h=24,offset=0):
    art=source('ponce',i).copy()
    # Keep the feet at the same baseline. Crouches have a lower crown.
    height=round((h-1)*[.94,.94,.91,.83,.63,.74,.92,.91,1][i])
    art.thumbnail((w,height),Image.Resampling.LANCZOS)
    art.putalpha(art.getchannel('A').point(lambda a:255 if a>=100 else 0))
    out=Image.new('RGBA',(w,h))
    out.paste(art,((w-art.width)//2,h-art.height-offset))
    return out

def ptr(obj):
    return {'m_FileID':0,'m_PathID':obj.path_id}

def bits(f):
    return struct.unpack('<I',struct.pack('<f',f))[0]

def track(clip,poses):
    """One discrete SpriteRenderer.sprite binding. Emit Unity streamed key frames."""
    mc=clip['m_MuscleClip']
    data=mc['m_Clip']['data']
    stream=data['m_StreamedClip']
    header=clip['m_MuscleClipSize']-4*len(stream['data'])-8*len(mc['m_ValueArrayDelta'])
    if header!=2528:raise ValueError('Unexpected clip format')
    frames=POSES[clip['m_Name']]
    keys=[]
    for i in range(len(frames)):
        time=mc['m_StopTime']*i/len(frames) if i else -3.4028234663852886e38
        keys.extend([bits(time),1,0,0,0,0,bits(i)])
    keys.extend([bits(float('inf')),0])
    stream.update(data=keys,curveCount=0,discreteCurveCount=1)
    data['m_ConstantClip']['data']=[]
    data['m_DenseClip'].update(m_SampleArray=[],m_CurveCount=0)
    mc['m_ValueArrayDelta']=[dict(m_Start=0.,m_Stop=float(len(frames)-1))]
    clip['m_MuscleClipSize']=header+len(keys)*4+8
    clip['m_Events']=[]
    binding=dict(path=zlib.crc32(LAYER.encode()),attribute=0,script={'m_FileID':0,'m_PathID':0},
                 typeID=212,customType=23,isPPtrCurve=1,isIntCurve=0,isSerializeReferenceCurve=0)
    clip['m_ClipBindingConstant']=dict(genericBindings=[binding],pptrCurveMapping=[poses[i] for i in frames])

def add_ponce(objects,new,base):
    def obj(p):return objects[p['m_PathID']]
    def tree(p):return obj(p).read_typetree()
    def add(p,t):
        n=new(obj(p));n.save_typetree(t);return ptr(n)
    src,definition=base
    entry=deepcopy(definition)
    def sprite(label,img,pivot):
        s=tree(definition['icon'])
        w,h=img.size
        s['m_Name']='Ponce-'+label
        rd=s['m_RD']
        tex=tree(rd['texture'])
        tex.update(m_Name=s['m_Name'],m_Width=w,m_Height=h,m_CompleteImageSize=w*h*4,m_TextureFormat=4,m_MipCount=1)
        tex['m_StreamData'].update(offset=0,size=0,path='')
        tex['image data']=img.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
        rd['texture']=add(rd['texture'],tex)
        s['m_Rect'].update(width=w,height=h)
        rd['textureRect'].update(width=w,height=h)
        s['m_Pivot'].update(x=.5,y=pivot/h)
        rd['uvTransform'].update(x=1,y=w/2,z=1,w=pivot)
        verts=rd['m_VertexData']
        if verts['m_VertexCount']!=4:raise ValueError('Expected sprite quad')
        verts['m_DataSize']=struct.pack('<12f',-w/2,h-pivot,0,w/2,h-pivot,0,-w/2,-pivot,0,w/2,-pivot,0)+bytes(32)
        s['m_RenderDataKey']=({f'data[{i}]':zlib.crc32((label+str(i)).encode()) for i in range(4)},21300000)
        return add(definition['icon'],s)
    poses=[sprite('pose'+str(i),frame(i),16) for i in range(9)]
    entry['icon']=sprite('icon',frame(0,16,16),8)
    cabin={i:sprite('cabin'+str(i),frame(i,85,46),23) for i in (0,1,2,3)}
    entry['cabinSprites']=[cabin[i] for i in (0,0,1,0,2,3,2,0)]
    entry.update(id=KEY,m_Name=KEY,order=20,bundles={'list':['main']},altIds=[],altName='',keys=[],layerName=LAYER,audioBreed='',pantingChance=0.,pantCount=0,cabinFps=5.)
    entry['viewedJournalFlag']['key']=KEY+'-viewed'
    entry['displayName']['m_TableEntryReference'].update(m_Key=KEY,m_KeyId=0)
    anim=tree(entry['animator'])
    ctrl=tree(anim['m_Controller'])
    ctrl['m_Name']=NAME
    # Keep the game's state and transition interface, with freshly authored sprite tracks.
    tracks=[]
    for p in ctrl['m_AnimationClips']:
        c=tree(p)
        track(c,poses)
        tracks.append(add(p,c))
    ctrl['m_AnimationClips']=tracks
    anim['m_Controller']=add(anim['m_Controller'],ctrl)
    go=tree(anim['m_GameObject'])
    root=tree(go['m_Component'][0]['component'])
    child=next(tree(p) for p in root['m_Children'] if tree(tree(p)['m_GameObject'])['m_Name']==definition['layerName'])
    bird=tree(child['m_GameObject'])
    renderer=tree(bird['m_Component'][1]['component'])
    parts=[go,root,anim,bird,child,renderer]
    old=[anim['m_GameObject'],go['m_Component'][0]['component'],entry['animator'],child['m_GameObject'],bird['m_Component'][0]['component'],bird['m_Component'][1]['component']]
    built=[new(obj(p)) for p in old]
    g,r,a,b,t,v=map(ptr,built)
    go.update(m_Name=NAME,m_Component=[dict(component=r),dict(component=a)])
    root.update(m_GameObject=g,m_Children=[t])
    anim['m_GameObject']=g
    bird.update(m_Name=LAYER,m_IsActive=True,m_Component=[dict(component=t),dict(component=v)])
    child.update(m_GameObject=b,m_Father=r)
    renderer.update(m_GameObject=b,m_Sprite=poses[0],m_Size=dict(x=30.,y=24.))
    for o,part in zip(built,parts):o.save_typetree(part)
    entry['animator']=a
    result=new(src)
    result.save_typetree(entry)
    return ptr(result)
