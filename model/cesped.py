"""Terreno y equipamiento. Sarrià, temporada 1996/97. Blender 4.4, metros.

Origen del campo en el centro. +X hacia Gol Sud, +Y hacia la cubierta.
Referencias de trabajo (sin incorporar fotos, logotipos ni fuentes externas):
* El CSIC documenta dos fosos de 12 plazas y uno de 3 m para delegados
  (E. Cruces, Informes de la Construcción, 1981, p. 185).
* RTVE, foto de la despedida de 1997: banquillos en el lado descubierto,
  redes tensadas, desgaste en porterías, anuncios planos en la hierba.
  https://img.rtve.es/imagenes/ultimo-partido-oficial-estadio-sarria/1594235427561.jpg
* Galería de Estadios de España, tribuna este y vista de la última jornada.
  https://espanaestadios.com/2018/12/10/barcelona-estadi-de-sarria/
  https://espanaestadios.com/wp-content/uploads/2018/12/espanyol210615ilastgame.jpg
* Perímetro medido sobre la planta reconstruida por sectores. 105 × 70 m
  es una hipótesis de partida. Verificación pendiente con plano de replanteo.
Las posiciones exactas de vallas, gráfica de los paneles, sección del foso,
corte, zonas de desgaste y accesorios son interpretaciones de las imágenes.
"""
import math
from math import sin, cos, pi, hypot, atan2
import random

import bpy
from mathutils import Vector

HALF_X, HALF_Y = 52.5, 35.0
POST_D = 0.12
LINE = 0.115
Z_LIME = 0.005
PITS = ((-9.0, 8.0), (0.0, 3.0), (9.0, 8.0))
# Supone cota de explanada bajo el estadio menor o igual a -0,85 m.
PIT_FRONT = -37.95
PIT_BACK = -39.84


def _srgb(rgb):
    def linear(x):
        x /= 255
        return x / 12.92 if x <= 0.04045 else ((x + .055) / 1.055) ** 2.4
    return tuple(linear(c) for c in rgb) + (1.0,)


def _material(name, rgb, rough=.72, metal=0.0):
    mat = bpy.data.materials.new('Campo · ' + name)
    mat.diffuse_color = _srgb(rgb)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = mat.diffuse_color
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    return mat


