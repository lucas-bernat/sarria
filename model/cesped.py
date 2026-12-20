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
from array import array
from pathlib import Path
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

    position = node('NewGeometry', -1790, 340, "Metros de campo").outputs['Position']
    fold = node('VectorMath', -1520, -255, "Ambas porterías")
    fold.operation = 'ABSOLUTE'
    set_in(fold, 0, position)
    folded = fold.outputs[0]
    sep = node('SeparateXYZ', -1410, 1375, "Eje de siega")
    set_in(sep, 0, position)
    # A slight weave at the edges of each pass and traces of the return rollers.
    drift = noise(.205,1.8,-1725,1800,"Desvío de la segadora")
    drift = op('MULTIPLY',drift,.48,-1480,1745,"Correcciones a mano")
    axis = op('ADD',sep.outputs['X'],drift,-1300,1550,"Guía de siega")
    phase = op('MULTIPLY', axis, pi / 5.25, -1210, 1375, "Pasadas de 5,25 m")
    phase = op('SINE', phase, 0., -1020, 1375, "Dirección")
    phase = op('MULTIPLY', phase, 8., -830, 1375, "Borde suave")
    phase = op('TANH', phase, 0., -650, 1375, "Bandas")
    stripes = op('MULTIPLY', phase, .029, -455, 1375, "Contraste de siega")
    rollers = op('MULTIPLY',axis,pi*2/1.75,-1170,1880,"Anchura de la cuchilla")
    rollers = op('COSINE',rollers,0.,-960,1880,"Bordes de pasada")
    rollers = op('POWER',rollers,16.,-745,1870,"Rodillos")
    rollers = op('MULTIPLY',rollers,-.023,-505,1870,"Presión sobre las puntas")
    stripes = op('ADD',stripes,rollers,-250,1600,"Pasadas y rodillos")
    broad = noise(.128, 3.1, -1210, 1020, "Riego y densidad")
    local = noise(1.46, 3.5, -1210, 640, "Manchas de césped")
    blade = noise(54., 2.4, -1210, 260, "Fibra y tierra")
    fibres = node('VectorMath',-1690,742,"Dirección de la fibra")
    fibres.operation = 'MULTIPLY'
    set_in(fibres,0,position)
    set_in(fibres,1,(1.38,.49,1.))
    micro = node('TexNoise',-1380,20,"Hojas tumbadas")
    set_in(micro,'Vector',fibres.outputs[0])
    set_in(micro,'Scale',129.)
    set_in(micro,'Detail',1.6)
    micro = micro.outputs['Fac']
    blade = mix(blade,micro,.47,-995,310,"Puntas de hoja")
    # A distinct 6–15 cm scale survives beyond the individual blades without
    # making the pitch look clouded or resorting to millions of extra faces.
    nap = noise(9.23,1.5,-1700,2180,"Huellas menudas · hierba aplastada")
    grain = mix(blade,nap,.46,-945,2010,"Textura a media distancia")
    col = mix(broad, local, .45, -900, 1060, "Variación de color")
    col = mix(col, grain, .49, -682, 1030, "Detalle fino")
    col = op("SUBTRACT",col,.50,-687,760,"Media")
    col = op("MULTIPLY",col,1.19,-480,780,"Relieve tonal")
    col = op("ADD",col,.497,-292,822,"Clorofila")
    col = op("ADD", col, stripes, -120, 1020, "Hierba peinada")
    ramp = node("ValToRGB", 147, 987, "Verde mediterráneo")
    set_in(ramp, 0, col)
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = .21, _srgb((27,62,30))
    cr.elements[1].position, cr.elements[1].color = .79, _srgb((127,150,72))
    el = cr.elements.new(.51)
    el.color = _srgb((68,113,48))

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
    walk = oval(7.7,36.6,12.8,1.42,-1230,-1195,"Tránsito de los suplentes")
    walk = op("MULTIPLY",walk,.36,-314,-1240,"Césped pisado")
    margin = op("ADD",walk,wr.outputs[0],830,-300,"Desgaste lateral",True)
    # Stud marks bunch up where play repeatedly changes direction. The broad
    # envelope is common to the goals, the noise is in unfolded field space.
    small = oval(47.6,3.6,6.8,7.7,-1230,-1580,"Salidas del portero")
    spot = oval(40.7,1.2,5.6,7.5,-1230,-1880,"Rechaces y punto de penalti")
    flank = oval(37.6,17.9,8.2,7.8,-1230,-2180,"Giros junto al área")
    hot = op('MAXIMUM',small,spot,-402,-1640,"Área pequeña y penalti")
    hot = op('MAXIMUM',hot,flank,-222,-1900,"Frente de ataque")
    amount = op('MULTIPLY',hot,.069,42,-1880,"Huella de intensidad")
    scars = noise(3.36,1.8,-1690,-2550,"Tepes levantados")
    scars = op('SUBTRACT',scars,.661,-1380,-2530,"Parches de tierra")
    scars = op('ADD',scars,amount,-1120,-2550,"Desgaste asimétrico")
    scars = op('MULTIPLY',scars,3.17,-910,-2550,"Tierra visible",True)
    studs = op('SUBTRACT',nap,.664,-722,-2220,"Arrancadas")
    studs = op('ADD',studs,amount,-454,-2240,"Agrupación de tacos")
    studs = op('MULTIPLY',studs,3.43,-241,-2300,"Pisadas",True)
    scars = op('MAXIMUM',scars,studs,234,-1970,"Huellas y terrones")
    clump = op('SUBTRACT',local,.28,171,-1630,"Tepes más expuestos")
    clump = op('MULTIPLY',clump,3.14,383,-1640,"Discontinuidad",True)
    scars = op('MULTIPLY',scars,clump,626,-1825,"Islas de riego")
    margin = op('MAXIMUM',margin,scars,1040,-370,"Rodadas y tepes")
    green = mix(ramp.outputs[0], soil, margin, 1095, 735, "Césped y calvas")
    link(green, bsdf.inputs["Base Color"])
    bump = node("Bump", 1115, 180, "Briznas a ras de campo")
    set_in(bump, 'Strength', .575)
    set_in(bump, 'Distance', .009)
    tuft = op('MULTIPLY',nap,1.35,152,-706,"Nervio de la mata")
    relief = mix(blade,tuft,.26,452,-780,"Microrrelieve")
    set_in(bump, 'Height', relief)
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


