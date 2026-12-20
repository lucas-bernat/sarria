"""Entorno de Sarrià. Volumetría de contexto, no un levantamiento de cada finca.

Las polilíneas próximas se trazan en el recorte ICGC de 910 × 680 m (junio
de 1994). Los alzados y los edificios lejanos son interpretativos. +X hacia
Gol Sud, +Y hacia la visera. Superficies escaneadas y geometría procedural.
"""
import bpy
from math import pi, radians, sin, cos, hypot, atan2
import random
from mathutils import Vector
from model import arbolado, fincas, mobiliario, coches

R = random.Random(19970621)
M = {}
BASE = -.17
A = radians(41.5)


def xy(u, v):
    """De píxeles del encuadre cartográfico ampliado a metros del estadio."""
    a, b = (u - 921) * .5, (v - 642) * .5
    return a*cos(A) + b*sin(A), a*sin(A) - b*cos(A)


def color(s):
    return tuple((int(s[i:i+2], 16)/255)**2.2 for i in (0, 2, 4)) + (1.,)


def mat(tag, h, rough=.76, grain=0., metal=0.):
    m = bpy.data.materials.new("BCN · " + tag)
    m.use_nodes = True
    m.diffuse_color = c = color(h)
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = c
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if grain:
        nt = m.node_tree
        tx = nt.nodes.new('ShaderNodeTexNoise')
        tx.inputs['Scale'].default_value = grain
        tx.inputs['Detail'].default_value = 5.
        tx.inputs['Roughness'].default_value = .76
        g = nt.nodes.new('ShaderNodeNewGeometry')
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = .22
        ramp.color_ramp.elements[0].color = tuple(t*.54 for t in c[:3])+(1.,)
        ramp.color_ramp.elements[1].position = .78
        ramp.color_ramp.elements[1].color = tuple(t*1.32 for t in c[:3])+(1.,)
        g.location=(-940,250); tx.location=(-720,250); ramp.location=(-470,250)
        nt.links.new(g.outputs[0], tx.inputs[0])
        nt.links.new(tx.outputs[0], ramp.inputs[0])
        nt.links.new(ramp.outputs[0],p.inputs[0])
    M[tag] = m
    return m


def materials():
    for tag, h in [('Pavimento','b0a79a'),('Tierra','947b61'),('Albero','bca078'),
                   ('Asfalto','55565a'),('Acera','acaaa4'),('Losas','bdbcb5'),
                   ('Terrado','a56a51'),('Ladrillo','9e6751'),('Obra vista','905846'),
                   ('Arena','bcab94'),('Ocre','bc906e'),('Piedra','c6b6a3'),
                   ('Cal','d8d5c9'), ('Marrón','765546'),('Garaje','797575'),
                   ('Hierba','5a6135'),('Copa','445033'),('Sombra','36442a'),
                   ('Hoja','636c3a'),('Olivo','7b8050'),('Tronco','978a71'),
                   ('Collserola','586454'),('Vallès','748072'),('Cumbre','84928b')]:
        mat(tag,h,.85,.5 if tag not in ['Asfalto','Acera'] else 2)
    for tag,h in [('Ventana','36434b'),('Cielo','6b7477'),('Cortina','afafa9'),('Cristal','263237'),('Reflejo','54646d')]:
        mat(tag,h,.24,0,.35)
    for tag,h in [('Línea','c9c4b1'),('Forja','34383a'),('Verde','285859'),
                  ('Acero','818889'),('Neumático','212325'),('Toldo','cb9e65'),
                  ('Persiana','9b8570'),('Alero','dedbd0'),('Faro','fff3d5'),
                  ('Rojo','9d291f'),('Matrícula','ebe9e2'),('Azul','28456a')]:
        mat(tag,h,.66)
    for i,h in enumerate(('ede8dc','a39f90','c34635','26394a','252933','a8b2ba','355d5f','8c3734','c8b797','305383')):
        mat('Carrocería '+str(i),h,.28,0,.37)


def group(title, parent=None):
    g=bpy.data.collections.new(title)
    (parent or bpy.context.scene.collection).children.link(g)
    return g


