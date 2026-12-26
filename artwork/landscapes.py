"""Render Kairo Browser's six original landscapes with Pillow and NumPy."""
from pathlib import Path
import random
import numpy as np
from PIL import Image, ImageDraw, ImageColor

ROOT = Path(__file__).resolve().parents[1]
W, H = 3840, 2160
X = np.arange(W, dtype='f')
Y = np.arange(H, dtype='f')[:, None]
# Sky stops, successive ridgelines, celestial position and light
SCENES = {
    'midnight': ('080b26 29295e 7556ae f8a9ae', '84518e 533b83 302461 19153e 0c0c24', 2900, 705, 'ffe5dc'),
    'sakura': ('341c42 884268 e5819d ffe2bf', 'c76a85 9c486d 753857 452340 25152d', 2690, 775, 'ffefcc'),
    'aurora': ('041127 073048 146161 8affe2', '238080 135563 0a3844 062231 03131f', 760, 720, '6affe4'),
    'eclipse': ('100613 370b25 a1082b ff5731', 'a01c31 750f2a 480e23 29091b 100914', 945, 765, 'ff4927'),
    'frost': ('0a1b40 28528a 70b6df e1f9ff', '72a5cf 4877a8 2a5081 193258 0b1932', 2890, 705, 'fff9df'),
    'sunset': ('260f43 912566 f55464 ffad44', 'ce4656 9c3057 61234a 391938 1f102c', 2820, 1260, 'ffdc7c'),
}


def rgb(code):
    return ImageColor.getrgb('#' + code)


def rough(rng, scale):
    return sum(np.interp(X, np.linspace(0, W, n), rng.uniform(-scale, scale, n)) * (15/n)**.72
               for n in (15, 33, 75, 170, 400, 980, 2200))