def _crown(x,y):
    """Interpretive 9 cm central crown, falling to zero at the paint on all sides."""
    return .09*max(0.,1.-(x/HALF_X)**2)*max(0.,1.-(y/HALF_Y)**2)


class _Lines(_Geometry):
    """Split long chalk quads every 80 cm so they follow the camber."""
    def rect(self,x0,x1,y0,y1,z,mat):
        if abs(x1-x0)<abs(y1-y0):
            n=math.ceil(abs(y1-y0)/.8)
            for j in range(n):
                super().rect(x0,x1,y0+(y1-y0)*j/n,y0+(y1-y0)*(j+1)/n,z,mat)
        else:
            n=math.ceil(abs(x1-x0)/.8)
            for j in range(n):
                super().rect(x0+(x1-x0)*j/n,x0+(x1-x0)*(j+1)/n,y0,y1,z,mat)

    def finish(self):
        self.v=[(x,y,z+_crown(x,y)) for x,y,z in self.v]
        ob=super().finish()
        # Whitewash colours the turf and should not cast a 5 mm ribbon shadow.
        ob.visible_shadow=False
        uv=ob.data.uv_layers.new(name="Borde de cal",do_init=False)
        coords=array('f')
        for inds in self.f:
            if len(inds)!=4:
                coords.extend((.5,.5)*len(inds))
                continue
            a,b,c=[Vector(self.v[i]) for i in inds[:3]]
            # A corner-arc segment is shorter than the width of the line.
            # Fade the radial edges only, never the joins between arc segments.
            delta0=abs((a-b).length-LINE)
            delta1=abs((b-c).length-LINE)
            across = (0,1,1,0) if delta0<delta1 else (0,0,1,1)
            for t in across:
                coords.extend((t,.5))
        uv.data.foreach_set("uv",coords)
        return ob


def _feather(mat):
    """Uneven whitewash coverage around the blade tips at each edge of a line."""
    nt = mat.node_tree
    def add(key,x,y):
        n=nt.nodes.new('ShaderNode'+key)
        n.location=(x,y)
        return n
    def op(key,a,b,x,y,clamp=False):
        n=add('Math',x,y)
        n.operation=key
        n.use_clamp=clamp
        for j,v in enumerate((a,b)):
            if isinstance(v,(float,int)):
                n.inputs[j].default_value=v
            else:
                nt.links.new(v,n.inputs[j])
        return n.outputs[0]
    coord=add('TexCoord',-1570,-810)
    sep=add('SeparateXYZ',-1350,-750)
    nt.links.new(coord.outputs['UV'],sep.inputs[0])
    edge=op('SUBTRACT',sep.outputs[0],.5,-1160,-705)
    edge=op('ABSOLUTE',edge,0.,-962,-705)
    edge=op('SUBTRACT',.447,edge,-773,-705)
    edge=op('MULTIPLY',edge,6.7,-586,-711)
    noise=add('TexNoise',-1230,-940)
    noise.inputs['Scale'].default_value=108.
    nt.links.new(coord.outputs['Object'],noise.inputs[0])
    grit=op('MULTIPLY',noise.outputs['Fac'],1.78,-788,-1080)
    grit=op('SUBTRACT',grit,.39,-580,-1080)
    mask=op('ADD',grit,edge,-390,-788,True)
    nt.links.new(mask,nt.nodes['Principled BSDF'].inputs['Alpha'])


