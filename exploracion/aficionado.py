"""Aficionado blanquiazul temporal. Mallas articuladas, sin ficheros externos."""
from math import sin, cos, pi, sqrt, atan2
from mathutils import Vector, Matrix
import bpy

PALETA = {
    'marino':'132744', 'azul':'1857AC', 'vivo':'2474CF', 'blanco':'F2F2E8',
    'pelo':'372820', 'piel':'C08A65', 'mejilla':'AD7053', 'sombra':'352825',
    'vaquero':'37516E', 'costura':'58728B', 'tejido':'2D435F', 'suela':'BCC6C2',
    'cuero':'92593A', 'goma':'252C36', 'oro':'EFB64A',
}

def color(h):
    return tuple(((int(h[i:i+2],16)/255.+.055)/1.055)**2.4 for i in (0,2,4))+(1.,)


class Forma:
    """Secciones elípticas con centros desplazables para ropa, calzado y cara."""
    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def perfil(self, filas, tono, n=24):
        base=len(self.v)
        for k, fila in enumerate(filas):
            z,rx,ry,*centro=fila
            x,y=(centro or (0.,0.))
            self.v.extend((x+rx*cos(i*2*pi/n), y+ry*sin(i*2*pi/n), z) for i in range(n))
            if not k:
                continue
            for i in range(n):
                a=base+(k-1)*n+i
                b=base+(k-1)*n+(i+1)%n
                self.f.append((a,b,b+n,a+n))
                self.m.append(tono(k,i,n) if callable(tono) else tono)
        fin=base+(len(filas)-1)*n
        self.f.extend((tuple(range(base+n-1,base-1,-1)),tuple(range(fin,fin+n))))
        self.m.extend([tono if isinstance(tono,str) else tono(1,0,n)]*2)

    def ovalo(self,x,y,z,a,b,c,tono,n=16):
        self.perfil([(z+c*sin(t),a*cos(t),b*cos(t),x,y)
                     for t in (-1.52,-1.16,-.78,-.36,0,.36,.78,1.16,1.52)],tono,n)

    def cinta(self,x,y,z,a,b,h,tono,n=24):
        self.perfil([(z-h/2,a,b,x,y),(z+h/2,a,b,x,y)],tono,n)

    def crear(self, actor, nombre):
        me=bpy.data.meshes.new(nombre)
        actor.mallas.append(me)
        me.from_pydata(self.v,[],self.f)
        indices = {}
        for nombre_mat in dict.fromkeys(self.m):
            indices[nombre_mat]=len(me.materials)
            me.materials.append(actor.materiales[nombre_mat])
        me.polygons.foreach_set('material_index',[indices[mat] for mat in self.m])
        for cara in me.polygons:
            cara.use_smooth = len(cara.vertices)==4
        me.update()
        ob=bpy.data.objects.new(nombre,me)
        actor.grupo.objects.link(ob)
        ob.hide_select=ob.hide_render=True
        actor.objetos.append(ob)
        return ob


def torso():
    g=Forma()
    # El origen se sitúa entre las caderas. El frente del personaje es -Y.
    g.perfil([(-.089,.149,.110),(-.026,.175,.131),(.085,.155,.108)],'vaquero')
    g.cinta(0,0,.054,.162,.121,.028,'cuero')
    def rayas(k,i,n):
        if k==1: return 'marino'
        u=abs(cos((i+.5)*2*pi/n))
        return 'azul' if u<.196 or .53<u<.83 else 'blanco'
    g.perfil([(.023,.182,.133),(.038,.184,.134),(.072,.187,.135),
              (.12,.171,.122),(.18,.173,.126),(.285,.186,.136,0,-.008),
              (.415,.209,.138,0,-.012),(.472,.210,.122,0,-.004),
              (.504,.182,.108),(.535,.104,.088)],rayas,48)
    g.cinta(0,0,.543,.075,.073,.117,'piel')
    g.perfil([(.507,.127,.114),(.531,.124,.111),(.547,.108,.099)],'marino')
    # Bufanda de punto, vuelta al cuello y dos extremos a distinta altura.
    for i in range(5):
        g.cinta(0,0,.525+.013*i,.121-.002*i,.116-.002*i,.014,
                ('vivo','blanco','azul','azul','marino')[i])
    for lado in (-1,1):
        atras = lado==1
        for j in range(10 if atras else 7):
            x=lado*(.076+.007*sin(j*.55))
            y=lado*(.089 if j==0 else .122 if j==1 else .137)
            g.cinta(x,y,.507-.029*j,.044,.014,.031,
                    ('azul','azul','blanco','blanco')[j%4],16)
        for k in range(7):
            g.cinta(x+.010*(k-3),y,.507-.029*j-.026,.003,.004,.028+.004*(k%2),'blanco',8)
    # Insignia de tejido tricolor en el pecho.
    for y,r,mat in ((-.142,.035,'oro'),(-.148,.030,'azul'),(-.153,.022,'blanco')):
        g.ovalo(.098,y,.399,r,.006,r,mat)
    return g


