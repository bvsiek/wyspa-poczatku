import numpy as np, json, random, sys, os
from collections import deque
OUT=sys.argv[1]; rng=np.random.default_rng(74); random.seed(74)
W,H=160,140
# tile legend
L={'~':'woda','≈':'płycizna',',':'piasek','.':'trawa',':':'droga','T':'drzewo','^':'skała','"':'bagno','f':'krzak/kwiaty',
   '#':'ściana','_':'podłoga','D':'drzwi','=':'pomost/most','>':'schody w dół','<':'schody w górę','o':'podłoga jaskini',
   'X':'skała (jaskinia)','s':'kanał','g':'krata kanału (w dół)','A':'ołtarz/świątynia','$':'depozyt','+':'płot'}
WALK=set(',.:"f_D=><osgA$≈')
def noise(scale, seed):
    r=np.random.default_rng(seed); gh,gw=H//scale+2,W//scale+2; g=r.random((gh,gw))
    ys=np.arange(H)/scale; xs=np.arange(W)/scale; y0=ys.astype(int); x0=xs.astype(int); fy=(ys-y0)[:,None]; fx=(xs-x0)[None,:]
    fy=fy*fy*(3-2*fy); fx=fx*fx*(3-2*fx)
    a=g[y0][:,x0]; b=g[y0][:,x0+1]; c=g[y0+1][:,x0]; d=g[y0+1][:,x0+1]
    return a*(1-fx)*(1-fy)+b*fx*(1-fy)+c*(1-fx)*fy+d*fx*fy
