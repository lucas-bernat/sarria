"""Aficionado de Sarrià. Doce piezas, reutilizables en el visor y en las fotos."""
from math import sin, cos, pi, sqrt, atan2, acos
from mathutils import Vector, Matrix
import bpy

PALETA = {
    'marino':'14284C', 'azul':'1655AD', 'vivo':'3576C2', 'blanco':'F2F1E9',
    'pelo':'30241F', 'mechon':'47332A', 'piel':'C38763', 'mejilla':'B36F50',
    'sombra':'3E2723', 'labio':'8F4F3B', 'vaquero':'435977', 'costura':'647895',
    'tejido':'334965', 'suela':'B5BAB7',  'goma':'252C36',
    'lona':'D6D8D2', 'ojal':'939891',
    'agua_azul':'869FD0','agua_blanca':'DADBDC','tinta_roja':'BA1925',
    'tinta_oro':'EDCA3F','tinta_verde':'327D42',
    'ribete':'CDD2D1','hilo':'B09567','punto':'174991','punto_claro':'E6E3D6',
    'unha':'C89076','cuero':'CBC9BC','talon':'20385A','tinta':'122447',
}

def color(h):
    return tuple(((int(h[i:i+2],16)/255.+.055)/1.055)**2.4 for i in (0,2,4))+(1.,)


class Forma:
    """Anillos de sección variable. El frente del aficionado es −Y."""
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def anillos(self, filas, tono):
        base=len(self.v)
        n=len(filas[0])
        for k, fila in enumerate(filas):
            self.v.extend(fila)
            if k==0:
                continue
            for i in range(n):
                a=base+(k-1)*n+i
                b=base+(k-1)*n+(i+1)%n
                self.f.append((a,b,b+n,a+n))
                self.m.append(tono(k,i,n) if callable(tono) else tono)
        fin=base+(len(filas)-1)*n
        self.f.extend((tuple(range(base+n-1,base-1,-1)),tuple(range(fin,fin+n))))
        self.m.extend([tono if isinstance(tono,str) else tono(1,0,n)]*2)

    def perfil(self, filas, tono, n=24, pliegue=None):
        curvas=[]
        for z,rx,ry,*centro in filas:
            x,y=(centro or (0.,0.))
            fila=[]
            for i in range(n):
                a=2*pi*i/n
                dr,dz = pliegue(a,z) if pliegue else (0.,0.)
                fila.append((x+(rx+dr)*cos(a), y+(ry+dr)*sin(a), z+dz))
            curvas.append(fila)
        self.anillos(curvas,tono)

    def ovalo(self,x,y,z,a,b,c,tono,n=14):
        self.perfil([(z+c*sin(t),a*cos(t),b*cos(t),x,y)
                     for t in (-1.52,-1.12,-.73,-.31,0,.31,.73,1.12,1.52)],tono,n)

    def hilo(self, puntos, radio, tono, n=6):
        """Vivo, costura o cordón de sección redonda."""
        p=list(map(Vector,puntos))
        anillos=[]
        u=None
        for k,centro in enumerate(p):
            eje=(p[min(k+1,len(p)-1)]-p[max(k-1,0)]).normalized()
            if u is None:
                u=eje.orthogonal().normalized()
            u=(u-eje*u.dot(eje)).normalized()
            v=eje.cross(u)
            anillos.append([tuple(centro+radio*(cos(2*pi*i/n)*u+sin(2*pi*i/n)*v)) for i in range(n)])
        self.anillos(anillos,tono)

    def crear(self, actor, nombre):
        me=bpy.data.meshes.new(nombre)
        actor.mallas.append(me)
        me.from_pydata(self.v,[],self.f)
        indices={}
        for nombre_mat in dict.fromkeys(self.m):
            indices[nombre_mat]=len(me.materials)
            me.materials.append(actor.materiales[nombre_mat])
        me.polygons.foreach_set('material_index',[indices[mat] for mat in self.m])
        for cara in me.polygons:
            cara.use_smooth=len(cara.vertices)==4
        me.update()
        ob=bpy.data.objects.new(nombre,me)
        actor.grupo.objects.link(ob)
        ob.hide_select=ob.hide_render=True
        actor.objetos.append(ob)
        return ob


def campana(x):
    """Perfil de una cresta del paño, de amplitud unitaria en el centro."""
    return 1./(1.+x*x)**2


def contorno(filas,z):
    """Interpolación cúbica local de la sección del patrón, en metros."""
    k=1
    while k<len(filas)-1 and z>filas[k][0]:
        k+=1
    a,b,c,d=filas[max(0,k-2)],filas[k-1],filas[k],filas[min(len(filas)-1,k+1)]
    h=c[0]-b[0]
    t=max(0.,min(1.,(z-b[0])/h))
    m=t*t*(3-2*t)
    return tuple(v+(w-v)*m+(w-u)*h/(c[0]-a[0])*t*(1-t)**2
                 -(x-v)*h/(d[0]-b[0])*t*t*(1-t) for u,v,w,x in zip(a[1:],b[1:],c[1:],d[1:]))