def cabeza():
    g=Forma()
    g.perfil([(-.099,.043,.049,0,-.029),(-.085,.064,.072,0,-.023),
              (-.043,.078,.091,0,-.012),(.012,.084,.104),(.065,.086,.097),
              (.104,.066,.081),(.126,.032,.048)],'piel')
    g.ovalo(0,.04,.029,.09,.08,.105,'pelo')
    for i in range(11):
        a=i*pi/10
        g.ovalo(.077*cos(a),.085*sin(a)+.009,-.017+.008*cos(3*a),.016,.025,.044,'pelo',12)
    for s in (-1,1):
        g.ovalo(.085*s,.001,-.012,.015,.018,.029,'piel')
        g.ovalo(.093*s,-.007,-.012,.006,.012,.017,'mejilla')
        g.ovalo(s*.034,-.096,.01,.013,.006,.007,'sombra')
        g.ovalo(s*.034,-.094,.029,.022,.005,.004,'pelo')
    g.ovalo(0,-.105,-.012,.014,.016,.02,'piel')
    g.ovalo(0,-.099,-.049,.022,.004,.003,'mejilla')
    g.perfil([(.044,.099,.117,0,.005),(.06,.102,.119,0,.005),
              (.092,.095,.113,0,.007),(.122,.076,.090,0,.01),
              (.142,.048,.059,0,.014),(.15,.012,.016,0,.014)],'azul')
    g.cinta(0,.005,.049,.101,.12,.012,'marino')
    g.cinta(0,.005,.059,.102,.120,.005,'blanco')
    g.ovalo(0,-.118,.045,.095,.081,.009,'marino')
    g.ovalo(0,-.120,.049,.094,.079,.009,'azul')
    g.ovalo(0,.015,.15,.013,.013,.007,'blanco')
    g.ovalo(0,.117,.074,.036,.008,.011,'marino')
    g.ovalo(0,.123,.073,.026,.003,.004,'blanco')
    return g