def _grass():
    """Color in metres, attached to the field mesh. No external textures."""
    mat = _material("Hierba natural · bandas y tierra", (78,115,55), .89)
    nt = mat.node_tree
    nodes, link = nt.nodes, nt.links.new
    bsdf = nodes.get('Principled BSDF')
    bsdf.location = (1550, 300)
    bsdf.inputs['Specular IOR Level'].default_value = .21
    nodes.get('Material Output').location = (1880, 300)

    def node(ntype, x, y, title):
        n = nodes.new('ShaderNode' + ntype)
        n.label = title
        n.location = (x, y)
        return n

    def set_in(n, socket, value):
        if isinstance(value, (float, int, tuple)):
            n.inputs[socket].default_value = value
        else:
            link(value, n.inputs[socket])

    def op(oper, a, b, x, y, label, clamp=False):
        n = node('Math', x, y, label)
        n.operation, n.use_clamp = oper, clamp
        set_in(n, 0, a)
        set_in(n, 1, b)
        return n.outputs[0]

    def mix(a, b, fac, x, y, label):
        n = node('MixRGB', x, y, label)
        set_in(n, 0, fac)
        set_in(n, 1, a)
        set_in(n, 2, b)
        return n.outputs[0]

    def noise(scale, detail, x, y, label):
        n = node('TexNoise', x, y, label)
        n.noise_dimensions = '3D'
        set_in(n, 'Vector', position)
        set_in(n, 'Scale', scale)
        set_in(n, 'Detail', detail)
        set_in(n, 'Roughness', .615)
        return n.outputs['Fac']

    def oval(dx, dy, sx, sy, x, y, label):
        v = node('VectorMath', x, y, label)
        v.operation = 'SUBTRACT'
        set_in(v, 0, folded)
        set_in(v, 1, (dx, dy, 0))
        m = node('VectorMath', x+195, y, "Semiejes en m")
        m.operation = 'MULTIPLY'
        set_in(m, 0, v.outputs[0])
        set_in(m, 1, (1/sx, 1/sy, 1))
        d = node('VectorMath', x+390, y, "Distancia")
        d.operation = 'LENGTH'
        set_in(d, 0, m.outputs[0])
        return op('SUBTRACT', 1., d.outputs['Value'], x+581, y, label, True)

    position = node('TexCoord', -1790, 340, "Metros locales").outputs['Object']
    fold = node('VectorMath', -1520, -255, "Ambas porterías")
    fold.operation = 'ABSOLUTE'
    set_in(fold, 0, position)
    folded = fold.outputs[0]
    sep = node('SeparateXYZ', -1410, 1375, "Eje de siega")
    set_in(sep, 0, position)
    phase = op('MULTIPLY', sep.outputs['X'], pi / 5.25, -1210, 1375, "Pasadas de 5,25 m")
    phase = op('SINE', phase, 0., -1020, 1375, "Dirección")
    phase = op('MULTIPLY', phase, 8., -830, 1375, "Borde suave")
    phase = op('TANH', phase, 0., -650, 1375, "Bandas")
    stripes = op('MULTIPLY', phase, .031, -455, 1375, "Contraste de siega")
    broad = noise(.128, 3.1, -1210, 1020, "Riego y densidad")
    local = noise(1.46, 3.5, -1210, 640, "Manchas de césped")
    blade = noise(41., 2.4, -1210, 260, "Fibra y tierra")
    # Combine at different scales to maintain the surface at eye level and in aerial shots.
    col = mix(broad, local, .51, -900, 1060, "Variación de color")
    col = mix(col, blade, .43, -682, 1030, "Detalle fino")
    col = op("ADD", col, stripes, -120, 1020, "Hierba peinada")
    ramp = node("ValToRGB", 147, 987, "Verde mediterráneo")
    set_in(ramp, 0, col)
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = .21, _srgb((32,69,29))
    cr.elements[1].position, cr.elements[1].color = .79, _srgb((111,144,60))
    el = cr.elements.new(.51)
    el.color = _srgb((66,112,41))

    mouth = oval(51.6, 0., 3.0, 7.1, -1230, -220, "Área de portero")
    mark = oval(41.5, 0., 1.13, 1.05, -1230, -535, "Punto de penalti")
    middle = oval(0., 0., 26., 12., -1230, -850, "Desgaste central")
    middle = op("MULTIPLY", middle, .23, -380, -895, "Poca calva en el centro")
    mark = op('MULTIPLY', mark, .66, -380, -585, "Tierra removida")
    wear = op('MAXIMUM', mouth, mark, -163, -350, "Acción del portero")
    wear = op('MAXIMUM', wear, middle, 48, -372, "Desgaste")
    speckle = mix(local, blade, .38, -370, 110, "Bordes irregulares")
    speckle = op('SUBTRACT', speckle, .5, -136, 80, "Tacos sobre la hierba")
    speckle = op('MULTIPLY', speckle, 1.45, 62, 80, "Rotura de la zona")
    wear = op('ADD', wear, speckle, 298, -225, "Moteado")
    wr = node("ValToRGB", 508, -243, "Suelo desgastado")
    set_in(wr, 0, wear)
    wr.color_ramp.elements[0].position = .12
    wr.color_ramp.elements[1].position = .82
    wr.color_ramp.interpolation = 'EASE'
    soil = mix(_srgb((89,67,42)), _srgb((179,149,99)), blade, 517, 297, "Tierra seca")
    green = mix(ramp.outputs[0], soil, wr.outputs[0], 1095, 735, "Césped y calvas")
    link(green, bsdf.inputs["Base Color"])
    bump = node("Bump", 1115, 180, "Briznas a ras de campo")
    set_in(bump, 'Strength', .38)
    set_in(bump, 'Distance', .012)
    set_in(bump, 'Height', blade)
    link(bump.outputs[0], bsdf.inputs['Normal'])
    return mat


