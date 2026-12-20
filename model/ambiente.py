"""Atrezzo de interpretación en el banquillo norte del lado oeste.

La documentación sitúa los fosos, pero no identifica estos enseres concretos
ni su posición el 21 de junio de 1997. Balón cosido, bidones, bolsa y bufanda
son recreaciones ambientales. Se ha dibujado la gráfica a partir de fotos del
NK 850 Geo de La Liga 96–97 (https://football-balls.com/ball-details/nike-nk-850-geo-official-match-ball-of-la-liga-1996-1997)
y de la heráldica del club (https://campaigns.rcdespanyol.com/ca/escuts).
El conjunto se guarda dentro del .blend y no enlaza archivos externos.
Todo el grupo se puede ocultar o quitar sin modificar la arquitectura.
"""
from itertools import combinations
import math
from math import sin, cos, atan2, pi
from random import Random

import bpy
from mathutils import Vector, Euler

from model.cesped import _Geometry, _material, _pigment, _uvs


def _fabric(name, color, freq, relief, sheen=0., rough=.66):
    """Two scales of variation. Physical dimensions refer to object-space metres."""
    mat = _material("Atrezzo · " + name, color, rough)
    tree = mat.node_tree
    def node(what, x, y):
        n = tree.nodes.new('ShaderNode' + what)
        n.location = x, y
        return n
    link = tree.links.new
    shader = tree.nodes['Principled BSDF']
    shader.inputs['Sheen Weight'].default_value = sheen
    shader.inputs['Specular IOR Level'].default_value = .30
    position = node('TexCoord', -1010, 60).outputs['Object']
    cloud = node('TexNoise', -780, 340)
    cloud.inputs['Scale'].default_value = 27.
    cloud.inputs['Detail'].default_value = 4.0
    cloud.inputs['Roughness'].default_value = .68
    link(position, cloud.inputs['Vector'])
    dye = node('ValToRGB', -465, 366)
    link(cloud.outputs['Fac'], dye.inputs['Fac'])
    for stop, f, p in zip(dye.color_ramp.elements, (.65, 1.15), (.20, .76)):
        stop.position = p
        stop.color = tuple(ch*f for ch in mat.diffuse_color[:3])+(1.,)
    link(dye.outputs['Color'], shader.inputs['Base Color'])
    grain = node('TexNoise', -786, -85)
    grain.inputs['Scale'].default_value = freq
    grain.inputs['Detail'].default_value = 2.
    grain.inputs['Roughness'].default_value = .64
    link(position, grain.inputs['Vector'])
    bump = node('Bump', -321, -72)
    bump.inputs['Strength'].default_value = .445
    bump.inputs['Distance'].default_value = relief
    relief_src = grain.outputs['Fac']
    if sheen:
        # Interlocking threads. Object-space bias leaves a weave on both the
        # vertical faces and the top of the duffel when there is no UV unwrap.
        coords = node('VectorRotate',-1240,-530)
        coords.rotation_type = 'EULER_XYZ'
        coords.inputs['Rotation'].default_value = (.62,.21,.12)
        link(position,coords.inputs['Vector'])
        rows = node('TexWave',-990,-539)
        columns = node('TexWave',-764,-524)
        for wave,axis,factor in ((rows,'X',1.),(columns,'Z',.84)):
            wave.bands_direction = axis
            wave.inputs['Scale'].default_value = freq*factor*.125
            wave.inputs['Distortion'].default_value = .57
            wave.inputs['Detail Scale'].default_value = 4.
            link(coords.outputs[0],wave.inputs[0])
        weave = node('Math',-508,-540)
        weave.operation='MULTIPLY'
        link(rows.outputs[0],weave.inputs[0])
        link(columns.outputs[0],weave.inputs[1])
        thread = node('MixRGB',-509,-234)
        thread.inputs[0].default_value=.70
        link(relief_src,thread.inputs[1])
        link(weave.outputs[0],thread.inputs[2])
        relief_src = thread.outputs[0]
        dyed = node('MixRGB',-210,200)
        dyed.blend_type='MULTIPLY'
        dyed.inputs[0].default_value=.34
        link(dye.outputs[0],dyed.inputs[1])
        link(relief_src,dyed.inputs[2])
        link(dyed.outputs[0],shader.inputs['Base Color'])
        bump.inputs['Strength'].default_value=.68
    link(relief_src,bump.inputs['Height'])
    link(bump.outputs['Normal'],shader.inputs['Normal'])
    return mat