def _field(col, m):
    """Contiguous grass and safety strips fitted to the real nonrectangular bowl."""
    g = _Geometry("01 · Césped y bandas de seguridad", col)
    base = m['grass']
    # Continuous quadrilateral surface, flush with the perimeter and sunk pits.
    xx = [-54.8]+[i*1.75 for i in range(-30,31)]+[54.8]
    yy = [-37.5]+[i*1.75 for i in range(-20,21)]+[37.5]
    g.v.extend((x,y,_crown(x,y)) for y in yy for x in xx)
    for j in range(len(yy)-1):
        for i in range(len(xx)-1):
            a = j*len(xx)+i
            g.face((a,a+1,a+len(xx)+1,a+len(xx)),base,True)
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
    pitch['cota_bandas_m'] = 0.0
    pitch['bombeo_central_m'] = .09

    # Lines are on separate meshes; thin height offsets prevent z-fighting at joins.
    l = _Lines("02 · Líneas de cal · 105 × 70 m",col)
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


def _painted_tips(source):
    """World-space pigment on the blades, continuous across linked patches.

    The signed distance is the union of the two half-lines and a quarter
    circle. It is measured in metres, just like the mesh for the whitewash.
    """
    mat=source.copy()
    mat.name=source.name+' · cal de esquina'
    nt=mat.node_tree
    link=nt.links.new
    def node(kind,x,y):
        n=nt.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        return n
    def calc(kind,a,b,x,y,clamp=False):
        n=node('Math',x,y)
        n.operation=kind
        n.use_clamp=clamp
        for j,value in enumerate((a,b)):
            if isinstance(value,(int,float)):
                n.inputs[j].default_value=value
            else:
                link(value,n.inputs[j])
        return n.outputs[0]
    geo=node('NewGeometry',-2810,-470)
    shift=node('VectorMath',-2600,-465)
    shift.operation='SUBTRACT'
    shift.inputs[1].default_value=(HALF_X-LINE/2,-HALF_Y+LINE/2,0.)
    link(geo.outputs['Position'],shift.inputs[0])
    sep=node('SeparateXYZ',-2380,-465)
    link(shift.outputs[0],sep.inputs[0])
    x,y=sep.outputs['X'],sep.outputs['Y']
    absx=calc('ABSOLUTE',x,0,-2150,-295)
    absy=calc('ABSOLUTE',y,0,-2150,-542)
    negative_y=calc('MULTIPLY',y,-1,-2150,-789)
    goal=calc('MAXIMUM',absx,negative_y,-1910,-241)
    touch=calc('MAXIMUM',absy,x,-1910,-497)
    sides=calc('MINIMUM',goal,touch,-1690,-317)
    xx=calc('MULTIPLY',x,x,-2150,-1036)
    yy=calc('MULTIPLY',y,y,-2150,-1283)
    rr=calc('ADD',xx,yy,-1920,-1069)
    radius=calc('SQRT',rr,0,-1710,-1080)
    ring=calc('SUBTRACT',radius,1.,-1510,-1080)
    ring=calc('ABSOLUTE',ring,0,-1310,-1080)
    clip=calc('MAXIMUM',x,negative_y,-1510,-788)
    arc=calc('MAXIMUM',ring,clip,-1050,-865)
    proximity=calc('MINIMUM',sides,arc,-835,-455)
    noise=node('TexNoise',-1230,-1506)
    noise.inputs['Scale'].default_value=133.
    noise.inputs['Detail'].default_value=1.6
    link(geo.outputs['Position'],noise.inputs[0])
    broken=calc('MULTIPLY',noise.outputs[0],.053,-950,-1450)
    width=calc('ADD',broken,LINE/2-.013,-708,-1015)
    pigment=calc('SUBTRACT',width,proximity,-495,-805)
    pigment=calc('MULTIPLY',pigment,34.,-277,-766,True)
    fleck=calc('MULTIPLY',noise.outputs[0],.32,-544,-1460)
    density=calc('ADD',fleck,.77,-312,-1137)
    coverage=calc('MULTIPLY',pigment,density,-65,-939,True)
    shader=nt.nodes['Principled BSDF']
    # Short, closely cut blades scatter light from the whole sward. Aim the
    # average shading normal upwards so it agrees with the distant field.
    normals=node('NewGeometry',-1070,847)
    bias=node('VectorMath',-846,807)
    bias.operation='ADD'
    link(normals.outputs['Normal'],bias.inputs[0])
    bias.inputs[1].default_value=(0.,0.,1.9)
    unit=node('VectorMath',-575,810)
    unit.operation='NORMALIZE'
    link(bias.outputs[0],unit.inputs[0])
    link(unit.outputs[0],shader.inputs['Normal'])
    base=shader.inputs['Base Color']
    dye=node('MixRGB',-285,412)
    dye.inputs[0].default_value=.48
    link(base.links[0].from_socket,dye.inputs[1])
    dye.inputs[2].default_value=_srgb((68,141,85))
    blend=node('MixRGB',-216,98)
    link(coverage,blend.inputs[0])
    link(dye.outputs[0],blend.inputs[1])
    blend.inputs[2].default_value=_srgb((234,234,215))
    link(blend.outputs[0],base)
    return mat


