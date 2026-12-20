"""Elementos no estructurales de las fincas próximas a Can Ràbia.

La cartografía fija la implantación. Las instalaciones, persianas y cubiertas
siguen tipologías barcelonesas. Las variaciones son deterministas por finca.
"""
from math import cos,sin,pi,hypot,atan2
import random


def paleta(mat):
    for n,c in [('Gres','90533f'), ('Peto','cfb99b'), ('Albardeja','ddd4be'),
        ('Pared de patio','8a795f'), ('Hueco','221f20'),('Lucernario','526462'),
        ('Zinc','827f76'), ('Azotea','ad8460'), ('Pizarra','615c56'),
        ('Bambú','ac8e60'), ('Lona tostada','b89366'), ('Persiana blanca','d2d1be'),
        ('Persiana verde','465549'),('Maceta','ac5236'),('Maceta oscura','593e28'),
        ('Balcón','415635'),('Geranio','ae4046'),('Hiedra','586336'),
        ('Lencería','dad2c3'),('Rayas','687571'),('Guía','705e51'),('Cornisa','d2bda3')]:
        mat(n,c,.76,3.4 if n in ('Gres','Cornisa','Peto','Zinc') else 0.)
    for n,c in [('Persiana aluminio','ababa2'),('Canalón','9b9b94'),('Mástil','a0a5a2')]:
        mat(n,c,.39,0.,.54)

def azotea(b,w,d,top,detail,title):
    r=random.Random('techo/' + title)
    B=b.box; h=top+.36
    lx=w*.5;ly=d*.5
    if not detail:
        if r.random()<.56:
            B(0,0,h+.42,w*.55,d*.34,1.1,'Peto')
            B(0,0,h+1.04,w*.55+.4,d*.34+.4,.18,'Zinc')
        return
    # Los pequeños patios y cabinas rompen el plano homogéneo de la rasilla.
    for i in range(max(1,round(w/17))):
        count=max(1,round(w/17))
        x=-lx+(i+.5)*w/count
        y=r.choice((-1.,1.))*d*r.uniform(.16,.27)
        span=min(5.9,w/count*.53)*r.uniform(.6,.96)
        depth=min(d*.28,r.uniform(3.,5.5))
        B(x,y,h+.037,span,depth,.1,'Hueco')
        for side in (-1,1):
            B(x+side*span/2,y,h+.55,.18,depth+.14,1.13,'Pared de patio')
            B(x,y+side*depth/2,h+.55,span,.18,1.13,'Peto')
            B(x+side*span/2,y,h+1.14,.245,depth+.26,.089,'Albardeja')
            B(x,y+side*depth/2,h+1.14,span,.245,.089,'Albardeja')
        if r.random()<.52:
            B(x,y,h+.82,span,depth,.07,'Lucernario')
            for j in range(7):
                B(x+span*(j/6-.5),y,h+.87,.055,depth,.061,'Zinc')
        # Salidas de humos, ventilación cerámica, desagües de zinc.
        for j in range(r.randint(3,7)):
            xx=x+r.uniform(-1.4,1.4); yy=-y+r.uniform(-1.52,1.52)
            z=r.uniform(.48,1.98)
            B(xx,yy,h+z*.5,.43,.52,z,r.choice(('Peto','Gres','Placa de cal')))
            B(xx,yy,h+z,.56,.64,.1,'Cornisa')
            B(xx,yy,h+z+.15,.37,.4,.23,'Pizarra')
            B(xx,yy,h+z+.32,.64,.76,.09,'Albardeja')
        if r.random()<.8:
            xx=x-w/count*.39
            B(xx,0,h+.5,.14,d-.43,1.,'Peto')
            B(xx,0,h+1,.19,d-.43,.075,'Albardeja')
            # Antenas de televisión VHF y UHF, orientadas aproximadamente a Collserola.
            if detail==2:
                xx+=.14;yy=-y
                H=h+r.uniform(3.3,6.6)
                b.stick((xx,yy,h),(xx,yy,H),.034,'Mástil')
                for iant in (0,1):
                    zz=H-iant*.9
                    a=r.uniform(.25,.78); u,v=cos(a),sin(a)
                    b.stick((xx-u*.72,yy-v*.72,zz),(xx+u*.72,yy+v*.72,zz),.021,'Mástil')
                    for j in range(6):
                        xt,yt=xx+(.25*j-.64)*u,yy+(.25*j-.64)*v
                        rad=.52-.048*j
                        b.stick((xt-rad*v,yt+rad*u,zz),(xt+rad*v,yt-rad*u,zz),.013,'Mástil',4)
                for dx in (-1,1):
                    b.stick((xx,yy,H-1.65),(xx+dx*1.55,yy,h+.1),.011,'Forja',4)
    for j in range(1,int(w/6.0)+1):
        B(-lx+5.8*j,0,h+.011,.046,d-.5,.019,'Guía')
    for j in range(1,int(d/5.0)+1):
        B(0,-ly+j*4.8,h+.013,w-.5,.042,.021,'Guía')
    for side in (-1,1):
        B(0,ly*side,top-.18,w+.48,.43,.255,'Cornisa')
        B(0,ly*side,top+.75,w+.12,.16,.84,'Peto')
        B(0,ly*side,top+1.19,w+.23,.26,.1,'Albardeja')
        B(lx*side,0,top+.75,.16,d,.84,'Peto')
        B(lx*side,0,top+1.19,.26,d+.1,.11,'Albardeja')


