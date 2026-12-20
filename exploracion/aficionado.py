"""Aficionado de Sarrià. Doce piezas, reutilizables en el visor y en las fotos."""
from math import sin, cos, pi, sqrt, atan2, acos, exp, ceil
from mathutils import Vector, Matrix
import bpy
from random import Random

PALETA = {
    'marino':'14284C', 'azul':'1655AD', 'vivo':'3576C2', 'blanco':'F2F1E9',
    'pelo':'2E201C', 'mechon':'4B332A', 'piel':'B97C5C', 'mejilla':'A9664F',
    'raiz':'1F1514', 'puntas':'694635', 'tejano':'3E5575', 'hilo':'98805A',
    'oro':'FFCE51', 'grana':'CE332D', 'escudo':'1283BD', 'bordado':'DBE1D6',
    'sarga':'265390', 'pespunte':'5578A8', 'canale':'142C51', 'lana':'164381',
    'nieve':'E2DFD0', 'oscuro':'0F2342',
    'sombra':'3E2723', 'labio':'8F4F3B', 'vaquero':'344C68', 'costura':'516A88',
    'tejido':'334965', 'suela':'B5BAB7',  'goma':'252C36',
    'lona':'D6D8D2', 'ojal':'939891',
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

    def perfil(self, filas, tono, n=24, pliegue=None, paso=None):
        # Los anillos auxiliares dan resolución a los pliegues conservando
        # el índice de cada banda de la prenda y sus límites de color.
        if paso:
            fuente=[tuple(f) if len(f)==5 else (*f,0.,0.) for f in filas]
            filas=[fuente[0]]
            bandas=[0]
            for k,(f,g) in enumerate(zip(fuente,fuente[1:]),1):
                m=ceil((g[0]-f[0])/paso)
                for j in range(1,m+1):
                    filas.append(tuple(u+(v-u)*j/m for u,v in zip(f,g)))
                    bandas.append(k)
            if callable(tono):
                original=tono
                tono=lambda k,i,n:original(bandas[k],i,n)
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
        return curvas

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
            r=radio[k] if isinstance(radio,tuple) else radio
            anillos.append([tuple(centro+r*(cos(2*pi*i/n)*u+sin(2*pi*i/n)*v)) for i in range(n)])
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


def pliegue(t):
    """Cresta redonda y valle desplazado, con decaimiento a ambos lados."""
    return exp(-t*t)-.63*exp(-1.45*(t+1.5)**2)


def bordar_escudo(g, situar):
    """Parche de gorra inspirado en el blasón de 1995. Bordado, sin mapa externo."""
    # El disco se adapta a la curvatura de la tela. Las tres franjas quedan
    # recortadas con precisión por el aro, incluso en una foto cercana.
    def circulo(r,z,tono):
        g.hilo([situar(r*cos(j*pi/24),r*sin(j*pi/24),z)
                for j in range(49)],.00075,tono,5)
    def disco(r,h,tono):
        g.anillos([[situar(r*cos(j*pi/24),r*sin(j*pi/24),d)
                   for j in range(48)] for d in (h,h+.00065)],tono)
    disco(1.,.0012,'grana')
    # Una superficie curva construida fila a fila evita que el distintivo
    # atraviese los paneles de la gorra.
    for k in range(36):
        t=-.995+k*1.99/36
        u=t+1.99/36
        def franja(v,h):
            w=sqrt(max(0.,1.-v*v))
            return [situar(.473*(v+q),.473*(q-v),h) for q in (-w,w)]
        tono='escudo' if abs((t+u)*.5)<.222 or .389<abs((t+u)*.5)<.834 else 'bordado'
        fila=franja(t,.0035)+franja(u,.0035)[::-1]
        g.anillos([franja(t,.0025)+franja(u,.0025)[::-1],fila],tono)
    circulo(1.,.002,'oro')
    circulo(.685,.003,'bordado')
    for j in range(28):
        a=2*pi*j/28
        g.hilo([situar(r*cos(a),r*sin(a),.0024) for r in (.776,.904)],.00047,'oro',5)
    for i in (-1,0,1):
        g.hilo([situar(.31*i+.239*cos(j*pi/10),1.065+.432*sin(j*pi/10),.002)
                for j in range(11)],.00108,'oro',6)
    g.hilo([situar(x,1.065-.108*x*x,.002) for x in (-.48,0,.48)],.0014,'oro')
    g.hilo([situar(0,z,.002) for z in (1.18,1.69)],.0009,'oro')


def torso():
    g=Forma()
    g.perfil([(-.097,.104,.076),(-.082,.138,.104),(-.046,.155,.116),
              (.011,.154,.117),(.081,.138,.102)],'vaquero')
    # Camiseta holgada, dobladillo algo caído en la espalda y tejido recogido a la cintura.
    def rayas(k,i,n):
        if k==1: return 'marino'
        if k==2: return 'vivo'
        u=abs(cos((i+.5)*2*pi/n))
        return 'azul' if u<.22 or .60<u<.94 else 'blanco'
    def tela(a,z):
        # Arrugas que arrancan en la sisa, tensión sobre los omóplatos y
        # bolsas oblicuas concentradas en la cintura.
        x,y=cos(a),sin(a)
        bajo=max(0.,1.-z*3.7)
        lateral=abs(x)
        f=(.0053*sin(11*a+z*4)+.003*cos(18*a-z*4)+.0039*sin(7*a-3*z))
        f*=max(.32,1.2-1.9*z)
        f+=.0037*sin(22*a+3.1*sin(z*9)+.8*sin(6*a))*(.34+lateral*.66)
        f+=.0025*cos(36*a-9*z)*(.3+bajo)
        for h,p,ancho,alto in ((.053,.049,.014,.010),(.112,-.058,.019,.012),
                (.183,-.086,.021,.010),(.265,.105,.017,.008),(.35,.077,.015,.008)):
            t=(z-h-p*x-.022*sin(3*a+13*h)-.009*cos(6*a+h*8))/ancho
            f+=alto*pliegue(t)*(.43+.57*abs(sin(a+h*10)))
        f+=.009*pliegue((z-.349+.12*(1.-lateral)-.014*sin(a*4))/.017)*lateral
        f-=.009*exp(-((x-.038)/.15)**2)*exp(-((z-.35)/.12)**2)*max(y,0.)
        return f, bajo*(.007*sin(5*a-4*z)-.016*y+.004*sin(11*a))
    g.perfil([(-.026,.186,.147),(-.020,.188,.148),(-.017,.188,.148),
              (.016,.184,.146),(.042,.181,.141),(.054,.176,.137),
              (.069,.178,.140),(.079,.178,.139),(.105,.172,.13),
              (.119,.169,.126),(.131,.172,.129),(.184,.170,.125),
              (.245,.172,.127,0,-.004),(.309,.183,.130,0,-.008),
              (.365,.195,.134,0,-.013),(.403,.201,.128,0,-.011),
              (.439,.218,.116,0,-.004),(.467,.221,.102),
              (.49,.202,.091),(.516,.142,.078),(.544,.089,.070)],rayas,120,tela,.0055)
    # El cuello se solapa con la nuca incluso al mirar hacia arriba.
    g.perfil([(.46,.097,.084),(.525,.077,.073),(.565,.065,.065,0,-.005),
              (.618,.061,.066,0,-.009),(.678,.066,.071,0,-.012)],'piel')
    # Bufanda de punto, con caída continua por delante y flecos irregulares.
    def vuelta(a,z):
        return (.004*cos(a*7+z*26)+.002*sin(11*a+z*8)+.0012*sin(54*a),
                .016*sin(2*a+.2)+.007*cos(3*a+1)+.009*sin(a)+.004*sin(4*a+18*z))
    vueltas=[(.483,.136,.114),(.493,.141,.122),(.503,.139,.121),
             (.509,.136,.117),(.516,.139,.119),(.532,.128,.110),
             (.542,.125,.111),(.546,.126,.112),(.55,.124,.110),
             (.565,.120,.105),(.572,.123,.105),(.58,.120,.103),
             (.588,.107,.096),(.592,.103,.089)]
    bandas=('canale','lana','canale','nieve','lana','nieve','canale','nieve',
            'lana','canale','lana','nieve','canale')
    g.perfil(vueltas,lambda k,i,n: bandas[k-1],128,vuelta,.004)
    # Cadeneta del tejido en los dos cantos, con dos vueltas superpuestas.
    for k in (1,6,10):
        z,rx,ry=vueltas[k]
        def punto(a):
            dr,dz=vuelta(a,z)
            return ((rx+dr)*cos(a),(ry+dr)*sin(a),z+dz)
        g.hilo([punto(j*pi/80) for j in range(161)],.00155,'canale',5)
    for lado in (-1,1):
        extremo=.185 if lado==1 else .256
        filas=[]
        for j in range(15):
            u=j/14.
            z=extremo+(.557-extremo)*u
            x=lado*(.062+.018*(1.-u)+.006*sin(6*u+lado))
            y=-.138-.009*sin(4*u)+.043*max(0.,(u-.73)/.27)
            filas.append((z,.041,.011,x,y))
        g.perfil(filas,lambda k,i,n: ('blanco','blanco','azul','azul','marino','azul')[k%6],20)
        _,_,_,x,y=filas[0]
        for j in range(11):
            a=x+(j-5)*.0069
            g.hilo([(a,y,extremo+.003),(a+.002*sin(j),y-.003,extremo-.013),
                    (a+.004*sin(j*3),y-.006,extremo-.028-.005*sin(j))],.0027,'blanco')
    # Galones planos siguiendo la caída del hombro y pespuntes del bajo.
    for s in (-1,1):
        for y,tono in ((.021,'blanco'),(.012,'vivo'),(.002,'blanco')):
            g.hilo([(s*.103,y,.537),(s*.144,y,.515),(s*.181,y,.500),
                    (s*.210,y,.484),(s*.224,y,.464)],.0021,tono)
    for z in (-.020,-.015):
        def borde(a):
            dr,dz=tela(a,z)
            return ((.188+dr)*cos(a),(.148+dr)*sin(a),z+dz)
        g.hilo([borde(j*pi/60) for j in range(121)],.00115,'marino',5)
    return g


def cabeza():
    g=Forma()
    # Mandíbula, pómulos, frente y cráneo. Orejas y rasgos en relieve.
    g.perfil([(-.115,.028,.037,0,-.055),(-.106,.047,.054,0,-.045),
              (-.092,.060,.069,0,-.032),(-.078,.067,.078,0,-.022),
              (-.043,.073,.091,0,-.010),(-.023,.079,.094,0,-.006),
              (-.005,.078,.093,0,-.003),(.018,.078,.097),(.04,.081,.098),
              (.076,.079,.089),(.108,.062,.070),(.125,.028,.038)],'piel',32)
    # Pelo corto a capas. La base se estrecha hacia la nuca, los mechones
    # recorren el cráneo y acaban en puntas irregulares por detrás de las orejas.
    g.perfil([(-.093,.030,.027,0,.036),(-.082,.048,.040,0,.038),
              (-.067,.061,.049,0,.041),(-.039,.077,.061,0,.041),
              (.003,.083,.078,0,.030),(.04,.087,.084,0,.023),
              (.077,.082,.077,0,.015),(.12,.048,.046)],'raiz',48)
    rnd=Random(1997)
    for i in range(255):
        a=pi*((i+rnd.random())/255)
        b=a+.17*cos(a)+rnd.uniform(-.055,.055)
        largo=rnd.uniform(-.009,.011)+.003*cos(a*8)+.005*sin(a*11)
        r=rnd.uniform(.0016,.0041)
        j=rnd.uniform(.0005,.0045)
        tono=rnd.choices(('raiz','pelo','mechon','puntas'),(4,9,5,1))[0]
        def hebra(t,rx,ry,y,z):
            u=a+(b-a)*t+.024*sin(5*t+i/9)
            return ((rx+j)*cos(u),y+(ry+j)*sin(u),z+largo*t)
        g.hilo([hebra(0,.084,.084,.022,.042),hebra(.3,.084,.079,.030,.002),
                hebra(.54,.080,.071,.036,-.027),hebra(.77,.075,.062,.040,-.05),
                hebra(.91,.069,.053,.041,-.067),hebra(1.,.061,.047,.038,-.080-.022*sin(a))],
               (r*.78,r,r*.97,r*.84,r*.48,r*.06),tono,5)
    for s in (-1,1):
        g.ovalo(s*.077,.001,-.024,.015,.021,.031,'piel')
        g.ovalo(s*.088,-.005,-.023,.006,.013,.020,'mejilla')
        g.ovalo(s*.076,-.020,.005,.008,.011,.034,'pelo')
        g.ovalo(s*.031,-.088,-.003,.014,.004,.005,'lona')
        g.ovalo(s*.030,-.092,-.003,.005,.0025,.005,'sombra')
        g.hilo([(s*.017,-.096,.011),(s*.032,-.091,.015),(s*.048,-.082,.012)],
               .0036,'pelo')
    g.perfil([(-.043,.013,.009,0,-.098),(-.037,.017,.016,0,-.104),
              (-.03,.011,.016,0,-.108),(.004,.007,.009,0,-.093)],'piel',14)
    g.hilo([(-.022,-.096,-.062),(0,-.102,-.064),(.022,-.096,-.062)],.0025,'labio')
    # Gorra de seis paneles, visera curvada, costuras y correa de ajuste.
    casco=[(.031,.094,.113,0,.002),(.036,.095,.114,0,.002),
           (.047,.094,.113,0,.002),(.076,.092,.107,0,.003),
           (.101,.083,.095,0,.005),(.125,.062,.071,0,.005),
           (.136,.043,.049,0,.006),(.142,.014,.018,0,.007)]
    def gorra(a,z):
        # Ligeras bolsas entre costuras. La unión de los seis paños es visible
        # tanto a contraluz como en la vista sólida.
        t=min(1.,(.142-z)/.04)
        return (t*(-.001*cos(6*a)+.0013*sin(9*a+14*z)+.0012*sin(17*a-7*z)
                   +.0017*pliegue((z-.054-.007*sin(a*3))/.006)),.0015*t*sin(4*a))
    g.perfil(casco,lambda k,i,n: 'marino' if k<3 else 'sarga',96,gorra,.004)
    def panel(a,k,saliente=0.):
        z,rx,ry,x,y=casco[k]
        dr,dz=gorra(a,z)
        return (x+(rx+dr+saliente)*cos(a),y+(ry+dr+saliente)*sin(a),z+dz)
    for i in range(6):
        a=2*pi*i/6
        g.hilo([panel(a,k) for k in range(1,8)],.0013,'marino')
        for s in (-1,1):
            g.hilo([panel(a+s*.035,k,.0003) for k in range(2,7)],.00064,'pespunte',5)
        u=a+pi/6
        if i!=1:
            ojo=Vector(panel(u,4,.0006))
            tx=Vector((-sin(u),cos(u),0))
            ty=Vector((-.5*cos(u),-.5*sin(u),.866))
            g.hilo([ojo+.0035*(tx*cos(j*pi/8)+ty*sin(j*pi/8)) for j in range(17)],.0012,'pespunte')
            g.ovalo(*ojo,.0026,.0026,.0026,'oscuro',8)
    for k in (1,2):
        g.hilo([panel(j*pi/48,k,.00035) for j in range(97)],.00078,'pespunte',5)
    g.ovalo(0,.005,.144,.009,.009,.005,'marino')
    g.ovalo(0,.110,.052,.038,.006,.016,'raiz')
    g.ovalo(0,.115,.041,.042,.005,.007,'marino')
    g.ovalo(.023,.12,.041,.007,.0018,.006,'ojal')
    for j in range(5):
        g.ovalo(-.030+.008*j,.12,.041,.0018,.001,.0018,'ojal',8)
    g.hilo([(.038*cos(j*pi/28),.115-.007*cos(j*pi/28)**2,
             .047+.021*sin(j*pi/28)) for j in range(29)],.00165,'marino')
    def parche(x,z,h):
        # Visto desde la nuca (eje +Y), la derecha de la foto es −X.
        u=-.0167*x
        v=.089+.0167*z
        y=.1062-.51*(v-.089)-4.6*(v-.089)**2-6.5*u*u
        return (u,y+h,v)
    bordar_escudo(g,parche)
    for s in (-1,1):
        g.hilo([(s*.089,.004,-.041),(s*.090,.014,-.029),(s*.091,.015,-.012),
                (s*.089,.009,.000),(s*.085,-.004,.002)],.0027,'piel')
    def visera(a,z):
        return 0.,-.019*cos(a)**2+.007*sin(a)
    g.perfil([(.035,.091,.073,0,-.119),(.039,.094,.077,0,-.119),
              (.041,.092,.076,0,-.119)],lambda k,i,n: 'marino' if k==1 else 'vivo',40,visera)
    return g


def extremidad(parte,s):
    g=Forma()
    def vaquero(a,z):
        x,y=cos(a)*s,sin(a)
        dr=.0028*sin(7*a+z*6)+.0016*sin(11*a-z*10)+.0015*sin(16*a+z*14)
        if parte=='pierna':
            alturas=((-.388,.028),(-.344,-.046),(-.293,.024),(-.112,.05),(-.072,-.015),(-.036,.023))
        else:
            alturas=((-.435,.04),(-.386,-.038),(-.343,.033),(-.197,.067),(-.126,-.035))
        for i,(h,m) in enumerate(alturas):
            dr+=(.0058+.0024*sin(i*7+a*2))*pliegue((z-h-m*y-.016*x-.008*sin(3*a+i))/.013)
        return dr,.005*sin(3*a+z*11)+.003*cos(a+z*6)

    def pespunte(filas,h0,h1):
        # Doble costura lateral sobre la superficie ya fruncida.
        for j,tono,r in ((0,'costura',.0024),(1,'hilo',.00088),(-1,'hilo',.00088)):
            puntos=[]
            for fila in filas:
                x,y,z=fila[(0 if s>0 else len(fila)//2)+j]
                if h0<=z<=h1:
                    puntos.append((x+s*.00065,y,z))
            g.hilo(puntos,r,tono,5)
    if parte=='muslo':
        filas=g.perfil([(-.511,.039,.042),(-.498,.058,.059),(-.474,.069,.071),
                  (-.449,.070,.076),(-.411,.072,.079),(-.377,.071,.077),
                  (-.343,.075,.083),(-.308,.079,.087),(-.245,.081,.096),
                  (-.131,.086,.110),(-.059,.083,.104),(.012,.073,.085),
                  (.051,.065,.077),(.076,.046,.047)],'vaquero',56,vaquero,.006)
        pespunte(filas,-.446,.01)
        # Refuerzo de la boca del bolsillo y remache de cobre.
        baja=[]
        for i in range(13):
            fila=filas[-22-i]
            x,y,z=fila[(0 if s>0 else 28)-s*(8-i//2)]
            baja.append((x+s*.001,y-.001,z))
        g.hilo(baja,.0022,'tejano')
        g.ovalo(*baja[-1],.0038,.0038,.0038,'hilo',8)
    elif parte=='pierna':
        filas=g.perfil([(-.434,.068,.077),(-.419,.069,.081),(-.409,.072,.082),
                  (-.391,.075,.083),(-.377,.069,.079),(-.361,.070,.081),
                  (-.35,.074,.082),(-.332,.073,.078),(-.315,.069,.076),
                  (-.279,.068,.073),(-.231,.068,.08,0,.006),(-.185,.072,.084,0,.008),
                  (-.143,.073,.087,0,.011),(-.093,.070,.081,0,.009),(-.074,.072,.08),
                  (-.052,.069,.075),(-.023,.071,.077),(.006,.068,.075),
                  (.036,.061,.063),(.062,.043,.043)],lambda k,i,n: 'tejido' if k==1 else 'vaquero',56,vaquero,.0055)
        pespunte(filas,-.423,.012)
        for j,mat in ((1,'costura'),(3,'hilo')):
            g.hilo(filas[j]+[filas[j][0]],.0013,mat,5)
    elif parte=='pie':
        # Zapatilla de piel, sobre el suelo con el tobillo a 8 cm.
        g.perfil([(-.028,.042,.055),(.043,.039,.043),(.074,.036,.041)],'lona')
        g.perfil([(-.08,.056,.131,0,-.042),(-.076,.060,.137,0,-.044),
            (-.067,.061,.138,0,-.044),(-.064,.061,.138,0,-.044),
            (-.049,.062,.137,0,-.044),(-.046,.059,.134,0,-.044)],
            lambda k,i,n: ('goma','goma','azul','suela','blanco')[k-1],32)
        g.perfil([(-.05,.059,.133,0,-.044),(-.029,.058,.133,0,-.044),
                  (-.018,.056,.125,0,-.041),(.001,.054,.100,0,-.022),
                  (.024,.053,.079,0,-.004),(.052,.051,.064,0,.006),
                  (.063,.05,.061,0,.007)],'blanco')
        g.ovalo(0,.061,.003,.046,.025,.038,'azul')
        g.ovalo(0,.079,.006,.028,.008,.013,'blanco')
        for side in (-1,1):
            g.hilo([(side*.052,-.093,-.015),(side*.058,-.045,-.023),
                    (side*.053,.022,.01),(side*.042,.055,.015)],.004,'azul')
        for i in range(5):
            g.hilo([(-.024,-.124+.015*i,.001+.007*i),(.024,-.12+.015*i,.002+.007*i)],.0028,'lona')
    elif parte=='brazo':
        g.perfil([(-.347,.028,.029),(-.329,.040,.043),(-.308,.043,.045),
              (-.281,.044,.046),(-.237,.046,.051),(-.205,.05,.056),
              (-.141,.055,.061),(-.104,.051,.057)],'piel')
        # La manga monta sobre el pecho y se estrecha suavemente hacia el puño.
        def frunce(a,z):
            x,y=cos(a)*s,sin(a)
            dr=.003*sin(7*a+6*z)+.0022*cos(11*a-14*z)
            for i,(h,m) in enumerate(((-.173,.040),(-.125,-.053),(-.064,-.064),(-.027,.032))):
                dr+=.0068*pliegue((z-h-m*y+.015*cos(3*a+i)+.014*x)/.012)*(.72+.28*cos(a+i))
            return dr,.006*sin(3*a+7*z)+.004*cos(a*5-z*3)-.01*x
        filas=g.perfil([(-.225,.066,.077),(-.217,.067,.078),(-.205,.068,.079),
            (-.201,.068,.080),(-.18,.069,.082),(-.156,.069,.081),
            (-.102,.074,.09,-s*.003,0),(-.059,.078,.094,-s*.008,0),
            (-.018,.081,.097,-s*.018,0),(.010,.077,.094,-s*.031,0),
            (.035,.067,.083,-s*.041,0),(.055,.056,.062,-s*.055,0),
            (.066,.037,.046,-s*.068,0)],
            lambda k,i,n: ('marino','blanco','vivo')[k-1] if k<4 else 'azul',72,frunce,.0045)
        for j,tono in ((1,'canale'),(4,'nieve'),(6,'marino')):
            g.hilo(filas[j]+[filas[j][0]],.00125,tono,5)
        # Las dos cintas cosidas recorren la copa en lugar de terminar en
        # la unión entre brazo y torso. Se deforman junto con la manga.
        for j,mat,r in ((-1,'blanco',.0022),(0,'vivo',.00175),(1,'blanco',.0022)):
            puntos=[]
            for fila in filas:
                x,y,z=fila[(0 if s>0 else 36)+j]
                if z>-.153:
                    puntos.append((x+s*.001,y,z))
            g.hilo(puntos,r,mat)

    elif parte=='antebrazo':
        g.perfil([(-.263,.026,.031),(-.239,.025,.031),(-.212,.026,.032),
              (-.172,.028,.036),(-.12,.035,.042),(-.080,.041,.048),
              (-.052,.043,.05),(-.019,.040,.046),(.013,.038,.041),(.03,.026,.032)],'piel')
        # Palma algo flexionada con pulgar y dedos de distinta longitud.
        g.perfil([(-.325,.017,.030,-s*.005,0),(-.309,.024,.039,-s*.003,0),
                  (-.281,.024,.039),(-.252,.022,.03),(-.236,.021,.027)],'piel',16)
        for j,largo in enumerate((.063,.072,.066,.050)):
            y=-.028+j*.018
            g.hilo([(0,y,-.304),(-s*.006,y,-.329),(-s*.020,y,-.31-.80*largo),
                    (-s*.033,y,-.31-largo)],.0084 if j!=3 else .0075,'piel',8)
        g.hilo([(-s*.005,-.019,-.271),(-s*.009,-.038,-.294),
                (-s*.020,-.047,-.316),(-s*.030,-.046,-.326)],.011,'piel',9)
        if s==1:
            g.perfil([(-.233,.03,.036),(-.21,.030,.036)],'marino')
            g.ovalo(s*.03,0,-.222,.006,.018,.018,'ojal')
            g.ovalo(s*.036,0,-.222,.002,.015,.015,'sombra')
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
        self.visible=True
        try:
            for k,v in PALETA.items():
                mat=bpy.data.materials.new('Paseo · '+k)
                mat.diffuse_color=color(v)
                mat.roughness=.78
                self.materiales[k]=mat
            self.torso=torso().crear(self,'Camiseta y bufanda')
            self.cabeza=cabeza().crear(self,'Aficionado · Gorra')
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
        origen=(trasladar(r.pos.x,r.pos.y,altura) @ rotar(r.cuerpo,'Z') @
                trasladar(-.014*mezcla*cos(fase),0,0))
        tronco=origen @ rotar(.069*mezcla*sin(fase),'Z') @ rotar(inclinacion)
        self.torso.matrix_world=tronco
        cuello=r.giro-r.cuerpo
        self.cabeza.matrix_world=(tronco @ trasladar(0,-.014,.693) @
            rotar(max(-.83,min(.83,atan2(sin(cuello),cos(cuello)))),'Z') @
            rotar(-inclinacion*.81-r.inclinacion*.43))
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
                y=-.303*avance*(1.+.18*sin(fase)**2)
                punto=cadera @ Vector((0,y,0))
                punto.z=r.pos.z
                cota=r.terreno.apoyo(punto,.335,.40)
                if cota is None:
                    cota=r.pos.z
                h=max(.34,altura-cota-.08-.108*vuelo)
                balanceo=-.27*vuelo*avance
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
            pie.matrix_world=cadera @ trasladar(0,y,-h) @ rotar(.072*s,'Z') @ rotar(balanceo)
            hombro=tronco @ trasladar(.195*s,-.008,.439)
            if sentado:
                # Codos próximos a las caderas y manos descansando sobre los muslos.
                brazo.matrix_world=hombro @ rotar(-inclinacion-.064) @ rotar(-.047*s,'Y')
                codo=brazo.matrix_world.translation + brazo.matrix_world.to_3x3() @ Vector((0,0,-.309))
                mano.matrix_world=Matrix.Translation(codo) @ rotar(r.cuerpo-.36*s,'Z') @ rotar(-1.524+(getattr(r,'altura_asiento',.44)-.36)*2.35)
            else:
                brazo.matrix_world=hombro @ rotar(-.097*s,'Y') @ rotar(.094+.405*avance)
                mano.matrix_world=(brazo.matrix_world @ trasladar(0,0,-.309) @
                    rotar(-.18-.26*mezcla-.67*max(0.,mezcla-1.)) @ rotar(.039*s,'Y'))

    def cerrar(self):
        for ob in self.objetos:
            bpy.data.objects.remove(ob,do_unlink=True)
        for me in self.mallas:
            if not me.users: bpy.data.meshes.remove(me)
        for mat in self.materiales.values():
            if not mat.users: bpy.data.materials.remove(mat)
        bpy.data.collections.remove(self.grupo)