class _Geometry:
    """Batch the many individual rods, ties and net filaments into named meshes."""
    def __init__(self, name, collection):
        self.name, self.col = name, collection
        self.v, self.f, self.indices, self.mats, self.smooth = [], [], [], {}, []

    def face(self, inds, mat, smooth=False):
        if mat not in self.mats:
            self.mats[mat] = len(self.mats)
        self.f.append(inds)
        self.indices.append(self.mats[mat])
        self.smooth.append(smooth)

    def patch(self, points, mat):
        i = len(self.v)
        self.v.extend(points)
        self.face(tuple(range(i, i + len(points))), mat)

    def rect(self, x0, x1, y0, y1, z, mat):
        if x0 > x1:
            x0, x1 = x1, x0
        if y0 > y1:
            y0, y1 = y1, y0
        self.patch([(x0,y0,z), (x1,y0,z), (x1,y1,z), (x0,y1,z)], mat)

    def box(self, center, dims, mat, angle=0.):
        x, y, z = center
        u, v, w = (d * .5 for d in dims)
        a, b = cos(angle), sin(angle)
        i = len(self.v)
        self.v.extend((x+a*p-b*q, y+b*p+a*q, z+r) for r in (-w,w)
                      for p,q in ((-u,-v),(u,-v),(u,v),(-u,v)))
        for face in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
            self.face(tuple(i+j for j in face), mat)

    def rod(self, a, b, radius, mat, count=8, caps=True):
        a, b = Vector(a), Vector(b)
        d = (b-a).normalized()
        if d.length_squared < .01:
            return
        side = Vector((1,0,0)) if abs(d.z) > .92 else Vector((0,0,1))
        u = d.cross(side).normalized() * radius
        v = d.cross(u)
        i = len(self.v)
        circle = [u*cos(j*2*pi/count) + v*sin(j*2*pi/count) for j in range(count)]
        self.v.extend(tuple(p+r) for p in (a,b) for r in circle)
        if caps:
            self.face(tuple(range(i+count-1,i-1,-1)),mat)
            self.face(tuple(range(i+count,i+2*count)),mat)
        for j in range(count):
            k = (j+1) % count
            self.face((i+j,i+k,i+k+count,i+j+count),mat,True)

    def finish(self):
        if not self.f:
            return None
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v, [], self.f)
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", self.indices)
        mesh.polygons.foreach_set("use_smooth", self.smooth)
        mesh.update()
        ob = bpy.data.objects.new(self.name, mesh)
        self.col.objects.link(ob)
        return ob