def _corner_turf(col,source):
    """One curved grass mesh, reused for the close view of the south-west corner."""
    data=source.data.copy()
    data.name='Ballico con pintura · córner de Gol Sud'
    for i,mat in enumerate(tuple(data.materials)):
        data.materials[i]=_painted_tips(mat)
    # Each blade has two root vertices, a pair at the fold and a tapered tip.
    # Keep a 15–24 mm cut at the flag. Only the outer fringe tapers away.
    for i in range(0,len(data.vertices),5):
        height=data.vertices[i+4].co.z
        height=.015+.009*min(1.,max(0.,(height-.009)/.023))
        data.vertices[i+4].co.z=height
        data.vertices[i+2].co.z=data.vertices[i+3].co.z=height*.57
    data.update()
    rng=random.Random(21061997)
    for j in range(-6,10):
        for i in range(-9,6):
            x,y=51.88+.5*i,-34.39+.5*j
            reach=hypot(i,j)
            if reach>9.3 or x>54. or y< -36.5:
                continue
            # Al alejarnos del poste se entremezclan briznas y césped corto.
            # Se evita una corona perfectamente circular en el plano del banderín.
            fade=max(0.,.5*reach-.73)
            tilt=.0067
            sink=fade*tilt*(1+.109*sin(i*1.51+j*2.63)+.081*cos(j*2.05-i))
            ob=bpy.data.objects.new('Ballico · córner Gol Sud',data)
            col.objects.link(ob)
            dx=_crown(x+.5,y)-_crown(x-.5,y)
            dy=_crown(x,y+.5)-_crown(x,y-.5)
            if sink>0.:
                dx-=tilt*i/reach
                dy-=tilt*j/reach
            ob.location=(x,y,_crown(x,y)-.0003-sink)
            ob.rotation_mode='ZXY'
            ob.rotation_euler=(dy,-dx,rng.randrange(4)*pi/2)
            ob.visible_shadow=False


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
            sy_sparse=(s<0 and k>=2050)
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
                tint=rng.choice(palette)
                if sy_sparse and x>30.:
                    continue
                z=_crown(px,py)-.001
                g.patch([(px-dy*w,py+dx*w,z),(px+dy*w,py-dx*w,z),
                         (px+dx*lean,py+dy*lean,z+stem)],tint)
    g.finish()

    # Use precisely the same cut height on the foreground and at the corner flag.
    # Linked patches keep the saved mesh small. Rotation and small z variations
    # hide repetitions while their material follows the absolute field position.
    shapes=[]
    for k in range(2):
        blade = _Geometry("01 · Ballico · hoja y macolla %d"%(k+1),col)
        for _ in range(1510):
            x,y = r(-.25,.25),r(-.25,.25)
            heading = r(-pi,pi)
            height=r(.013,.027)
            for _ in range(5):
                a = heading+r(-2.81,2.81)
                w = r(.00085,.0023)
                stem = height*r(.65,1.12)
                lean = r(.003,.015)
                dx,dy = cos(a),sin(a)
                px,py = x+r(-.006,.006),y+r(-.006,.006)
                mat = rng.choice((m['grass'],m['grass'],m['grass'],*palette[:3],m['grass']))
                blade.patch([(px-dy*w,py+dx*w,-.0017),(px+dy*w,py-dx*w,-.0017),
                             (px+dx*lean,py+dy*lean,stem)],mat)
        shapes.append(blade.finish())

    # Fine stems on the one patch close enough to see the grass at eye level.
    def shoots(label,colors):
        mat=_material(label,colors[1],.77)
        nt=mat.node_tree
        shader=nt.nodes['Principled BSDF']
        shader.inputs['Specular IOR Level'].default_value=.23
        tc=nt.nodes.new("ShaderNodeTexCoord")
        tc.location=(-1050,330)
        xyz=nt.nodes.new("ShaderNodeSeparateXYZ")
        xyz.location=(-810,330)
        nt.links.new(tc.outputs["Generated"],xyz.inputs[0])
        ramp=nt.nodes.new("ShaderNodeValToRGB")
        ramp.location=(-552,313)
        cr=ramp.color_ramp
        cr.elements[0].color=_srgb(colors[0])
        cr.elements[1].color=_srgb(colors[2])
        cr.elements.new(.48).color=_srgb(colors[1])
        nt.links.new(xyz.outputs['Z'],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],shader.inputs['Base Color'])
        return mat

    green=shoots('Brizna · verde',[(28,56,21),(70,113,39),(135,153,64)])
    pine=shoots('Brizna · umbría',[(25,45,21),(46,89,34),(95,139,54)])
    yellow=shoots('Brizna · rastrojo',[(61,57,21),(121,136,41),(175,162,82)])
    tuft=_Geometry("01 · Ballico junto al banquillo",col)
    for _ in range(2270):
        x,y=r(-.25,.25),r(-.25,.25)
        heading=r(-pi,pi)
        height=r(.014,.027)
        hue=rng.choice((green,green,pine,pine,pine,green,yellow))
        for _ in range(5):
            a=heading+r(-2.56,2.56)
            w=r(.00068,.00155)
            stem=height*r(.65,1.19)
            lean=r(.003,.018)
            dx,dy=cos(a),sin(a)
            px,py=x+r(-.007,.007),y+r(-.007,.007)
            i=len(tuft.v)
            mx,my=px+dx*lean*.24,py+dy*lean*.24
            twist=a+r(-.67,.67)
            sx,sy=sin(twist)*w*.77,cos(twist)*w*.77
            tuft.v.extend([(px-dy*w,py+dx*w,-.0017),(px+dy*w,py-dx*w,-.0017),
                           (mx+sx,my-sy,.57*stem),(mx-sx,my+sy,.57*stem),
                           (px+dx*lean,py+dy*lean,stem)])
            tuft.face((i,i+1,i+2,i+3),hue,True)
            tuft.face((i+3,i+2,i+4),hue,True)
    near=tuft.finish()
    _corner_turf(col,near)

    def carpet(x0,y0,nx,ny,step,fade=False,diagonal=False):
        for j in range(ny):
            for i in range(nx):
                # Outer two metres taper to individual tips, not a cut rectangular edge.
                radius=hypot((2*i+1-nx)/nx,(2*j+1-ny)/ny)
                if diagonal:
                    # Taper along the direction of play instead of ending the
                    # patch across a single row of turf. Similar instance count.
                    u,v=i+.5-nx*.5,j+.5-ny*.5
                    radius=hypot((u+v)/16.7,(u-v)/8.12)
                if fade and radius>=1.:
                    continue
                source=near if step<.75 else shapes[rng.randrange(2)]
                ob=bpy.data.objects.new("Ballico · mata de banda",source.data)
                col.objects.link(ob)
                x,y=x0+(i+.5)*step,y0+(j+.5)*step
                z=_crown(x,y)
                # Lower blades at the outside of the patch to blend into the shader.
                short = .63 if min(i,j,nx-i-1,ny-j-1)==0 else 1.
                if fade:
                    short=max(.012,1.-radius**1.65)**1.7
                dx=_crown(x+.5,y)-_crown(x-.5,y)
                dy=_crown(x,y+.5)-_crown(x,y-.5)
                ob.location=(x,y,z-.0007)
                ob.rotation_mode='ZXY'
                ob.rotation_euler=(dy,-dx,rng.randrange(4)*pi/2)
                ob.scale=(step*2,step*2,r(.83,1.07)*short)
    carpet(-8.95,-37.946,10,5,.5)
    carpet(-52.48,-29.48,22,22,1.,True,True)
    carpet(-3.1,35.18,6,2,1.,True)
    for source in shapes+[near]:
        bpy.data.objects.remove(source,do_unlink=True)