def detalles(b,w,d,n,detail,style,title):
    if not detail:return
    r=random.Random('balcon/'+title)
    B=b.box
    bays=max(2,round(w/3.5)); step=w/bays
    balcony=style in ('balcon','mitre','galeria','bloque')
    y=-d*.5
    # Bajantes de aguas y abrazaderas en la medianera.
    for j in range(1+bays//5):
        x=-w*.5+.31+j*step*5
        if x>w*.5-.3: continue
        Y=y-(1.96 if balcony else .24)
        B(x,Y,n*1.525+1.86,.099,.145,n*3.05+3.65,'Canalón')
        if detail==2:
            for k in range(n):
                B(x,Y,3.8+k*3.05,.16,.19,.059,'Forja')
    for k in range(n):
        z=3.65+3.05*k
        if not balcony and style=='vertical':
            B(0,y-.17,z,w,.33,.185,'Cornisa')
        for j in range(bays):
            x=-w*.5+(j+.5)*step
            if detail==1 and r.random()<.66: continue
            wi=step*(.83 if balcony else .5)
            col=r.choice(('Guía','Cal','Persiana aluminio'))
            for u in (-1,1):
                B(x+u*wi/2,y-.13,z+1.62,.078,.14,2.04,col)
            B(x,y-.127,z+2.55,wi+.18,.19,.154,col)
            if r.random()<.49:
                f=r.choice((.16,.32,.62,.92,1.14,1.42))
                sh=r.choice(('Bambú','Persiana blanca','Persiana verde','Persiana aluminio'))
                B(x,y-.21,z+2.50-f/2,wi-.06,.076,f,sh)
                B(x,y-.26,z+2.49-f,wi,.094,.064,'Guía')
                if detail==2 and f>.8:
                    for row in range(1,int(f/.113)):
                        B(x,y-.255,z+2.5-.113*row,wi-.062,.036,.014,'Guía')
            if not balcony:continue
            Y=y-1.88
            if detail==2:
                for m in range(1,6):
                    B(x+(m-3)*step/5,Y,z+.859,.024,.033,.285,'Forja')
            if r.random()<.25:
                # Tiestos, geranios y matas que caen por la barandilla.
                u=x+r.uniform(-.67,.67)
                B(u,Y,z+.8,.7,.24,.245,r.choice(('Maceta','Maceta oscura')))
                for l in range(8):
                    h=r.uniform(.07,.34)
                    a=r.uniform(-.31,.31);v=r.uniform(-.17,.14)
                    b.stick((u+a,Y+v,z+.89),(u+a*1.32,Y+v-.09,z+.90+h),.098,
                         r.choice(('Hiedra','Balcón','Balcón','Geranio')),5,.065)
            if r.random()<.125 and detail==2:
                # Toldos con faldón cosido. Anclaje independiente del pasamanos.
                shade=r.choice(('Lona tostada','Toldo','Persiana verde','Lencería'))
                for q in range(9):
                    xa=x+wi*((q-4.5)/9)
                    xb=xa+wi/9
                    b.faces([(xa,y-.2,z+2.76),(xb,y-.2,z+2.76),(xb,Y-.24,z+1.67),(xa,Y-.24,z+1.67)],[(0,1,2,3)],shade if q%2==0 else 'Lencería')
                    B((xa+xb)/2,Y-.24,z+1.575,wi/9,.034,.19,shade if q%2==0 else 'Lencería')
                for v in (-1,1):
                    b.stick((x+v*wi*.48,y-.3,z+1.07),(x+v*wi*.48,Y-.24,z+1.67),.018,'Acero')