def _field(col, m):
    """Contiguous grass and safety strips fitted to the real nonrectangular bowl."""
    g = _Geometry("01 · Césped y bandas de seguridad", col)
    base = m['grass']
    # A single central quad, with genuine apertures in the strip at the three dugouts.
    g.rect(-54.8, 54.8, -37.5, 37.5, 0, base)
    # Extra span to the field-side lip of each recess, without any coplanar overlap.
    xsteps = sorted(set([i*54.8/32 for i in range(-32,33)] +
                        [c+s*w/2 for c,w in PITS for s in (-1,1)]))
    for s in (-1,1):
        for x0,x1 in zip(xsteps, xsteps[1:]):
            y0, y1 = _edge_side(s,x0)+s*.25, _edge_side(s,x1)+s*.25
            start = s*37.5
            if s<0 and any(abs((x0+x1)/2-c)<w/2 for c,w in PITS):
                g.rect(x0,x1,PIT_FRONT,-37.5,0.,base)
                start = PIT_BACK
            pts = [(x0,start,0), (x1,start,0), (x1,y1,0), (x0,y0,0)]
            if y0 + y1 < 2*start:
                pts.reverse()
            g.patch(pts,base)
        for j in range(60):
            y0,y1 = -37.5+j*1.25, -37.5+(j+1)*1.25
            x0,x1 = _edge_end(s,y0)+s*.24, _edge_end(s,y1)+s*.24
            pts = [(s*54.8,y0,0), (x0,y0,0), (x1,y1,0), (s*54.8,y1,0)]
            g.patch(pts if s>0 else pts[::-1],base)
    pitch = g.finish()
    pitch['lineas_m'] = [105.,70.]
    pitch['cota_campo_m'] = 0.0

    # Lines are on separate meshes; thin height offsets prevent z-fighting at joins.
    l = _Geometry("02 · Líneas de cal · 105 × 70 m",col)
    lime = m['lime']
    def arc(x,y,r,a,b,num,z=Z_LIME):
        for i in range(num):
            t,t2 = a+(b-a)*i/num,a+(b-a)*(i+1)/num
            p, q = r-LINE/2, r+LINE/2
            l.patch([(x+p*cos(t),y+p*sin(t),z), (x+q*cos(t),y+q*sin(t),z),
                     (x+q*cos(t2),y+q*sin(t2),z), (x+p*cos(t2),y+p*sin(t2),z)],lime)

    def dot(x,y):
        l.patch([(x+.115*cos(i*pi/16),y+.115*sin(i*pi/16),Z_LIME+.002)
                 for i in range(32)],lime)

    l.rect(-LINE/2,LINE/2,-35+LINE,35-LINE,Z_LIME,lime)
    arc(0,0,9.15,0,2*pi,168,Z_LIME+.001)
    dot(0,0)
    for s in (-1,1):
        l.rect(-52.5,52.5, s*35,s*(35-LINE),Z_LIME,lime)
        l.rect(s*52.5,s*(52.5-LINE),-35+LINE,35-LINE,Z_LIME,lime)
        # Distance from the *inside* of the goalposts to the box sides.
        for depth in (5.5,16.5):
            w = 3.66+depth
            xx = s*(52.5-depth)
            l.rect(xx,xx+s*LINE,-w,w,Z_LIME,lime)
            for t in (-1,1):
                l.rect(xx+s*LINE,s*(52.5-LINE),t*w,t*(w-LINE),Z_LIME,lime)
        alpha = math.acos(5.5/9.15)
        direction = pi if s > 0 else 0.
        arc(s*41.5,0,9.15,direction-alpha,direction+alpha,64,Z_LIME+.001)
        dot(s*41.5,0)
        for t in (-1,1):
            a = {(1,1):pi,(1,-1):pi/2,(-1,-1):0,(-1,1):1.5*pi}[s,t]
            arc(s*(52.5-LINE/2),t*(35-LINE/2),1.,a,a+pi/2,22,Z_LIME+.001)
            l.rect(s*(52.5-10.15)-LINE/2,s*(52.5-10.15)+LINE/2,t*35.10,t*35.42,Z_LIME,lime)
            l.rect(s*52.60,s*52.92,t*(35-10.15)-LINE/2,t*(35-10.15)+LINE/2,Z_LIME,lime)
    l.finish()


def _edge_side(s,x):
    return s*(37.5+(1.2 if s>0 else 3.5)*(1-(x/54.8)**2))


def _edge_end(s,y):
    return s*(54.8+2.6*(1-(y/37.5)**2))