class Mesh:
    """Primitivas por lotes en coordenadas de cada finca."""
    def __init__(self):
        self.v=[]; self.f=[]; self.mi=[]; self.slots={}
    def faces(self, verts, faces, id):
        offset=len(self.v); self.v.extend(verts)
        idx=self.slots.setdefault(id,len(self.slots))
        self.f.extend(tuple(offset+i for i in f) for f in faces)
        self.mi.extend([idx]*len(faces))
    def box(self,x,y,z,w,d,h,m,a=0.):
        if min(w,d,h)<=0: return
        c=cos(a); s=sin(a)
        u=w*.5*c; v=w*.5*s; p=d*.5*s; q=d*.5*c
        pts=((x-u+p,y-v-q),(x+u+p,y+v-q),(x+u-p,y+v+q),(x-u-p,y-v+q))
        self.faces([(i,j,k) for k in (z-h/2,z+h/2) for i,j in pts],
                   ((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)),m)
    def line(self,a,b,w,z,h,m):
        x,y=a; u,v=b
        self.box((x+u)/2,(y+v)/2,z,hypot(u-x,v-y),w,h,m,atan2(v-y,u-x))
    def stick(self,a,b,r,m,n=6,end=None):
        a,b=Vector(a),Vector(b)
        z=(b-a).normalized(); x=z.orthogonal().normalized(); y=z.cross(x)
        self.faces([tuple(p+rad*(cos(t*2*pi/n)*x+sin(t*2*pi/n)*y))
                    for p,rad in [(a,r),(b,r if end is None else end)] for t in range(n)],
                   [tuple(reversed(range(n))),tuple(range(n,2*n))]+
                   [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],m)
    def obj(self,name,c,loc=(0,0,0),angle=0):
        me=bpy.data.meshes.new(name)
        me.from_pydata(self.v,[],self.f)
        for s in self.slots: me.materials.append(M[s])
        me.polygons.foreach_set('material_index',self.mi); me.update()
        obj=bpy.data.objects.new(name,me); c.objects.link(obj)
        obj.location=loc; obj.rotation_euler.z=angle
        return obj


def slab(c,title,origin,w,d,n,theta,kind='Piedra',detail=1,style='balcon',h0=0):
    """Fachada al sur local (-Y), alturas en plantas y cuerpo de coronación."""
    b=Mesh(); B=b.box
    floors=3.05; top=n*floors+3.65
    B(0,0,(top-h0)/2,w,d,top+h0,kind)
    B(0,0,top+.11,w+.43,d+.42,.22,'Piedra')
    B(0,0,top+.27,w-.35,d-.35,.17,R.choice(['Terrado','Terrado','Garaje']))
    for side in (-1,1):
        B(0,side*(d/2-.08),top+.48,w,.18,.67,kind)
        B(side*(w/2-.08),0,top+.48,.18,d,.67,kind)
    if style=='bloque':
        B(0,-d*.5,top/2,w+.06,.9,top,'Marrón')
    if detail:
        glass=['Ventana','Cristal','Reflejo','Ventana','Cielo','Cortina']
        bays=max(2,round(w/3.5)); step=w/bays
        for s in (-1,1):
            if s==1 and detail==1: continue
            front=d*.5*s
            balconies=(style in ['balcon','mitre','bloque','galeria'] and s==-1)
            cream='Cal' if style!='bloque' else 'Piedra'
            for k in range(n):
                z=3.65+floors*k
                if balconies:
                    B(0,front+s*.88,z,w+.21,1.97,.20,cream)
                    B(0,front+s*1.78,z+.39,w,.13,.67,'Piedra' if style in ('mitre','galeria') else kind)
                    B(0,front+s*1.79,z+.97,w,.07,.077,'Forja')
                    if style=='mitre':
                        B(0,front+s*1.87,z+.52,w,.06,.46,'Forja')
                for j in range(bays):
                    x=(j+.5)*step-w/2
                    tint=R.choice(glass)
                    width=step*(.83 if balconies else .50)
                    height=2.31 if balconies else 1.52
                    B(x,front+s*.04,z+2.52-height/2,width,.14,height,tint)
                    if detail==2 or s<0:
                        B(x,front+s*.128,z+2.52-height/2,.056,.05,height,cream)
                        B(x,front+s*.105,z+2.52-height,width+.15,.25,.10,cream)
                        if R.random()<.28:
                            h=R.uniform(.28,1.5)
                            B(x,front+s*.162,z+2.52-h/2,width,.065,h,R.choice(['Alero','Persiana','Piedra']))
                    if balconies and detail>=2:
                        B(x+step*.47,front+s*1.76,z+.58,.053,.072,1.,'Forja')
                        if j%3==1:
                            B(x-step*.5,front+s*.88,z+1.40,.13,1.67,2.82,kind)
                        if R.random()<.18:
                            a=R.choice(['Toldo','Alero','Toldo','Verde'])
                            b.faces([(x+dx*width*.57,front+s*dy,z+dz) for dx,dy,dz in
                                    [(-1,.1,2.86),(1,.1,2.86),(1,2.16,2.18),(-1,2.16,2.18)]],[(0,1,2,3)],a)
                            B(x,front+s*2.16,z+2.075,width*1.14,.072,.21,a)
            for j in range(bays):
                x=(j+.5)*step-w/2
                B(x,front+s*.07,1.68,step-.54,.19,3.17,'Cristal')
                B(x-step/2,front+s*.15,1.68,.33,.4,3.34,cream)
        for s in (-1,1):
            for k in range(n):
                for j in range(1,max(2,round(d/4))):
                    y=-d/2+j*d/max(2,round(d/4))
                    B(s*(w/2+.02),y,5.24+floors*k,.10,1.2,1.5,R.choice(glass))
                    if detail>=2: B(s*(w/2+.08),y,4.43+floors*k,.24,1.4,.12,'Cal')
        if style=='mitre':
            for j in range(1,round(w/11)):
                B(w*j/round(w/11)-w/2,-d*.5-.92,top/2,.21,1.86,top,kind)
    else:
        for k in range(n):
            for s in (-1,1):
                B(0,s*d/2,5.24+floors*k,w*.93,.14,1.30,'Reflejo')
                B(s*w/2,0,5.24+floors*k,.16,d*.77,1.3,'Ventana')
        for i in range(max(2,int(w/5))):
            for s in (-1,1):
                B(-w/2+i*5,s*(d/2+.06),top/2,.59,.21,top,kind)
    for j in range(max(1,round(w/16))):
        x=R.uniform(-w*.38,w*.38); y=R.uniform(-d*.30,d*.30)
        h=R.uniform(1.4,3.8)
        B(x,y,top+h/2,3.65,4.11,h,kind)
        B(x,y,top+h,4,4.33,.16,'Cal')
        if detail:
            for k in range(3):
                u=x+R.uniform(-1.6,1.6)
                B(u,y,top+h+.5,.33,.33,.94,'Marrón')
                B(u,y,top+h+1.01,.52,.52,.11,'Cal')
            if R.random()<.85:
                b.stick((x,y,top+h),(x,y,top+h+3.75),.044,'Forja')
                for k in range(3):
                    b.stick((x-1,y,top+h+2.6+.4*k),(x+1,y,top+h+2.6+.4*k),.028,'Acero')
    fincas.azotea(b,w,d,top,detail,title)
    fincas.detalles(b,w,d,n,detail,style,title)
    return b.obj(title,c,(*origin,BASE+h0),theta)