def _chair(g,cx,cy,width,m):
    """Filleted, slightly cupped shell with turned lip and a two-colour backrest."""
    blue, white, metal = m['seat'],m['white'],m['metal']
    # Section in the YZ plane, clockwise from the rear as seen from the stands.
    profile=[(-.231,-.25),(.191,-.25),(.221,-.246),(.236,-.236),(.24,-.218),
             (.235,-.200),(.222,-.188),(.198,-.181),(.102,-.187),(.02,-.197),
             (-.071,-.197),(-.115,-.187),(-.15,-.157),(-.163,-.104),
             (-.171,-.014),(-.175,.066),(-.184,.169),(-.185,.204),
             (-.19,.225),(-.203,.235),(-.231,.235),(-.246,.228),(-.254,.206),
             (-.26,.126),(-.261,.076),(-.255,-.08),(-.25,-.2),(-.245,-.236)]
    n=len(profile)
    row=(-1.,-.988,-.951,-.85,-.63,-.36,0.,.36,.63,.85,.951,.988,1.)
    start=len(g.v)
    for u in row:
        for j,(y,z) in enumerate(profile):
            # Rolled corners, shallow lumbar relief and moulded side bolsters.
            factor=max(0.,(abs(u)-.929)/.071)**2
            if 4<=j<=13:
                z+=.014*u**2*(1.-factor)
            if 12<=j<=17:
                y+=.018*u**2*(1.-factor)
            if j>=17:
                z-=.03*abs(u)**6
            g.v.append((cx+u*width*.5,cy+y*(1.-.055*factor),z*(1.-.045*factor)))
    for r in range(len(row)-1):
        for j in range(n):
            a=start+r*n+j
            b=start+r*n+(j+1)%n
            g.face((a,b,b+n,a+n),white if 17<=j<=21 else blue,True)
    g.face(tuple(range(start+n-1,start-1,-1)),blue)
    end=start+n*(len(row)-1)
    g.face(tuple(range(end,end+n)),blue)
    for s in (-1,1):
        x=cx+s*width*.387
        g.rod((x,cy-.256,-.287),(x,cy-.256,.142),.012,metal)
        for z,y in ((.133,-.172),(-.081,-.153)):
            g.rod((x,cy+y-.014,z),(x,cy+y,z),.0085,metal,10)
        g.rod((x,cy-.113,-.259),(x,cy+.211,-.259),.012,metal,8)


