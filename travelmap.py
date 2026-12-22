"""The Halifax River on the game's own travel map.

halifax-map.png and halifax-map-portrait.png hold only the changed pixels: the lower river, the barrier island,
Ponce Inlet and Spruce Creek, generated with ElevenLabs and fitted to the map's pixel size and colours. They are
laid over the player's own map texture. Portrait (x, y) = (390 - y, x - 80).
"""
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
PATCHES = {"map-bg": "halifax-map.png", "map-bg-portrait": "halifax-map-portrait.png"}


def decode(obj):
    """The stock BC7 map texture as an upright RGBA image."""
    import texture2ddecoder
    from UnityPy.helpers import ResourceReader
    tex = obj.read()
    data = bytes(tex.image_data)
    if tex.m_TextureFormat == 4:
        img = Image.frombytes("RGBA", (tex.m_Width, tex.m_Height), data)
    else:
        if tex.m_TextureFormat != 25:
            raise ValueError("Unexpected map texture format")
        if not data:
            sd = tex.m_StreamData
            data = bytes(ResourceReader.get_resource_data(sd.path, obj.assets_file, sd.offset, sd.size))
        raw = texture2ddecoder.decode_bc7(data, tex.m_Width, tex.m_Height)
        img = Image.frombytes("RGBA", (tex.m_Width, tex.m_Height), raw, "raw", "BGRA")
    return img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def paint(name, stock):
    patch = Image.open(HERE / PATCHES[name]).convert("RGBA")
    if patch.size != stock.size:
        raise ValueError("Travel map size changed")
    out = stock.convert("RGBA")
    out.alpha_composite(patch)
    return out


def store(obj, tree, img):
    """Write an upright picture into a texture as plain RGBA32."""
    tree["m_TextureFormat"], tree["m_MipCount"] = 4, 1
    tree["image data"] = img.convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes()
    tree["m_CompleteImageSize"] = len(tree["image data"])
    tree["m_StreamData"].update(offset=0, size=0, path="")
    obj.save_typetree(tree)


def core(raw):
    """core_assets_all.bundle with the Halifax on both travel maps and in Rusty's shop."""
    import UnityPy
    env = UnityPy.load(raw)
    found = {}
    for o in env.objects:
        if o.type.name == "Texture2D":
            tt = o.read_typetree()
            if tt["m_Name"] in PATCHES:
                if tt["m_Name"] in found:
                    raise ValueError("Duplicate map texture")
                found[tt["m_Name"]] = (o, tt)
    if set(found) != set(PATCHES):
        raise ValueError("Travel map not found")
    for name, (o, tt) in found.items():
        store(o, tt, paint(name, decode(o)))
    from progress import shop
    shop(env)
    return env.file.save(packer="lz4")
