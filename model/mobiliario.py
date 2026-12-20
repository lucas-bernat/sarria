"""Avinguda de Sarrià, acera del estadio. Evocación tipológica de los años 90.

La ubicación exacta de estas piezas en junio de 1997 no consta en el vuelo.
Las coordenadas siguen los dos quiebros del vial occidental de barrio.py.
Una malla compartida por cada tipo de elemento. No se modifica la calzada.
"""
from math import atan, cos, pi, sin
import bpy


SUELO = -.17
# Segmentos del vial local que pasa frente a los accesos de Tribuna.
EJE = ((-67.46, -83.72), (-14.74, -90.49), (33.06, -84.91), (80.31, -71.15))


def _borde(x, margen):
    for p,q in zip(EJE, EJE[1:]):
        if x <= q[0]:
            a = (q[1]-p[1])/(q[0]-p[0])
            return p[1] + a*(x-p[0]) + (3.3+margen)*(1+a*a)**.5, atan(a)
    raise ValueError(x)


def _pinturas(mat,M):
    for name,tone,rough,grain,metal in [
        ('Fundición','333D3B',.59,9,.51),('Antracita','262D2D',.67,8,.39),
        ('Inox pulido','A3AAA7',.34,0,.77),('Zinc mate','788585',.51,12,.58),
        ('Granito de bordillo','9F9B91',.87,15,0),('Goma','1B2023',.78,0,0),
        ('Madera de iroko','9E6136',.62,5,0),('Listón tostado','875031',.69,6,0),
        ('Amarillo viario','E3A924',.57,3,.19),('Señal azul','0A4F95',.46,0,.12),
        ('Esfera roja','6A2720',.29,0,.14),('Esfera amarilla','AC6B1E',.32,0,.12),
        ('Vidrio verde','254239',.36,0,.18),('Luz de paso','44AC78',.33,0,.08),
        ('Luz de espera','D24A31',.3,0,.05),('Opalina','D3D4C9',.27,0,.12),
        ('Azul teléfono','164076',.41,0,.16),('Verde teléfono','519580',.47,0,.15),
        ('Cristal de mampara','92ACAC',.12,0,.04)]:
        if name not in M:
            mat(name,tone,rough,grain,metal)
    shader=M['Cristal de mampara'].node_tree.nodes['Principled BSDF']
    shader.inputs['Transmission Weight'].default_value=.88
    shader.inputs['IOR'].default_value=1.48
    shader.inputs['Alpha'].default_value=.37
    for name in ('Luz de paso','Luz de espera'):
        bs=M[name].node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=M[name].diffuse_color
        bs.inputs['Emission Strength'].default_value=1.8


def _banco(b):
    # Patas de fundición con cartelas, tablero de listones y pernos vistos.
    for x in (-.648,.648):
        for sign in (-1,1):
            y=sign*.202
            b.box(x,y,.021,.114,.122,.058,'Fundición')
            b.stick((x,y,.037),(x,sign*.137,.363),.033,'Fundición',8,.044)
            b.stick((x,y,.045),(x,y,.058),.016,'Inox pulido',6)
        b.stick((x,-.237,.379),(x,.213,.379),.037,'Fundición',8)
        b.stick((x,.175,.351),(x,.337,.843),.033,'Fundición',8,.028)
        b.stick((x,-.154,.374),(x,-.159,.583),.022,'Fundición',7)
        b.stick((x,-.159,.583),(x,.256,.617),.024,'Fundición',7)
        b.stick((x,-.119,.3),(x,.158,.152),.016,'Fundición')
    for i in range(8):
        back=i>=5
        h=.441 if not back else .542+(i-5)*.113
        y=-.198+.095*i if not back else .197+(i-5)*.043
        b.box(0,y,h,1.82,.039 if back else .083,.1 if back else .046,
              'Listón tostado' if i in (1,4,5) else 'Madera de iroko')
        for x in (-.648,.648):
            if back:
                b.stick((x,y-.025,h),(x,y-.018,h),.012,'Inox pulido',8)
            else:
                b.stick((x,y,h+.022),(x,y,h+.027),.011,'Inox pulido',8)