def city(parent):
    c=group('6.1 · Primera línea de manzanas',parent)
    far=group('6.2 · Tejido urbano lejano',parent)
    def building(label,p,q,d,n,kind,style='balcon',detail=2,offset=0):
        x,y=xy(*p); a,b=xy(*q)
        angle=atan2(b-y,a-x)
        return slab(c,label,((a+x)/2-d/2*sin(angle),(b+y)/2+d/2*cos(angle)),
                    hypot(b-y,a-x),d,n,angle,kind,detail,style,offset)
    # Los dos grandes edificios de balcones enfrente del Gol Nord.
    building('Mitre · terrazas largas',(620,615),(801,470),17,9,'Ocre','mitre')
    building('Mitre · miradores blancos',(815,450),(924,350),16,8,'Piedra','galeria')
    building('Mitre · esquina',(480,697),(608,620),19,10,'Arena','bloque')
    building('Mitre · ático',(920,345),(978,285),17,7,'Obra vista')
    # Fondo de Gol Sud y edificios laterales del camino de Can Ràbia.
    building('Can Ràbia · viviendas',(1155,635),(1130,575),19,8,'Ladrillo','vertical')
    building('Can Ràbia · balcones',(1170,693),(1157,650),18,9,'Ocre','balcon')
    building('Can Ràbia · torre',(1190,765),(1173,710),19,8,'Obra vista','vertical')
    # Bloques escalonados de la acera occidental de la avenida.
    for i in range(6):
        x=773-i*45; y=792-i*8
        building('Avinguda de Sarrià · módulo %d'%(i+1),(x,y),(x-44,y-8),[21,23,22,19,22,21][i],[9,8,9,10,9,9][i],('Piedra','Arena','Ocre','Piedra','Arena','Piedra')[i],('vertical','galeria','vertical','balcon','vertical','vertical')[i])
    building('Avinguda de Sarrià · torre de esquina',(825,800),(779,792),16,10,'Arena','vertical')
    building('Sarrià · obra vista',(905,920),(843,910),23,10,'Ladrillo','vertical')
    building('Sarrià · balconeras',(1051,958),(935,929),19,11,'Obra vista','galeria')
    building('Sarrià · viviendas traseras',(1107,1060),(1039,983),15,9,'Piedra','mitre')
    building('Sarrià · torre roja',(876,1017),(824,989),22,10,'Obra vista','vertical')
    # Complejo angular que enmarca el marcador hacia la Diagonal.
    for i,(pos,ang,length) in enumerate([((225,26),1.88,43),((224,-12),1.29,36),((234,-40),.87,27)]):
        angle=ang+pi
        slab(c,'Diagonal · franjas de vidrio %d'%i,pos,length,19,10,angle,'Piedra',2,'mitre')
        b=Mesh()
        for j in [-1,1]:
            b.box(j*(length/2-.7),-9.5,18,1.5,6.8,36,'Verde')
            b.box(j*(length/2-.7),-9.6,36.1,1.75,7.1,.26,'Cal')
        for j in range(10):
            b.box(0,-11.5,4.2+j*3.05,length-.4,.13,1.,'Verde')
        b.obj('Diagonal · machones y bandas',c,(*pos,BASE),angle)
    for i in range(3):
        for j in range(3):
            u=1253+74*j+14*i; v=404-16*j+65*i
            building('Fincas de Ganduxer',(u+45,v+1),(u,v+10),20,7+int((i+j)%3),'Piedra','balcon',1)
    # Conjunto de fondo. Mantiene el primer cinturón libre para las fincas trazadas.
    for i in range(-9,10):
        for j in range(-8,9):
            x=i*49+R.uniform(-5,5); y=j*49+R.uniform(-4,4)
            if -187<x<267 and -193<y<215: continue
            if hypot(x,y)>490: continue
            if x>195 and y<-265: continue
            if R.random()<.10: continue
            title='Manzana de fondo · %d/%d'%(i,j)
            slab(far,title,(x,y),R.uniform(23,42),R.uniform(16,32),R.randint(4,11),
                 R.choice([.05,.13,-.22,.40]),R.choice(['Ladrillo','Piedra','Arena','Ocre','Obra vista','Cal']),
                 1 if hypot(x,y)<238 else 0,'vertical',max(0,-x*.034-3.5))
    # Segunda línea de edificios que se ve a través de los huecos de la primera.
    for i,(x,y,w,d,n,a) in enumerate([(-154,45,65,19,7,92),(-146,104,41,29,6,75),(-137,-15,37,22,6,90),
            (-181,-69,56,23,7,78),(106,170,50,21,9,28),(172,123,40,19,9,0),(169,-129,29,21,9,20),
            (143,-161,42,27,8,49),(-18,-171,46,22,10,26),(12,-151,27,22,8,26),
            (63,-165,33,20,8,90),(197,69,52,21,8,120),(-13,180,55,26,7,44),(-72,174,29,20,7,70)]):
        slab(c,'Segunda línea · %02d'%i,(x,y),w,d,n,radians(a),R.choice(['Cal','Piedra','Ladrillo','Arena','Ocre']),1)


