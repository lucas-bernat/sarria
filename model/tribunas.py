"""Gradas largas de Sarrià para Blender 4.4. Ejecutar build() tras importar.

En metros, centro de campo en (0,0,0), Gol Nord en -X. La tribuna principal
oeste (-Y) es curva y tiene el piso superior a la intemperie. La marquesina
sobre la tribuna de Preferencia está al este (+Y). No intercambiar las dos.

Referencias:
- La planta y secciones de Cruces, Informes de la Construcción (1981),
  pp. 184–185, doi:10.3989/ic.1981.v33.i333-334-335-336.2207.
- Memoria del proyecto de tribuna de 1956, en arquitecturacatalana.cat.
  Referencias de 6 + 8 + 14 filas altas, crujías de 7 m y paso de 1,20 m.
- Vuelo del ICGC de 1994. Curvatura y longitud según el contorno de cubierta.
- https://espanaestadios.com/2018/12/10/barcelona-estadi-de-sarria/
  En particular espanyol130120a.jpg (1996), espanyol1sarria-1992.jpg,
  espanyol030218c.jpg, espanyol170118a.jpg y espanyol210615ilastgame.jpg.

Hipótesis: los espesores, alturas, pórticos y trazado de vomitorios se han
ajustado por proporción. La modulación de los asientos y los rótulos evoca las
fotografías, no constituye inventario exacto de localidades o patrocinadores.
"""
from math import ceil, cos, sin, atan2, pi
import random

import bpy
from mathutils import Vector

EDGE = 54.8
BAY = EDGE * 2 / 9
# A genuine opening in the model, placed at the second aisle from Gol Nord.
# This is an architectural reconstruction of a possible route, not a surveyed
# entrance or a claim that this staircase had precisely this alignment.
ENTRY_X = -EDGE + 2*BAY
ENTRY_BOW = 1.2 * (1 - (ENTRY_X/EDGE)**2)
ENTRY_FIRST = 54.987
ENTRY_GROUND = -.12
ENTRY_LANDING = .65 + 9*.246 + .20
ENTRY_STEPS = 18
ENTRY_TREAD = .333
ENTRY_RISE = (ENTRY_LANDING - ENTRY_GROUND)/ENTRY_STEPS
ENTRY_END = ENTRY_FIRST - (ENTRY_STEPS-1)*ENTRY_TREAD

_M = {}


def _color(code):
    def linear(x):
        x /= 255
        return x / 12.92 if x < .04045 else ((x+.055)/1.055)**2.4
    return tuple(linear(int(code[i:i+2], 16)) for i in (0,2,4)) + (1,)


def _surface(key, code, rough=.7, metal=0, weather=0, glow=0):
    m = bpy.data.materials.new('Sarrià · ' + key)
    _M[key] = m
    color = _color(code)
    m.diffuse_color = color
    m.use_nodes = True
    tree = m.node_tree
    b = tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = color
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if glow:
        b.inputs['Emission Color'].default_value = color
        b.inputs['Emission Strength'].default_value = glow
    if weather:
        coord = tree.nodes.new('ShaderNodeTexCoord')
        coord.location = (-960, 0)
        noise = tree.nodes.new('ShaderNodeTexNoise')
        noise.location = (-730, 0)
        noise.inputs['Scale'].default_value = 1.8
        noise.inputs['Detail'].default_value = 6
        noise.inputs['Roughness'].default_value = .68
        ramp = tree.nodes.new('ShaderNodeValToRGB')
        ramp.location = (-450, 80)
        for stop, pos, amt in zip(ramp.color_ramp.elements, (.24, .77), (1-weather, 1+.48*weather)):
            stop.position = pos
            stop.color = tuple(v*amt for v in color[:3]) + (1,)
        bump = tree.nodes.new('ShaderNodeBump')
        bump.location = (-360, -210)
        bump.inputs['Strength'].default_value = .21
        bump.inputs['Distance'].default_value = .035
        tree.links.new(coord.outputs['Object'], noise.inputs['Vector'])
        tree.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'], b.inputs['Normal'])
        tree.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    return m


def _materials():
    _M.clear()
    for key, code, var in [('Pórticos','ACA99C',.52), ('Cemento','B5B0A6',.55),
                           ('Peldaños','C0B9A9',.54), ('Solera','9B9588',.52),
                           ('Canto','D6D0BD',.32), ('Viga','86847C',.43),
                           ('Enfoscado','E0DAC7',.36), ('Ladrillo','A57660',.48),
                           ('Grada de pie','8D867B',.68), ('Contrahuella','766E64',.82),
                           ('Piedra gastada','AEA493',.62), ('Junta','65645F',.42)]:
        _surface(key, code, .86, weather=var)
    for key, code, rough, metallic in [
            ('Pasamanos','D4D8D2',.4,.32), ('Acero','889299',.48,.60),
            ('Hierro','475157',.51,.52), ('Malla','737A7A',.5,.54),
            ('Chapa','929692',.61,.36), ('Cubierta','888985',.68,.25),
            ('Trama','586164',.49,.58), ('Interior','2B2824',.96,0),
            ('Vano','171919',.92,0), ('Ventana','405762',.17,.42),
            ('Vidrio','536974',.2,.35), ('Visera','AAB19E',.5,.1),
            ('Portón','46667F',.57,.21), ('Azul','285691',.5,.06),
            ('Marfil','EEECE1',.5,0), ('Óxido','A73F30',.56,0),
            ('Ocre','E9BD50',.62,0), ('Verde','38635D',.58,0),
            ('Tinta','1A2B40',.4,0), ('Grana','7E3731',.56,0)]:
        _surface(key, code, rough, metallic)
    _surface('Proyector', 'F8EACC', .21,.16,glow=.32)
    for prefix, shades in [('Blanco', ('E8E7DD','DFDFD5','E0E4DF','EBE9E1')),
                           ('Perico', ('315A93','325C99','365D94','3B649D')),
                           ('Palco', ('3F3734','383033','463A3A','392C2D'))]:
        for n, tone in enumerate(shades):
            _surface(prefix+str(n), tone, .43, .06)


def _collection(name):
    group = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(group)
    return group


