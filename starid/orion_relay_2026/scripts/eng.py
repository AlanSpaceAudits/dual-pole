# English pages: the paper of the scan with its print removed, and the translation set line for line in the same places
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FR="fonts/IMFeENrm28P.ttf"; FI="fonts/IMFeENit28P.ttf"; FB="/usr/share/fonts/TTF/DejaVuSerif.ttf"
def paper(f,boxes):
    a=cv2.imread(f); out=a.copy()
    for x0,y0,x1,y1 in boxes:
        r=a[y0:y1,x0:x1]; s=cv2.GaussianBlur(cv2.resize(cv2.morphologyEx(cv2.resize(r,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA),cv2.MORPH_CLOSE,np.ones((25,25),np.uint8)),(x1-x0,y1-y0)),(0,0),14).astype(np.float32); rng=np.random.default_rng(3); n=cv2.GaussianBlur(rng.normal(0,1,r.shape[:2]).astype(np.float32),(0,0),1.1)*5+cv2.GaussianBlur(rng.normal(0,1,r.shape[:2]).astype(np.float32),(0,0),7)*18; m=np.zeros(r.shape[:2],np.float32); m[14:-14,14:-14]=1; m=cv2.GaussianBlur(m,(0,0),6)[...,None]; out[y0:y1,x0:x1]=np.clip((s-3+n[...,None])*m+r*(1-m),0,255)
    return Image.fromarray(cv2.cvtColor(out,cv2.COLOR_BGR2RGB))
def sett(im,lines,size,x0,x1,color=(48,40,32)):
    """lines: (baseline y, text, justify, left, right). Marks: {..} highlight, _.._ italic, ^x superscript"""
    L=Image.new("L",im.size,0); d=ImageDraw.Draw(L); hi=[]
    def runs(w,st):
        o=[]; i=0
        while i<len(w):
            ch=w[i]
            if ch=="{": st["h"]=True
            elif ch=="}": o.append(("}",None,0)); st["h"]=False
            elif ch=="_": st["i"]=not st["i"]
            elif ch=="^": i+=1; o.append((w[i],ImageFont.truetype(FR,int(size*.62)),-size*.30))
            elif ch in "ε′″⅖": o.append((ch,ImageFont.truetype(FB,int(size*(.62 if ch=="⅖" else .78))),0 if ch in "ε" else (-size*.04 if ch=="⅖" else 0)))
            else: o.append((ch,ImageFont.truetype(FI if st["i"] else FR,size),0))
            if o and o[-1][1] is not None: o[-1]=o[-1]+(st["h"],)
            i+=1
        g=[]
        for q in o:  # join letters of one font so that kerning works
            if q[1] is None: continue
            if g and g[-1][1].path==q[1].path and g[-1][1].size==q[1].size and g[-1][2]==q[2] and g[-1][3]==q[3]: g[-1]=(g[-1][0]+q[0],)+g[-1][1:]
            else: g.append(q)
        return g
    st=dict(h=False,i=False)
    for y,t,just,a,b in lines:
        ws=[runs(w,st) for w in t.split(" ")]; wd=[sum(q[1].getlength(q[0]) for q in w) for w in ws]; sp=(b-a-sum(wd))/max(1,len(ws)-1) if just else size*.30; (sp<size*.16 or sp>size*.62) and print(round(sp/size,2),t)
        x=a; h0=None; last=x
        for w,v in zip(ws,wd):
            if any(q[3] for q in w) and h0 is None: h0=x
            if h0 is not None and not any(q[3] for q in w): hi.append((h0-5,y-size*.80,last+5,y+size*.25)); h0=None
            for q in w: d.text((x,y+q[2]),q[0],font=q[1],fill=255,anchor="ls"); x+=q[1].getlength(q[0])
            last=x; x+=sp
        if h0 is not None: hi.append((h0-5,y-size*.80,last+5,y+size*.25))
    k=np.asarray(L.filter(ImageFilter.GaussianBlur(size*.013)),np.float32)/255; rng=np.random.default_rng(5); k*=np.clip(.93+cv2.GaussianBlur(rng.normal(0,1,k.shape).astype(np.float32),(0,0),2)*.35,.72,1); A=np.asarray(im,np.float32); return Image.fromarray(np.clip(A*(1-k[...,None])+np.array(color,np.float32)*k[...,None],0,255).astype(np.uint8)),hi
T=["62. As we propose to employ by preference the","simultaneous observations, it is necessary that we","{add the distance 1^d 25′ 48″ to that of 1^d 41′ 13″}","which M. de la Condamine found; since the Star was","between our two Zeniths. The result, neglecting a","small fraction of a second, which is only too allowable,","{3^d 7′ 1″} for the interval between the two Observatories,","that of Mama-Tarqui & the second of Cochesqui. This","same interval reduced to the level of Carabourou is","{176940 toises.} * Whence it follows that the first degree","of the Meridian is 56767 toises. But Carabourou, al-","though the lowest of all our stations, being raised","1226 toises above the level of the Sea, we must make","the size of the degree undergo a reduction of 21⅖ tois.","** which makes it 56746 tois. Finally we must add 6","to 7 toises, because the standard of our measures","must have expanded a little through the heat, when","we measured our two bases, which made us commit","in the reckoning a small error by defect. This ad-","dition becomes necessary, to bring all to the term of","14 or 15 degrees of M. Reaumur’s Thermometer, as","has been done in Europe. Thus, having regard to all, we","{have 56753 toises for the length of the first degree}","{of the Meridian at the level of the Sea.}"]
def bouguer():
    im=paper("p_421.jpg",[(300,425,1335,1405)]); y=lambda i: 470+i*39.65; L=[(y(i),t,i<23,466+(34 if i==0 else 0),1313) for i,t in enumerate(T)]; im,h=sett(im,L,37.5,466,1313)
    n=[(846,"* See",0,355,0),(876,"Sec. III.",0,324,0),(905,"Num. 40.",0,324,0),(1025,"** See",0,342,0),(1054,"Sec. III.",0,324,0),(1083,"Num. 62.",0,324,0)]; im,_=sett(im,n,29,0,0); return im,h
def condamine():
    im=paper("p_147.jpg",[(670,1415,2360,1700)]); im,h=sett(im,[(1487,"» had invited us to make use {of the star of the second",1,692,2200),(1571,"» magnitude, which is in the middle of the belt of _Orion_,} &",1,692,2200),(1654,"» _Bayer_ has marked ε. But the weather, which by day hardly",1,692,2200)],61,692,2200); return im,h