def trazo(g,puntos,radios,tono,n=8):
    """Tubo de sección variable para nudillos, remates y flecos."""
    puntos=[Vector(p) for p in puntos]
    filas=[]
    for j,(p,r) in enumerate(zip(puntos,radios)):
        w=(puntos[min(j+1,len(puntos)-1)]-puntos[max(j-1,0)]).normalized()
        u=w.orthogonal().normalized() if not j else (u-w*u.dot(w)).normalized()
        v=w.cross(u)
        filas.append([tuple(p+r*(cos(2*pi*i/n)*u+sin(2*pi*i/n)*v)) for i in range(n)])
    g.anillos(filas,tono)


def camiseta(g):
    # Espalda holgada, sin entallar. El cuerpo del tejido cuelga de los hombros,
    # recoge holgura a ambos lados de la cintura y vuelve a abrirse en la cadera.
    molde=((-0.066,.187,.143,.010),(-.049,.192,.147,.009),(.007,.186,.144,.006),
           (.066,.181,.139,.004),(.105,.178,.130,.003),(.168,.173,.126,-.001),
           (.258,.185,.128,-.008),(.345,.201,.13,-.011),(.403,.205,.127,-.007),
           (.450,.211,.119,.002),(.476,.203,.103,.002),(.494,.181,.090,.002),
           (.515,.134,.079,0.),(.537,.090,.067,0.))
    n=160
    anillos=[]
    alturas=[-.066,-.064,-.058,-.056]+[-.052+j*.006 for j in range(99)]+[.537]
    for z in alturas:
        rx,ry,dy=contorno(molde,z)
        suelto=max(0.,min(1.,1.-(z-.15)/.36))
        bajo=max(0.,1.-(z+.066)*3.2)
        fila=[]
        for i in range(n):
            a=2*pi*i/n
            c,b=cos(a),sin(a)
            u=rx*c
            # Líneas de tensión distintas a cada lado. El hundimiento sigue al pliegue.
            ond=.70*cos(3*a+.7)+.29*cos(a-.3)+.16*sin(7*a)
            pliegue=.0090*campana((z-.082-.039*ond+.011*sin(a*6-1.2))/.019)
            pliegue-=.0076*campana((z-.056-.038*ond+.014*sin(a*6-1.2))/.013)
            pliegue+=.012*campana((z-.150+.095*c-.025*sin(a*4+1.2))/.026)*(.5+.5*c)
            pliegue-=.0075*campana((z-.121+.095*c-.025*sin(a*4+1.2))/.018)*(.5+.5*c)
            pliegue+=.008*campana((z-.173-.064*c+.027*sin(a*3))/.017)*(.55-.44*c)
            pliegue+=.009*campana((z-.266-.107*c+.010*cos(5*a))/.018)*campana((c-.58)/.63)
            pliegue-=.007*campana((z-.281-.107*c+.010*cos(5*a))/.015)*campana((c-.58)/.63)
            pliegue+=.006*campana((z-.239+.154*c-.006*cos(3*a))/.019)*campana((c+.70)/.4)
            # Crestas largas y estrechas en la caída. Se dispersan hacia el dobladillo.
            f=a+.12*sin(z*7+a*2)+.031*cos(16*z+a*5)
            pliegue+=(.36+.64*suelto)*(.0052*sin(9*f+z*6)+.0036*sin(16*f-z*3)
                       +.0028*sin(21*f+.7)+.0016*sin(29*f+z*10))
            pliegue+=.005*campana((z-.405)/.083)*sin(12*a+.8)*abs(c)
            if b>0:
                # Omóplatos bajo la camiseta y canal de la columna.
                pliegue+=campana((z-.395)/.10)*(.01*campana((abs(u)-.103)/.068)-.009*campana(u/.061))
            # Sección ligeramente aplanada en el pecho y en la espalda.
            x=(rx+pliegue)*c*(1+.075*b*b)+.005*sin(z*9)*b
            y=dy+(ry+pliegue)*b*(1+.095*c*c)
            h=z+bajo*(-.014*b+.011*sin(3*a+.6)+.005*cos(7*a-.5)+.006*sin(a+.1))
            h+=.0035*sin(4*a+z*13)*suelto
            fila.append((x,y,h))
        anillos.append(fila)
    def color_tejido(k,i,n):
        # Réplica de aficionado 1996/97. El gran sello se sublima en dos tonos.
        u=abs(cos((i+.5)*2*pi/n))
        return 'azul' if u<.304 or u>.865 else 'blanco'
    g.anillos(anillos,color_tejido)
    # Pespunte doble siguiendo el paño, incluidos los pliegues.
    for k in (2,3):
        fila=anillos[k]
        g.hilo([*fila,fila[0]],.00078,'ribete',5)
    for i in (0,n//2):
        g.hilo([row[i] for row in anillos[:-22]],.0014,'marino',6)
    return anillos


def serigrafia(g,camisa):
    """Plantillas de tinta en coordenadas de la prenda, sin imágenes externas.

    Inspirada en la camiseta de aficionado de 1996/97, sin dorsal. Las letras se
    construyen con Bfont, incluida en Blender. La malla final no depende de curvas.
    """
    def punto(x,z,dorso=False,salto=.0011):
        lado=1 if dorso else -1
        a=acos(max(-1.,min(1.,-x*lado/.225)))
        if not dorso: a=2*pi-a
        u=a*len(camisa[0])/(2*pi)
        v=max(0.,min(len(camisa)-1.01,(z+.052)/.006+4))
        i,j=int(u),int(v)
        du,dv=u-i,v-j
        a,b=camisa[j],camisa[j+1]
        k=(i+1)%len(a)
        xyz=[(1-dv)*((1-du)*a[i][q]+du*a[k][q])+dv*((1-du)*b[i][q]+du*b[k][q]) for q in range(3)]
        xyz[1]+=lado*salto
        return tuple(xyz)

    def texto(cadena,ancho,alto,proyeccion,tono,dorso=False,salto=.002):
        curva=bpy.data.curves.new('Molde de imprenta','FONT')
        ob=bpy.data.objects.new('Molde de imprenta',curva)
        try:
            curva.body=cadena
            curva.resolution_u=3
            curva.fill_mode='FRONT'
            me=ob.to_mesh()
            xy=[tuple(v.co[:2]) for v in me.vertices]
            x0,x1=min(x for x,y in xy),max(x for x,y in xy)
            y0,y1=min(y for x,y in xy),max(y for x,y in xy)
            xy=[proyeccion(((x-x0)/(x1-x0)-.5)*ancho,((y-y0)/(y1-y0)-.5)*alto) for x,y in xy]
            # La diagonal de una N puede cruzar varios pliegues. Dividir su cara
            # antes de proyectarla mantiene el estampado unido a la tela.
            vertices={}
            def vert(p):
                if p not in vertices:
                    vertices[p]=len(g.v)
                    g.v.append(punto(*p,dorso,salto))
                return vertices[p]
            def triangulo(a,b,c):
                lados=[(a,b,c),(b,c,a),(c,a,b)]
                def d(t):
                    p,q,_=t
                    return (p[0]-q[0])**2+(p[1]-q[1])**2
                p,q,r=max(lados,key=d)
                if d((p,q,r))>.006**2:
                    m=((p[0]+q[0])*.5,(p[1]+q[1])*.5)
                    triangulo(p,m,r)
                    triangulo(m,q,r)
                else:
                    g.f.append((vert(p),vert(q),vert(r)))
                    g.m.append(tono((a[0]+b[0]+c[0])/3) if callable(tono) else tono)
            me.calc_loop_triangles()
            for tri in me.loop_triangles:
                triangulo(*(xy[i] for i in tri.vertices))
        finally:
            ob.to_mesh_clear()
            bpy.data.objects.remove(ob,do_unlink=True)
            bpy.data.curves.remove(curva)

    def fondo(x):
        return abs(x)<.225*cos(2*pi*32/160) or abs(x)>.225*cos(2*pi*13/160)
    def agua(poligono,dorso):
        # Se corta el dibujo en las mismas cinco franjas que la prenda.
        contornos=[poligono]
        for corte in (-.196,-.0695,.0695,.196):
            resto=[]
            for trozo in contornos:
                lados=[[],[]]
                for p,q in zip(trozo,trozo[1:]+trozo[:1]):
                    l=p[0]>corte
                    lados[l].append(p)
                    if (q[0]>corte)!=l:
                        cruce=(corte,p[1]+(corte-p[0])*(q[1]-p[1])/(q[0]-p[0]))
                        for parte in lados: parte.append(cruce)
                resto.extend(t for t in lados if len(t)>2)
            contornos=resto
        for t in contornos:
            k=len(g.v)
            g.v.extend(punto(x,z,dorso,.0009) for x,z in t)
            g.f.append(tuple(range(k,k+len(t))))
            g.m.append('agua_azul' if fondo(sum(x for x,z in t)/len(t)) else 'agua_blanca')
    # El borde circular y las barras diagonales son curvas recortadas. Los puntos
    # se proyectan sobre la misma camiseta triangulada que se usa durante el paseo.
    for dorso in (True,False):
        for i in range(120):
            a=i*pi/60.
            for j in range(8):
                r=.092+j*.005
                agua([(-.096+rr*cos(aa),.248+rr*sin(aa)) for aa,rr in
                    ((a,r),(a,r+.005),(a+pi/60,r+.005),(a+pi/60,r))],dorso)
        for centro in (-.071,-.024,.024,.071):
            for i in range(5):
                t0=centro+(i-2.5)*.0047
                for j in range(30):
                    u=-1+j/15
                    pts=[]
                    for t,q in ((t0,u),(t0+.0047,u),(t0+.0047,u+1/15),(t0,u+1/15)):
                        w=q*sqrt(max(0.,.088**2-t*t))
                        pts.append((-.096+.83*t+.558*w,.248-.558*t+.83*w))
                    agua(pts,dorso)

    # La marca de agua se invierte según la franja sobre la que se imprimió.
    for dorso in (False,True):
        for superior,cadena,ancho in ((True,'R.C.D. ESPANYOL',.265),(False,'DE BARCELONA',.262)):
            signo=1 if superior else -1
            def arco(x,y):
                a=signo*(pi/2-x/.112)
                return -.096+(.112+signo*y)*cos(a),.248+(.112+signo*y)*sin(a)
            def tinta(x):
                return 'azul' if abs(x)<.068 or abs(x)>.194 else 'blanco'
            texto(cadena,ancho,.024,arco,tinta,dorso)
    texto('R.C.D. Espanyol',.094,.013,lambda x,y:(x+.18*y,.449+y),'blanco',True)
    # Cartela del patrocinador de pecho y tres bandas de color.
    for i in range(32):
        x0=-.127+.254*i/32
        x1=x0+.254/32
        for j in range(16):
            z=.235+.006*j
            base=len(g.v)
            for x,h in ((x0,z),(x1,z),(x1,z+.006),(x0,z+.006)):
                g.v.append(punto(x,h,False,.0023))
            g.f.append((base,base+1,base+2,base+3))
            k=int(j-.90*sin(x0*28))
            g.m.append('blanco' if k<1 or k>11 else ('vivo' if k<=4 else 'tinta_oro' if k<=7 else 'tinta_verde'))
    for dx,dy in ((-.0025,-.0025),(.0025,-.0025),(0,.0025),(0.,0.)):
        fondo=bool(dx or dy)
        texto('DANI',.224,.065,lambda x,y:(x+dx,.284+y+dy),
              'tinta' if fondo else 'tinta_roja',False,.004 if fondo else .0055)
    # Escote, tapeta de canalé y puntas de polo. Todas las líneas apoyan
    # sobre el mismo contorno frontal, incluso en los pliegues bajo la clavícula.
    for lado in (-1,1):
        for j in range(22):
            for i in range(10):
                base=len(g.v)
                for q,l in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
                    t=l/22.
                    x=lado*(.007+.077*t)*(q/10)
                    z=.428+.108*t
                    g.v.append(punto(x,z,False,.0019))
                g.f.append(tuple((base+r) for r in ((0,1,2,3) if lado==1 else (0,3,2,1))))
                g.m.append('blanco' if j>4 and i<8 else 'marino')
        for j in range(19):
            for i in range(11):
                base=len(g.v)
                for q,l in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
                    t=l/19.
                    u=q/11.
                    x=lado*(.041+.041*t+(.087-.021*t)*u)
                    z=.424+.103*t+.045*(1.-t)*u
                    g.v.append(punto(x,z,False,.005+.011*(1-u)**2*(1-t)+.004*sin(pi*u)))
                g.f.append(tuple((base+r) for r in ((0,1,2,3) if lado==1 else (0,3,2,1))))
                g.m.append('blanco' if i==1 else 'marino' if i==0 else 'azul')
        g.hilo([punto(lado*(.004+.061*i/16),.409+.101*i/16,False,.0038) for i in range(17)],.005,'marino')
    texto('PUMA',.052,.014,lambda x,y:(x-.089,.391+y),'tinta')
    # Bordado del pecho, a la izquierda del portador.
    for radio,salto,tono in ((.029,.0023,'tinta'),(.026,.0032,'tinta_roja'),(.019,.0041,'blanco')):
        base=len(g.v)
        g.v.append(punto(.091,.394,False,salto))
        for i in range(36):
            a=2*pi*i/36
            g.v.append(punto(.091+radio*cos(a),.394+radio*sin(a),False,salto))
            g.f.append((base,base+1+i,base+1+(i+1)%36))
            g.m.append(tono)
    for k in (-1,0,1):
        v=k*.011
        l=sqrt(.017**2-v*v)
        g.hilo([punto(.091+.707*(t+v),.394+.707*(t-v),False,.0055) for t in (-l,0,l)],.0031,'azul')
    g.hilo([punto(.091+x,.422+z,False,.004) for x,z in
            ((-.011,0),(-.016,.012),(-.006,.006),(0,.017),(.006,.006),(.016,.012),(.011,0),(-.011,0))],.0024,'tinta_oro')


def cuello(g):
    # Polo abierto y puños de canalé. Las dos puntas se apoyan en las clavículas.
    filas=[]
    for k in range(9):
        fila=[]
        t=k/8
        for i in range(50):
            a=2*pi*i/49
            u=.68+(2*pi-1.36)*i/49
            x,y=sin(u),-cos(u)
            delantera=max(0.,-y)
            fila.append((x*(.082+.018*t),y*(.077+.013*t)+.003,
                         .551-.040*t-.064*delantera**3*(.5+t*.5)+.004*sin(3*a)))
        filas.append(fila)
    for j in range(8):
        for i in range(49):
            k=len(g.v)
            g.v.extend([filas[j][i],filas[j+1][i],filas[j+1][i+1],filas[j][i+1]])
            g.f.append((k,k+1,k+2,k+3))
            g.m.append('blanco' if j==6 else 'marino' if j==7 else 'azul')


def bufanda(g,camisa):
    # Tira abierta. La cara interna rodea la nuca y se dobla sobre los hombros.
    # El tramo superior de cada lado se arquea hacia atrás, sin remates en pico.
    for s in (-1,1):
        filas=[]
        n=24
        z0=.185 if s==1 else .216
        for j in range(69):
            t=min(1.,j/48)
            v=max(0.,(j-48)/20.)
            z=z0+t*(.475-z0)
            base=camisa[min(len(camisa)-1,round((z+.052)/.006)+4)]
            fila=[]
            for i in range(n):
                a=2*pi*i/n
                u=cos(a)
                x=s*(.152-.009*t-.012*t**5+.004*cos(4*t+s))+.027*u
                ref=min(base[len(base)//2:],key=lambda q:abs(q[0]-x))
                y=ref[1]-.021+.003*cos(7*u+t*5)+.005*sin(a)-.005*u*sin(4*t)
                y=y*(1.-t**6)+(-.096+s*.021*u+.005*sin(a))*t**6
                h=z+(.010*u+.0027*sin(7*u+6*t))*(1-t)
                if v:
                    # Curva de Bézier que deja plano el extremo bajo el cuello trasero.
                    x=(1.-v**3)*x+s*.015*v**3
                    y+=.177*(.5-.5*cos(pi*v))-.021*s*u*v
                    h+=.039*sin(pi*v)+.009*v-s*.012*u*sin(pi*v)-.003*u*u
                fila.append((x,y,h))
            filas.append(fila)
        def banda(k,i,n):
            if k>47: return 'punto'
            return ('marino','punto_claro','punto_claro','punto','punto','punto','punto',
                    'punto','punto','punto_claro','punto_claro','punto_claro','punto_claro',
                    'punto_claro','punto','punto')[((k-1)+2*(s>0))%16]
        g.anillos(filas,banda)
        for i in (0,n//2):
            g.hilo([fila[i] for fila in filas],.001,'punto_claro',5)
        for j in range(13):
            x,y,h=filas[0][j]
            v=.026+.008*cos(3.4*j)
            trazo(g,[(x,y,h+.002),(x+.002*sin(j),y-.003,h-v*.3),
                (x+.004*cos(4*j),y-.007,h-v*.77),(x+.006*sin(7*j),y-.009,h-v)],
                (.0019,.0023,.0015,.0006),'punto' if j%3==0 else 'punto_claro',6)


def torso():
    g=Forma()
    g.perfil([(-.101,.107,.069),(-.088,.14,.099),(-.066,.153,.12),
              (-.012,.157,.119),(.054,.147,.109)],'vaquero')
    camisa=camiseta(g)
    g.perfil([(.50,.079,.074),(.535,.082,.072),(.539,.081,.072),(.546,.073,.069),
              (.552,.070,.066),(.554,.068,.064)],'blanco',48)
    serigrafia(g,camisa)
    cuello(g)
    bufanda(g,camisa)
    return g


def acabado():
    import importlib.util
    from pathlib import Path
    spec=importlib.util.spec_from_file_location('sarria_retrato', Path(__file__).with_name('retrato.py'))
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def vaqueros(g,s,arriba):
    # Corte recto noventero. Rodilla, gemelo, boca de pernera y talón tienen
    # secciones diferentes. Los pliegues del denim se concentran en la corva.
    if arriba:
        molde=((- .511,.033,.039,0.),(-.483,.062,.070,.003),(-.449,.066,.074,-.003),
            (-.420,.07,.074,-.004),(-.378,.068,.078,-.004),(-.310,.072,.091,-.007),
            (-.22,.081,.102,-.006),(-.145,.086,.108,-.004),(-.092,.087,.115,.003),
            (-.045,.087,.109,.006),(.014,.080,.085,.004),(.075,.045,.051,0.))
        alturas=[-.511+j*.008 for j in range(74)]
    else:
        molde=((- .447,.065,.074,0.),(-.421,.067,.073,.001),(-.39,.070,.081,.007),
              (-.333,.064,.076,.008),(-.267,.062,.069,.013),(-.21,.066,.073,.014),
              (-.16,.071,.079,.016),(-.113,.072,.082,.012),(-.078,.068,.078,.003),
              (-.04,.066,.07,-.001),(-.011,.064,.072,.001),(.031,.056,.062,0.),(.058,.041,.043,0.))
        alturas=[-.447,-.444,-.438]+[-.435+j*.006 for j in range(83)]
    n=36
    filas=[]
    for z in alturas:
        rx,ry,y=contorno(molde,z)
        fila=[]
        for i in range(n):
            a=i*2*pi/n
            c,b=cos(a),sin(a)
            dr=.0026*sin(6*a+z*6+s)+.0017*sin(11*a+z*11)
            h=z
            if arriba:
                # Corva y pliegues de tensión desde la cadera hacia el interior.
                dr+=.007*(.55+.44*b)*sin(118*z+3*c*s)*campana((z+.398)/.08)
                dr+=.0041*campana((z+.263+.102*c*s)/.022)-.006*campana((z+.222+.077*c*s)/.029)
                dr+=.006*campana((z+.133-.045*c*s)/.019)*(.55-.45*b)
                dr-=.006*campana((z+.148-.045*c*s)/.014)*(.51-.49*b)
                dr+=.004*(.7*sin(8*a+z*12)+.22*cos(3*a-z*7))*campana((z+.245)/.235)
            else:
                f=z+.018*s*c-.016*sin(2*a+z*4)
                dr+=.0085*sin(97*f+.6*s)*campana((z+.385)/.091)
                dr+=.0055*sin(123*z-3.4*c-.7*s)*campana((z+.074)/.074)*(.68+.32*b)
                dr+=.009*campana((z+.326+.054*c*s+.013*b)/.023)-.006*campana((z+.285+.049*c*s+.011*b)/.021)
                dr+=.003*sin(5*a+.8+9*z)
                h+=campana((z+.423)/.10)*(.012*sin(a*3+s)+.008*cos(a*5+1)-.014*b)
            fila.append(((rx+dr)*c,y+(ry+dr)*b,h))
        filas.append(fila)
    g.anillos(filas,lambda k,i,n: 'tejido' if k<=2 and not arriba else 'vaquero')
    # Pespunte exterior, discreto y doble. Bolsillo cosido sobre la curva del muslo.
    idx=0 if s==1 else n//2
    for delta,tono,radio in ((0,'tejido',.0017),(.004,'hilo',.00068)):
        g.hilo([(row[idx][0],row[idx][1]+delta,row[idx][2]) for row in filas[3:-5]],radio,tono,5)
    if arriba:
        curvas=[]
        for j in range(9):
            fila=[]
            for i in range(3,16):
                u=(i-9)/6
                z=-.169+.033*abs(u)+(j/8)*(.12-.033*abs(u))+.004*s*u
                k=(z+.511)/.008
                a,b=filas[int(k)][i],filas[int(k)+1][i]
                p=tuple((x+(y-x)*(k-int(k))) for x,y in zip(a,b))
                fila.append((p[0]*1.018,p[1]*1.026,p[2]))
            curvas.append(fila)
        for j,fila in enumerate(curvas):
            base=len(g.v)
            g.v.extend(fila)
            if j:
                for i in range(len(fila)-1):
                    q=base+i
                    g.f.append((q-13,q-12,q+1,q))
                    g.m.append('tejido' if j==8 else 'vaquero')
        g.hilo([r[0] for r in curvas[::-1]]+curvas[0][1:-1]+[r[-1] for r in curvas],.0011,'hilo',5)
        for k in (3,7):
            g.hilo(curvas[k],.00089,'hilo',5)
    else:
        g.hilo(filas[2]+[filas[2][0]],.001,'hilo',5)


def deportivas(g,s):
    # Horma de tenis con puntera más ancha que el talón, suela de goma,
    # contrafuerte, paneles de piel, ojales y cordones cruzados.
    g.perfil([(-.037,.037,.044),(.042,.033,.039),(.064,.031,.039)],'lona')
    horma=((- .08,.050,.128,-.043),(-.076,.053,.136,-.044),(-.069,.055,.138,-.044),
        (-.065,.055,.138,-.044),(-.056,.055,.138,-.044),(-.05,.054,.137,-.044),
        (-.047,.053,.136,-.044),(-.042,.052,.135,-.044),(-.025,.051,.132,-.044),
        (-.016,.050,.128,-.043),(-.007,.049,.111,-.034),(.003,.048,.095,-.021),
        (.019,.047,.077,-.01),(.037,.045,.068,-.003),(.055,.041,.059,.003))
    n=40
    filas=[]
    for z,rx,ry,y0 in horma:
        fila=[]
        for i in range(n):
            a=i*2*pi/n
            c,b=cos(a),sin(a)
            x=rx*c*(1+.48*b*b-.12*b)-.006*s*b*b*max(0.,-b)
            y=y0+ry*b
            h=z+.013*max(0.,-b)**6+.004*max(0.,b)**4
            fila.append((x,y,h))
        filas.append(fila)
    def panel(k,i,n):
        a=(i+.5)*2*pi/n
        if k<3: return 'goma'
        if k==3: return 'talon'
        if k<6: return 'suela'
        if k==6: return 'lona'
        if sin(a)>.75 and k>7: return 'talon'
        if sin(a)<-.8 and k<10: return 'cuero'
        if sin(a)<-.85 and k>=11: return 'lona'
        return 'blanco'
    g.anillos(filas,panel)
    for k in (6,9):
        g.hilo(filas[k]+[filas[k][0]],.0013,'ribete',5)
    for k in (1,-1):
        g.hilo([(k*.047,-.113,-.030),(k*.053,-.067,-.026),(k*.052,-.031,-.018),
                (k*.051,.003,-.004),(k*.048,.031,.015)],.0037,'talon')
        g.hilo([(k*.047,-.103,-.035),(k*.053,-.062,-.033),(k*.052,-.031,-.025),
                (k*.051,.003,-.011),(k*.048,.031,.008)],.0016,'vivo')
    # Lengüeta y cinco pares de ojales.
    for j in range(5):
        for k in (-1,1):
            y=-.127+j*.014
            z=-.004+j*.009
            g.ovalo(.026*k,y,z,.004,.004,.002,'ojal',8)
            g.hilo([(.027*k,y,z),(0,y+.007,z+.009),(-.026*k,y+.014,z+.008)],.0024,'lona',6)
    g.hilo([(-.018,.072,-.002),(0,.078,-.003),(.018,.072,-.002)],.003,'lona')
    g.hilo([(-.018,.068,.003),(0,.074,.001),(.018,.068,.003)],.0015,'vivo')


def manga(g,s):
    g.perfil([(-.349,.020,.022,0,.007),(-.336,.032,.037,0,.005),(-.315,.037,.043,0,.004),
        (-.296,.039,.044,0,.003),(-.267,.043,.042,0,-.002),(-.236,.045,.047,0,-.003),
        (-.196,.048,.055,0,-.006),(-.142,.052,.058,0,-.005)],'piel',24)
    patron=((- .256,.069,.081,.001),(-.249,.071,.084,.001),(-.211,.071,.085,.002),
        (-.168,.073,.084,.002),(-.121,.072,.085,.001),(-.077,.074,.091,-.005),
        (-.049,.075,.094,-.010),(-.015,.077,.091,-.017),(.015,.070,.083,-.036),
        (.033,.059,.070,-.055),(.057,.038,.045,-.077))
    alturas=[-.256,-.253,-.247]+[-.242+.006*j for j in range(51)]
    filas=[]
    n=48
    for z in alturas:
        rx,ry,x=contorno(patron,z)
        fila=[]
        for i in range(n):
            a=2*pi*i/n
            c,b=cos(a),sin(a)
            t=max(0.,min(1.,-z/.19))
            dr=.0036*sin(6*a+9*z+s)+.0024*sin(11*a-11*z)+.0032*sin(4*a+s+12*z)
            dr+=(.008*campana((z+.137+.046*c*s+.02*b)/.020)
                -.007*campana((z+.162+.054*c*s+.02*b)/.016))*(.74-.26*c*s)
            dr+=.005*campana((z+.066+.037*c*s-.019*b)/.021)
            fila.append((x*s+(rx+dr)*c,(ry+dr)*b,.008*t*sin(3*a+s)+z-.013*c*s*t))
        filas.append(fila)
    def panel(k,i,n):
        c=cos(2*pi*(i+.5)/n)*s
        if k<=2: return 'marino' if k==1 else 'azul'
        if k>42: return 'blanco'
        if .75<c<.83: return 'azul'
        return 'blanco' if c>.54 or c<-.6 else 'azul'
    g.anillos(filas,panel)
    g.hilo(filas[2]+[filas[2][0]],.0011,'ribete',5)
    g.hilo(filas[42]+[filas[42][0]],.0014,'azul',6)
    for i in ((5,43) if s>0 else (19,29)):
        g.hilo([row[i] for row in filas[1:43]],.002,'azul',6)


def antebrazo(g,s):
    # Masa del braquiorradial, estrechamiento del carpo y nudillos diferenciados.
    g.perfil([(-.254,.022,.029,-s*.003,-.004),(-.232,.023,.03,-s*.003,-.004),
            (-.211,.025,.029,-s*.002,-.003),(-.171,.026,.032,0,-.002),
            (-.131,.033,.039,s*.003,-.003),(-.094,.038,.044,s*.004,-.002),
            (-.069,.040,.046,s*.003,.001),(-.042,.041,.044,s*.002,.003),
            (-.022,.038,.042,0,.005),(.009,.034,.039,0,.006),(.029,.023,.027,0,.007)],'piel',24)
    g.perfil([(-.321,.014,.030,-s*.006,-.003),(-.309,.021,.039,-s*.004,-.005),
              (-.292,.021,.041,-s*.003,-.006),(-.278,.020,.038,-s*.003,-.006),
              (-.252,.021,.031,-s*.003,-.005),(-.226,.021,.028,-s*.002,-.004)],'piel',20)
    for j,(largo,ancho) in enumerate(((.072,.0091),(.079,.0095),(.072,.0089),(.056,.0074))):
        y=-.034+.0185*j
        z=-.303+.004*cos(1.6*j)
        cierre=.034+.004*j
        trazo(g,[(0,y,z+.006),(-.001*s,y,z-.009),(-.005*s,y+.001,z-.36*largo),
             (-.014*s,y+.001,z-.66*largo),(-s*(cierre-.01),y-.002,z-.90*largo),
             (-s*cierre,y-.004,z-largo),(-s*(cierre+.004),y-.004,z-largo+.001)],
             [ancho*t for t in (1.,1.1,.93,.95,.82,.72,.28)],'piel',10)
        g.ovalo(-s*(cierre-.013),y-.002,z-largo-.001,.006,.0057,.0014,'unha',8)
        trazo(g,[(.013*s,y,z),(.017*s,y*.86,z+.026),(.016*s,y*.67,z+.050)],
              (.002,.0013,.0006),'piel',6)
    trazo(g,[(-s*.009,-.022,-.266),(-s*.014,-.033,-.286),(-s*.022,-.046,-.302),
              (-s*.031,-.048,-.318),(-s*.038,-.044,-.329),(-s*.038,-.044,-.333)],
             (.014,.0145,.011,.0105,.009,.004),'piel',10)
    if s==1:
        g.perfil([(-.232,.027,.035,-.002,-.004),(-.209,.029,.036,-.002,-.004)],'marino')
        g.ovalo(.027,-.003,-.221,.006,.018,.018,'ojal')
        g.ovalo(.033,-.003,-.221,.002,.015,.015,'sombra')
        g.hilo([(.035,-.012,-.220),(.035,-.003,-.221),(.035,.002,-.214)],.001,'blanco')


def extremidad(parte,s):
    g=Forma()
    if parte in ('muslo','pierna'): vaqueros(g,s,parte=='muslo')
    elif parte=='pie': deportivas(g,s)
    elif parte=='brazo': manga(g,s)
    elif parte=='antebrazo': antebrazo(g,s)
    return g


def trasladar(x,y,z):
    return Matrix.Translation((x,y,z))


def rotar(a,eje='X'):
    return Matrix.Rotation(a,4,eje)


class Aficionado:
    def __init__(self, escena):
        self.grupo=bpy.data.collections.new('Visita temporal · Aficionado')
        escena.collection.children.link(self.grupo)
        self.objetos=[]
        self.mallas=[]
        self.materiales={}
        self.texturas={}
        self.retrato=acabado()
        self.visible=True
        try:
            for k,v in PALETA.items():
                mat=bpy.data.materials.new('Paseo · '+k)
                mat.diffuse_color=color(v)
                mat.roughness=.78
                self.materiales[k]=mat
            self.torso=torso().crear(self,'Camiseta y bufanda')
            self.cabeza=self.retrato.cabeza(self)
            self.retrato.vestir(self)
            self.miembros={s:[extremidad(p,s).crear(self,'Aficionado · '+p)
                        for p in ('muslo','pierna','pie','brazo','antebrazo')] for s in (-1,1)}
        except Exception:
            self.cerrar()
            raise

    def situar(self,r,visible):
        if visible!=self.visible:
            for ob in self.objetos:
                ob.hide_viewport=not visible
            self.visible=visible
        if not visible:
            return
        sentado=getattr(r,'sentado',False)
        fase,mezcla=r.paso,min(1.3,r.ritmo)
        if sentado:
            mezcla=0.
            altura=r.z+getattr(r,'altura_asiento',.44)+.105
            inclinacion=.182
        else:
            # La pelvis desciende en el doble apoyo y se desplaza al pie de carga.
            altura=r.z+.936-.030*mezcla*sin(fase)**2
            inclinacion=.025+.052*mezcla+.14*max(0.,mezcla-1.)
        reposo=0. if sentado else max(0.,1.-mezcla)
        lateral=.022*reposo-.019*mezcla*cos(fase)
        origen=trasladar(r.pos.x,r.pos.y,altura) @ rotar(r.cuerpo,'Z') @ trasladar(lateral,0,0)
        tronco=(origen @ rotar(.088*mezcla*sin(fase)+.056*reposo,'Z') @
                rotar(-.043*reposo+.034*mezcla*cos(fase+.31),'Y') @ rotar(inclinacion))
        self.torso.matrix_world=tronco
        cuello=r.giro-r.cuerpo
        self.cabeza.matrix_world=(tronco @ trasladar(0,-.014,.623) @
            rotar(max(-.83,min(.83,atan2(sin(cuello),cos(cuello)))),'Z') @
            rotar(-inclinacion*.81-r.inclinacion*.36) @ trasladar(0,0,.070))
        for s,(muslo,pierna,pie,brazo,mano) in self.miembros.items():
            avance=sin(fase)*s*mezcla
            vuelo=max(0.,cos(fase)*s)*mezcla
            cadera=origen @ trasladar(.083*s,0,0)
            if sentado:
                y=-.237-.004*s
                h=altura-r.z-.08
                balanceo=0.
            else:
                # Dos apoyos por ciclo, con velocidad casi constante respecto al suelo.
                # La pierna de apoyo recorre el suelo a velocidad uniforme. La de
                # retorno acelera hacia delante, levanta el pie y amortigua la llegada.
                phi=atan2(s*cos(fase),s*sin(fase))
                u=abs(phi)/pi
                t=u*u*(3.-2.*u) if phi>0. else u
                y=(2.*t-1.)*(.3725*min(1.,mezcla)+.45*max(0.,mezcla-1.))+.051*s*reposo
                punto=cadera @ Vector((0,y,0))
                punto.z=r.pos.z
                cota=r.terreno.apoyo(punto,.335,.40)
                if cota is None:
                    cota=r.pos.z
                h=max(.34,altura-cota-.08-.108*vuelo)
                balanceo=-.43*vuelo*avance
            # Rodilla anterior: los ejes de ambos segmentos se tocan en toda la zancada.
            d=sqrt(h*h+y*y)
            # Con los dos pies quietos se relajan las piernas casi extendidas.
            largo=.896 if sentado else .86+.036*min(1.,mezcla)
            escala=max(largo,d)/.896
            flex=acos(min(1.,d/largo))
            ang=atan2(y,h)
            estirar=Matrix.Diagonal((1.,1.,escala,1.))
            muslo.matrix_world=cadera @ rotar(ang-flex) @ estirar
            rodilla=cadera @ rotar(ang-flex) @ trasladar(0,0,-.448*escala)
            pierna.matrix_world=rodilla @ rotar(2*flex) @ estirar
            pie.matrix_world=cadera @ trasladar(0,y,-h) @ rotar((.081+.052*reposo)*s,'Z') @ rotar(balanceo)
            hombro=tronco @ trasladar(.194*s,-.005,.435+.004*s)
            if sentado:
                # Codos próximos a las caderas y manos descansando sobre los muslos.
                brazo.matrix_world=hombro @ rotar(-inclinacion-.064) @ rotar(-.047*s,'Y')
                codo=brazo.matrix_world.translation + brazo.matrix_world.to_3x3() @ Vector((0,0,-.309))
                mano.matrix_world=Matrix.Translation(codo) @ rotar(r.cuerpo-.36*s,'Z') @ rotar(-1.524+(getattr(r,'altura_asiento',.44)-.36)*2.35)
            else:
                brazo.matrix_world=(hombro @ rotar(-(.095+.011*s+.03*mezcla)*s,'Y') @
                                    rotar(.119+.063*s*reposo+.42*avance))
                mano.matrix_world=(brazo.matrix_world @ trasladar(0,0,-.309) @
                    rotar(-.27-.05*s*reposo-.22*mezcla-.9*max(0.,mezcla-1.)) @
                    rotar(.066*s,'Y') @ rotar(.32*s,'Z'))

    def cerrar(self):
        for ob in self.objetos:
            bpy.data.objects.remove(ob,do_unlink=True)
        for me in self.mallas:
            if not me.users: bpy.data.meshes.remove(me)
        for mat in self.materiales.values():
            if not mat.users: bpy.data.materials.remove(mat)
        for imagen in self.texturas.values():
            if not imagen.users: bpy.data.images.remove(imagen)
        self.texturas.clear()
        bpy.data.collections.remove(self.grupo)