class Geo:
    """Se construye hacia +D en ambos costados y se invierte Y al terminar."""
    def __init__(self, group, side, bow):
        self.group, self.side, self.bow = group, side, bow
        self.clear()

    def clear(self):
        self.v, self.f, self.idx, self.ids = [], [], [], {}

    def pt(self, x, d, z):
        return (x, d + self.bow * (1 - (x / EDGE)**2), z)

    def _ring(self, mat, a, b, cap=True):
        start = len(self.v)
        n = len(a)
        self.v.extend(a)
        self.v.extend(b)
        mi = self.ids.setdefault(mat,len(self.ids))
        if cap:
            self.f.append(tuple(range(start+n-1,start-1,-1)))
            self.f.append(tuple(range(start+n,start+n+n)))
        for i in range(start,start+n):
            j = i+1 if i+1 < start+n else start
            self.f.append((i,j,j+n,i+n))
        self.idx.extend([mi]*(n+2*int(cap)))

    def prism(self, mat, x1, x2, section, span=3.6):
        n = max(1,ceil((x2-x1)/span))
        for i in range(n):
            a,b = x1 + (x2-x1)*i/n, x1 + (x2-x1)*(i+1)/n
            self._ring(mat,[self.pt(a,d,z) for d,z in section],
                       [self.pt(b,d,z) for d,z in section])

    def box(self, mat, x1, x2, d1, d2, z1, z2):
        self.prism(mat,x1,x2,[(d1,z1),(d2,z1),(d2,z2),(d1,z2)])

    def rod(self, mat, a, b, radius=.025, sides=6):
        # Real cylindrical handrails, tie rods and diagonal braces.
        p,q = Vector(self.pt(*a)),Vector(self.pt(*b))
        axis = (q-p).normalized()
        v = axis.cross(Vector((0,0,1)) if abs(axis.z)<.95 else Vector((0,1,0))).normalized()
        w = axis.cross(v)
        shape = [radius*(v*cos(2*pi*t/sides)+w*sin(2*pi*t/sides)) for t in range(sides)]
        self._ring(mat,[tuple(p+r) for r in shape],[tuple(q+r) for r in shape])

    def flush(self, name, bevel=0):
        if not self.f:
            return
        mesh = bpy.data.meshes.new(name)
        if self.side < 0:
            for n,f in enumerate(self.f):
                self.f[n] = f[::-1]
        mesh.from_pydata([(x,self.side*d,z) for x,d,z in self.v],[],self.f)
        for mat in self.ids:
            mesh.materials.append(_M[mat])
        mesh.polygons.foreach_set('material_index',self.idx)
        mesh.update()
        obj = bpy.data.objects.new(name,mesh)
        self.group.objects.link(obj)
        if bevel:
            mod = obj.modifiers.new('Aristas matadas','BEVEL')
            mod.width = bevel
            mod.segments = 1
        self.clear()
        return obj

    def label(self, text, mat, x, d, z, w, h, exterior=False):
        curve = bpy.data.curves.new('Rotulación · '+text, type='FONT')
        curve.body, curve.align_x, curve.align_y = text,'CENTER','CENTER'
        curve.size, curve.space_character = 1, 1.02
        curve.resolution_u = 4
        curve.offset = .009
        curve.materials.append(_M[mat])
        obj = bpy.data.objects.new('Cartela · '+text,curve)
        self.group.objects.link(obj)
        x,depth,z = self.pt(x,d,z)
        obj.location = (x,self.side*depth,z)
        angle = atan2(-2*self.side*self.bow*x, EDGE**2)
        obj.rotation_euler = (pi/2, 0, angle + (0 if (self.side>0)!=exterior else pi))
        obj.scale = (min(w/(.66*len(text)),1.90*h), h*1.18, 1)


def _rail(g, x1,x2,d,z,h=.92, rail='Pasamanos', pickets=False):
    n=max(1,ceil((x2-x1)/1.75))
    for i in range(n):
        a,b = x1+(x2-x1)*i/n, x1+(x2-x1)*(i+1)/n
        for level in (.42*h,h):
            g.rod(rail,(a,d,z+level),(b,d,z+level),.021 if level<h else .029)
        g.rod(rail,(a,d,z-.035),(a,d,z+h),.024)
        if pickets:
            for j in range(1,10):
                x=a+(b-a)*j/10
                g.rod(rail,(x,d,z+.045),(x,d,z+h),.010,4)
    g.rod(rail,(x2,d,z-.035),(x2,d,z+h),.024)


def _run_rail(g,x,d1,d2,z1,z2,h=.91, mat='Pasamanos', step=1.55):
    n=max(1,ceil((d2-d1)/step))
    for j in range(n+1):
        d=d1+(d2-d1)*j/n
        z=z1+(z2-z1)*j/n
        g.rod(mat,(x,d,z-.22),(x,d,z+h),.025)
    for zh in (h,.50*h):
        g.rod(mat,(x,d1,z1+zh),(x,d2,z2+zh),.027)


def _bench(g, x,d,z,mat, low):
    # Moulded polypropylene bucket seat. The two wings curve inwards.
    profile = [(-.206,.304),(-.208,.358),(-.160,.385),(.096,.366),
               (.149,.398),(.177,.515 if low else .707),
               (.200,.533 if low else .723),(.216,.520 if low else .707),
               (.185,.382),(.125,.333),(-.137,.337),(-.180,.304)]
    def section(off, wing):
        return [g.pt(x+off,d+dy-wing*max(0,h-.39)*.17+(.034*wing**2 if dy<-.12 else 0),
                     z+h+wing*(.024 if i<5 or i>8 else -.042*wing))
                for i,(dy,h) in enumerate(profile)]
    # Reverse loop so that a cross section has outward winding towards +X.
    curves = [section(off, wing)[::-1] for off,wing in
              ((-.224,1),(-.182,.36),(0,0),(.182,.36),(.224,1))]
    base=len(g.v)
    for loop in curves:
        g.v.extend(loop)
    n=len(curves[0])
    g.f.append(tuple(range(base+n-1,base-1,-1)))
    g.f.append(tuple(range(base+4*n,base+5*n)))
    for i in range(base,base+4*n):
        j=i+1 if (i-base+1)%n else i+1-n
        g.f.append((i,j,j+n,i+n))
    g.idx.extend([g.ids.setdefault(mat,len(g.ids))]*(2+4*n))
    g.box('Hierro',x-.095,x+.095,d-.045,d+.092,z,z+.345)


def _seatline(g, rng, a,b,d,z, shade, low):
    n=int((b-a)/.497)
    if n<1:
        return 0
    for i in range(n):
        x=a+(i+.5)*(b-a)/n
        _bench(g,x,d,z,shade+str(rng.randrange(4)),low)
    return n