def _papelera(b):
    # Cubeta urbana basculante entre dos montantes. Boca y perfiles huecos.
    for s in (-1,1):
        x=s*.243
        b.box(x,0,.026,.129,.098,.056,'Fundición')
        b.stick((x,0,.04),(x,0,.954),.023,'Fundición',8)
        b.stick((x-s*.048,0,.732),(x+s*.03,0,.732),.033,'Inox pulido',8)
    b.stick((0,0,.235),(0,0,.769),.162,'Antracita',18,.193)
    b.stick((0,0,.77),(0,0,.778),.188,'Goma',20)
    for i in range(24):
        a=i*2*pi/24
        c,s=cos(a),sin(a)
        b.stick((.163*c,.163*s,.267),(.202*c,.202*s,.853),.011,'Fundición',5)
        for z,r in ((.254,.164),(.825,.201),(.866,.204)):
            b.stick((r*c,r*s,z),(r*cos(a+pi/12),r*sin(a+pi/12),z),.014,'Fundición',5)
    b.stick((-.24,0,.96),(.24,0,.96),.023,'Fundición',7)


def _bolardo(b):
    for z,h,r,end,m in [(0,.064,.079,.075,'Fundición'),(.064,.096,.074,.062,'Fundición'),
                       (.096,.714,.062,.049,'Fundición'),(.714,.776,.051,.051,'Inox pulido'),
                       (.776,.825,.055,.054,'Fundición'),(.825,.848,.054,.019,'Fundición')]:
        b.stick((0,0,z),(0,0,h),r,m,12,end)


def _farola(b):
    # Fuste troncocónico, tapa de registro, brazo curvo y óptica de sodio.
    for a,z,r,rr in ((0,.09,.207,.202),(.09,.62,.139,.125),(.62,.83,.125,.084),(.83,6.34,.083,.049)):
        b.stick((0,0,a),(0,0,z),r,'Zinc mate',10,rr)
    b.box(0,-.117,.381,.104,.028,.306,'Antracita')
    b.box(0,-.134,.381,.089,.007,.278,'Zinc mate')
    pts=[(0,0,6.32),(0,-.076,6.61),(0,-.24,6.805),(0,-.5,6.91),(0,-1.25,7.005)]
    for p,q in zip(pts,pts[1:]):
        b.stick(p,q,.048,'Zinc mate',9)
    b.box(0,-1.487,6.999,.335,.71,.115,'Antracita')
    b.box(0,-1.476,7.073,.287,.618,.056,'Zinc mate')
    b.box(0,-1.51,6.929,.303,.649,.049,'Inox pulido')
    b.box(0,-1.55,6.871,.244,.472,.071,'Opalina')


def _semaforo(b):
    for a,z,r,m in ((0,.10,.119,'Fundición'),(.10,.31,.095,'Amarillo viario'),(.31,3.275,.054,'Amarillo viario')):
        b.stick((0,0,a),(0,0,z),r,m,12)
    for h in (2.25,3.165):
        b.stick((0,0,h),(0,-.178,h),.043,'Amarillo viario',8)
    b.box(0,-.186,2.71,.368,.202,1.029,'Amarillo viario')
    b.box(0,-.298,2.71,.343,.046,.987,'Goma')
    for i,mat in enumerate(('Luz de paso','Esfera amarilla','Esfera roja')):
        z=2.40+i*.31
        b.stick((0,-.318,z),(0,-.34,z),.133,'Antracita',14)
        b.stick((0,-.34,z),(0,-.352,z),.105,mat,18,.094)
        # Cada visera se abre en la parte inferior para poder ver el disco.
        vs=[]
        for j in range(13):
            ang=(j/12-.5)*3.55
            x=.132*sin(ang)
            zz=z+.132*cos(ang)
            vs.extend(((x,-.325,zz),(x,-.392-.114*cos(ang),zz)))
        b.faces(vs,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(12)],'Goma')
    # Caja bajo el semáforo para el peatón que cruza hacia el campo.
    b.box(.113,0,1.832,.223,.289,.507,'Amarillo viario')
    b.box(.231,0,1.832,.024,.243,.461,'Goma')
    for i in (-1,1):
        z=1.832+i*.111
        col='Luz de espera' if i>0 else 'Vidrio verde'
        b.stick((.245,0,z+.05),(.248,0,z+.05),.018,col,8)
        b.box(.247,0,z+.004,.006,.041,.051,col)
        for side in (-1,1):
            b.stick((.247,side*.012,z-.018),(.247,side*.027,z-.068),.009,col,5)
            b.stick((.247,side*.019,z+.026),(.247,side*.043,z-.017),.008,col,5)