def _materials():
    mats = dict(
        ivory=_pigment(_fabric("Cuero marfil · NK 850 Geo", (245,242,234), 630, .00065, rough=.37)),
        badge=_pigment(_fabric("Escudo bordado",(254,250,248),425,.001,.19)),
        black=_fabric("Cuero negro", (30,30,32), 630, .00065, rough=.43),
        seam=_material("Costura de cuero", (44,39,34),.81),
        canvas=_fabric("Lona añil", (22,50,100), 610, .00079, .24),
        ocean=_fabric("Bolsillo azul", (27,78,156), 610, .00077, .25),
        tape=_fabric("Cincha azul oscuro", (16,28,47), 410, .00074, .17),
        piping=_fabric("Ribete marfil", (209,211,205), 345, .00045, .13),
        wool=_fabric("Lana azul", (27,87,176), 395, .00168, .46,.84),
        cream=_fabric("Lana blanca", (235,232,219), 395, .00168, .46,.84),
        rib=_fabric("Lana azul oscura", (18,47,91), 400, .00149,.36,.83),
        metal=_material("Tirador de aluminio", (153,157,157), .35,.76),
        bottle=_material("Polietileno translúcido", (200,212,206), .28),
        lid=_material("Tapón de plástico azul", (26,80,157), .37),
        amber=_material("Tapón de plástico miel", (227,153,52), .39),
        valve=_material("Válvula de goma", (68,69,65), .82),
    )

    # Milky soft plastic in contact with water. The lower part is slightly darker.
    mat = mats['bottle']
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Transmission Weight'].default_value=.23
    bsdf.inputs['Subsurface Weight'].default_value=.29
    bsdf.inputs['Subsurface Scale'].default_value=.009
    bsdf.inputs['IOR'].default_value=1.48
    bsdf.inputs['Coat Weight'].default_value=.32
    bsdf.inputs['Coat Roughness'].default_value=.18
    tc=nt.nodes.new('ShaderNodeTexCoord')
    tc.location=(-900,372)
    sep=nt.nodes.new('ShaderNodeSeparateXYZ')
    sep.location=(-680,371)
    nt.links.new(tc.outputs['Generated'],sep.inputs[0])
    level=nt.nodes.new('ShaderNodeValToRGB')
    level.name='Nivel de agua'
    level.location=(-474,372)
    level.color_ramp.elements[0].position=.42
    level.color_ramp.elements[0].color=(.34,.49,.55,1)
    level.color_ramp.elements[1].position=.44
    level.color_ramp.elements[1].color=(.69,.70,.62,1)
    nt.links.new(sep.outputs['Z'],level.inputs[0])
    nt.links.new(level.outputs[0],bsdf.inputs['Base Color'])
    mats['half'] = mat.copy()
    mats['half'].name = mat.name + ' · medio lleno'
    stops = mats['half'].node_tree.nodes['Nivel de agua'].color_ramp.elements
    stops[0].position=.292
    stops[1].position=.308
    drop = _material('Atrezzo · condensación',(190,210,220),.089)
    drop_shader = drop.node_tree.nodes['Principled BSDF']
    drop_shader.inputs['IOR'].default_value=1.333
    drop_shader.inputs['Transmission Weight'].default_value=.78
    mats['drop']=drop
    return mats


def _curve(g, points, radius, mat, count=7, loop=False):
    pairs = zip(points, points[1:]+[points[0]] if loop else points[1:])
    for a,b in pairs:
        g.rod(a,b,radius,mat,count,False)


def _ringed(g, rings, colors, smooth=True):
    """Closed successive rings around a solid. Bottom to top, CCW viewed from top."""
    n = len(rings[0])
    k = len(g.v)
    for ring in rings:
        g.v.extend(ring)
    g.face(tuple(range(k+n-1,k-1,-1)),colors[0])
    for j,mat in enumerate(colors):
        for i in range(n):
            a,b = k+j*n+i,k+j*n+(i+1)%n
            face = (a,b,b+n,a+n)
            g.face(face,mat,smooth)
    k += n*len(colors)
    g.face(tuple(range(k,k+n)),colors[-1])