def _strip(g, x1,x2,d1,d2,z1,z2, thick, mat):
    g.prism(mat,x1,x2, [(d1,z1-thick),(d2,z2-thick),(d2,z2),(d1,z1)])


def _step_profile(start, n, tread, z, rise):
    return [(start+i*tread,start+(i+1)*tread,z+i*rise) for i in range(n)]


def _profile(east,upper):
    if not upper:
        rows=_step_profile(37.5,10 if east else 9,.70 if east else .72,.65,.246 if east else .271)
        last=rows[-1]
        rows.append((last[1],last[1]+1.2,last[2]+.20))
        rows.extend(_step_profile(rows[-1][1],7 if east else 10,.76 if east else .80,
                                  rows[-1][2]+.265,.306 if east else .312))
    elif east:
        rows=_step_profile(42.45,10,.762,8.15,.472)
        rows.append((50.07,51.21,12.88))
        rows.extend(_step_profile(51.21,10,.762,13.32,.515))
    else:
        rows=_step_profile(42.55,6,.825,8.40,.461)
        rows.append((47.5,48.55,11.17))
        rows.extend(_step_profile(48.55,8,.588,11.54,.381))
        rows.append((53.254,54.254,14.575))
        rows.extend(_step_profile(54.254,14,.559,14.94,.397))
    return rows


def _cutouts(east,upper):
    # x centre, width, first and last removed tread (exclusive), tunnel.
    if not upper:
        gates=[(-EDGE+BAY*i,1.88,11 if east else 10,17 if east else 17,False)
               for i in range(1,9) if east or i not in (3,4,5,6)]
        if east:
            gates += [(0,4.4,0,10,True)]
        return gates
    if east:
        return [((i-4)*BAY,2.05,11,16,False) for i in (1,3,5,7)]
    return [(-EDGE+BAY*i,1.93,7,13,False) for i in range(1,9)]+[
        (-EDGE+BAY*(i+.5),1.67,16 if i%2==0 else 21,22 if i%2==0 else 27,False)
        for i in range(9)]


def _omit(a,b,holes):
    cursor=a
    for i,j in sorted(holes):
        if i>=b or j<=a:
            continue
        if i>cursor:
            yield cursor,i
        cursor=max(cursor,j)
    if cursor<b:
        yield cursor,b


def _concrete(g, rows, gaps, tag, upper):
    for index,(d1,d2,z) in enumerate(rows):
        removed=[(x-w/2,x+w/2) for x,w,i,j,t in gaps if i<=index<j]
        previous=rows[index-1][2] if index else z-.22
        standing=upper and g.side<0
        for a,b in _omit(-EDGE,EDGE,removed):
            surface='Grada de pie' if standing else ('Cemento' if index%3 else 'Peldaños')
            g.prism(surface,a,b,[(d1,previous-.28),(d2,z-.28),(d2,z),(d1,z)])
            if standing:
                # Weathered faces and contrasting worn noses on the open terraces.
                g.box('Contrahuella',a,b,d1-.014,d1+.004,previous-.003,z-.052)
                g.box('Junta',a,b,d1-.017,d1+.003,previous-.005,previous+.044)
            g.box('Piedra gastada' if standing else 'Canto',a,b,d1-.022,d1+.028,z-.055,z+.003)
        for i in range(1,9):
            x=-EDGE+BAY*i
            if any(lo-.5<x<hi+.5 for lo,hi in removed):
                continue
            if index and z-previous>.22:
                g.box('Peldaños',x-.53,x+.53,d1-(d2-d1)*.43,d1,
                      previous-.016,(previous+z)*.5)
    first,last=rows[0],rows[-1]
    if not upper:
        gaps0=[(x-w/2,x+w/2) for x,w,i,j,t in gaps if t]
        for a,b in _omit(-EDGE,EDGE,gaps0):
            g.box('Cemento',a,b,37.485,37.78,-.18,first[2]-.08)
    for side in (-1,1):
        x=side*(EDGE-.08)
        for i,(d,e,z) in enumerate(rows):
            zp=rows[i+1][2] if i+1<len(rows) else z+.31
            _strip(g,x-.08,x+.08,d,e,z+.55,zp+.55,1.23,'Pórticos')
        _run_rail(g,x,first[0],last[1],first[2],last[2]+.35,.97)
    g.flush(tag+' · Gradas y escaleras')


def _portals(g,rows,gaps,tag,upper):
    for x,w,lo,hi,tunnel in gaps:
        a,b=x-w/2,x+w/2
        d1=rows[lo][0]
        d2=rows[hi-1][1]
        z=0 if tunnel else rows[lo-1][2]
        z2=rows[hi][2]
        live = not upper and g.side==1 and abs(x-ENTRY_X)<.01
        if tunnel:
            # Rectilinear mouth emerging between the white pitch-side blocks.
            g.box('Solera',a,b,d1,d2+3.8,-.08,.006)
            g.box('Vano',a,b,d2+3.73,d2+3.85,0,z2+.62)
            g.box('Interior',a,b,d2,d2+3.8,2.48,2.60)
        elif not live:
            _strip(g,a,b,d1,d2+1.6,z,z-.42,.21,'Solera')
            g.box('Interior',a,b,d2+1.56,d2+1.76,z-.45,z2-.18)
        for edge in (a,b):
            g.prism('Pórticos',edge-.078,edge+.078,[(d1,z-.12),
                     (d2+1.64,z-.47),(d2+1.64,z2+.2),(d2,z2+.24),(d1,z+.33)])
            _run_rail(g,edge,d1,d2,z,z2,.94)
        _rail(g,a-.1,b+.1,d2+.06,z2,.93)
        if upper or (g.side>0 and not tunnel):
            g.box('Marfil',a-.08,b+.08,d2-.025,d2+.016,z2-.20,z2+.73)
            g.label('DANI' if g.side<0 else 'ESPAÑOL','Óxido',x,d2-.052,z2+.26,w*.83,.51)
    g.flush(tag+' · Bocas de acceso y antepechos')