def _parking(b):
    b.stick((0,0,-.022),(0,0,2.96),.039,'Zinc mate',10)
    b.stick((0,0,0),(0,0,.09),.079,'Antracita',8)
    b.box(0,-.058,2.605,.672,.052,.728,'Inox pulido')
    b.box(0,-.088,2.605,.641,.012,.696,'Línea')
    b.box(0,-.098,2.605,.59,.012,.645,'Señal azul')
    b.box(-.117,-.108,2.596,.091,.009,.434,'Cal')
    b.box(-.031,-.108,2.779,.182,.009,.078,'Cal')
    b.box(-.027,-.108,2.57,.184,.009,.079,'Cal')
    pts=[(.051+.104*cos(t*pi/12),-.108,2.674+.104*sin(t*pi/12)) for t in range(-6,7)]
    for p,q in zip(pts,pts[1:]):
        b.stick(p,q,.041,'Cal',6)
    for h in (2.37,2.85):
        b.box(0,-.028,h,.463,.066,.048,'Zinc mate')


def _telefono(b):
    # Teléfono público de monedas en una cabina abierta, con dos paravientos.
    steel='Inox pulido'
    blue='Azul teléfono'
    b.box(0,0,.042,1.009,.901,.09,'Granito de bordillo')
    for sign in (-1,1):
        x=sign*.45
        for y in (-.374,.37):
            b.box(x,y,1.147,.057,.059,2.178,steel)
            b.box(x,y,.117,.082,.086,.09,'Antracita')
        for z in (.432,1.106,2.082):
            b.box(x,0,z,.062,.747,.054,steel)
        for z,h in ((.766,.617),(1.59,.921)):
            b.box(x,0,z,.012,.69,h,'Cristal de mampara')
        b.box(x,0,.282,.033,.692,.251,blue)
    b.box(0,.36,1.18,.869,.048,1.894,'Zinc mate')
    b.box(0,.325,1.38,.808,.027,1.287,'Opalina')
    b.box(0,0,2.193,1.038,.925,.234,blue)
    b.box(0,0,2.334,1.079,.966,.063,steel)
    b.box(0,0,2.058,.858,.703,.045,'Opalina')
    # Banda antigua de identificación en el cajón superior, sobre ambos flancos.
    for side in (-1,1):
        for j in range(4):
            b.box(side*.521,0,2.137+j*.039,.009,.727,.019,'Verde teléfono')
        b.box(side*.529,0,2.192,.011,.031,.146,'Cal')
        b.box(side*.529,0,2.256,.011,.129,.026,'Cal')
    for i in range(5):
        b.box(0,-.465,2.126+i*.034,.806,.009,.015,'Verde teléfono')
    b.box(0,-.475,2.198,.035,.012,.15,'Cal')
    b.box(0,-.475,2.264,.134,.012,.029,'Cal')
    # Cuerpo del aparato, recogemonedas, pantalla y teclado 3 × 4.
    b.box(.059,.214,1.284,.452,.202,.682,blue)
    b.box(.065,.104,1.284,.392,.037,.576,'Zinc mate')
    b.box(.07,.078,1.468,.254,.021,.092,'Goma')
    b.box(.07,.064,1.461,.216,.012,.054,'Vidrio verde')
    b.box(.168,.078,1.071,.117,.02,.056,'Antracita')
    b.box(.187,.077,1.361,.013,.021,.076,'Goma')
    b.box(-.015,.08,1.233,.164,.017,.208,'Antracita')
    for j in range(4):
        for k in range(3):
            b.box(-.064+k*.049,.056,1.311-j*.05,.033,.028,.032,steel)
    b.box(-.234,.189,1.379,.134,.199,.334,'Zinc mate')
    b.box(-.237,.071,1.385,.069,.06,.272,'Goma')
    for z in (1.242,1.518):
        b.stick((-.234,.048,z),(-.234,.153,z),.059,'Goma',10,.048)
    pts=[(-.236+.166*t,.065-.104*sin(t*pi),1.214-.225*t-.245*sin(t*pi)) for t in [j/24 for j in range(25)]]
    for p,q in zip(pts,pts[1:]):
        b.stick(p,q,.008,'Antracita',5)
    b.box(0,.167,.835,.751,.331,.041,steel)