def _lathe(g,x,y,profile,mat,res=48):
    rings = [[(x+r*cos(i*2*pi/res),y+r*sin(i*2*pi/res),z)
              for i in range(res)] for r,z in profile]
    _ringed(g,rings,[mat]*(len(rings)-1))


def _football(col,m):
    """32 individually curved and rolled panels from a truncated icosahedron."""
    g = _Geometry("Balón de cuero · 12 pentágonos y 20 hexágonos",col)
    centre = Vector((-5.995,-37.575,.1094))
    radius = .11
    # Deep lining visible between the rounded leather panels.
    _lathe(g, centre.x,centre.y,
           [(.108*cos(a*pi/48),centre.z+.108*sin(a*pi/48))
            for a in range(-23,24)], m['seam'],72)
    phi = (1+math.sqrt(5))/2
    rot = Euler((.46,.64,-.19)).to_matrix()
    verts = [rot@Vector(p).normalized() for a in (-1,1) for b in (-phi,phi)
             for p in ((0,a,b),(a,b,0),(b,0,a))]
    adj = [[j for j,v in enumerate(verts) if .01 < (v-u).length < 1.1] for u in verts]
    corner = {(i,j):(2*verts[i]+verts[j]).normalized()
              for i in range(12) for j in adj[i]}
    faces = [([corner[i,j] for j in adj[i]],m['ivory']) for i in range(12)]
    for i,j,k in combinations(range(12),3):
        if j in adj[i] and k in adj[i] and k in adj[j]:
            faces.append(([corner[u,v] for u,v in ((i,j),(j,i),(j,k),(k,j),(k,i),(i,k))],
                          m['ivory']))
    assert len(faces) == 32
    for index,(poly,mat) in enumerate(faces):
        n = sum(poly, Vector()).normalized()
        u = n.orthogonal().normalized()
        v = n.cross(u)
        poly.sort(key=lambda p: atan2(p.dot(v),p.dot(u)))
        boundary = [a.lerp(b,i/10).normalized() for a,b in zip(poly,poly[1:]+[poly[0]])
                    for i in range(10)]
        start = len(g.v)
        g.v.append(tuple(centre+n*radius))
        count = len(boundary)
        # Radius diminishes in the last 1.5 mm, creating recessed stitching lines.
        for ring,(ratio,dip) in enumerate(((.15,0),(.32,.000012),(.50,.000052),
                                          (.68,.000098),(.82,.000167),(.921,.000262),
                                          (.962,.00049),(.982,.00094),(.986,.00208))):
            idx = len(g.v)
            g.v.extend(tuple(centre + n.lerp(p,ratio).normalized()*(radius-dip))
                       for p in boundary)
            for k in range(count):
                a,b = idx+k,idx+(k+1)%count
                g.face((start,a,b) if ring==0 else (a-count,a,b,b-count),mat,True)
        if index==0:
            g.rod(centre+n*.1097,centre+n*.11025,.0031,m['valve'],16)
            g.rod(centre+n*.1102,centre+n*.11032,.0012,m['seam'],12)
    ob=g.finish()
    # Registration follows the same curved, sewn panel surfaces on both sides.
    n = Vector((-.65,.70,.30)).normalized()
    u = Vector((0.,0.,1.)).cross(n).normalized()
    v = n.cross(u)
    def ink(point):
        d=(Vector(point)-centre)/radius
        return (5148+276*(1+d.dot(u)),1164+276*(1.-d.dot(v)))
    _uvs(ob,[ink(pt) for pt in g.v],
         lambda pos: 5424 if (pos-centre).dot(n)<0. else None)
    ob['diámetro_m'] = .22
    return ob