def road(mesh,points,w,lanes=2,off=0.,edge=True):
    for k,(p,q) in enumerate(zip(points,points[1:])):
        x,y=p; X,Y=q
        d=hypot(X-x,Y-y); c=(X-x)/d; s=(Y-y)/d; a=atan2(s,c)
        x0=(X+x)/2; y0=(Y+y)/2
        mesh.box(x0,y0,BASE+.019+off,d+.78,w,.045,'Asfalto',a)
        for i in range(1,lanes):
            v=w*(i/lanes-.5)
            for j in range(int(d/5)):
                mesh.box(x+(j*5+2.5)*c-v*s,y+(j*5+2.5)*s+v*c,BASE+.042+off,2,.106,.0016,'Línea',a)
        if edge:
            for f in [-1,1]:
                v=(w/2+1.15)*f
                mesh.box(x0-v*s,y0+v*c,BASE+.087+off,d+.09,2.3,.187,'Acera',a)
                v=(w/2+.054)*f
                mesh.box(x0-v*s,y0+v*c,BASE+.11+off,d+.09,.21,.21,'Losas',a)
        if k>0 and d>27:
            for j in range(-int(w/2)+1,int(w/2)):
                mesh.box(x+4*c-j*s,y+4*s+j*c,BASE+.042+off,3.4,.5,.0016,'Línea',a)