def _seats(g,rows,gaps,tag,east,upper):
    rng=random.Random(815+13*upper+east)
    count=0
    for i in range(9):
        left=-EDGE+BAY*i+.60
        right=left+BAY-1.20
        for idx,(d1,d2,z) in enumerate(rows):
            if d2-d1>.99 or (upper and not east):
                continue
            holes=[(x-w*.5-.21,x+w*.5+.21) for x,w,lo,hi,_ in gaps if lo<=idx<hi]
            if upper:
                color='Perico' if i%2==0 else 'Blanco'
            else:
                color='Blanco' if idx<(10 if east else 9) else 'Perico'
                if not east and idx>=10 and i in (3,4,5):
                    color='Blanco' if idx in (10,13,16) else 'Palco'
            for a,b in _omit(left,right,holes):
                count+=_seatline(g,rng,a,b,d1+(d2-d1)*.62,z,color,
                                 low=(color=='Blanco' and not upper and idx<10))
        if i%3==2:
            obj=g.flush(f'{tag} · Butacas {i-1} a {i+1}')
            if obj:
                obj['localidades_modeladas']=count
            count=0


def _protection(g,rows,east,upper,tag):
    if upper and not east:
        # Short, individual hoop rails on the old west amphitheatre, below
        # the continuous mesh which separated the standing area.
        for j in range(1,9):
            stair=-EDGE+BAY*j
            for i in range(6):
                d,e,z=rows[i]
                for x in (stair-.59,stair+.59):
                    p=[(x,d+.045,z),(x,d+.045,z+.745),
                       (x,d+.11,z+.82),(x,e-.16,z+.82),
                       (x,e-.07,z+.745),(x,e-.07,z)]
                    for a,b in zip(p,p[1:]):
                        g.rod('Pasamanos',a,b,.024)
            for low,high in ((13,15),(16,29)):
                d,z=rows[low][0],rows[low][2]
                _run_rail(g,stair, d,rows[high][1],z,rows[high][2]+.3,.80,'Acero')
        # The lower six rows were separated from the standing section by
        # a continuous pale railing interrupted at the stair heads.
        for idx in (7,16):
            d,z=rows[idx][0],rows[idx][2]
            for j in range(9):
                x=-EDGE+BAY*j
                holes=[(c-w/2-.095,c+w/2+.095) for c,w,lo,hi,t in _cutouts(False,True)
                       if lo<=idx<hi]
                for a,b in _omit(x+.72,x+BAY-.72,holes):
                    _rail(g,a,b,d-.04,z,.84,pickets=True)
        d,z=rows[16][0]-.016,rows[16][2]+.80
        for j in range(73):
            x=-EDGE+2*EDGE*j/72
            g.rod('Malla',(x,d,z-.28),(x,d,z+2.7),.022,5)
        for j in range(12):
            h=z+.18+j*.225
            for i in range(24):
                a=-EDGE+EDGE*i/12
                g.rod('Malla',(a,d,h),(a+EDGE/12,d,h),.0065,4)
        for j in range(12):
            x=-EDGE+(j+.5)*EDGE/6
            for idx in (19,24):
                d,z=rows[idx][0],rows[idx][2]
                if idx==24 and j%2==0:
                    continue
                if min(abs(x-c) for c,w,lo,hi,t in _cutouts(False,True) if lo<=idx<hi) < 2.65:
                    continue
                _rail(g,x-1.53,x+1.53,d+.16,z,.9,'Acero')
    elif upper:
        for j in range(9):
            x=-EDGE+BAY*j
            for i in (0,11):
                d,z=rows[i][0],rows[i][2]
                holes=[(c-w/2-.095,c+w/2+.095) for c,w,lo,hi,t in _cutouts(True,True)
                       if lo<=i<hi]
                for a,b in _omit(x+.57,x+BAY-.57,holes):
                    _rail(g,a,b,d-.03,z,.78)
        for j in range(1,9):
            x=-EDGE+BAY*j
            for a,b in ((0,10),(11,21)):
                _run_rail(g,x,rows[a][0],rows[b-1][1],rows[a][2],rows[b-1][2]+.35,.74)
    else:
        line=10 if east else 9
        d,_,z=rows[line]
        for j in range(9):
            x=-EDGE+BAY*j
            if not east or j!=4:
                _rail(g,x+.62,x+BAY-.62,d+.07,z,.69,'Acero')
        # Lower edge retains a shallow blue-painted curb.
        for a,b in ((-EDGE,-2.20),(2.20,EDGE)) if east else ((-EDGE,EDGE),):
            g.box('Cemento',a,b,37.478,37.615,.567,1.02)
            g.box('Portón',a,b,37.46,37.64,1.02,1.078)
    g.flush(tag+' · Barandillas de sector')


def _palcos(g,rows):
    for idx in (10,13,16,19):
        d,e,z=rows[idx]
        for j in (-1,0,1):
            x=j*BAY
            g.box('Pórticos',x-BAY/2+.55,x+BAY/2-.55,d-.04,d+.06,z-.22,z+.44)
            g.box('Palco0',x-BAY/2+.5,x+BAY/2-.5,d-.07,d+.12,z+.44,z+.482)
            for i in (-1,0,1):
                xx=x+i*3.64
                for off in (-1.78,1.78):
                    g.box('Hierro',xx+off-.025,xx+off+.025,d,d+1.95,z,z+.48)
    d=rows[-1][1]
    z=rows[-1][2]
    g.box('Enfoscado',-19.1,19.1,d,d+2.37,z-.48,z+2.32)
    for i in range(25):
        x=(i-12)*1.49
        g.box('Hierro',x-.746,x+.746,d-.045,d+.02,z+.62,z+2.12)
        g.box('Vidrio' if i%4 else 'Ventana',x-.71,x+.71,d-.058,d-.042,z+.67,z+2.05)
    g.box('Canto',-19.15,19.15,d-.53,d+2.41,z+2.27,z+2.41)
    g.flush('Oeste · Cabinas y palcos de prensa')