def _water(col,m):
    for k,(x,y) in enumerate([(-7.003,-37.713),(-6.853,-37.605)]):
        g = _Geometry("Bidón de banda "+str(k+1),col)
        cap = m['lid' if k==0 else 'amber']
        # Low cylindrical base and rounded shoulders with three moulded grip rings.
        profile = [(.028,0),(.036,.0017),(.038,.005),(.038,.017),
                   (.0376,.019),(.0376,.108),(.038,.112),(.038,.130)]
        for z in (.132,.142,.152):
            profile += [(.0379,z),(.036,z+.002),(.0358,z+.0045),
                        (.0378,z+.0065),(.038,z+.009)]
        profile += [(.0377,.165),(.036,.169),(.032,.176),(.027,.179),
                    (.024,.183),(.024,.196)]
        _lathe(g,x,y,profile,m['bottle' if not k else 'half'])
        # The moulded measuring marks are unnumbered and sit off the central axis.
        for j in range(10):
            a=1.47+k*.38
            b=a+(.36 if j%3==0 else .165)
            z=.044+.0067*j
            def tick(t):
                return (x+.03805*cos(t),y+.03805*sin(t),z)
            for i in range(4):
                g.rod(tick(a+(b-a)*i/4),tick(a+(b-a)*(i+1)/4),.00063,m['lid'],5,False)
        rng = Random(1730+k)
        for _ in range(32):
            a=rng.uniform(.82,3.33)
            z=rng.uniform(.04,.113)
            r=rng.uniform(.00048,.00155)
            xx,yy=x+.03755*cos(a),y+.03755*sin(a)
            _lathe(g,xx,yy,[(r*.56,z-r),(r,z-r*.18),(r*.82,z+r*.65),
                            (r*.28,z+r*1.32)],m['drop'],7)
        _lathe(g,x,y,[(.026,.187),(.028,.189),(.028,.201),
                      (.026,.204),(.015,.205),(.010,.208),(.009,.212)],cap)
        _lathe(g,x,y,[(.007,.211),(.007,.221),(.009,.223),(.009,.226),(.007,.227)],
               m['valve'],24)
        _lathe(g,x,y,[(.003,.227),(.003,.2272)],m['black'],20)
        for j in range(44):
            a=2*pi*j/44
            p=(x+.028*cos(a),y+.028*sin(a))
            g.rod((*p,.1895),(*p,.200),.00068,cap,5,False)
        for z,w in ((.024,.0075),(.035,.0024),(.115,.003)):
            _lathe(g,x,y,[(.03805,z),(.03805,z+w)],m['lid'])
        g.finish()


def _signed_power(a,p):
    return math.copysign(abs(a)**p,a)