def render(name, spec):
    sky, layers, cx, cy, light = spec
    r = random.Random(name)
    rng = np.random.default_rng(r.getrandbits(32))
    colors = list(map(rgb, layers.split()))
    stops = list(zip(*map(rgb, sky.split())))
    dist = np.hypot(X-cx, Y-cy)
    glow = np.exp(-dist / 480) * .72
    if name == 'eclipse':
        glow += 1.45 * np.exp(-abs(dist-237) / 46)
    if name == 'aurora':
        for i in range(2):
            edge = 530 + 250*i + 245*np.sin(X/610 + i) + 57*np.sin(X/176+i) + rough(rng, 13)
            a = edge-Y
            glow += np.exp(-np.maximum(a, -a*5)/260) * (.6+.34*np.cos(X/540+i)) * (1+rough(rng, .06)+rng.uniform(-.08,.08,W))
    grain = rng.normal(0, 1.05, dist.shape).astype('f')
    pixels = np.empty((H, W, 3), dtype='uint8')
    for j, channel in enumerate(stops):
        base = np.interp(Y, [0, 690, 1190, 1540], channel)
        pixels[:,:,j] = np.clip(base + (rgb(light)[j]-base)*glow + grain, 0, 255)
    im = Image.fromarray(pixels)
    d = ImageDraw.Draw(im, 'RGBA')
    if name in ('aurora','midnight','eclipse','frost'):
        for _ in range(1650):
            x, y = r.randrange(W), r.randrange(1230)
            size = r.choice([1,1,1,2,3])
            d.ellipse((x-size,y-size,x+size,y+size), (240,250,255,r.randrange(45,208)))
            if r.random() < .017:
                d.line((x-7,y,x+7,y), (255,255,255,145), 2)
                d.line((x,y-11,x,y+11), (255,255,255,180), 2)
    if name != 'aurora':
        radius = {'eclipse':238, 'sunset':230, 'frost':106}.get(name, 164)
        d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius), rgb(light) if name!='eclipse' else '#170917', outline='#ffdaac', width=5)
    if name == 'midnight':
        for x,y in [(480,670),(980,390),(740,510)]:
            for j in range(240):
                d.line((x+j,y-j*.53,x+j+1,y-(j+1)*.53),(220,238,255,230-j*230//240),3)
    if name in ('sakura','sunset','frost'):
        for _ in range(46):
            x,y = r.randrange(W),r.randrange(785,1340)
            d.ellipse((x-250,y,x+r.randrange(80,720),y+r.randrange(3,23)),(255,225,204,36))
    water = name in ('aurora','sunset')
    for k, col in enumerate(colors):
        heights = [1210,1090,1330,1520,1640,1480,1160,1240,1040]
        if k%2:
            heights.reverse()
        ridge = np.interp(X,np.linspace(0,W,9),heights) + 144*k + rough(rng, 108)
        if water:
            ridge = 1350 + 93*k + rough(rng, 95) - 300*(abs(X-1920)/1920)**2
            if name == 'sunset':
                ridge += np.clip((X-1390)*2.3, -100, 620) + 120*np.sin(X/600)
        if k==1 and name in ('sakura','frost','aurora'):
            for x,y,w in ([(2890,1010,800)] if name=='sakura' else [(450,755,605),(1050,1020,495),(3330,840,700)]):
                d.polygon([(x-w,1540),(x-68,y),(x+48,y-8),(x+w,1540),(x+2*w,H),(x-2*w,H)],col)
                d.polygon([(x+48,y-8),(x+w,1540),(x+2*w,H),(x-365,H)],colors[2])
                d.polygon([(x-68,y),(x+48,y-8),(x+w*.32,y+(1540-y)*.3),(x+65,y+106),(x+82,y+194),(x-10,y+95),(x-w*.3,y+245),(x-118,y+135),(x-w*.45,y+(1540-y)*.42)],(255,244,244,174))
        if water and k==3:
            mirror = np.asarray(im)[1499:839:-1].copy()
            for row in range(len(mirror)):
                mirror[row] = np.roll(mirror[row],r.randrange(-36,37),axis=0)
            im.paste(Image.fromarray(mirror),(0,1500))
            d.rectangle((0,1500,W,H),(12,10,39,99))
            for _ in range(2150):
                x,y = r.randrange(W),r.randrange(1500,H)
                d.line((x,y,x+r.randrange(4,125),y),(*rgb(light),r.randrange(70,195) if abs(cx-x)<175 else r.randrange(8,45)),r.randrange(1,5))
        if water and k>=3:
            ridge = 1540+225*(k-3)+880*np.sin(np.pi*X/W)+rough(rng,48)
        d.polygon([(0,H),*enumerate(ridge.astype(int).tolist()),(W,H)],col)
        if k>=3 and name not in ('sakura','eclipse','sunset'):
            for x in range(0,W,9):
                y = ridge[x]+10
                height = r.uniform(22,145)*(k-2)*abs(x-1920)/1920
                for f in (.5,.75,1):
                    w = height*f*.17
                    d.polygon([(x-w,y-height*(1-f)),(x,y-height*(1.24-f*.54)),(x+w,y-height*(1-f))],col)
    if name=='sakura':
        def branch(x,y,length,angle,width):
            u,v = x+np.cos(angle)*length,y+np.sin(angle)*length
            d.line((x,y,u,v),colors[-1],width)
            if width>5:
                for turn in (-.44,.25):
                    branch(u,v,length*r.uniform(.63,.83),angle+turn+r.uniform(-.21,.21),int(width*.66))
            else:
                for _ in range(46):
                    a,b = r.gauss(u,43),r.gauss(v,28)
                    d.ellipse((a,b,a+21,b+17),r.choice(['#ed779a','#ffbbbc','#ffdaCE','#b64269']))
        branch(-110,795,439,-.49,62)
        for _ in range(120):
            x,y = r.randrange(W),r.randrange(H)
            d.polygon([(x,y),(x+9,y-13),(x+28,y-17),(x+18,y-3)],(255,184,198,190))
    if name=='sunset':
        for _ in range(11):
            x,y = r.randrange(2820,3470),r.randrange(840,1100)
            d.line((x-29,y-9,x-8,y-6,x,y,x+17,y-14,x+32,y-18),colors[3],4)
    im.save(ROOT/'home'/f'{name}.webp', quality=89, method=5)
    return im.resize((640,360),Image.Resampling.LANCZOS)


if __name__ == '__main__':
    sheet = Image.new('RGB',(1280,1080))
    for index, (name,spec) in enumerate(SCENES.items()):
        sheet.paste(render(name,spec),(640*(index%2),360*(index//2)))
    sheet.save(ROOT/'.firefox'/'wallpapers.jpg',quality=94)