def _corner_flags(col,m):
    """Blue and white striped cloth hanging almost vertically beside the staff.

    The club photograph of 21 June 1997 shows the near corner from outside the
    quarter circle. The folds and the unseen reverse are interpretive.
    """
    g = _Geometry("04 · Banderines de esquina · junio de 1997",col)
    stripe=[]
    for name,color in (("Azul", (20,52,103)), ("Blanco", (235,233,221))):
        fabric=_weather(_material("Banderín · "+name,color,.8),236.,.00067,.56,.14)
        fabric.node_tree.nodes['Principled BSDF'].inputs['Sheen Weight'].default_value=.25
        stripe.append(fabric)

    # Sections across the hanging cloth. Right and depth are measured in
    # the local axes of each corner, with the staff at (0,0). A low outer
    # fold turns back behind the hoist instead of extending into play.
    leading=[Vector(v) for v in (
        (-.012,.014,1.532),(-.023,.068,1.493),(-.033,.122,1.437),
        (-.013,.162,1.379),(.022,.121,1.319),(.041,.072,1.251),(.056,.036,1.178))]
    trailing=[Vector(v) for v in (
        (-.012,.015,1.153),(-.115,.022,1.126),(-.085,.078,1.061),
        (-.041,.111,.994),(-.035,.134,.913),(-.012,.098,.867),(.068,.035,.956))]

    def curve(points,u):
        scaled=u*(len(points)-1)
        k=min(int(scaled),len(points)-2)
        a,b,c,d=points[max(k-1,0)],points[k],points[k+1],points[min(k+2,len(points)-1)]
        t=scaled-k
        return (2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t*t*t)*.5

    for sx in (-1,1):
        for sy in (-1,1):
            x,y = sx*(HALF_X-LINE/2),sy*(HALF_Y-LINE/2)
            g.rod((x,y,0),(x,y,1.566),.016,m['white'],18)
            g.rod((x,y,.002),(x,y,.144),.0185,m['metal'],14)
            g.rod((x,y,.122),(x,y,.146),.027,m['steel'],14)
            g.rod((x,y,1.558),(x,y,1.576),.019,m['steel'],16)
            g.rod((x,y,1.566),(x,y,1.58),.014,m['metal'],16)
            for h in (1.16,1.511):
                g.rod((x,y,h),(x,y,h+.014),.0193,stripe[1],16)
            angle=atan2(-sy,-sx)+.053*(sx+sy)
            front=Vector((cos(angle),sin(angle),0))
            right=Vector((front.y,-front.x,0))
            def point(u,v):
                a,d,z=curve(leading,u).lerp(curve(trailing,u),v)
                fold=sin(pi*v)*sin(pi*u)
                a+=.009*fold*sin(13*u+v+sy*.21)
                d+=.011*fold*sin(16*u-2*v+sx*.49)
                z+=.008*fold*cos(11*u+3.7*v)
                return tuple(Vector((x,y,z))+right*a+front*d)

            nu,nv=30,25
            start=len(g.v)
            for i in range(nu+1):
                for j in range(nv+1):
                    g.v.append(point(i/nu,j/nv))
            for i in range(nu):
                for j in range(nv):
                    k=start+i*(nv+1)+j
                    g.face((k,k+nv+1,k+nv+2,k+1),stripe[(j//5)%2],True)
            for i in range(nu):
                g.rod(point(i/nu,1),point((i+1)/nu,1),.0017,stripe[0],5,False)
            for j in range(nv):
                g.rod(point(1,j/nv),point(1,(j+1)/nv),.0016,stripe[0],5,False)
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
        for k in range(round(w/.55)):
            x=lo+.19+.55*k
            for y in (front-.021,front-.118):
                g.rod((x,y,.039),(x,y,.044),.010,m['steel'],8)
                g.rod((x,y,.044),(x,y,.046),.007,galvanized,6)
        for j in range(3):
            g.rod((lo,front-.051-.019*j,.041),(hi,front-.051-.019*j,.041),
                  .0032,m['steel'],6)
        # Stepped access on the side of each pit closest to the centre line.
        near_lo = cx>=0
        step_x = lo+.48 if near_lo else hi-.48
        for j in range(4):
            top = -j*.161
            sy = front-.2-j*.30
            g.box((step_x,sy,(top+floor)/2),(.81,.305,top-floor),m['cement'])
            g.box((step_x,sy-.133,top+.004),(.8,.035,.008),galvanized)
            for grip in (-.008,0.,.008):
                g.rod((step_x-.395,sy-.133+grip,top+.008),
                      (step_x+.395,sy-.133+grip,top+.008),.0023,m['steel'],5)
            for side in (-1,1):
                q=step_x+.378*side
                g.rod((q,sy-.133,top+.008),(q,sy-.133,top+.013),.007,m['metal'],8)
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
            _chair(g,px,cy,wide,m)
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
        edge.width = .004
        edge.segments = 3
        edge.limit_method = 'ANGLE'
        edge.angle_limit = math.radians(55)
        glass.finish()


def _atlas():
    """One packed atlas shared by screen prints, the bag badge and the football."""
    key = 'pintura-campo-97.jpg'
    im = bpy.data.images.get(key)
    if im is None:
        im = bpy.data.images.load(str(Path(__file__).resolve().parents[1]/'assets'/key))
        im.pack()
        im.filepath = '//assets/' + key
    return im


def _pigment(mat, scale=1.):
    """Modulate any base (cloth, ivory leather, coated steel) with the baked ink."""
    tree = mat.node_tree
    shader = tree.nodes['Principled BSDF']
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = _atlas()
    tex.label = 'Pintura de 1997 · arte de la maqueta'
    tex.location = (-650,720)
    tex.interpolation = 'Linear'
    tex.extension = 'EXTEND'
    ink = tree.nodes.new('ShaderNodeMixRGB')
    ink.location = (-250,470)
    ink.blend_type = 'MULTIPLY'
    ink.inputs[0].default_value = scale
    color = shader.inputs['Base Color']
    if color.links:
        tree.links.new(color.links[0].from_socket,ink.inputs[1])
    else:
        ink.inputs[1].default_value = color.default_value
    tree.links.new(tex.outputs[0],ink.inputs[2])
    tree.links.new(ink.outputs[0],color)
    return mat


def _uvs(ob, coords, reverse=None):
    """Assign per-vertex atlas pixel positions. Origin in the top-left."""
    mesh = ob.data
    uv = mesh.uv_layers.new(name="Pintura de imprenta",do_init=False)
    values = array('f')
    for face in mesh.polygons:
        mirror = reverse(face.center) if reverse else None
        for i in face.vertices:
            u,v=coords[i]
            if mirror is not None:
                u=2*mirror-u
            values.extend((u/6528.,1.-v/1728.))
    uv.data.foreach_set("uv",values)


def _weather(mat, scale, depth, strength=.38, stain=.14):
    """Finish on sheet metal, painted lines, acrylic and cast mouldings."""
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    def add(kind,x,y):
        n = nt.nodes.new('ShaderNode'+kind)
        n.location = (x,y)
        return n
    link = nt.links.new
    position = add('TexCoord',-1180,-240).outputs['Object']
    def noise(s,y):
        node = add('TexNoise',-937,y)
        node.inputs['Scale'].default_value = s
        node.inputs['Detail'].default_value = 3.5
        node.inputs['Roughness'].default_value = .63
        link(position,node.inputs['Vector'])
        return node.outputs['Fac']
    big = noise(scale*.075,310)
    fine = noise(scale,-90)
    mix = add('MixRGB',-660,115)
    mix.inputs[0].default_value = .58
    link(big,mix.inputs[1])
    link(fine,mix.inputs[2])
    ramp = add('ValToRGB',-470,245)
    for stop, factor, pos in zip(ramp.color_ramp.elements,(1.-stain,1.04),(.24,.72)):
        stop.color = tuple(c*factor for c in mat.diffuse_color[:3])+(1.,)
        stop.position = pos
    link(mix.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],bsdf.inputs['Base Color'])
    bump = add('Bump',-348,-93)
    bump.inputs['Distance'].default_value = depth
    bump.inputs['Strength'].default_value = strength
    link(fine,bump.inputs['Height'])
    link(bump.outputs['Normal'],bsdf.inputs['Normal'])
    rough = add('MapRange',-630,-230)
    r = bsdf.inputs['Roughness'].default_value
    rough.inputs['To Min'].default_value = max(.03,r-.24)
    rough.inputs['To Max'].default_value = min(1.,r+.22)
    link(big,rough.inputs[0])
    link(rough.outputs[0],bsdf.inputs['Roughness'])
    return mat


def _boards(col,m):
    # Order is modeled on the west-side photo and the 1997 RTVE view. It varies by game.
    boards = _Geometry("06 · Carteles y caballetes de banda",col)
    prints = _Geometry("06 · Chapa y lona · rotulación de época",col)
    fence = _Geometry("07 · Cerramiento · montantes y remate",col)
    mesh = _Geometry("07 · Cerramiento · malla galvanizada",col)
    enamel = _pigment(_weather(_material('Serigrafía sobre chapa',(250,247,237),.37,.065),
                                4.4,.0043,.52,.235))
    tarp = _pigment(_weather(_material('Lona de portería',(245,244,236),.66),
                              18.,.007,.61,.28))
    coords = []
    rng = random.Random(210697)
    seq = {
        # The north and south ends have different runs. Avoid a recurring visual pattern.
        (-1,0):[10,1,6,9,4,13,10,12,2,3,4,8,11],
        (1,0):[8,3,2,5,4,12,10,13,7,1,6,4,14],
        (-1,-1):[12,0,1,2,3,4,6],
        (-1,1):[3,2,8,4,6,14,12],
        (1,-1):[14,8,12,10,9,6,3,11,7],
        (1,1):[4,1,6,0,2,8,13,15,3],
    }

    def canvas(idx,at,mat,nu,nv):
        start = len(prints.v)
        ox,oy = idx%4*1632+16,idx//4*288+16
        for j in range(nv+1):
            for i in range(nu+1):
                u,v=i/nu,j/nv
                prints.v.append(at(u,v))
                coords.append((ox+u*1600,oy+(1-v)*256))
        for j in range(nv):
            for i in range(nu):
                a=start+j*(nu+1)+i
                prints.face((a,a+1,a+nu+2,a+nu+1),mat,True)

    def board(a,b,idx):
        x,y = (a[0]+b[0])/2,(a[1]+b[1])/2
        dx,dy = b[0]-a[0],b[1]-a[1]
        length = hypot(dx,dy)-.027
        th = atan2(dy,dx)
        tx,ty = cos(th),sin(th)
        nx,ny = ty,-tx
        def at(u,v,z):
            return x+tx*u+nx*v,y+ty*u+ny*v,z
        phase = rng.uniform(0,2*pi)
        # Slight sag between fixings in 0.8 mm sheet stock. Sheet faces the grass.
        def skin(u,v):
            ripple = .005*sin(15*u+phase+v)*sin(pi*v)+.002*cos(35*u+phase-2*v)
            return at((u-.5)*length,.035+ripple,.046+v*.795)
        canvas(idx,skin,enamel,27,4)
        boards.box(at(0.,-.011,.432),(length,.065,.814),m['back'],th)
        boards.box(at(0.,-.007,.849),(length,.095,.022),m['metal'],th)
        boards.box(at(0.,-.007,.028),(length,.1,.042),m['steel'],th)
        for t in (-1,1):
            q=t*(length*.5-.095)
            boards.box(at(t*(length*.5-.005),.035,.441),(.012,.021,.793),m['metal'],th)
            boards.rod(at(q,-.036,.767),at(q,-.393,.018),.021,m['steel'],7)
            boards.rod(at(q,-.393,.018),at(q,.04,.018),.016,m['steel'],7)
            for pos in (q,t*length*.17):
                for z in (.094,.794):
                    boards.rod(at(pos,.026,z),at(pos,.043,z),.014,m['steel'],8)
                    boards.rod(at(pos,.043,z),at(pos,.047,z),.009,m['metal'],6)
    def panels(f, a,b,designs):
        for i,idx in enumerate(designs):
            n=len(designs)
            board(f(a+(b-a)*i/n),f(a+(b-a)*(i+1)/n),idx)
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
        panels(end,-36.45,36.45,seq[s,0])
        grille(end_fence,-37.03,37.03,24,3.11)
        gap = 2.25 if s>0 else 13.65
        for t in (-1,1):
            lo,hi = (-53.93,-gap) if t<0 else (gap,53.93)
            panels(side,lo,hi,seq[s,t])
            la,lb = (-54.25,-2.31) if t<0 else (2.31,54.25)
            grille(side_fence,la,lb,17,2.58)
        # Flat fabric at the sides of the goals as in the RTVE view.
        for t,idx in [(-1,16),(1,17)]:
            def cloth(u,v):
                fold = .0038*sin(18*u+2*v)*cos(6*v+u) + .002*cos(49*u-v)
                return (s*(52.77+2.52*v),t*8.58-s*(u-.5)*6.24,.011+fold)
            canvas(idx,cloth,tarp,38,10)
            for u in (.01,.99):
                for v in (.015,.985):
                    x,y,z = cloth(u,v)
                    boards.rod((x,y,z-.005),(x,y,z+.003),.021,m['metal'],9)
    boards.finish()
    _uvs(prints.finish(),coords)
    fence.finish()
    mesh.finish()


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
    mats['back'] = _weather(_material('Reverso · acero cincado',(136,137,127),.58,.39),11.,.002)
    _weather(mats['steel'],8.4,.0033,stain=.36)
    _weather(mats['metal'],28.,.0017,stain=.25)
    _weather(mats['lime'],69.,.007,.67,.41)
    _feather(mats['lime'])
    _weather(mats['blue'],108.,.0016,stain=.19)
    mats['seat'] = _weather(_material('Butaca moldeada · azul',(25,75,156),.40),
                            83.,.0014,.27,.23)
    _weather(mats['white'],16.,.0021,stain=.20)
    # Use a tinted surface over transparency rather than thick refractive glass
    # for the old transparent dugout covers photographed at the stadium.
    ac = _material("Metacrilato de banquillo", (177,208,215),.25,.1)
    ac.diffuse_color = (*ac.diffuse_color[:3],.41)
    _weather(ac,2.,.0017,.54,.26)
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