def training(parent):
    b=Mesh(); B=b.box
    # Anexo levantado en la esquina suroeste de Gol Sud.
    B(70,-58.2,5.12,27.0,9.2,10.54,'Ladrillo')
    for z in (.2,3.38,6.89,10.17):
        B(70,-58.2,z,27.5,9.8,.24,'Piedra')
    for s in (-1,1):
        for j in range(10):
            x=57.95+j*2.67
            for z in (1.83,5.26,8.57):
                B(x,-58.2+s*4.63,z,2.44,.12,2.02,'Ventana')
                for u in (-.64,0,.64): B(x+u,-58.2+s*4.72,z,.052,.10,2.02,'Acero')
                B(x,-58.2+s*4.74,z+.32,2.38,.10,.055,'Acero')
            B(x-1.21,-58.2+s*4.75,5.12,.15,.29,10.54,'Cal')
    for j in range(6):
        B(58.1+j*4.74,-63.86,1.62,.22,.22,3.58,'Cal')
    B(70,-63.64,3.45,27.22,2.25,.23,'Piedra')
    B(70,-58.2,10.44,27.51,9.76,.25,'Terrado')
    for j in range(3):
        B(60+j*9,-57.83,10.78,2.1,2.4,.5,'Garaje')
    b.obj('Anexo de Gol Sud · cubierta de rasilla',parent)
    b=Mesh(); B=b.box
    # El contorno oscuro que se ve tras Gol Sud en el vuelo de 1994.
    # La parcela se estrecha junto a la calle. Uso y pavimento estimados.
    campo=[(87,-9.9),(127.5,-9.9),(129.6,11.6),(93,32.1),(83.4,26.5),(84.15,4)]
    b.faces([(x,y,BASE+.025) for x,y in campo],[tuple(range(len(campo)))],'Hierba')
    for a,d in zip(campo,campo[1:]+campo[:1]):
        b.line(a,d,.19,.36,.96,'Piedra')
        length=hypot(d[1]-a[1],d[0]-a[0])
        div=int(length/3.4)+1
        for j in range(div):
            u=j/div
            x=a[0]+(d[0]-a[0])*u;y=a[1]+(d[1]-a[1])*u
            B(x,y,2.22,.083,.083,4.52,'Acero')
        for h in range(15):
            b.line(a,d,.014,.87+h*.25,.018,'Forja')
    # El campo de entrenamiento se reconoce por el par de porterías blancas
    # en sentido transversal al eje del estadio. Posiciones aproximadas.
    for y,sgn in ((-6.27,-1),(24.1,1)):
        for x in (95.5,100.5):
            b.stick((x,y,BASE+.024),(x,y,1.98),.053,'Cal',10)
            b.stick((x,y,1.92),(x,y+sgn*1.34,BASE+.026),.036,'Cal',8)
            b.stick((x,y,BASE+.04),(x,y+sgn*1.34,BASE+.04),.034,'Cal',8)
        b.stick((95.46,y,1.98),(100.54,y,1.98),.054,'Cal',10)
        for i in range(26):
            x=95.5+i*.2
            b.stick((x,y,1.96),(x,y+sgn*1.34,BASE+.026),.007,'Línea',4)
        for j in range(1,12):
            u=j/12
            b.stick((95.5,y+sgn*u*1.34,1.96-u*2.10),(100.5,y+sgn*u*1.34,1.96-u*2.10),.006,'Línea',4)
    # Pista contigua, tapia y pabellón bajo junto al anexo.
    B(110,-34,BASE+.008,43,41,.03,'Tierra')
    # El extremo inmediato a Gol Sud era un conjunto de almacenes y cobertizos.
    r=random.Random(1996)
    for k in (0,1):
        x=92.7+10.8*k
        B(x,-17.5,1.34-.33*k,7.3,9.1,3.01-.66*k,'Garaje' if k else 'Ladrillo')
        for t in range(17):
            B(x+(.46*t-3.68),-17.5,3.08-abs(8-t)*.043-.66*k,.47,9.6,.091,'Alero' if k!=1 else 'Zinc')
        for t in (-1,1):
            B(x+t*2,-22.12,1.21-.33*k,2.92,.14,2.72-.66*k,'Forja')
    for i in range(22):
        x=91.7+r.uniform(0,35); y=r.uniform(-48,-28)
        a=r.uniform(-.24,.12); k=r.choice(('Garaje','Piedra','Polvo','Zinc','Marrón'))
        for j in range(r.randrange(2,7)):
            B(x,y,BASE+.092+j*.15,3.4,1.36,.135,k,a)
    B(104,-56.2,1.56,30,8.2,3.45,'Cal')
    for j in range(12):
        B(90.25+j*2.5,-60.32,1.52,2.25,.14,1.82,'Ventana')
        B(90.25+j*2.5,-60.48,1.52,.068,.17,1.9,'Cal')
    for sign in [-1,1]:
        for i in range(80):
            y=-56.2+sign*(i+.5)*.055
            B(104,y,4.07-.01*i,30.7,.064,.126 if i%3==0 else .068,'Alero')
    for a,d in [((83.6,-64.1),(148,-50)),((148,-50),(169,-17)),
                ((169,-17),(131.6,11.3)),((88.4,-51),(88.4,-11.4)),
                ((88.4,-11.4),(130.1,-11.4))]:
        b.line(a,d,.21,1,2.41,'Piedra')
        b.line(a,d,.31,2.22,.11,'Ladrillo')
    b.obj('Instalaciones anexas · estimación sobre el vuelo de 1994',parent)