def _ribbon(g,rows,east):
    d,z=rows[0][0],rows[0][2]
    g.box('Pórticos',-EDGE,EDGE,d-.23,d+.10,z-.63,z+.27)
    g.box('Canto',-EDGE-.04,EDGE+.04,d-.30,d+.12,z-.78,z-.63)
    g.box('Hierro',-EDGE,EDGE,d-.28,d+.015,z+.15,z+.25)
    if not east:
        # Cantilevered translucent rain visor on the west stand. It is
        # distinct from the large steel roof of the stand across the pitch.
        for i in range(32):
            a=-EDGE+i*EDGE/16
            b=a+EDGE/16
            _strip(g,a,b,d-2.16,d-.17,z-.98,z-.76,.058,'Visera')
            _strip(g,a-.04,a+.04,d-2.19,d-.10,z-.92,z-.70,.15,'Hierro')
        g.box('Hierro',-EDGE,EDGE,d-2.2,d-2.10,z-1.04,z-.92)
        g.box('Canto',-EDGE,EDGE,d-.34,d-.25,z-.56,z+.33)
    if east:
        panels=[('Marfil','Azul','Caixa de Sabadell'),('Ocre','Tinta','MOTOR REPRIS'),
                ('Marfil','Óxido','DANI'),('Azul','Marfil','Banc Sabadell'),
                ('Marfil','Azul','R.C.D. ESPANYOL'),('Óxido','Marfil','Caixa de Terrassa'),
                ('Marfil','Óxido','DANI'),('Ocre','Tinta','MOTOR REPRIS'),
                ('Marfil','Azul','Caixa de Sabadell')]
    else:
        panels=[('Ocre','Tinta','OPEL  ·  MOTOR REPRIS'),('Marfil','Azul',''),
                ('Óxido','Marfil','CAIXA DE TERRASSA'),('Azul','Marfil','Caixa de Sabadell'),
                ('Marfil','Azul',''),('Verde','Marfil','Gama Jardí'),
                ('Marfil','Azul',''),('Óxido','Marfil','Caixa de Sabadell'),
                ('Ocre','Tinta','OPEL  ·  MOTOR REPRIS')]
    for i,(bg,fg,name) in enumerate(panels):
        a=-EDGE+BAY*i
        b=a+BAY
        g.box(bg,a+.012,b-.012,d-.392,d-.341,z-.51,z+.31)
        if name:
            # Each panel is almost planar. Place the baseline tangentially.
            g.label(name,fg,(a+b)/2,d-.438,z-.105,BAY-.78,.608)
    g.flush(('Este' if east else 'Oeste')+' · Frente y publicidad del voladizo')


def _supports(g,rows,upper,east,tag):
    n=16 if not east else 15
    for i in range(n+1):
        x=-EDGE+.24+(2*EDGE-.48)*i/n
        width=.20 if i not in (0,n) else .238
        # Secondary beams pass on either side of the access openings.
        opening=next(((c,w) for c,w,lo,hi,t in _cutouts(east,upper)
                      if abs(c-x)<w/2+width+.18),None)
        offset_x=x
        if opening:
            c,w=opening
            offset_x=c+(1 if x>=c else -1)*(w/2+width+.21)
        for a,b in zip(rows,rows[1:]):
            _strip(g,offset_x-width,offset_x+width,a[0],b[0],a[2]-.50,b[2]-.50,
                   .62 if upper else .32,'Viga')
        if upper:
            # Radial frames with raking struts under the back of each stand.
            y=rows[-1][1]
            h=rows[-1][2]
            g.box('Pórticos',x-width,x+width,y-.23,y+.28,-.12,h+.79)
            g.box('Pórticos',x-width,x+width,52.01,52.63,-.12,11.91 if east else 13.18)
            g.prism('Pórticos',x-width,x+width,
                    [(48.5,9.49),(52.09,5.94),(52.58,6.57),(48.89,9.93)])
            g.prism('Pórticos',x-width,x+width,
                    [(52.19,3.46),(y-.18,10.33),(y-.18,11.25),(52.19,4.30)])
            for ht in (3.44,7.06,10.86):
                g.box('Viga',x-width,x+width,52.29,y+.32,ht-.54,ht)
        else:
            z=rows[-1][2]
            d=rows[-1][1]
            if not east or abs(offset_x)>3:
                g.box('Pórticos',offset_x-width,offset_x+width,d-.60,d-.18,-.09,z-.24)
                g.box('Pórticos',offset_x-width,offset_x+width,46.00,46.43,-.09,2.65)
    if not upper:
        end=rows[-1][1]
        cuts=[(-2.2,2.2),(ENTRY_X-1.16,ENTRY_X+1.16)] if east else []
        for a,b in _omit(-EDGE,EDGE,cuts):
            g.box('Interior',a,b,end+.20,end+.42,-.15,rows[-1][2]+.35)
            g.box('Pórticos',a,b,end-.14,end+.36,rows[-1][2]-.57,rows[-1][2]+.10)
        for s in (-1,1):
            x=s*(EDGE-.152)
            for i,(d,e,z) in enumerate(rows):
                g.box('Pórticos',x-.11,x+.11,d,e,-.17,z)
    g.flush(tag+' · Pórticos y nervios')


