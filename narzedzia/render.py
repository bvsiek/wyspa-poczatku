import json,sys,os
from PIL import Image, ImageDraw, ImageFont
M=json.load(open(sys.argv[1])); OUT=sys.argv[2]
C={'~':(36,82,150),'≈':(70,130,190),',':(222,205,150),'.':(110,170,80),':':(170,130,85),'T':(40,100,45),'^':(120,115,110),
   '"':(85,110,70),'f':(150,190,90),'#':(70,60,55),'_':(185,150,105),'D':(120,75,35),'=':(150,105,60),'>':(240,220,40),'<':(240,220,40),
   'o':(150,130,105),'X':(40,35,32),'s':(95,105,95),'g':(240,220,40),'A':(250,250,250),'$':(240,190,40),'+':(140,105,70)}
MON={'rabbit':(255,255,255),'rat':(160,160,160),'deer':(200,150,90),'wolf':(120,120,140),'bear':(110,70,40),'snake':(120,220,80),
     'bug':(200,120,40),'spider':(60,60,60),'cave rat':(130,110,90),'troll':(70,140,90),'rotworm':(210,140,150),'poison spider':(170,240,60),
     'skeleton':(235,235,220),'orc':(90,150,60),'minotaur':(200,50,40)}
W,H=M['szerokosc'],M['wysokosc']; T=5
font=ImageFont.load_default()
imgs=[]
for z in ('7','8'):
    im=Image.new('RGB',(W*T,H*T)); d=ImageDraw.Draw(im)
    for y,row in enumerate(M['pietra'][z]):
        for x,c in enumerate(row): d.rectangle([x*T,y*T,x*T+T-1,y*T+T-1],fill=C.get(c,(255,0,255)))
    for s in M['spawny']:
        if str(s['z'])==z:
            x,y=s['x']*T+2,s['y']*T+2; r=s['promien']*T
            d.ellipse([x-r,y-r,x+r,y+r],outline=MON[s['potwor']],width=1); d.ellipse([x-3,y-3,x+3,y+3],fill=MON[s['potwor']])
    if z=='7':
        for n in M['npc']: d.rectangle([n['x']*T-2,n['y']*T-2,n['x']*T+6,n['y']*T+6],fill=(255,60,200))
    d.rectangle([0,0,170,14],fill=(0,0,0)); d.text((4,2),'Pietro 7 (powierzchnia)' if z=='7' else 'Pietro 8 (podziemia)',fill=(255,255,255),font=font)
    imgs.append(im)
leg=Image.new('RGB',(170,H*T),(25,25,25)); d=ImageDraw.Draw(leg); y=6
d.text((6,y),'Potwory (kolo = spawn):',fill=(255,255,255),font=font); y+=16
for k,v in MON.items(): d.ellipse([8,y+2,16,y+10],fill=v); d.text((22,y),k,fill=(230,230,230),font=font); y+=14
y+=8; d.rectangle([8,y+2,16,y+10],fill=(255,60,200)); d.text((22,y),'NPC',fill=(230,230,230),font=font); y+=14
d.rectangle([8,y+2,16,y+10],fill=(240,220,40)); d.text((22,y),'schody / krata',fill=(230,230,230),font=font); y+=14
d.rectangle([8,y+2,16,y+10],fill=(250,250,250)); d.text((22,y),'oltarz (start)',fill=(230,230,230),font=font)
out=Image.new('RGB',(W*T*2+170+10,H*T),(25,25,25)); out.paste(imgs[0],(0,0)); out.paste(imgs[1],(W*T+5,0)); out.paste(leg,(W*T*2+10,0))
out.save(os.path.join(OUT,'podglad_mapy.png'))
# Tiled export: tileset image + tmj
chars=list(C.keys()); TS=16
ts=Image.new('RGB',(TS*len(chars),TS)); d=ImageDraw.Draw(ts)
for i,c in enumerate(chars): d.rectangle([i*TS,0,i*TS+TS-1,TS-1],fill=C[c])
ts.save(os.path.join(OUT,'tileset_robocze.png'))
gid={c:i+1 for i,c in enumerate(chars)}
layers=[]; lid=1
for z in ('7','8'):
    data=[gid[c] for row in M['pietra'][z] for c in row]
    layers.append({'id':lid,'name':'pietro_'+z,'type':'tilelayer','width':W,'height':H,'x':0,'y':0,'opacity':1,'visible':z=='7','data':data}); lid+=1
    objs=[]
    for i,s in enumerate(M['spawny']):
        if str(s['z'])==z:
            objs.append({'id':1000*int(z)+i,'name':s['potwor'],'type':'spawn','x':s['x']*TS,'y':s['y']*TS,'width':0,'height':0,'point':True,'rotation':0,'visible':True,
                         'properties':[{'name':'promien','type':'int','value':s['promien']},{'name':'ilosc','type':'int','value':s['ilosc']},{'name':'respawn_s','type':'int','value':s['respawn_s']}]})
    if z=='7':
        for i,n in enumerate(M['npc']):
            objs.append({'id':9000+i,'name':n['name'],'type':'npc','x':n['x']*TS,'y':n['y']*TS,'width':0,'height':0,'point':True,'rotation':0,'visible':True,'properties':[{'name':'rola','type':'string','value':n['rola']}]})
    layers.append({'id':lid,'name':'obiekty_'+z,'type':'objectgroup','draworder':'topdown','x':0,'y':0,'opacity':1,'visible':z=='7','objects':objs}); lid+=1
tmj={'type':'map','version':'1.10','tiledversion':'1.10.2','orientation':'orthogonal','renderorder':'right-down','width':W,'height':H,'tilewidth':TS,'tileheight':TS,'infinite':False,
     'nextlayerid':lid,'nextobjectid':20000,'layers':layers,
     'tilesets':[{'firstgid':1,'name':'robocze','image':'tileset_robocze.png','imagewidth':TS*len(chars),'imageheight':TS,'tilewidth':TS,'tileheight':TS,'tilecount':len(chars),'columns':len(chars),'margin':0,'spacing':0,
                  'tiles':[{'id':i,'properties':[{'name':'znak','type':'string','value':c},{'name':'nazwa','type':'string','value':M['legenda'][c]},{'name':'chodliwe','type':'bool','value':c in M['chodliwe']}]} for i,c in enumerate(chars)]}]}
json.dump(tmj,open(os.path.join(OUT,'mapa_tiled.tmj'),'w'),ensure_ascii=False)
print('ok')