n=noise(16,1)*0.6+noise(7,2)*0.4
yy,xx=np.mgrid[0:H,0:W]; cx,cy=W/2,H/2
dist=np.sqrt(((xx-cx)/(W*0.42))**2+((yy-cy)/(H*0.42))**2)
land=(dist+ (n-0.5)*0.55)<1.0
S=np.full((H,W),'~',dtype='<U1')
S[land]='.'
# shallow + sand
from scipy.ndimage import binary_dilation, binary_erosion, label
lab,_=label(land); big=np.argmax(np.bincount(lab.ravel())[1:])+1; land=lab==big
S[:]='~'; S[land]='.'
coast=land & ~binary_erosion(land,iterations=2); S[coast]=','
S[binary_dilation(land,iterations=1)&~land]='≈'
inner=binary_erosion(land,iterations=3)
nf=noise(9,3)*0.7+noise(4,6)*0.3; nm=noise(10,4)*0.7+noise(4,7)*0.3; ns=noise(8,5)*0.7+noise(3,8)*0.3
# regions
north=yy<cy-18; east=xx>cx+22; south=yy>cy+22; west=xx<cx-24
forest=inner&((north&(nf>0.42))|(west&(nf>0.55))|(nf>0.72)); S[forest]='T'
mount=inner&east&(nm>0.45); S[mount]='^'
swamp=inner&south&(ns>0.5)&~mount; S[swamp]='"'
S[inner&south&(ns>0.78)]='≈'
fl=inner&(S=='.')&(rng.random((H,W))<0.04); S[fl]='f'
# village
VX,VY=int(cx)-14,int(cy)-11; VW,VH=30,22
S[VY-2:VY+VH+2,VX-2:VX+VW+2]='.'
S[VY-2:VY+VH+2,VX-2]='+';S[VY-2:VY+VH+2,VX+VW+1]='+';S[VY-2,VX-2:VX+VW+2]='+';S[VY+VH+1,VX-2:VX+VW+2]='+'
npcs=[]
def building(x,y,w,h,door,name,role,inside=None):
    S[y:y+h,x:x+w]='#'; S[y+1:y+h-1,x+1:x+w-1]='_'
    dx,dy=door; S[dy,dx]='D'
    if inside: S[inside[1],inside[0]]=inside[2]
    npcs.append({'name':name,'rola':role,'x':x+w//2,'y':y+h//2,'z':7})
mx,my=VX+VW//2,VY+VH//2
S[my,VX-2:VX+VW+2]=':'; S[VY-2:VY+VH+2,mx]=':'
S[my-2:my+3,mx-3:mx+4]=':'  # plac
building(VX+1,VY+1,9,7,(VX+5,VY+7),'Kapłanka Wiesława','świątynia — leczenie, punkt odrodzenia',(VX+5,VY+3,'A'))
building(VX+20,VY+1,9,7,(VX+24,VY+7),'Kowal Bogdan','sklep z bronią',None)
building(VX+1,VY+14,9,7,(VX+5,VY+14),'Zielarka Jagna','żywność, narzędzia',None)
building(VX+20,VY+14,9,7,(VX+24,VY+14),'Zbrojmistrzyni Hela','zbroje i tarcze',None)
building(mx-3,VY+14,7,5,(mx,VY+14),'Skryba Lech','depozyt i bank',(mx,VY+16,'$'))
grate=(mx+4,my+2); S[grate[1],grate[0]]='g'
temple=(VX+5,VY+4)
# roads to landmarks (simple L-paths, tunnelling through trees, bridging water)
def road(a,b):
    x,y=a
    while (x,y)!=b:
        if x!=b[0] and (y==b[1] or random.random()<0.5): x+=1 if b[0]>x else -1
        elif y!=b[1]: y+=1 if b[1]>y else -1
        c=S[y,x]
        if c in '~≈': S[y,x]='='
        elif c not in 'DgA$_#<>': S[y,x]=':'
def find(mask_fn, near, tries=4000):
    best=None
    for _ in range(tries):
        x=int(rng.integers(5,W-5)); y=int(rng.integers(5,H-5))
        if mask_fn(x,y):
            d=abs(x-near[0])+abs(y-near[1])
            if best is None or d<best[0]: best=(d,x,y)
    return best[1],best[2]
landat=lambda x,y: land[y,x] and inner[y,x]
P={}
P['las']=find(lambda x,y: forest[y,x], (int(cx),18))
P['jaskinia_trolli']=find(lambda x,y: mount[y,x], (W-30,int(cy)))
P['bagno']=find(lambda x,y: swamp[y,x], (int(cx),H-22))
P['krypta']=find(lambda x,y: landat(x,y) and west[y,x], (22,int(cy)+10))
P['nora_szczurow']=find(lambda x,y: landat(x,y), (int(cx)+30,int(cy)-35))
P['wyjscie_minotaury']=find(lambda x,y: landat(x,y) and north[y,x] and west[y,x], (30,25))
# dock on east coast
dy=int(cy)+4; dx=W-1
while not land[dy,dx]: dx-=1
P['przystan']=(dx,dy)
for k in ['las','jaskinia_trolli','bagno','krypta','nora_szczurow','wyjscie_minotaury']:
    road((mx,my),P[k])
road((mx,my),(dx,dy))
for i in range(1,7): S[dy,dx+i]='='
npcs.append({'name':'Kapitan Zbyszek','rola':'statek na kontynent (od poziomu 8)','x':dx+6,'y':dy,'z':7})
# ---------------- underground z=8
U=np.full((H,W),'X',dtype='<U1')
def carve(start, steps, width=1, seed=0):
    r=random.Random(seed); x,y=start; cells=[]
    for _ in range(steps):
        for oy in range(-width,width+1):
            for ox in range(-width,width+1):
                if 2<=x+ox<W-2 and 2<=y+oy<H-2: U[y+oy,x+ox]='o'; cells.append((x+ox,y+oy))
        dx_,dy_=r.choice([(1,0),(-1,0),(0,1),(0,-1)]); x=min(W-4,max(3,x+dx_)); y=min(H-4,max(3,y+dy_))
    return cells
caves={}
caves['jaskinia_trolli']=carve(P['jaskinia_trolli'],700,1,11)
caves['krypta']=carve(P['krypta'],500,1,12)
caves['nora_szczurow']=carve(P['nora_szczurow'],450,1,13)
caves['bagno']=carve(P['bagno'],350,1,14)
# minotaur deep cave: long tunnel from its entrance
caves['wyjscie_minotaury']=carve(P['wyjscie_minotaury'],900,1,15)
# sewers under village
sew=[]
for y in range(VY,VY+VH,6):
    for x in range(VX-4,VX+VW+4): U[y,x]='s'; sew.append((x,y))
for x in range(VX,VX+VW+1,8):
    for y in range(VY,VY+VH): U[y,x]='s'; sew.append((x,y))
# connect grate to sewer grid
gx,gy=grate
for y in range(min(gy,VY),max(gy,VY)+1): U[y,gx]='s'
for x in range(min(gx,VX),max(gx,VX)+1): U[gy,x]='s'
caves['kanaly']=sew
for k in ['jaskinia_trolli','krypta','nora_szczurow','bagno','wyjscie_minotaury']:
    x,y=P[k]; S[y,x]='>'; U[y,x]='<'
U[gy,gx]='<'
# connectivity check from start on z7 with stairs linking z8
seen=set(); q=deque([(temple[0],temple[1]+1,7)])
while q:
    x,y,z=q.popleft()
    if (x,y,z) in seen: continue
    G=S if z==7 else U
    if not(0<=x<W and 0<=y<H) or G[y,x] not in WALK: continue
    seen.add((x,y,z))
    if G[y,x] in '>g': q.append((x,y,8))
    if G[y,x]=='<': q.append((x,y,7))
    for ddx,ddy in ((1,0),(-1,0),(0,1),(0,-1)): q.append((x+ddx,y+ddy,z))
# --------------- spawns
SP=[]
def spawn(monster, cells_or_mask, count, radius=3, respawn=60, z=7, n_groups=1, seed=0):
    r=random.Random(seed)
    cells=cells_or_mask
    walk=[(x,y) for x,y in cells if (x,y,z) in seen]
    for _ in range(n_groups):
        x,y=r.choice(walk)
        SP.append({'potwor':monster,'x':x,'y':y,'z':z,'promien':radius,'ilosc':count,'respawn_s':respawn})
def mask_cells(m):
    ys,xs=np.nonzero(m); return list(zip(xs.tolist(),ys.tolist()))
open_land=land&(np.isin(S,list('.f')))
nearv=(abs(xx-mx)<30)&(abs(yy-my)<26)&~((abs(xx-mx)<VW//2+4)&(abs(yy-my)<VH//2+4))
spawn('rabbit',mask_cells(open_land&nearv),2,4,60,7,4,1)
spawn('rat',mask_cells(open_land&nearv),1,3,60,7,3,2)
spawn('deer',mask_cells(binary_dilation(forest,iterations=2)&open_land),2,5,90,7,4,3)
spawn('wolf',mask_cells(binary_dilation(forest,iterations=2)&open_land&north),2,4,90,7,4,4)
spawn('bear',mask_cells(binary_dilation(forest,iterations=2)&open_land&west),1,3,180,7,2,5)
spawn('snake',mask_cells(swamp|(binary_dilation(swamp,iterations=2)&open_land)),2,4,90,7,4,6)
spawn('bug',mask_cells(open_land&east),2,4,90,7,3,7)
spawn('spider',mask_cells(binary_dilation(forest,iterations=1)&open_land),1,3,60,7,3,8)
spawn('rat',caves['kanaly'],2,3,45,8,5,9)
spawn('cave rat',caves['kanaly'],1,3,60,8,3,10)
spawn('troll',caves['jaskinia_trolli'],2,4,90,8,6,11)
spawn('cave rat',caves['nora_szczurow'],2,4,60,8,4,12)
spawn('rotworm',caves['nora_szczurow'],1,3,120,8,3,13)
spawn('poison spider',caves['bagno'],2,3,90,8,3,14)
spawn('snake',caves['bagno'],1,3,90,8,2,15)
spawn('skeleton',caves['krypta'],2,3,120,8,4,16)
spawn('orc',caves['wyjscie_minotaury'][:300],2,4,120,8,3,17)
spawn('rotworm',caves['wyjscie_minotaury'][300:600],2,4,120,8,3,18)
spawn('minotaur',caves['wyjscie_minotaury'][600:],1,3,300,8,3,19)
mapa={'nazwa':'Wyspa Początku (autorska, inspirowana Rookgaardem)','szerokosc':W,'wysokosc':H,
      'legenda':L,'chodliwe':sorted(WALK),
      'pietra':{'7':[''.join(r) for r in S],'8':[''.join(r) for r in U]},
      'start_gracza':{'x':temple[0],'y':temple[1]+1,'z':7},
      'miejsca':{k:{'x':v[0],'y':v[1]} for k,v in P.items()} | {'krata_kanalu':{'x':gx,'y':gy}},
      'npc':npcs,'spawny':SP}
json.dump(mapa,open(os.path.join(OUT,'mapa.json'),'w'),ensure_ascii=False,indent=1)
bad=[s for s in SP if (s['x'],s['y'],s['z']) not in seen]
unreached=[k for k,v in P.items() if (v[0],v[1],7) not in seen]
print('spawns',len(SP),'unreachable spawns',len(bad),'unreached places',unreached,'npcs',len(npcs))