def car_proto(idx):
    return coches.crear(idx,Mesh)


def treetop(idx):
    return arbolado.crear(idx,Mesh)


def solar(b,tree):
    """Desmonte al otro lado de la calle tras Preferència, según el vuelo de 1996."""
    # El límite se recorta contra las calles de la ortofoto. Las casetas y la
    # vegetación espontánea sólo dan escala al solar, no documentan su uso.
    r=random.Random(614)
    def punto(u,v):
        return xy(921+(u-571.5)*2/3,642+(v-405)*2/3)
    def z(u,v,extra=0.):
        return (*punto(u,v),BASE+.013+extra)
    contorno=[(632,27),(700,-29),(870,-32),(938,237),(864,257),(811,230)]
    b.faces([z(*p) for p in contorno],[tuple(reversed(range(len(contorno))))],'Tierra')
    for j,(a,c) in enumerate(zip(contorno,contorno[1:]+contorno[:1])):
        x,y=punto(*a);X,Y=punto(*c)
        if j in (0,1):continue
        b.line((x,y),(X,Y),.17,.04,.39,'Piedra')
        n=round(hypot(X-x,Y-y)/3.8)
        for t in range(n):
            f=t/n;xx=x+(X-x)*f;yy=y+(Y-y)*f
            b.box(xx,yy,.83,.061,.061,1.96,'Forja')
            for _ in range(r.randrange(9,26)):
                m=r.choice(('Secano','Jaramago','Hierbajo','Hierba'))
                u=xx+r.gauss(0,1.08); v=yy+r.gauss(0,.81)
                a=r.random()*pi
                rad=r.uniform(.16,.84)
                for k in range(4):
                    b.stick((u,v,BASE+.018),(u+rad*cos(a+k),v+rad*sin(a+k),BASE+rad*r.uniform(.36,1.39)),rad*.3,m,4,.04)
        for h in range(7):b.line((x,y),(X,Y),.012,.29+h*.241,.015,'Forja')
    # Rastros de zahorra, sin parcelas de coches repetidas.
    for i in range(58):
        u=r.uniform(716,891);v=r.uniform(2,min((u-653)*1.05,216))
        x,y=punto(u,v); a=r.uniform(-.3,.08)
        if u>852 and v<.29*(u-852):continue
        m=r.choice(('Tierra pisada','Baldío','Polvo'))
        d=r.uniform(.2,.88)
        b.box(x,y,BASE+.0136+i*.00004,r.uniform(.68,6.4),d,.0006,m,a)
    for j in range(8):
        x,y=punto(896+j*6,52+j*23)
        tree(x,y,r.uniform(.73,1.17))