def _goals(col, m):
    # Back curtain and roof share the same sagged boundary. The mesh is actual threadwork,
    # so parallax, silhouette and diagonal light through it survive a moving camera.
    for s,name in ((-1,"Nord"), (1,"Sud")):
        g = _Geometry("03 · Gol "+name+" · marco y tensores",col)
        net = _Geometry("03 · Gol "+name+" · red de cuerda",col)
        white, twine, steel = m["white"], m["twine"], m["steel"]
        x = s*(HALF_X-POST_D/2)
        y = 3.66+POST_D/2
        h = 2.44+POST_D/2
        floor = .038
        rear = 2.12
        def curtain(u,v):
            # Normalized horizontal [-1,1], vertical [0,1], in metres.
            return (x+s*(rear+.28*sin(v*pi)+.055*cos(u*pi/2)*sin(v*pi)),
                    y*u, floor+(2.36-.105*(1-u*u)-floor)*v)
        def roof(u,v):
            return (x+s*rear*v, y*u, h-(h-2.36+.105*(1-u*u))*v-.13*sin(v*pi))

        def side(t,u,v):
            a = roof(t,u)
            return (x+s*(rear*u+.28*sin(v*pi)*u),
                    y*t+t*.072*sin(u*pi)*sin(v*pi), floor+(a[2]-floor)*v)

        def mesh_net(fn,nu,nv,hor,ver):
            for j in range(nv+1):
                for i in range(hor):
                    u=i/hor
                    v=j/nv
                    net.rod(fn(u,v), fn((i+1)/hor,v),.0043,twine,4,False)
            for i in range(nu+1):
                for j in range(ver):
                    u=i/nu
                    v=j/ver
                    net.rod(fn(u,v),fn(u,(j+1)/ver),.0043,twine,4,False)

        g.rod((x,-y-.06,h),(x,y+.06,h),.06,white,28)
        for t in (-1,1):
            g.rod((x,y*t,-.012), (x,y*t,h),.06,white,28)
            g.rod((x,y*t,.002), (x,y*t,.08),.071,white,20)
            g.rod((x,y*t,floor),(x+s*rear,y*t,floor),.026,white,12)
            peg = (x+s*3.30,t*(y+.83),2.79)
            g.rod((peg[0],peg[1],0),peg,.027,steel,10)
            g.rod((peg[0],peg[1],2.70),peg,.032,white,10)
            g.rod(peg,curtain(t,1),.009,twine,6)
            g.rod(curtain(t,1),curtain(t,0),.0075,twine,6)
            g.rod((x,y*t,h),curtain(t,1.),.013,twine,8)
            for i in range(12):
                g.rod((x,t*y,i*.20+.10),(x+.055*s,t*y,i*.20+.10),.012,m["steel"],6)
            mesh_net(lambda u,v:side(t,u,v),19,21,10,10)
        g.rod(curtain(-1,0),curtain(1,0),.0255,white,12)
        for i in range(18):
            g.rod(curtain(i/9-1,1),curtain((i+1)/9-1,1),.011,twine,6)
        mesh_net(lambda u,v: curtain(2*u-1,v),66,21,16,12)
        mesh_net(lambda u,v: roof(2*u-1,v),66,19,16,12)
        g.finish()
        net.finish()


def _tufts(col,m):
    """Short grass tufts lend relief to the touchlines and goalmouths in close-ups.

    The custom cards stay low and are intentionally sparse. The continuous
    procedural pitch behind them carries almost all colour in the wide shots.
    """
    rng = random.Random(19970621)
    r = rng.uniform
    g = _Geometry("01 · Briznas · calvas y bandas",col)
    palette = (m['grass_dark'],m['grass_light'],m['grass_light'],m['grass_tips'])
    for s in (-1,1):
        for k in range(4100):
            if k<2050:
                u,v = r(49.2,53.7),r(-6.5,6.5)
                # Leave a bare, trodden patch and two sharp white lines.
                if ((u-51.75)/1.72)**2+(v/4.2)**2 < r(.50,1.5) or 52.36<u<52.52:
                    continue
                x,y = s*u,v
            else:
                x,y = r(-52.,52.), s*r(35.02,36.37)
            heading = r(-pi,pi)
            for _ in range(6):
                a = heading+r(-1.95,1.95)
                w = r(.0016,.004)
                stem = r(.009,.028)
                lean = r(.004,.019)
                dx,dy = cos(a),sin(a)
                px,py = x+r(-.018,.018),y+r(-.018,.018)
                g.patch([(px-dy*w,py+dx*w,-.001),(px+dy*w,py-dx*w,-.001),
                         (px+dx*lean,py+dy*lean,stem)],rng.choice(palette))
    g.finish()


def _corner_flags(col,m):
    g = _Geometry("04 · Banderines de esquina",col)
    for sx in (-1,1):
        for sy in (-1,1):
            x,y = sx*(HALF_X-LINE/2),sy*(HALF_Y-LINE/2)
            g.rod((x,y,0),(x,y,1.565),.020,m['white'],14)
            g.rod((x,y,.01),(x,y,.085),.038,m['steel'],12)
            g.rod((x,y,1.54),(x,y,1.581),.025,m['blue'],12)
            def point(u,v):
                theta = .65*sx+1.34*sy
                ripple = .057*sin(8.5*u+1.42*v+theta) * u**.72
                return (x+.394*u, y-.087*u + ripple,
                        1.524 - v*.296 - u*u*.090 + .025*sin(u*pi*2-v)*u)
            for i in range(18):
                for j in range(10):
                    aa, bb = i/18, (i+1)/18
                    cc, dd = j/10,(j+1)/10
                    g.patch([point(aa,cc),point(bb,cc),point(bb,dd),point(aa,dd)],
                            m['blue'] if j<5 else m['white'])
    g.finish()