def _facade(g,rows,east):
    d=rows[-1][1]
    h=rows[-1][2]
    n=15 if east else 16
    width=(2*EDGE-.48)/n
    for ht in (3.44,7.06,10.86):
        if east and ht==3.44:
            for a,b in _omit(-EDGE,EDGE,[(ENTRY_X-1.16,ENTRY_X+1.16)]):
                g.box('Cemento',a,b,52.12,d+.25,ht-.24,ht)
            g.box('Cemento',ENTRY_X-1.16,ENTRY_X+1.16,55.62,d+.25,ht-.24,ht)
        else:
            g.box('Cemento',-EDGE,EDGE,52.12,d+.25,ht-.24,ht)
        g.box('Canto',-EDGE,EDGE,d-.2,d+.40,ht-.31,ht+.05)
        g.box('Pórticos',-EDGE,EDGE,d-.18,d+.25,ht,ht+.76)
        _rail(g,-EDGE,EDGE,d+.03,ht+.76,.33,'Hierro')
    for low,base in [(0,3.44),(3.44,7.06),(7.06,10.86)]:
        cuts=[(ENTRY_X-1.16,ENTRY_X+1.16)] if east and low<7 else []
        for a,b in _omit(-EDGE,EDGE,cuts):
            g.box('Viga',a,b,53.05,53.25,low,base)
    for i in range(n):
        a=-EDGE+.24+i*width+.20
        b=a+width-.4
        x=(a+b)/2
        if east and i==3:
            # Chamfered pedestrian gate. Only the two leaves beside it close.
            for lo,hi in ((a,ENTRY_X-1.1),(ENTRY_X+1.10,b)):
                g.box('Portón',lo,hi,d-.06,d+.13,-.14,2.99)
                n=max(2,round((hi-lo)/.17))
                for j in range(n+1):
                    xx=lo+(hi-lo)*j/n
                    g.box('Hierro',xx-.017,xx+.017,d+.128,d+.18,-.12,3.)
                for z in (.16,1.35,2.74):
                    g.box('Acero',lo,hi,d+.17,d+.212,z,z+.052)
            g.box('Hierro',a,b,d-.08,d+.15,2.70,3.14)
            g.box('Azul',ENTRY_X-1.85,ENTRY_X+1.85,d+.42,d+.52,3.045,3.794)
            g.label('PREFERÈNCIA','Marfil',ENTRY_X,d+.535,3.43,3.13,.45,True)
        elif i%3==0 or i%3==2:
            g.box('Vano',a,b,d-.08,d+.01,-.06,3.12)
            g.box('Portón',a+.1,b-.1,d+.015,d+.14,.035,2.88)
            for k in range(23):
                xx=a+.14+k*(b-a-.28)/22
                g.box('Hierro',xx-.017,xx+.017,d+.128,d+.173,.05,2.88)
            for z in (.16,1.34,2.74):
                g.box('Acero',a+.03,b-.03,d+.17,d+.215,z,z+.055)
            g.box('Hierro',x-.04,x+.04,d+.18,d+.22,.02,2.88)
            g.box('Azul',x-.62,x+.62,d+.40,d+.45,3.10,3.94)
            # Exact door numbering in 1997 is unverified. Use period-style
            # signs only for the odd-numbered west frontage visible on the plan.
            if not east and i in (0,2,3,5,6):
                number={0:13,2:11,3:9,5:5,6:3}[i]
                g.label(str(number),'Marfil',x,d+.47,3.53,1.02,.54,True)
            else:
                g.label('ACCÉS','Marfil',x,d+.47,3.53,1.04,.37,True)
        else:
            g.box('Ladrillo',a,b,d-.06,d+.15,-.2,3.18)
            g.box('Canto',a+.49,b-.49,d+.15,d+.17,.92,2.49)
            for k in (-1,0,1):
                xx=x+k*1.68
                g.box('Hierro',xx-.71,xx+.71,d+.18,d+.24,1.04,2.32)
                g.box('Ventana',xx-.63,xx+.63,d+.245,d+.25,1.14,2.24)
                for t in range(5):
                    xx0=xx+(t-2)*.22
                    g.box('Acero',xx0-.018,xx0+.018,d+.252,d+.28,1.07,2.29)
            g.box('Canto',a+.29,b-.29,d+.17,d+.51,.93,1.04)
        if i in (1,n-2) or (not east and i in (6,9)):
            g.box('Enfoscado',a,b,d-.11,d+.16,3.55,h+.63)
            for ht in (6.1,9.74,13.36,16.65):
                g.box('Hierro',x-1.83,x+1.83,d+.17,d+.21,ht-.82,ht)
                for j in range(6):
                    z=ht-.77+j*.135
                    g.box('Acero',x-1.84,x+1.84,d+.21,d+.33,z,z+.038)
        if i%2==0:
            g.rod('Acero',(a-.11,d+.4,-.02),(a-.11,d+.4,h+.75),.071,8)
        if i in (2,5,8,11,14):
            for j in range(2):
                zz=3.44+3.62*j
                direct=1 if j==0 else -1
                for k in range(20):
                    xx=x+direct*(k-9.5)*.304
                    z=zz+(k+1)*3.62/20
                    g.box('Cemento',xx-.152,xx+.152,d-2.6,d-.99,z-.31,z)
                for dep in (d-2.57,d-1.04):
                    g.rod('Hierro',(x-direct*3.04,dep,zz+.9),(x+direct*3.04,dep,zz+4.52),.043)
    if not east:
        # Narrow vent visible above the last rows of the uncovered west end.
        g.box('Hierro',-EDGE,EDGE,d-.244,d-.193,h+.17,h+.47)
        for j in range(84):
            x=-EDGE+(j+.5)*EDGE/42
            g.box('Cemento',x-.063,x+.063,d-.26,d-.209,h+.15,h+.53)
    g.box('Pórticos',-EDGE,EDGE,d-.21,d+.26,h-.48,h+1.15)
    g.box('Canto',-EDGE-.06,EDGE+.06,d-.26,d+.32,h+1.15,h+1.23)
    if not east:
        # Projecting two-storey press block; its ornament is conjectural.
        for z in (3.8,7.38):
            g.box('Enfoscado',-16.15,16.15,d+.20,d+3.41,z,z+3.57)
            for j in range(22):
                x=(j-10.5)*1.43
                g.box('Hierro',x-.713,x+.713,d+3.405,d+3.49,z+.82,z+2.95)
                g.box('Vidrio' if j%3 else 'Ventana',x-.66,x+.66,d+3.49,d+3.52,z+.904,z+2.89)
            g.box('Canto',-16.29,16.29,d+.17,d+3.76,z+3.32,z+3.64)
        for x in (-15.2,-7.6,0,7.6,15.2):
            g.box('Pórticos',x-.32,x+.32,d+2.1,d+2.81,-.08,3.88)
        g.box('Viga',-16.15,16.15,d+.35,d+3.48,3.41,3.83)
    g.flush(('Este' if east else 'Oeste')+' · Fachada porticada y accesos')