def landscape(parent):
    cars=group('6.3 · Aparcamientos y tráfico',parent)
    trees=group('6.4 · Arbolado viario',parent)
    b=Mesh(); B=b.box
    B(0,0,-1.31,2500,2500,.54,'Pavimento')
    # Vacío bajo el césped reservado a los banquillos excavados.
    for s in [-1,1]:
        B(s*582,0,-.61,1020,1600,.88,'Pavimento')
        B(0,s*390,-.61,144,688,.88,'Pavimento')
    roads=[([(348,816),(558,716),(732,606),(903,449),(986,353),(1060,228)],17.,5),
           ([(402,795),(561,835),(819,883),(1100,941),(1489,1036)],15.,4),
           ([(1083,110),(1152,308),(1238,554),(1324,831),(1392,958)],19.,5),
           ([(949,404),(1060,534),(1123,670),(1198,894)],7.,2),
           ([(675,637),(709,678),(779,758),(858,813),(947,855)],6.6,2),
           ([(713,682),(545,754)],6.8,2), ([(986,847),(942,911)],6.5,2),
           ([(1228,564),(1089,604)],7.,2), ([(1003,397),(849,180)],8.,2)]
    for k,(pts,w,l) in enumerate(roads):
        road(b,[xy(*p) for p in pts],w,l,.0017*k,k!=4)
    # Los accesos a las fincas al este del solar completan el borde de manzana.
    def orto(u,v):
        return xy(921+(u-571.5)*2/3,642+(v-405)*2/3)
    for line in [((879,-52),(907,68),(941,211),(955,260)),((953,254),(874,274),(829,277)),
                 ((912,513),(1008,488)),((943,604),(1034,580))]:
        road(b,[orto(*pt) for pt in line],6.,2,.002)
    for j in (-4,-3,3,4):
        if j<-3 or j>=3:
            road(b,[(j*49+24,-295),(j*49+24,284)],8,2,.01)
    b.obj('Cotas de calle · Ronda, avenida y accesos',parent)
    training(parent)
    mobiliario.construir(parent, Mesh, mat, M)
    # Se comparten once mallas de vehículos y cinco prototipos de árbol.
    car_models={}; tree_models={}
    def place(factory,bank,collection,name,index,x,y,z,angle,scale):
        if index not in bank:
            obj=factory(index).obj(name,collection)
            bank[index]=obj.data
        else:
            obj=bpy.data.objects.new(name,bank[index]); collection.objects.link(obj)
        obj.location=(x,y,z); obj.rotation_euler.z=angle; obj.scale=(scale,)*3
    aparcados=[]
    def car(x,y,a,scale=1,modelo=None,altura=.046):
        # Prueba de los ejes separadores sobre la huella de cada vehículo.
        for u,v,t in aparcados:
            if hypot(x-u,y-v)>5.4: continue
            if all(abs((x-u)*cos(k)+(y-v)*sin(k)) <
                   sum(2.34*abs(cos(q-k))+1.01*abs(sin(q-k)) for q in (a,t))
                   for k in (a,a+pi/2,t,t+pi/2)):
                return
        aparcados.append((x,y,a))
        i=R.choice([0,0,0,1,2,3,4,5,5,6,7,8,9]) if modelo is None else modelo
        label='Taxi · Barcelona' if i==10 else 'Turismo · años noventa'
        place(car_proto,car_models,cars,label,i,x,y,BASE+altura,a,scale)
    def tree(x,y,sz):
        i=len(tree_models) if len(tree_models)<5 else (R.randrange(2) if hypot(x-53,y+79)<48 or hypot(x+30,y-65)<32 else R.randrange(2,5))
        place(treetop,tree_models,trees,'Plátano de sombra',i,x,y,BASE,R.random()*2*pi,sz)
    b=Mesh()
    car(42.06,-80.36,atan2(13.76,47.25),modelo=10,altura=.048)
    for x in (-54,-47,-37,-31,-20.5,-5.2,2.1,14.4,20.5,28.3,55.2,61.1):
        xx,yy,slope=((-67.46,-83.72,-6.77/52.72) if x < -14.74 else
                     (-14.74,-90.49,5.58/47.8) if x < 33.06 else (33.06,-84.91,13.76/47.25))
        car(x,yy+(x-xx)*slope+R.uniform(1.82,2.01),atan2(slope,1)+R.uniform(-.022,.022),altura=.048)
    # El solar tras Preferència estaba casi vacío en la fotografía de 1996.
    # Se conserva una hilera corta al borde meridional, fuera del vial.
    solar(b,tree)
    # Entrada lateral junto al aparcamiento de los socios.
    for x in (62.4,66.8,70.4):
        tree(x,-79.8+ .28*(x-62.4),1.34)
    for xx,yy,count,angle in [(11.2,77.8,9,-.397),
                              (34.5,-96,11,.50),(34.9,-104,14,.50),(34.3,-112,13,.50),
                              (-31,151.7,8,.08),
                              (138.8,38.2,14,-.60),(144.3,44.0,13,-.60)]:
        c=cos(angle);s=sin(angle)
        b.box(xx+c*count*1.28,yy+s*count*1.28,BASE+.026,count*2.56+3,6.5,.04,'Garaje',angle)
        for i in range(count):
            x=xx+c*2.56*i; y=yy+s*2.56*i
            b.box(x-1.2*c,y-1.2*s,BASE+.057,.07,4.9,.01,'Línea',angle)
            if R.random()<.75:
                car(x+R.uniform(-.22,.22),y+R.uniform(-.12,.12),angle+pi/2+R.choice([0,pi])+R.uniform(-.05,.05))
    for i,(points,w,lanes) in enumerate(roads[:5]):
        for a,v in zip(points,points[1:]):
            x,y=xy(*a); x1,y1=xy(*v)
            ang=atan2(y1-y,x1-x); l=hypot(y1-y,x1-x)
            c=cos(ang);s=sin(ang)
            for j in range(0,int(l)-1,8):
                side=R.choice([-1,1])
                u=j+R.uniform(1,6)
                if R.random()<.4 and i!=4:
                    r=side*w*.25
                    car(x+u*c-r*s,y+u*s+r*c,ang+pi*(side>0),altura=.0415+.0017*i)
                for side in [-1,1]:
                    r=side*(w*.5+1.25)
                    tx=x+j*c-r*s; ty=y+j*s+r*c
                    if i==4 or (i==0 and side==1 and -65<ty<45): continue
                    if j%24==0:
                        b.stick((tx,ty,0),(tx,ty,6.9),.088,'Forja',6,.056)
                        b.stick((tx,ty,6.9),(tx+s*side*1.25,ty-c*side*1.25,7.36),.055,'Acero')
                        b.box(tx+s*side*1.25,ty-c*side*1.25,7.33,.59,.30,.13,'Acero',ang+pi/2)
                    if R.random()<.88 and (abs(tx)>80 or ty>73 or ty<-80):
                        tree(tx+.5,ty+.6,R.uniform(.91,1.77))
    for i in range(12):
        tree(-56+i*8.5,72.6+R.uniform(-.9,.9),R.uniform(.91,1.32))
    for i in range(15):
        tree(-67+R.uniform(-.6,.6),65+4.5*i,R.uniform(.85,1.15))
    for x in (-72.,-66.,-60.,-54.,-45.,-32.5,-23.,-16.,-8.,4.,12.,21.,33.,40.,49.,58.,65.,74.):
        if -51<x<12: continue
        tree(x,-76.+.0018*x*x,R.uniform(.94,1.3))
    # Realce de los encuentros de acera y de la zona de bolardos.
    for m in range(3):
        for x in range(-47,55,2):
            p0=mobiliario._borde(x,.34+1.21*m)
            p1=mobiliario._borde(x+2,.34+1.21*m)
            b.line((x,p0[0]),(x+2,p1[0]),.012,BASE+.001,.001,'Garaje')
            if not m:
                b.line((x,p0[0]),(x,mobiliario._borde(x,2.76)[0]),.012,BASE+.001,.001,'Garaje')
    # Murete, puertas y aceras. Se deja libre el acceso a Preferència.
    for x0,x1 in [(-54,-34.2),(-26.5,-6.5),(6.5,51)]:
        b.box((x0+x1)/2,65,.17,x1-x0,.21,.69,'Piedra')
        for z in (.6,1.39): b.box((x0+x1)/2,65,z,x1-x0,.05,.05,'Acero')
        for j in range(int((x1-x0)/.37)):
            b.box(x0+j*.37,65,.966,.046,.046,.91,'Forja')
    for i in range(18):
        x=-53.9+i*6.05
        b.box(x,61.7,-.148,.012,5.7,.055,'Garaje')
    for j in range(90):
        x,y=R.uniform(-240,245),R.uniform(-230,201)
        if 128<hypot(x,y)<195: tree(x,y,R.uniform(1.1,2.25))
    b.obj('Marcas de plaza y alumbrado urbano',parent)