def _bag(col,m):
    """Soft duffel with end piping, sewn webbing, curved handles and zipper."""
    g = _Geometry("Bolsa de material · lona y cremallera",col)
    x0,y0 = -6.46,-37.705
    ang = -.134
    def tr(x,y,z):
        return (x0+x*cos(ang)-y*sin(ang),y0+x*sin(ang)+y*cos(ang),z)
    def body(x,t,scale=1.,extra=0.):
        yy = .15*_signed_power(cos(t),.59)*scale
        zz = .143*_signed_power(sin(t),.60)*scale
        soft = .0043*sin(x*46+.4+4*t)*sin(3*t+1.6) + .0029*cos(9*t+11*x)
        soft += .0032*cos(21*t-x*34+.4*sin(x*36))*sin(8*x-1.4)**4
        skin = soft*(.77+.23*cos(14*x)) + extra
        return tr(x,yy+skin*cos(t),max(.001, .141+zz+skin*sin(t)+.004*sin(9*x)*max(0.,sin(t))))
    count = 64
    grid = [(-.302,.25),(-.301,.52),(-.298,.80),(-.288,.915),(-.271,.972)]
    grid += [(-.25+i*.5/40,1.) for i in range(41)]
    grid += [(.271,.972),(.288,.915),(.298,.80),(.301,.52),(.302,.25)]
    rings = [[body(x,j*2*pi/count,scale) for j in range(count)] for x,scale in grid]
    _ringed(g,rings,[m['canvas']]*(len(grid)-1))
    for d in (-1,1):
        pts = [body(.273*d,j*2*pi/count,.975,.0015) for j in range(count)]
        _curve(g,pts,.0036,m['piping'],8,True)
    # Seam underneath the top zip.
    for j in range(44):
        x,x2=-.265+.53*j/44,-.265+.53*(j+1)/44
        g.patch([body(x,1.556,1.,.001),body(x2,1.556,1.,.001),
                 body(x2,1.586,1.,.001),body(x,1.586,1.,.001)],m['tape'])
        g.rod(body(x,pi/2,1.,.0024),body(x2,pi/2,1.,.0024),.002,m['metal'],6,False)
    # Webbing travels vertically over each side and curves into the handles.
    for sign in (-1,1):
        sockets=[]
        for x in (-.155,.155):
            for i in range(27):
                t = -1.37+2.58*i/27
                t2 = t+2.58/27
                if sign<0:
                    t,t2 = pi-t,pi-t2
                g.patch([body(x-.019,t,1.,.0034),body(x-.019,t2,1.,.0034),
                         body(x+.019,t2,1.,.0034),body(x+.019,t,1.,.0034)],m['tape'])
                for dx in (-.015,.015):
                    g.rod(body(x+dx,t,1.,.0041),body(x+dx,t2,1.,.0041),
                          .00055,m['canvas'],4,False)
            pp = body(x,1.21 if sign>0 else pi-1.21,1.,.003)
            sockets.append(Vector(pp) + Vector((0.,0.,.018)))
            for d in (-1,1):
                g.rod((pp[0]+d*.019,pp[1],pp[2]-.006),
                      (pp[0]+d*.019,pp[1],pp[2]+.019),.0022,m['metal'])
            for z in (-.006,.019):
                g.rod((pp[0]-.019,pp[1],pp[2]+z),(pp[0]+.019,pp[1],pp[2]+z),.0021,m['metal'])
        def handle(j,off):
            t = j*pi/42
            # Anchor both ends on the exact buckle positions, even on creased cloth.
            pivot = sockets[0].lerp(sockets[1],(1.-cos(t))*.5)
            dx = -off*cos(t)
            dy = -sign*.052*sin(t)**.91+.0165*sin(t*1.95)*sin(t)
            dz = (.118+off*.93)*sin(t)**.79+.011*sin(t*2)
            return tuple(pivot+Vector((dx*cos(ang)-dy*sin(ang),dx*sin(ang)+dy*cos(ang),dz)))
        for j in range(42):
            g.patch([handle(j,-.015),handle(j,.015),handle(j+1,.015),
                     handle(j+1,-.015)],m['tape'])
            for off in (-.015,.015):
                g.rod(handle(j,off),handle(j+1,off),.00195,m['tape'],7,False)
        # Twin ivory-edged lateral pockets.
        g.box(tr(0.,sign*.151,.115),(.264,.023,.131),m['ocean'],ang)
        for z in (.055,.165):
            g.rod(tr(-.124,sign*.164,z),tr(.124,sign*.164,z),.0021,m['piping'],8)
        for d in (-1,1):
            g.rod(tr(-.124,sign*.164,.15+d*.002),tr(.124,sign*.164,.15+d*.002),
                  .0018,m['tape'],6)
        _curve(g,[tr(.082,sign*.166,.148),tr(.084,sign*.177,.122),
                  tr(.096,sign*.177,.122),tr(.094,sign*.166,.148)],.0019,m['metal'],8,True)
    patch=_Geometry('Escudo · bordado en el bolsillo',col)
    patch.patch([tr(x,.1638,z) for x,z in ((.043,.059),(-.043,.059),(-.043,.145),(.043,.145))],m['badge'])
    _uvs(patch.finish(),[(577,1727),(863,1727),(863,1441),(577,1441)])
    for side in (-1,1):
        for i in range(17):
            start=-.042+i*.005
            g.rod(tr(start,.1642,.102+.042*side),tr(start+.003,.1642,.102+.042*side),.00053,m['ocean'],4,False)
            g.rod(tr(side*.042,.1642,.102+start),tr(side*.042,.1642,.105+start),.00053,m['ocean'],4,False)
    ob = g.finish()
    bevel=ob.modifiers.new("Bordes cosidos", 'BEVEL')
    bevel.width,bevel.segments,bevel.angle_limit=.003,2,math.radians(58.)