def extremidad(parte, s):
    g=Forma()
    if parte=='muslo':
        g.perfil([(-.45,.068,.075),(-.41,.074,.082),(-.27,.083,.091),(-.115,.092,.109),
                  (-.042,.092,.112),(.03,.079,.091)],'vaquero')
        g.cinta(.085*s,0,-.158,.004,.006,.19,'costura',8)
    elif parte=='pierna':
        g.perfil([(-.437,.066,.073),(-.403,.069,.075),(-.364,.068,.073),(-.34,.073,.079),
                  (-.264,.067,.076),(-.128,.080,.088,0,.008),(-.04,.073,.08),(.033,.069,.076)],'tejido')
        g.cinta(0,0,-.415,.073,.081,.035,'costura')
    elif parte=='pie':
        g.cinta(0,0,.044,.044,.055,.144,'marino')
        g.cinta(0,-.045,-.066,.064,.145,.028,'goma')
        g.cinta(0,-.045,-.050,.066,.147,.026,'suela')
        g.perfil([(-.042,.064,.143,0,-.045),(-.02,.063,.141,0,-.043),
                  (.004,.06,.118,0,-.03),(.042,.056,.079,0,.006),(.068,.046,.062)],'blanco')
        g.ovalo(0,.066,-.01,.053,.031,.036,'azul')
        for i in range(3):
            g.ovalo(0,-.122+.018*i,.007+i*.008,.041,.005,.005,'marino',12)
    elif parte=='brazo':
        g.perfil([(-.338,.041,.044),(-.267,.047,.051),(-.15,.056,.061),(-.105,.058,.058)],'piel')
        g.perfil([(-.212,.069,.076),(-.17,.071,.079),(-.048,.075,.088),(.012,.063,.072),
                  (.042,.04,.047),(.05,.022,.029)],'azul')
        g.cinta(0,0,-.201,.070,.077,.014,'blanco')
        g.cinta(0,0,-.214,.069,.076,.009,'marino')
    elif parte=='antebrazo':
        g.perfil([(-.262,.028,.033),(-.21,.032,.036),(-.07,.046,.05),(-.02,.047,.049),
                  (.027,.041,.045)],'piel')
        g.ovalo(0,-.003,-.309,.028,.044,.065,'piel')
        g.ovalo(-s*.012,-.037,-.295,.018,.019,.039,'piel')
        if s==1:
            g.cinta(0,0,-.234,.034,.038,.025,'marino')
            g.ovalo(s*.034,0,-.234,.007,.017,.017,'suela')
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
        fase, mezcla = r.paso, r.ritmo
        # Apoyo alterno y flexión de rodilla según la cota de cada pie.
        altura=r.z+.922-.027*mezcla*(.5+.5*cos(2*fase))
        origen=trasladar(r.pos.x,r.pos.y,altura) @ rotar(r.cuerpo,'Z')
        tronco=origen @ rotar(.048*mezcla*sin(fase),'Z') @ rotar(.05*mezcla)
        self.torso.matrix_world=tronco
        cuello=r.giro-r.cuerpo
        self.cabeza.matrix_world=(tronco @ trasladar(0,-.009,.713) @
            rotar(max(-.66,min(.66,atan2(sin(cuello),cos(cuello)))),'Z') @ rotar(-r.inclinacion*.33))
        for s,(muslo,pierna,pie,brazo,mano) in self.miembros.items():
            zancada=sin(fase)*s*mezcla
            vuelo=max(0.,cos(fase)*s)*mezcla
            y=-.285*zancada
            cadera=origen @ trasladar(.084*s,0,0)
            punto=cadera @ Vector((0,y,0))
            punto.z=r.pos.z
            cota=r.terreno.apoyo(punto,.335,.40)
            if cota is None: cota=r.pos.z
            h=max(.42,altura-cota-.08-.115*vuelo)
            # Resolver el triángulo cadera–rodilla–tobillo en el plano de la marcha.
            d=sqrt(h*h+y*y)
            largo=min(.895,d)
            flex=atan2(sqrt(max(0.,.448**2-(largo*.5)**2)),largo*.5)
            ang=atan2(y,h)
            escala=Matrix.Diagonal((1.,1.,d/largo,1.))
            muslo.matrix_world=cadera @ rotar(ang-flex) @ escala
            rodilla=cadera @ rotar(ang-flex) @ trasladar(0,0,-.448*d/largo)
            pierna.matrix_world=rodilla @ rotar(ang+flex) @ escala
            pie.matrix_world=cadera @ trasladar(0,y,-h) @ rotar(-.16*vuelo)
            hombro=tronco @ trasladar(.213*s,0,.45) @ rotar(-.105*s,'Y')
            brazo.matrix_world=hombro @ rotar(.095+.39*zancada)
            mano.matrix_world=brazo.matrix_world @ trasladar(0,0,-.322) @ rotar(-.23-.25*mezcla)

    def cerrar(self):
        for ob in self.objetos:
            bpy.data.objects.remove(ob,do_unlink=True)
        for me in self.mallas:
            if not me.users: bpy.data.meshes.remove(me)
        for mat in self.materiales.values():
            if not mat.users: bpy.data.materials.remove(mat)
        bpy.data.collections.remove(self.grupo)