def _pits(col,m):
    """Low transparent hoods, sunken dugouts, concrete stairs and 12 + 12 seats."""
    for cx,w in PITS:
        g = _Geometry(("05 · Foso de delegados" if cx==0 else
                       "05 · Banquillo "+("Nord" if cx<0 else "Sud")), col)
        glass = _Geometry("05 · Marquesina curva %+.0f m" % cx,col)
        lo,hi = cx-w/2,cx+w/2
        front,back = PIT_FRONT, PIT_BACK
        galvanized = m['metal']
        floor = -.65
        g.box((cx,(back+front)/2,floor-.045), (w,front-back,.09),m['cement'])
        g.box((cx,back+.035,.04),(w,.076,1.42),m['cement'])
        for q in (lo+.038,hi-.038):
            g.box((q,(back+front)/2,-.27),(.076,front-back,.776),m['cement'])
        g.box((cx,front-.034,-.32),(w,.068,.67),m['cement'])
        g.box((cx,front-.071,.015),(w,.142,.052),galvanized)
        # Stepped access on the side of each pit closest to the centre line.
        near_lo = cx>=0
        step_x = lo+.48 if near_lo else hi-.48
        for j in range(4):
            top = -j*.161
            sy = front-.2-j*.30
            g.box((step_x,sy,(top+floor)/2),(.81,.305,top-floor),m['cement'])
            g.box((step_x,sy-.133,top+.004),(.8,.035,.008),galvanized)
        x1,x2 = (lo+.945,hi-.08) if near_lo else (lo+.08,hi-.945)
        middle, width = (x1+x2)/2, x2-x1
        # The opaque blue kickboard and narrow bench face the pitch.
        cy = back+.675
        g.box((middle,cy,floor+.20),(width-.04,.37,.38),m['ink'])
        g.box((middle,cy,floor+.395),(width,.472,.043),galvanized)
        count = 12 if w>4 else 3
        for i in range(count):
            px = x1+(i+.5)*width/count
            wide = min(.49,width/count-.042)
            g.box((px,cy+.015,floor+.435),(wide,.439,.073),m['blue'])
            g.box((px,cy-.221,floor+.65),(wide,.072,.466),m['blue'])
            g.box((px,cy-.211,floor+.875),(wide-.015,.073,.042),m['white'])
            g.rod((px-.184,cy-.249,floor+.32),(px-.184,cy-.249,floor+.83),.012,galvanized)
        # Roof is a translucent quarter ellipse with projecting peak.
        def frame(x,j):
            a=j*pi/20
            return (x,back+.097+1.365*(1-cos(a)),.35+.69*sin(a))
        segments = 6 if count==12 else 2
        for j in range(11):
            if j<10:
                glass.patch([frame(x1,j),frame(x1,j+1),frame(x2,j+1),frame(x2,j)],m['acrylic'])
            if j in (0,6,10):
                g.rod(frame(x1,j),frame(x2,j),.021,galvanized,8)
        for k in range(segments+1):
            xx=x1+(x2-x1)*k/segments
            for j in range(10):
                g.rod(frame(xx,j),frame(xx,j+1),.017,galvanized,8)
            g.rod((xx,back+.097,0),frame(xx,0),.018,galvanized)
            if k in (0,segments):
                tip = frame(xx,10)
                g.rod(tip,(xx,tip[1],floor),.021,m['white'])
                glass.patch([frame(xx,j) for j in range(11)]+[(xx,tip[1],0),(xx,back+.097,0)],m['acrylic'])
        pit = g.finish()
        edge = pit.modifiers.new("Cantos de las butacas", 'BEVEL')
        edge.width = .016
        edge.segments = 3
        edge.limit_method = 'ANGLE'
        edge.angle_limit = math.radians(55)
        glass.finish()