def _roof(g):
    # A shallow corrugated steel sail, slightly higher above the field.
    front,back=40.18,59.97
    def h(d):
        return 23.48 - (d-front)*.067
    _strip(g,-EDGE-.48,EDGE+.48,front,back,h(front),h(back),.105,'Cubierta')
    for i in range(231):
        x=-EDGE-.48+(2*EDGE+.96)*i/230
        _strip(g,x-.019,x+.019,front,back,h(front)+.058,h(back)+.058,.06,'Chapa')
    for i in range(14):
        d=front+i*(back-front)/13
        g.box('Trama',-EDGE-.47,EDGE+.47,d-.061,d+.061,h(d)-.25,h(d)-.08)
        g.box('Acero',-EDGE-.47,EDGE+.47,d-.105,d+.105,h(d)-.28,h(d)-.245)
    # Small glazed/louvred screen at the head of the covered terrace.
    g.box('Trama',-EDGE,EDGE,59.32,59.43,20.69,21.87)
    for j in range(285):
        x=-EDGE+2*EDGE*j/284
        g.box('Chapa',x-.04,x+.04,59.24,59.32,19.46,21.91)
        g.box('Trama',x-.141,x+.141,59.32,59.40,19.46,20.71)
    for i in range(16):
        x=-EDGE+.24+(2*EDGE-.48)*i/15
        g.box('Pórticos',x-.175,x+.175,58.54,59.11,17.81,h(58.81)+.07)
        g.box('Acero',x-.129,x+.129,58.84,59.20,h(58.98)-.22,h(58.98)+1.47)
        # Triangular tension frames on top are legible from aerial views.
        g.rod('Chapa',(x,49.06,h(49.06)+.10),(x,59.03,h(59.03)+1.40),.106,8)
        g.rod('Trama',(x,49.06,h(49.06)+.03),(x,59.03,h(59.03)+.22),.074)
        for j in range(4):
            t=(j+1)/5
            d=49.06+(59.03-49.06)*t
            g.rod('Trama',(x,d,h(d)+.04),(x,d,h(d)+.08+1.285*t),.044)
        _strip(g,x-.073,x+.073,front,back,h(front)-.15,h(back)-.15,.27,'Trama')
        _strip(g,x-.089,x+.089,front,back,h(front)-.59,h(back)-1.65,.13,'Hierro')
        for j in range(18):
            d1=front+(back-front)*j/18
            d2=front+(back-front)*(j+1)/18
            z1=h(d1)-(.34 if j%2 else .62+j*1.05/18)
            z2=h(d2)-(.34 if (j+1)%2 else .62+(j+1)*1.05/18)
            g.rod('Trama',(x,d1,z1),(x,d2,z2),.045,5)
    # Open catwalk at the eaves. Twin banks of rectangular steel reflectors.
    g.box('Hierro',-EDGE-.50,EDGE+.50,front-.10,front+.03,h(front)-.16,h(front)+.08)
    g.box('Acero',-EDGE-.53,EDGE+.53,front-.16,front+.07,h(front)+.075,h(front)+.133)
    g.box('Hierro',-EDGE-.32,EDGE+.32,front+.16,front+1.09,21.46,21.57)
    g.box('Trama',-EDGE-.42,EDGE+.42,front+.12,front+.29,21.34,21.56)
    _rail(g,-EDGE-.27,EDGE+.27,front+.18,21.56,.76,'Trama')
    for i in range(49):
        x=-EDGE+i*EDGE/24
        g.box('Trama',x-.028,x+.028,front+.33,front+.43,21.46,h(front)-.10)
        if i%3==0:
            g.rod('Hierro',(x,front+.18,21.46),(x,front+1.93,h(front+1.93)-.25),.042)
    for i in range(78):
        x=-EDGE+.91+(2*EDGE-1.82)*i/77
        g.box('Trama',x-.35,x+.35,front+.23,front+.77,22.24,22.94)
        g.box('Acero',x-.026,x+.026,front+.37,front+.48,22.91,23.31)
        g.prism('Acero',x-.33,x+.33,[(front+.06,22.85),(front+.38,22.24),
                                      (front+.49,22.31),(front+.17,22.91)])
        g.prism('Proyector',x-.26,x+.26,[(front+.075,22.801),(front+.342,22.288),
                                          (front+.375,22.314),(front+.11,22.83)])
    for x in (-EDGE-.26,EDGE+.26):
        _strip(g,x-.055,x+.055,front,back,h(front)+.049,h(back)+.049,.37,'Acero')
        for d in (front+.21,front+1.03):
            g.rod('Hierro',(x,d,21.48),(x,d,24.33),.04)
        for j in range(10):
            g.rod('Acero',(x,front+.21,21.64+j*.291),(x,front+1.03,21.64+j*.291),.026)
    g.flush('Este · Marquesina, cerchas y 78 reflectores')


def build():
    """Create both long stands and return their editable collections."""
    _materials()
    stands=[]
    for side, title in ((-1,'Oeste · Tribuna principal'),(1,'Este · Preferencia cubierta')):
        group=_collection(title)
        stands.append(group)
        east=side==1
        for upper in (False,True):
            tag=('Este' if east else 'Oeste')+(' · Anfiteatro' if upper else ' · Tribuna baja')
            g=Geo(group,side,(0 if upper else 1.2) if east else 3.5)
            rows=_profile(east,upper)
            gaps=_cutouts(east,upper)
            _concrete(g,rows,gaps,tag,upper)
            _portals(g,rows,gaps,tag,upper)
            _seats(g,rows,gaps,tag,east,upper)
            _protection(g,rows,east,upper,tag)
            _supports(g,rows,upper,east,tag)
            if not upper and not east:
                _palcos(g,rows)
            if upper:
                _ribbon(g,rows,east)
                _facade(g,rows,east)
                if east:
                    _roof(g)
                    _entrance(group)
    return stands


def _entry_lamp(g, center, z, energy):
    """Period fluorescent tube guarded by a folded metal trough."""
    x=ENTRY_X
    g.box('Hierro',x-.69,x+.69,center-.13,center+.13,z-.036,z+.092)
    g.box('Canto',x-.655,x+.655,center-.115,center+.115,z-.057,z-.029)
    for dy in (-.06,.06):
        g.rod('Tubo', (x-.597,center+dy,z-.088),(x+.597,center+dy,z-.088),.029,10)
        for sign in (-1,1):
            u=x+.601*sign
            g.box('Enfoscado',u-.028,u+.028,center+dy-.04,center+dy+.04,z-.126,z-.043)
    data=bpy.data.lights.new('Luz de acceso · fluorescente',type='AREA')
    data.shape='RECTANGLE'
    data.size=1.11
    data.size_y=.132
    data.color=(1,.879,.735)
    data.energy=energy
    lamp=bpy.data.objects.new('Fluorescente · Preferencia',data)
    g.group.objects.link(lamp)
    lamp.location=(x,center,z-.138)


