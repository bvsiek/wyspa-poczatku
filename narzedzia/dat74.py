import struct
def parse(path):
    b=open(path,'rb').read(); p=0
    def u8():
        nonlocal p; v=b[p]; p+=1; return v
    def u16():
        nonlocal p; v=struct.unpack_from('<H',b,p)[0]; p+=2; return v
    sig=struct.unpack_from('<I',b,0)[0]; p=4
    ic,oc,ec,dc=u16(),u16(),u16(),u16()
    objs={}
    total=ic+oc+ec+dc
    for i in range(100,total+1):
        flags={}
        while True:
            f=u8()
            if f==0xFF: break
            # 7.4 flags with payload: 0 ground(speed u16), 16 light(u16,u16), 20 displacement? 
            if f==0: flags['ground']=u16()
            elif f==16: flags['light']=(u16(),u16())
            elif f==19: flags['elevation']=u16()
            elif f==22: flags['minimap']=u16()
            elif f in (7,8): flags[f]=u16()
            elif f==21: flags['light2']=(u16(),u16())
            elif f in (29,32,34): flags[f]=u16()
            else: flags[f]=True
        w=u8(); h=u8()
        if w>1 or h>1: u8()
        layers=u8(); px=u8(); py=u8(); an=u8()
        n=w*h*layers*px*py*an
        start=p
        spr=list(struct.unpack_from('<%dH'%n,b,p)); p+=2*n
        kind='item' if i<=ic else 'outfit' if i<=ic+oc else 'effect' if i<=ic+oc+ec else 'missile'
        objs[i]=dict(kind=kind,flags=flags,w=w,h=h,layers=layers,px=px,py=py,anim=an,sprites=spr,spr_offset=start)
    return dict(sig=sig,counts=(ic,oc,ec,dc),objs=objs,raw=b)
if __name__=='__main__':
    import sys; d=parse(sys.argv[1]); print(hex(d['sig']),d['counts'],len(d['objs']))
    allspr=set(s for o in d['objs'].values() for s in o['sprites']); print('sprites used',len(allspr),max(allspr))