def _scarf(col,m):
    """A folded wool strip falling down the back, over the seat and out to the pit."""
    g = _Geometry("Bufanda blanquiazul · punto y flecos",col)
    # Last seat of the north dugout. Co-ordinates are (y,z) in the cross-section.
    profile = [
        (-39.468,-.105), (-39.455,.036), (-39.442,.157),
        (-39.436,.227), (-39.428,.25), (-39.411,.257),
        (-39.367,.259), (-39.343,.255), (-39.329,.237),
        (-39.322,.173), (-39.315,.04), (-39.30,-.091),
        (-39.281,-.139), (-39.243,-.158), (-39.146,-.163),
        (-39.064,-.158), (-38.987,-.163), (-38.949,-.166),
        (-38.924,-.184), (-38.911,-.236), (-38.902,-.322),
        (-38.901,-.405), (-38.893,-.477),
    ]
    pts = [Vector((0.,y,z)) for y,z in profile]
    path=[]
    for i,p1 in enumerate(pts[:-1]):
        p0,p2,p3=pts[max(i-1,0)],pts[i+1],pts[min(i+2,len(pts)-1)]
        for j in range(7):
            t=j/7
            path.append((2*p1 + (p2-p0)*t + (2*p0-5*p1+4*p2-p3)*t*t +
                         (-p0+3*p1-3*p2+p3)*t*t*t)*.5)
    path.append(pts[-1])
    dist=[0.]
    for a,b in zip(path,path[1:]):
        dist.append(dist[-1]+(a-b).length)
    last=len(path)-1
    def point(i,u):
        t=dist[i]
        p=path[i]
        tangent=(path[min(i+1,last)]-path[max(i-1,0)]).normalized()
        outward=Vector((0.,-tangent.z,tangent.y))
        amount=.0037+.0032*abs(tangent.z)
        rib = (sin(4.2*pi*u+t*4.4) + .29*cos(8.2*pi*u-6*t)) * amount
        edge = .0028*u**4
        drape = .006*sin(t*4+2.)*u + .012*cos(2.6*t)*u*u
        xx = -6.227+.091*u+.023*sin(t*3.9)+.009*cos(t*12)*u
        return tuple(p + Vector((xx,0.,0.))+outward*(rib+edge)+tangent*drape)

    nu=28
    for i in range(last+1):
        g.v.extend(point(i,2*j/nu-1.) for j in range(nu+1))
    for i in range(last):
        t=.5*(dist[i]+dist[i+1])
        end_distance=min(t,dist[-1]-t)
        band = int((t+.045)/.103)
        yarn = m['wool'] if band%2==0 else m['cream']
        if end_distance<.051:
            yarn = m['cream'] if .016<end_distance<.032 else m['rib']
        for j in range(nu):
            a=i*(nu+1)+j
            g.face((a,a+1,a+nu+2,a+nu+1),yarn,True)
    strip = g.finish()
    hem = strip.modifiers.new("Dobladillo de punto",'SOLIDIFY')
    hem.thickness = .0035
    hem.offset = 0.
    fleece = _Geometry("Bufanda · flecos de lana",col)
    rng = Random(1997)
    for i in (0,last):
        for j in range(42):
            u = 2*j/41.-1.
            x,y,z = point(i,u)
            a = rng.uniform(0,2*pi)
            drop = rng.uniform(.061,.091)
            for twist in (-1,1):
                p = [(x+(.003*sin(2*pi*t+a)+.005*t*u+.0018*twist*cos(12*t+a))*t,
                      y+(.003*cos(t*5+a)+.002*twist*sin(t*12+a))*t,
                      z-drop*t) for t in (0.,.14,.29,.47,.64,.82,1.)]
                _curve(fleece,p,.00135,m['cream'] if (j//3)%2 else m['wool'],5)
    fleece.finish()


def build():
    """Add just the removable period props. No dependencies on scene state or lights."""
    collection = bpy.data.collections.new("Atrezzo · banquillo Nord · interpretación")
    bpy.context.scene.collection.children.link(collection)
    collection['fuente'] = "Elementos de ambientación. Objetos y emplazamiento interpretativos."
    mats = _materials()
    _football(collection,mats)
    _water(collection,mats)
    _bag(collection,mats)
    _scarf(collection,mats)
    for ob in collection.objects:
        # Keep every origin at its own base to make the pieces individually adjustable.
        bbox=[Vector(v) for v in ob.bound_box]
        loc=sum(bbox,Vector())/len(bbox)
        loc.z=min(p.z for p in bbox)
        for v in ob.data.vertices:
            v.co -= loc
        ob.location = loc
        ob.data.update()
    return collection