def _text(col, word, center, angle, width, height, mat, floor=False):
    """Editable, plain type recalling the local advertising, without image files."""
    font = bpy.data.curves.new('Rótulo · '+word, 'FONT')
    font.body = word
    font.align_x, font.align_y = 'CENTER','CENTER'
    font.resolution_u = 4
    font.offset = .009
    font.materials.append(mat)
    ob = bpy.data.objects.new('Rótulo · '+word,font)
    col.objects.link(ob)
    ob.location = center
    ob.rotation_euler = (0 if floor else pi/2,0,angle)
    # Use the built-in Bfont in normal weight. The caller fits all panels in one evaluation.
    return ob, width, height


def _fit_text(tasks):
    bpy.context.view_layer.update()
    for ob,w,h in tasks:
        bounds = ob.bound_box
        span = max(b[0] for b in bounds)-min(b[0] for b in bounds)
        high = max(b[1] for b in bounds)-min(b[1] for b in bounds)
        ob.scale = (min(w/max(span,.01),h*2.45),h/max(high,.01),1.)


def _boards(col,m):
    # Readable words observed in the 90s archive; coloured panels stand in for
    # screen-printed artwork. Their order varies between games.
    signs = [
        ('SANTA LUCÍA','gold','red'), ('VICHY CATALAN','cream','ink'),
        ('PANAMOTOR','white','green'), ('MoviStar','ink','aqua'),
        ('Estrella Damm','red','cream'), ('PUMA','ink','white'),
        ('la Caixa','marine','white'), ('TOYOTA','white','red'),
        ('OPEL','gold','ink'), ('El Periódico','red','white'),
        ('FINISTERRE','white','red'), ('Caixa de Sabadell','blue','cream'),
    ]
    boards = _Geometry("06 · Carteles y caballetes de banda",col)
    fence = _Geometry("07 · Cerramiento · montantes y remate",col)
    mesh = _Geometry("07 · Cerramiento · malla galvanizada",col)
    words = []
    def board(a,b,idx):
        x,y = (a[0]+b[0])/2,(a[1]+b[1])/2
        dx,dy = b[0]-a[0],b[1]-a[1]
        length = hypot(dx,dy)-.027
        th = atan2(dy,dx)
        tx,ty = cos(th),sin(th)
        nx,ny = ty,-tx
        def at(u,v,z):
            return x+tx*u+nx*v,y+ty*u+ny*v,z
        copy, color, ink = signs[idx%len(signs)]
        boards.box(at(0.,0.,.432),(length,.066,.818),m[color],th)
        boards.box(at(0.,-.015,.854),(length,.084,.034),m['metal'],th)
        boards.box(at(0.,-.015,.023),(length,.099,.046),m['steel'],th)
        for t in (-1,1):
            q = t*(length*.5-.21)
            boards.rod(at(q,-.036,.767),at(q,-.393,.018),.021,m['steel'],6)
            boards.rod(at(q,-.393,.018),at(q,.04,.018),.016,m['steel'],6)
            for z in (.10,.76):
                boards.rod(at(q,.031,z),at(q,.039,z),.013,m['metal'],7)
        words.append(_text(col,copy,at(0.,.037,.426),th,length*.90,.56,m[ink]))
    def panels(f, a,b,count,idx):
        for i in range(count):
            board(f(a+(b-a)*i/count),f(a+(b-a)*(i+1)/count),i+idx)
    def grille(f,a,b,count,h):
        steel=m['steel']
        for i in range(count+1):
            d = a+(b-a)*i/count
            p=f(d)
            fence.rod((*p,.025),(*p,h+.04),.031,steel,8)
            fence.rod((*p,.025),(*p,.24),.045,m['metal'],8)
            if i==count:
                continue
            q=f(a+(b-a)*(i+1)/count)
            for z,r in [(.78,.012),(h,.022),(h-.65,.009)]:
                fence.rod((*p,z),(*q,z),r,steel,6)
            for j in range(1,23):
                u = j/23
                point = (p[0]*(1-u)+q[0]*u,p[1]*(1-u)+q[1]*u)
                mesh.rod((*point,.78),(*point,h),.00172,m['wire'],3,False)
            num = round((h-.78)/.144)
            for j in range(1,num):
                z = .78+(h-.78)*j/num
                mesh.rod((*p,z),(*q,z),.00172,m['wire'],3,False)
    for s in (-1,1):
        # Draw each panel from the left to the right as seen from the field.
        end = lambda u: (_edge_end(s,u)-s*.98,-s*u)
        end_fence = lambda u: (_edge_end(s,u)-s*.55,-s*u)
        side = lambda u: (s*u,_edge_side(s,u)-s*.93)
        side_fence = lambda u: (s*u,_edge_side(s,u)-s*.42)
        panels(end,-36.45,36.45,13,5 if s>0 else 9)
        grille(end_fence,-37.03,37.03,24,3.11)
        gap = 2.25 if s>0 else 13.65
        for t in (-1,1):
            lo,hi = (-53.93,-gap) if t<0 else (gap,53.93)
            panels(side,lo,hi,9 if s>0 else 7,(3*s+t)%len(signs))
            la,lb = (-54.25,-2.31) if t<0 else (2.31,54.25)
            grille(side_fence,la,lb,17,2.58)
        # OPEL and la Caixa at the two sides of the goal: flat advertising mats.
        for t,word,bg,fg in [(-1,'OPEL','cream','ink'),(1,'la Caixa','ink','white')]:
            center=(s*54.03,t*8.58,.008)
            boards.rect(s*52.77,s*55.29,center[1]-3.12,center[1]+3.12,.007,m[bg])
            words.append(_text(col,word,center,-s*pi/2,5.51,1.65,m[fg],True))
    boards.finish()
    fence.finish()
    mesh.finish()
    _fit_text(words)


