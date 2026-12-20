import math, sys
LANG=sys.argv[1]
if LANG=='en': from eng import bouguer, condamine; PB,HB=bouguer(); PC,HC=condamine()
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ft=lambda s,b=True: ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans%s.ttf"%("-Bold" if b else ""),s); W=Image.new("RGB",(1920,1310),(9,13,20)); d=ImageDraw.Draw(W); G=(255,205,90); C=(110,220,255); S=(190,200,212); GR=(125,230,150)
d.text((40,24),"From Orion's belt to the Earth's belt",font=ft(44),fill="white"); d.text((40,84),"Ecuador, 1736 to 1743: the middle star of the belt, a zenith telescope, and wooden rods laid on the ground",font=ft(21,False),fill=S)
def scan(f,box,w,x,y,hi):
    i=(Image.open(f) if isinstance(f,str) else f).convert("RGB").crop(box); k=w/i.width; i=i.resize((w,int(i.height*k)),Image.LANCZOS); o=Image.new("RGBA",i.size,(0,0,0,0)); q=ImageDraw.Draw(o)
    for a in hi: q.rectangle([(a[0]-box[0])*k,(a[1]-box[1])*k,(a[2]-box[0])*k,(a[3]-box[1])*k],fill=(255,210,0,105))
    h=Image.new("RGB",i.size,(255,225,60)); m=o.split()[3]; i=Image.composite(Image.blend(i,Image.composite(i,h,Image.eval(i.convert("L"),lambda v:255-v)),.75),i,m.point(lambda v:255 if v else 0)); W.paste(i,(x,y)); d.rectangle([x,y,x+i.width,y+i.height],outline=(90,110,135),width=2); return y+i.height
d.text((40,134),"The star"+(" (English translation, set like the page)" if LANG=="en" else " (original page)"),font=ft(23),fill=G); y=scan("p_147.jpg",(680,1425,2350,1685),830,40,168,[(1560,1440,2210,1503),(735,1522,1960,1597)]) if LANG=="fr" else scan(PC,(680,1425,2350,1685),830,40,168,HC)
d.text((40,y+8),"English: \"the star of the second magnitude, which is in the middle of the belt of Orion\"" if LANG=="fr" else "Original: « l'étoile de la seconde grandeur, qui est au milieu de la ceinture d'Orion »",font=ft(17,False),fill=S); d.text((40,y+32),"La Condamine, C.-M. de (1751). Mesure des trois premiers degrés du méridien, p. 130.",font=ft(14,False),fill=(140,152,168))
y+=70; d.text((40,y),"The measurement"+(" (English translation, set like the page)" if LANG=="en" else " (original page)"),font=ft(23),fill=G); y2=scan("p_421.jpg",(312,436,1330,1392),830,40,y+34,[(460,516,1310,556),(460,672,640,715),(460,790,700,832),(460,1308,1310,1350),(460,1348,900,1390)]) if LANG=="fr" else scan(PB,(312,436,1330,1392),830,40,y+34,HB)
d.text((40,y2+8),"Bouguer, P. (1749). La figure de la terre, p. 272.",font=ft(14,False),fill=(140,152,168))
# drawing: two places, two plumb lines, one direction to the star
cx,cy,R=1400,1290,700; a1,a2=math.radians(90+10.2),math.radians(90-12.2); pt=lambda a,r:(cx+r*math.cos(a),cy-r*math.sin(a)); d.arc([cx-R,cy-R,cx+R,cy+R],241,299,fill=(80,150,110),width=5)
for a,n,t,sgn in ((a1,"Cochasquí","1° 25′ 48″",-1),(a2,"Tarqui","1° 41′ 13″",1)):
    p=pt(a,R); u=pt(a,R+185); dn=pt(a,R-40); d.line([dn,u],fill=(150,170,195),width=2); e=(p[0],p[1]-285); d.line([p,e],fill=G,width=3); d.ellipse([p[0]-7,p[1]-7,p[0]+7,p[1]+7],fill=C); d.text((p[0]+sgn*22,p[1]-32),n,font=ft(20),fill=C,anchor="ra" if sgn<0 else "la"); d.text((u[0]+sgn*10,u[1]-4),"overhead",font=ft(15,False),fill=S,anchor="rm" if sgn<0 else "lm"); d.text((p[0]-sgn*14,p[1]-215),t,font=ft(20),fill=G,anchor="lm" if sgn<0 else "rm")
d.text((cx-10,262),"to the belt star",font=ft(18),fill=G,anchor="mm"); p1,p2=pt(a1,R),pt(a2,R); d.text((cx-8,cy-R+44),"344.9 km on the ground",font=ft(20),fill=GR,anchor="mm"); d.text((cx-8,cy-R+72),"measured with rods and triangles",font=ft(15,False),fill=S,anchor="mm"); d.text((cx,150),"Angles drawn larger than life",font=ft(14,False),fill=(140,152,168),anchor="mm")
d.rectangle([930,800,1880,1240],fill=(14,20,30),outline=(60,80,105),width=2); L=[("1° 25′ 48″  +  1° 41′ 13″  =  3° 7′ 1″","how far \"overhead\" turned between the two places",G),("176,940 toises  ×  1.949 m  =  344.9 km","the ground between them",GR),("56,753 toises  =  110.61 km for each degree","Bouguer's value at sea level",C),("110.61 km  ×  360  =  39,821 km","the Earth's belt, from Orion's belt. Today, round the poles: 40,008 km","white")]
for i,(a,b,c) in enumerate(L): d.text((960,822+i*100),a,font=ft(29 if i<3 else 35),fill=c); d.text((960,822+i*100+(41 if i<3 else 48)),b,font=ft(18,False),fill=S)
W.save(f"data/belt_{LANG}.png"); print(y2)