def construir(parent,Mesh,mat,M):
    _pinturas(mat,M)
    col=bpy.data.collections.new('6.5 · Acera de Tribuna · mobiliario urbano')
    parent.children.link(col)
    def serie(nombre, factory, points):
        base=Mesh()
        factory(base)
        origin=None
        for x,y,angle in points:
            if origin is None:
                obj=base.obj(nombre,col)
                origin=obj
            else:
                obj=origin.copy()
                col.objects.link(obj)
            obj.location=(x,y,SUELO)
            obj.rotation_euler.z=angle
    def bordillo(x,margin,turn=0):
        y,a=_borde(x,margin)
        return (x,y,a+turn)
    # El vial gira ligeramente a la altura del paso de cebra. Se deja una
    # apertura para los peatones y nunca se prolonga el bordillo sobre la marca.
    curb=Mesh()
    for x0,x1 in ((-51,-13.9),(-9.2,32.9),(33.3,33.7),(38.0,54.5)):
        n=round((x1-x0)/1.04)
        if n==0: continue
        for i in range(n):
            a=x0+i*(x1-x0)/n
            b=x0+(i+1)*(x1-x0)/n
            # El rebaje salva el resalto a ambos lados de los dos pasos.
            dz=.058 if (i==0 and x0 in (-9.2,38.0)) or (i==n-1 and x1 in (-13.9,33.7)) else 0.
            curb.line((a,_borde(a,.127)[0]),(b,_borde(b,.127)[0]),.235,-.126-dz,.179,'Granito de bordillo')
    curb.obj('Bordillo de granito · lado estadio',col)
    serie('Pilona de fundición',_bolardo,[bordillo(x,.558) for x in
          (-42,-37,-32,-27,-22,-17,-14.5,-8,-3,2,7,12,17,22,27,30,32.3,39.5,42,44.5,47,49.5,52)])
    serie('Banco de lamas de madera',_banco,[(44.18,-71.86,.29),(24.48,-74.01,.14),(7.29,-75.6,.03),(-24.8,-73.2,-.08)])
    serie('Papelera basculante',_papelera,[(42.62,-72.11,.22),(26.06,-74.1,.16),(8.97,-75.42,.01),(-23.1,-73.38,-.05)])
    serie('Farola de báculo',_farola,[bordillo(x,1.14) for x in (-44.,-15.7,12.84,39.78)])
    serie('Semáforo de paso',_semaforo,[bordillo(x,.71,pi/2) for x in (38.23,-8.87)])
    serie('Aparcamiento',_parking,[bordillo(23.6,.84,pi/2-.135)])
    serie('Cabina de teléfono público',_telefono,[(35.85,-74.84,1.18)])
    return col