def _materials():
    colors = {
        'lime': ("Pintura de cal", (224,225,207)),
        'white': ("Esmalte blanco", (232,232,223),.39,.1),
        'cream': ("Crema", (234,222,198)),
        'twine': ("Cordón trenzado", (207,208,195),.78),
        'steel': ("Acero pavonado", (65,74,74),.46,.57),
        'metal': ("Aluminio satinado", (168,174,170),.42,.64),
        'wire': ("Alambre", (78,84,80),.52,.36),
        'ink': ("Negro tinta", (26,30,36)),
        'red': ("Rojo imprenta", (185,37,37)),
        'green': ("Botella", (18,92,61)),
        'blue': ("Azul medio", (33,83,151)),
        'marine': ("Azul ultramar", (18,42,91)),
        'aqua': ("Turquesa", (69,155,143)),
        'gold': ("Amarillo", (237,189,68)),
        'grass_dark': ("Hoja · sombra", (47,95,34)),
        'grass_light': ("Hoja · corte", (94,132,50)),
        'grass_tips': ("Hoja · puntas secas", (125,142,67)),
        'cement': ("Hormigón de los fosos", (156,151,137)),
    }
    mats = {k:_material(*values) for k,values in colors.items()}
    mats['grass'] = _grass()
    # Use a tinted surface over transparency rather than thick refractive glass
    # for the old transparent dugout covers photographed at the stadium.
    ac = _material("Metacrilato de banquillo", (177,208,215),.25,.1)
    ac.diffuse_color = (*ac.diffuse_color[:3],.41)
    tree = ac.node_tree
    tr = tree.nodes.new('ShaderNodeBsdfTransparent')
    mix = tree.nodes.new('ShaderNodeMixShader')
    tr.location = (-10,-470)
    mix.location = (300,255)
    tree.nodes.get('Material Output').location = (550,250)
    mix.inputs[0].default_value = .39
    tree.links.new(tr.outputs[0],mix.inputs[1])
    tree.links.new(tree.nodes['Principled BSDF'].outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
    mats['acrylic']=ac
    return mats


def build():
    """Populate the active scene without changing world, lighting or camera."""
    parent = bpy.data.collections.new('Terreno de juego · 1996–97')
    bpy.context.scene.collection.children.link(parent)
    def group(name):
        child = bpy.data.collections.new(name)
        parent.children.link(child)
        return child
    m = _materials()
    ground = group('Césped y líneas')
    _field(ground,m)
    _tufts(ground,m)
    equipment = group('Porterías, redes y esquinas')
    _goals(equipment,m)
    _corner_flags(equipment,m)
    _pits(group('Fosos de banda oeste'),m)
    _boards(group('Cerramiento y publicidad de época'),m)
    return parent