def _entrance(group):
    """Continuous pedestrian cut from the eastern apron, through bay 3."""
    _surface('Pintura de zócalo','375677',.54,weather=.29)
    _surface('Revoco de paso','D3CDB9',.84,weather=.46)
    _surface('Tubo','FFF2DC',.26,glow=3.4)
    _surface('Borde de escalón','C9B367',.69,weather=.43)
    _surface('Terrazo','98978D',.8,weather=.46)
    g=Geo(group,1,0)
    x=ENTRY_X
    start=ENTRY_FIRST
    end=ENTRY_END
    h0,h1=ENTRY_GROUND,ENTRY_LANDING
    ds=ENTRY_TREAD
    dh=ENTRY_RISE
    front=45.7+ENTRY_BOW
    hood=50.26+ENTRY_BOW
    # The footway is 5 cm above the surrounding asphalt and is partly covered.
    g.box('Junta',x-2.24,x+5.02,59.0,66.34,-.22,h0-.018)
    for ix in range(6):
        x0=x-2.23+1.206*ix
        for iy in range(8):
            y=59.005+iy*.916
            g.box('Solera' if (ix*3+iy)%11==2 else 'Cemento',
                  x0,x0+1.197,y,y+.907,h0-.04,h0)
    g.box('Terrazo', x-1.10,x+1.10,start,59.006,h0-.144,h0)
    g.box('Hierro',x-1.10,x+1.10,59.22,59.34,h0,h0+.003)
    for i in range(44):
        xx=x-1.1+i*.05
        g.box('Acero',xx,xx+.022,59.22,59.34,h0+.003,h0+.009)
    # Eighteen real steps, not the inclined plane used to smooth the camera.
    for i in range(ENTRY_STEPS):
        y=start-i*ds
        z=h0+(i+1)*dh
        g.box('Terrazo',x-.964,x+.964,y-ds,y,z-dh-.225,z)
        g.box('Canto',x-.961,x+.961,y-.049,y+.013,z-.041,z+.002)
        g.box('Junta',x-.911,x+.911,y-.089,y-.072,z,z+.0018)
        if i in (0,ENTRY_STEPS-1):
            g.box('Borde de escalón',x-.914,x+.914,y-.055,y-.009,z+.002,z+.004)
    # Short landing ties into the bowed transversal passage, with a tiny overlap.
    g.box('Terrazo',x-.96,x+.96,front-.052,end-ds+.007,h1-.26,h1-.001)
    for j in range(4):
        y=front+.46+j*.585
        g.box('Solera',x-.87,x+.87,y,y+.008,h1-.001,h1+.0004)
    g.flush('Este · Umbral y 18 peldaños del acceso')

    # A coffered passage between the bearing frames. Painted waist-height
    # dado, exposed pipes, open gate leaves, tubular handles and a landing.
    for sign in (-1,1):
        u=x+sign*.96
        g.box('Revoco de paso',u-.082,u+.082,start-.13,58.94,h0-.16,3.22)
        g.prism('Revoco de paso',u-.086,u+.086,[(front,h1-.28),(end-.34,h1-.32),
            (start,h0-.39),(start,3.18),(hood,5.029),(hood,5.36),(front,h1+.23)])
        run=[(58.95,h0),(start+.16,h0),(end-.17,h1),(front+.02,h1)]
        for (d2,z2),(d1,z1) in zip(run,run[1:]):
            v=x+sign*.873
            _strip(g,v-.014,v+.014,d1,d2,z1+.873,z2+.873,1.18,'Pintura de zócalo')
            _strip(g,v-.016,v+.016,d1,d2,z1+.958,z2+.958,.034,'Pintura de zócalo')
            _strip(g,v-.018,v+.018,d1,d2,z1+.11,z2+.11,.37,'Junta')
            px=x+sign*.751
            g.rod('Pasamanos',(px,d1,z1+.90),(px,d2,z2+.90),.034,12)
            for j in range(ceil((d2-d1)/1.28)):
                d=d1+.185+j*1.28
                z=z1+(z2-z1)*(d-d1)/(d2-d1)+.90
                g.rod('Acero',(px,d,z-.09),(px,d,z),.018)
                g.rod('Acero',(px,d,z-.09),(v,d,z-.09),.018)
                g.rod('Acero',(v-sign*.025,d,z-.09),(v,d,z-.09),.051,10)
        # Full-height painted steel gate posts with old-style hinges.
        u=x+sign*1.02
        g.box('Hierro',u-.068,u+.068,58.72,59.10,h0,2.955)
        g.box('Portón',u-.060,u+.060,59.102,59.125,h0+.05,2.72)
        for z in (.19,1.29,2.48):
            g.rod('Acero',(u,59.143,z-.087),(u,59.143,z+.087),.038,8)
    # Opening below the tier must clear the stair nosings and the railings.
    g.box('Cemento',x-1.15,x+1.15,55.27,59.01,2.73,2.98)
    _strip(g,x-1.10,x+1.10,hood+.03,55.28,4.555,2.73,.17,'Cemento')
    for offset in (-.805,.759):
        g.rod('Acero',(x+offset,hood+.09,4.29),(x+offset,55.39,2.493),.036,8)
        g.rod('Acero',(x+offset,55.39,2.493),(x+offset,58.89,2.493),.036,8)
        for yy in (57.23,55.45,54.08,52.36):
            zz=2.493+max(0,55.39-yy)*.426
            g.rod('Hierro',(x+offset,yy,zz-.048),(x+offset,yy,zz+.145),.029,6)
    _entry_lamp(g,57.26,2.646,42)
    _entry_lamp(g,54.65,2.721,43)
    _entry_lamp(g,52.02,3.87,52)
    g.flush('Este · Pasillo, zócalo, pasamanos y luminarias')


def _smooth(a,b,y):
    t=min(1,max(0,(y-a)/(b-a)))
    return t*t*(3-2*t)


def route_points():
    """Return (camera position, look-at point) pairs from street to pitch.

    The 90 spans cover 26.7 m in plan. Heights follow a smoothed envelope at
    eye level 1.63 m above each tread, including the descent to the front.
    There is no timing or head bob here. Use these pairs to animate a camera.
    """
    points=[]
    y_front=44.50+ENTRY_BOW
    for i in range(91):
        y=65.90-26.70*i/90
        x=ENTRY_X+.60*_smooth(60.0,65.90,y)
        if y>ENTRY_FIRST+.5*ENTRY_TREAD:
            foot=ENTRY_GROUND
        elif y>ENTRY_END-.5*ENTRY_TREAD:
            foot=ENTRY_GROUND+(ENTRY_FIRST+.5*ENTRY_TREAD-y)*ENTRY_RISE/ENTRY_TREAD
        elif y>y_front+.15:
            foot=ENTRY_LANDING
        elif y>y_front-.15:
            foot=ENTRY_LANDING-.20*_smooth(y_front+.15,y_front-.15,y)
        else:
            foot=ENTRY_LANDING-.20-.246*max(0,(y_front-.488-y)/.70)
        z=foot+1.63
        # Keep enough upper wall in shot to see the painted entrance sign.
        pitch=.167*_smooth(59.6,65.3,y)
        pitch+=.265*_smooth(59.6,55.5,y)*(1-_smooth(53.6,49.55,y))
        pitch-=.08*_smooth(50.1,46.5,y)*(1-_smooth(44.9,40.0,y))
        pitch+=.042*_smooth(42.4,39.25,y)
        yaw=-.131*_smooth(59.8,65.9,y)+.49*_smooth(50.1,42.8,y)+.11*_smooth(42.1,39.2,y)
        points.append(((x,y,z),(x+8*sin(yaw),y-8*cos(yaw),z+8*pitch)))
    return points