def horizon(parent):
    b=Mesh()
    for ring in range(3):
        r=580+164*ring
        verts=[]; fs=[]
        for k in range(301):
            a=k*pi/150
            h=16+(max(.0,-cos(a+.41))**2)*(75+ring*26)
            h+=8*sin(6*a+ring)+11*sin(10*a+ring)+5*cos(27*a)+R.uniform(-3,3)
            verts.extend([(r*cos(a),r*sin(a),-4),(r*cos(a),r*sin(a),h)])
            if k: fs.append((2*k-2,2*k-1,2*k+1,2*k))
        b.faces(verts,fs,('Collserola','Vallès','Cumbre')[ring])
    b.obj('Relieve de fondo · perfil aproximado',parent)


def build():
    R.seed(19970621)
    materials()
    arbolado.materiales(mat,M)
    fincas.paleta(mat)
    coches.materiales(mat,M)
    for tag in ('Taxi amarillo','Laca de turismo 10'):
        p=M[tag].node_tree.nodes['Principled BSDF']
        p.inputs['Coat Weight'].default_value=.21
        p.inputs['Coat Roughness'].default_value=.27
        p.inputs['Roughness'].default_value=.33
    for tag,h in [('Jaramago','74683a'),('Tierra pisada','99856a'),('Polvo','aca18c'),('Secano','73684b'),('Hierbajo','6e722f'),('Baldío','968060')]:
        mat(tag,h,.92,.87)
    mat('Placa de cal','d3cbb4',.8)
    for key in ('Ventana','Cristal','Reflejo','Cielo'):
        bs=M[key].node_tree.nodes.get('Principled BSDF')
        bs.inputs['Coat Weight'].default_value=.72
        bs.inputs['Coat Roughness'].default_value=.115
        bs.inputs['Roughness'].default_value=.135
    parent=group('06  Barcelona  ·  volumen de contexto')
    landscape(parent); city(parent); horizon(parent)
    return parent
