"""Graderíos de pie, marcador y torres de Sarrià hacia 1997. Metros, z=0 en el césped.

Fuentes de forma y proporciones (las fotografías no forman parte de la escena):
* ICGC, ortofoto del 01-06-1994. Fondo de General Mitre más corto que el Sur.
* Cruces, «Estadios sede» (1981), págs. 184–185. Sectores, accesos y reforma.
* Archivo gráfico https://espanaestadios.com/2018/12/10/barcelona-estadi-de-sarria/
  Vistas espanyol040624a, 110724c, 210615e, 170118d y 170118e.
* RTVE, https://img.rtve.es/imagenes/ultimo-partido-oficial-estadio-sarria/1594235427561.jpg

* Captura cenital y foto oblicua aportadas por el usuario. Siete accesos en
  Mitre alineados con el campo. Los anuncios se contrastan con las vistas de
  despedida 170118d/e, que muestran DANI sobre las bocas y Buckler en el Sur.

El número de filas, las curvas de enlace, alturas, ubicación de las torres y
circulaciones interiores son aproximaciones. Los rótulos son interpretaciones
tipográficas de anuncios visibles en las fotografías, sin texturas de archivo.
"""
from collections import defaultdict
from pathlib import Path
from math import cos, sin, pi, sqrt, ceil
import bpy
from mathutils import Matrix, Vector


ATLAS = Path(__file__).resolve().parents[1] / 'assets' / 'pintura-goles-97.jpg'

def _rgb(s):
    def lin(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return (*[lin(s[i:i+2]) for i in (0, 2, 4)], 1.)


def _palette():
    def mk(name, tone, rough=.72, metal=0, weather=False):
        m = bpy.data.materials.new('Gols · ' + name)
        m.use_nodes = True
        m.diffuse_color = col = _rgb(tone)
        nt = m.node_tree
        p = nt.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value = col
        p.inputs['Roughness'].default_value = rough
        p.inputs['Metallic'].default_value = metal
        if weather:
            # Noise uses actual metres, continuous even across sector seams.
            coords = nt.nodes.new("ShaderNodeTexCoord")
            coords.location = (-850, 20)
            tex = nt.nodes.new("ShaderNodeTexNoise")
            tex.location = (-615, 20)
            tex.inputs['Scale'].default_value = 1.65
            tex.inputs['Detail'].default_value = 6
            tex.inputs['Roughness'].default_value = .74
            nt.links.new(coords.outputs['Object'], tex.inputs['Vector'])
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.location = (-350, 270)
            for e, v, t in zip(ramp.color_ramp.elements, (.56, 1.18), (.27, .72)):
                e.position = t
                e.color = tuple(x*v for x in col[:3]) + (1.,)
            nt.links.new(tex.outputs['Fac'], ramp.inputs[0])
            nt.links.new(ramp.outputs[0], p.inputs['Base Color'])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.location = (-320, -120)
            bump.inputs['Strength'].default_value = .22
            bump.inputs['Distance'].default_value = .012
            nt.links.new(tex.outputs['Fac'], bump.inputs['Height'])
            nt.links.new(bump.outputs[0], p.inputs['Normal'])
        return m

    def bounced(name,tone,energy,metal=0,warm=False):
        # Aproximación de la irradiancia difusa que llega de las aberturas
        # laterales a las piezas de la galería. No introduce luces de escena.
        m=mk(name,tone,.84 if not metal else .47,metal,weather=True)
        tree=m.node_tree
        shader=tree.nodes.get('Principled BSDF')
        tint=tree.nodes.new('ShaderNodeMixRGB')
        tint.location=(-270,-390)
        tint.blend_type='MULTIPLY'
        tint.inputs[0].default_value=1.
        tint.inputs[2].default_value=(1.,.79,.55,1.) if warm else (.69,.82,1.,1.)
        tint.label='Rebote interior' if warm else 'Rebote de luz de cielo'
        tree.links.new(shader.inputs['Base Color'].links[0].from_socket,tint.inputs[1])
        tree.links.new(tint.outputs[0],shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value=energy
        # Como en un mapa de luz horneado, no se muestrean como lámparas.
        m.cycles.emission_sampling='NONE'
        return m

    ink=mk('Cartelería impresa', 'F0ECDE', .61)
    source=bpy.data.images.get(ATLAS.name) or bpy.data.images.load(str(ATLAS),check_existing=True)
    source.pack()
    source.filepath='//assets/'+ATLAS.name
    nodes=ink.node_tree.nodes
    tex=nodes.new('ShaderNodeTexImage')
    tex.image=source
    tex.extension='EXTEND'
    tex.location=(-575,265)
    ink.node_tree.links.new(tex.outputs['Color'],nodes['Principled BSDF'].inputs['Base Color'])
    fabrics={}
    for key,tone in [('mar','1C5091'),('sal','D8DBD4'),('groc','E6B93A'),('roig','AF2124')]:
        m=mk('Lona · '+key,tone,.86)
        shader=m.node_tree.nodes['Principled BSDF']
        shader.inputs['Sheen Weight'].default_value=.28
        shader.inputs['Subsurface Weight'].default_value=.045
        fabrics[key]=m
    return {
        'print':ink, **fabrics,
        'slab': mk('Hormigón visto', 'AAA59B', .9, weather=True),
        'step': mk('Peldaño', 'BEB9AB', .86, weather=True),
        'stone': mk('Cemento gastado', 'B6B2A6', .88, weather=True),
        'lip': mk('Canto pulido', 'CFC9BA', .78, weather=True),
        'stain': mk('Junta y patina', '77746D', .95, weather=True),
        'wall': mk('Revoco', 'DDD4BF', .86, weather=True),
        'brick': mk('Fábrica cerámica', 'AE7558', .88, weather=True),
        'steel': mk('Galvanizado', 'A3ABAE', .43, .54),
        'paint': mk('Esmalte claro', 'DFE3DA', .45, .18),
        'beam': mk('Cerrajería', '48555B', .58, .44),
        'back': mk('Pizarra', '242B32', .58, .23),
        'dark': mk('Lamas', '10161D', .57, .18),
        'glass': mk('Cristal de cabina', '22343E', .13, .54),
        'jamb': bounced('Cemento en umbría','AEA89D',.025),
        'basement': bounced('Fábrica bajo grada','77766F',.016),
        'gallery': bounced('Encalado de galería','BBBAB0',.018),
        'innerrail': bounced('Tubo de escalera','B2B6AE',.068,.47),
        'skirting': bounced('Zócalo de azulejo','3A5969',.039),
        'nosings': bounced('Borde de huella','D7CFC0',.04),
        'glassblock': bounced('Pavés de galería','99ACB1',.089),
        'glassold': bounced('Pavés envejecido','899B9B',.081),
        'opaline': bounced('Plafón de galería','E3DFCA',.36,warm=True),
        'patina': bounced('Encalado del recodo','ACA193',.029,warm=True),
        'exit': bounced('Placa de salida','365E54',.076,warm=True),
        'ivory': bounced('Letra de salida','FFF1CE',.15,warm=True),
        'seal': mk('Goma de estanqueidad', '272929', .79),
        'bulb': mk('Lámpara de vidrio', 'E6E4D1', .17, .24),
        'alum': mk('Reflector parabólico', 'B1B8BB', .28, .74),
        'amber': mk('Cristal de matriz', '504630', .36, .28),
        'enamel': mk('Esmalte granate', '992222', .56),
        'cream': mk('Pintura de imprenta', 'E9DDAE', .68),
        'ochre': mk('Cerámica de cubierta', '9D6C56', .89, weather=True),
        'lamp': mk('Reflector plateado', 'E0E4DB', .29, .36),
        'blue': mk('Azul de club', '21558E', .62),
        'indigo': mk('Azul marino', '153864', .63),
        'red': mk('Carmín', 'B83029', .63),
        'white': mk('Vinilo blanco', 'EDEBE1', .66),
        'yellow': mk('Amarillo', 'F5C953', .6),
        'gold': mk('Ribete ocre', 'BA904B', .55, .35),
        'green': mk('Verde', '1F5548', .7),
    }


V = Vector
UP = V((0, 0, 1))
X_AXIS = V((1, 0, 0))
Y_AXIS = V((0, 1, 0))


class _Batch:
    """Indexed geometry per architectural component, with material slots."""
    def __init__(self):
        self.v = []
        self.f = []
        self.m = []
        self.channels = {}
        self.smooth_ids = []
        self.prints = {}

    def part(self, mat, points, faces):
        i = len(self.v)
        self.v.extend(points)
        self.f.extend(tuple(i + x for x in f) for f in faces)
        self.m.extend([self.channels.setdefault(mat, len(self.channels))] * len(faces))

    def prism(self, mat, lo, hi):
        # Both rings wind counterclockwise when viewed from above.
        self.part(mat, [*lo, *hi], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
                                     (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])

    def box(self, mat, pos, size, axes=(X_AXIS, Y_AXIS, UP)):
        p = V(pos)
        a, b, c = (v * (.5 * d) for v, d in zip(axes, size))
        ring = (p-a-b, p+a-b, p+a+b, p-a+b)
        self.prism(mat, [x-c for x in ring], [x+c for x in ring])

    def sign(self, cell, pos, size, axes, back='steel'):
        # El anverso del cajón metálico comparte vértices con el bastidor.
        self.box(back,pos,size,axes)
        face=len(self.f)-5
        self.m[face]=self.channels.setdefault('print',len(self.channels))
        if cell<14:
            x,y=(cell%4)*1024+12,(cell//4)*512+6
            w,h=1000,500
        else:
            x,y=((cell-14)%2)*2048+16,2048+((cell-14)//2)*256+8
            w,h=2016,240
        self.prints[face]=[(u/4096,1-v/2560) for u,v in ((x,y+h),(x+w,y+h),(x+w,y),(x,y))]

    def foot(self, p, size=.071):
        self.rod('beam',p-UP*.018,p+UP*.012,size,8)
        self.rod('steel',p+UP*.012,p+UP*.048,size*.63,8)
        for sign in (-1,1):
            bolt=p+Y_AXIS*(size*.81*sign)
            self.rod('steel',bolt+UP*.011,bolt+UP*.027,.010,6)

    def rod(self, mat, p0, p1, r, n=7, r_end=None):
        p0, p1 = V(p0), V(p1)
        w = (p1-p0).normalized()
        if not w.length_squared:
            return
        u = w.cross(UP if abs(w.z)<.93 else X_AXIS).normalized()
        v = w.cross(u)
        ring = [cos(2*pi*i/n)*u + sin(2*pi*i/n)*v for i in range(n)]
        faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
        faces.extend((i, (i+1)%n, (i+1)%n+n, i+n) for i in range(n))
        if n>5:
            self.smooth_ids.extend(range(len(self.f)+2, len(self.f)+n+2))
        self.part(mat, [p0+q*r for q in ring]+[p1+q*(r if r_end is None else r_end) for q in ring], faces)

    def bent_rail(self, mat, a, b, height=.89, r=.034):
        # Pipe bent around a 105 mm former, fixed by two short foot plates.
        u=(b-a).normalized()
        k=.105
        centreline=[a]
        for t in _range(0,1,6):
            centreline.append(a+UP*(height-k*(1-t)**2)+u*(k*t*t))
        for t in _range(0,1,6):
            centreline.append(b+UP*(height-k*t*t)-u*(k*(1-t)**2))
        centreline.append(b)
        lateral=u.cross(UP).normalized()
        n=10
        rings=[]
        for i,point in enumerate(centreline):
            direction=(centreline[min(i+1,len(centreline)-1)]-centreline[max(0,i-1)]).normalized()
            dv=direction.cross(lateral)
            rings.extend(point+r*(lateral*cos(j*2*pi/n)+dv*sin(j*2*pi/n)) for j in range(n))
        quads=[]
        for i in range(len(centreline)-1):
            for j in range(n):
                k=i*n+j
                m=i*n+(j+1)%n
                quads.append((k,m,m+n,k+n))
        self.smooth_ids.extend(range(len(self.f),len(self.f)+len(quads)))
        self.part(mat,rings,quads)
        for p in (a,b):
            self.rod('beam',p-UP*.013,p+UP*.018,.068,10)
            self.rod('steel',p+UP*.009,p+UP*.062,.045,10)

    def girder(self, mat, p, q, w, h):
        along = (q-p).normalized()
        right = UP.cross(along).normalized()
        self.box(mat, (p+q)*.5, ((q-p).length, w, h), (along, right, along.cross(right)))

    def finish(self, name, collection, mats):
        if not self.f:
            return
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.v, [], self.f)
        for key in self.channels:
            data.materials.append(mats[key])
        data.polygons.foreach_set('material_index', self.m)
        if self.smooth_ids:
            smooth = [False]*len(self.f)
            for i in self.smooth_ids:
                smooth[i] = True
            data.polygons.foreach_set('use_smooth', smooth)
        if self.prints:
            uv=data.uv_layers.new(name='Cartelería 1997',do_init=False)
            for face,coords in self.prints.items():
                for j,point in zip(data.polygons[face].loop_indices,coords):
                    uv.data[j].uv=point
        data.update()
        ob = bpy.data.objects.new(name, data)
        collection.objects.link(ob)
        return ob


def _axes(normal):
    """Horizontal letter axis, elevation axis and vector to viewer."""
    return (UP.cross(normal).normalized(), UP, normal)


def _caption(col, mat, content, pos, normal, width, height, italic=False):
    data = bpy.data.curves.new('Rotulación · ' + content, 'FONT')
    data.body = content
    data.align_x = 'CENTER'
    data.align_y = 'CENTER'
    data.size = 1
    data.extrude = .006
    data.resolution_u = 4
    data.shear = .15 if italic else 0
    data.materials.append(mat)
    label = bpy.data.objects.new('Rótulo · '+content, data)
    col.objects.link(label)
    label.location = pos
    label.rotation_euler = Matrix(_axes(normal)).transposed().to_euler()
    # Approximate type bounds, then fit computed glyphs together in build().
    label['zona_rotulo'] = [width, height]
    return label


def _line(seq, batch, mat, radius, n=7):
    for a,b in zip(seq, seq[1:]):
        batch.rod(mat, a, b, radius, n)


def _range(a, b, n):
    return [a + (b-a)*i/n for i in range(n+1)]


class _End:
    def __init__(self, sign, parent, mats):
        self.s = sign
        self.south = sign > 0
        self.name = 'Gol Sud' if self.south else 'Gol Nord'
        self.col = bpy.data.collections.new(self.name + (' · Marcador' if self.south else ' · General Mitre'))
        parent.children.link(self.col)
        self.parts = defaultdict(_Batch)
        self.mats = mats
        self.labels = []
        self.back = 86.2 if self.south else 73.55
        self.depth = self.back - 57.4
        # Landings consume actual horizontal distance, not an additional riser.
        self.n = 44 if self.south else 34
        self.passes = {15: 1.18, 27: 1.35, 36: .98} if self.south else {12: 1.04, 27: .73}
        self.width = (self.depth - sum(self.passes.values())) / self.n
        self.rise = .276 if self.south else .248
        self.portals = ([(9, 16, c) for c in (-29, -11.5, 11.5, 29)] +
                        [(23, 30, c) for c in (-30, -19.5, -9, 9, 19.5, 30)]) if self.south else [
                            (12, 22, 11.05 * i) for i in range(-3, 4)]
        self.half = .94 if self.south else 1.49
        self.shoulder = 35.1
        self.a = [-34.6, -24.1, -14.4, 14.4, 24.1, 34.6] if self.south else [
            -27.625, -16.575, -5.525, 5.525, 16.575, 27.625]
        self.steps = [self.d(i) for i in range(self.n+1)]
        self.breaks = {*_range(-37.5, 37.5, 50)}
        for _,_,q in self.portals:
            self.breaks.update((q-self.half, q+self.half))
        if not self.south:
            for side in (-1, 1):
                self.breaks.update(side*x for x in _range(self.shoulder,37.5,16))
        for q in self.a:
            self.breaks.update((q-.44,q+.44))
        self.breaks = sorted(set(round(x,6) for x in self.breaks))
        self.top = self.z(self.n-1)

    def z(self, i):
        # Gentle bowl at ground level, steeper on the top bank.
        return .65 + i*self.rise + .00085*i*(i-self.n)

    def d(self, i):
        return self.width*i + sum(w for k,w in self.passes.items() if i>=k)

    def p(self, q, d, z):
        """Interpolate straight ends of the side stands into a shallow cubic bow."""
        t = abs(q)/37.5
        f = d / self.depth
        u = 1-t
        x0 = 54.8 + 2.6*(1-t*t)
        if not self.south:
            # Mitre: una bóveda rebajada con dos cuartos de elipse en los
            # encuentros. En los siete cortes dX/dd = -1 y dY/dd = 0.
            if abs(q) <= self.shoulder:
                return V((-(x0+d), q, z))
            side = -1 if q<0 else 1
            phi = (abs(q)-self.shoulder)/(37.5-self.shoulder)*pi/2
            rx = self.back - 54.8 - 2.6*(self.shoulder/37.5)**2
            ry = (51.65 if q<0 else 50.8) - self.shoulder
            xb = 54.8 + rx*cos(phi)
            yb = side*(self.shoulder+ry*sin(phi))
            return V((-(x0+(xb-x0)*f), q+(yb-q)*f, z))
        y3 = 54.5 if q<0 else 53.0
        y1 = 31.3
        x2 = 80
        xb = (u**3+3*u*u*t)*self.back+3*u*t*t*x2+t**3*54.8
        yb = (3*u*u*t*y1+(3*u*t*t+t**3)*y3) * (-1 if q<0 else 1)
        return V((self.s*(x0+(xb-x0)*f), q+(yb-q)*f, z))

    def divide(self, a, b, depth, count):
        # Medir la longitud del arco real, también en los dos retornos de esquina.
        if self.south or (abs(a)<=self.shoulder and abs(b)<=self.shoulder):
            return _range(a,b,count)
        import bisect
        stations = _range(a,b,200)
        samples = [self.p(v,depth,0) for v in stations]
        distances = [0.]
        for p,q in zip(samples,samples[1:]):
            distances.append(distances[-1] + (q-p).length)
        values = [a]
        for d in _range(0,distances[-1],count)[1:-1]:
            k = bisect.bisect_left(distances,d)
            t = (d-distances[k-1])/(distances[k]-distances[k-1])
            values.append(stations[k-1]*(1-t) + stations[k]*t)
        return values+[b]

    def patch(self, batch, mat, a, b, d0, d1, z0, z1, h):
        ring=[self.p(a,d0,z0), self.p(a,d1,z1), self.p(b,d1,z1), self.p(b,d0,z0)]
        if not self.south:
            ring.reverse()
        if isinstance(h, tuple):
            bottom = [self.p(a,d0,h[0]), self.p(a,d1,h[1]), self.p(b,d1,h[1]), self.p(b,d0,h[0])]
            if not self.south:
                bottom.reverse()
        else:
            bottom=[x-UP*h for x in ring]
        batch.prism(mat, bottom, ring)

    def text(self, txt, c, p, normal, w, h, italic=False):
        self.labels.append(_caption(self.col,self.mats[c],txt,p,normal,w,h,italic))

    def rail(self, a, b, d, z, height, bars=2, mat='steel', spacing=1.7, grille=False):
        g=self.parts['Barandillas y quitamiedos']
        span=(self.p(a,d,0)-self.p(b,d,0)).length
        n=max(1, ceil(span/spacing))
        pts=[self.p(q,d,z) for q in self.divide(a,b,d,n)]
        for p in pts:
            g.foot(p)
            g.rod(mat,p,p+UP*height,.033)
            g.rod(mat,p+UP*(height-.06),p+UP*(height+.015),.042,7)
        for i in range(bars):
            zv=height*(1-i/bars)
            _line([p+UP*zv for p in pts],g,mat,.039 if i==0 else .021)
        if grille:
            for p0,p1 in zip(pts,pts[1:]):
                for t in range(1,7):
                    v=p0.lerp(p1,t/7)
                    g.rod(mat,v+UP*.08,v+UP*height,.012,4)

    def tiers(self):
        steps=self.parts['Hormigón · graderío de pie']
        details=self.parts['Peldaños de paso y juntas']
        for j, (a,b) in enumerate(zip(self.breaks, self.breaks[1:])):
            q=(a+b)*.5
            path=any(abs(q-c)<.44 for c in self.a)
            self.patch(steps,'slab',a,b,.002,.21,.6,.6,.73)
            for i in range(self.n):
                if any(lo<=i<hi and abs(q-center)<self.half for lo,hi,center in self.portals):
                    continue
                if self.south and i>=34 and -10.5<q<4.5:
                    continue
                z=self.z(i)
                d0,d1=self.steps[i:i+2]
                mat='lip' if path else ('stone' if (j*3+i)%7 in (0,1) else 'step')
                self.patch(steps,mat,a,b,d0,d1,z,z,.46 if self.south else .4)
                if i in self.passes:
                    self.patch(details,'stone',a,b,d0,d0+.04,z+.002,z+.002,.04)
                if path and i>0:
                    self.patch(details,'slab',a,b,d0-.5*self.width,d0,z-.5*(z-self.z(i-1)),z-.5*(z-self.z(i-1)),.16)
                if not path and b-a>.05:
                    self.patch(details,'lip',a,b,d0-.009,d0+.047,z+.002,z+.002,.032)
                    self.patch(details,'stain',a,b,d0-.003,d0+.009,z-.032,z-.032,.025)
            if self.south and -10.5<q<4.5:
                self.patch(steps,'slab',a,b,self.depth-.32,self.depth,self.top+.03,self.top+.03,self.top-self.z(33)+.17)
            self.patch(steps, 'slab',a,b,self.depth-.2,self.depth-.001,self.top+.49,self.top+.49,.56)
            self.patch(steps, 'lip',a,b,self.depth-.245,self.depth+.05,self.top+.53,self.top+.53,.07)
        # Radial tubular handrails interrupt the banks but leave the aisles open.
        radial = self.a[:] if self.south else self.a + [-36.55, -35.55, 35.55, 36.55]
        for q in radial:
            corner = not self.south and abs(q) > self.shoulder
            for idx in range(7 if corner else 0,self.n,5):
                end=min(idx+4,self.n-1)
                if end<=idx:
                    continue
                left=q if corner else q+.46
                a=self.p(left,self.d(idx)+.13,self.z(idx))
                b=self.p(left,self.d(end)+.13,self.z(end))
                rail=self.parts['Pasamanos de escalera']
                rail.bent_rail('paint',a,b)
        self.rail(-37.5,37.5,.07,.65,1.02,2,spacing=2.)
        self.rail(-37.5,37.5,self.depth-.1,self.top+.49,.66,2,'beam',2.6)
        for i in self.passes:
            stops=sorted([(-37.5,-37.5),(37.5,37.5)]+[(x-.56,x+.56) for x in self.a]+
                         [(q-self.half-.13,q+self.half+.13) for lo,hi,q in self.portals if lo<=i<hi]+
                         ([(-10.6,4.6)] if self.south and i>=34 else []))
            for (_,lo),(hi,_) in zip(stops,stops[1:]):
                if hi-lo>.24:
                    self.rail(lo,hi,self.d(i)-self.width-.10,self.z(i-1),.98,3,'steel',1.9,grille=self.south and i>25)
        if self.south:
            # Upper terraces had a denser set of rails than the lower bank.
            for i in (20,24,31,39,42):
                for a,b in zip(self.a,self.a[1:]):
                    mid=(a+b)*.5
                    if i>=34 and -11<mid<5:
                        continue
                    if any(lo<=i<hi and a<q<b for lo,hi,q in self.portals):
                        continue
                    self.rail(a+.6,b-.6,self.d(i)+.12,self.z(i),.96,2,'steel',2.25)

    def tunnels(self):
        """Pasos abiertos. La primera huella da a un tramo de escalera bajo la losa."""
        for idx,(lo,hi,q) in enumerate(self.portals):
            # Las mallas separadas permiten aislar cada sección o medir su gálibo.
            g=self.parts['Boca %02d · paso bajo grada' % (idx+1)]
            a,b=q-self.half,q+self.half
            d0,d1=self.d(lo),self.d(hi)
            z0=self.z(lo-1)
            span=d1-d0
            ref=self.p(q,d0,0)
            def point(y,d,z):
                if self.south:
                    return self.p(y,d0+d,z)
                return V((ref.x-d,y,z))

            def wall(mat,left,right,start,stop,low,high):
                def face(z):
                    v0,v1=z if isinstance(z,tuple) else (z,z)
                    ring=[point(left,start,v0), point(left,stop,v1),
                          point(right,stop,v1), point(right,start,v0)]
                    return ring if self.south else ring[::-1]
                g.prism(mat,face(low),face(high))

            # La anchura libre de Mitre es de 2,66 m. El frente tiene un dintel
            # de hormigón y una losa que cubre el tramo de bajada a la galería.
            mouth=1.46 if not self.south else min(1.45,.31*span)
            ceil_z=self.z(hi)-.252
            top=ceil_z+.24
            thick=.135 if self.south else .16
            stop=span+2.85
            dest=self.top*.5-.13 if lo>20 else .025
            n=max(1,ceil((z0-dest)/.175))
            begin=.84
            tread=min(.30,(stop-begin-1.34)/n)
            rise=(z0-dest)/n
            last=begin+n*tread
            wall('stone',a,b,-.26,begin,z0-.28,z0-.009)
            wall('nosings',a,b,begin-.077,begin+.014,z0-.042,z0-.007)
            for delta in (.021,.042):
                wall('stain',a,b,begin-delta-.004,begin-delta,z0-.007,z0-.004)
            for j in range(n):
                h=z0-(j+1)*rise
                d=begin+j*tread
                wall('jamb',a,b,d,d+tread,h-.24,h)
                wall('nosings' if j<7 else 'jamb',a,b,d+tread-.061,d+tread+.012,h-.033,h+.002)
                wall('stain',a+.14,b-.14,d+tread-.026,d+tread-.019,h+.002,h+.004)
            wall('basement',a,b,last,stop+.1,dest-.28,dest-.004)

            if not self.south:
                wall('basement',a-1.26,b+1.26,stop+.68,stop+.85,dest-.22,ceil_z+.14)
            # Retorno situado detrás del último peldaño. Una pared se interrumpe
            # antes de llegar a él para dejar el desembarco lateral en recodo.
            wall('patina',a-.03,b+.03,stop,stop+.19,dest-.16,top+.14)
            # El codo de la galería evita vistas directas al exterior.
            v=a-1.28 if idx%2==0 else b+1.28
            wall('basement',v-.10,v+.10,stop-2.05,stop+.78,dest-.12,ceil_z+.13)
            wall('basement',min(v,q),max(v,q),stop-1.37,stop+.2,dest-.19,dest-.009)
            wall('basement',min(v,q),max(v,q),stop-1.42,stop+.2,ceil_z,ceil_z+.17)
            # La galería se dobla hacia un vano lateral. El pasamanos continúa
            # alrededor de la esquina y remata contra la pared, a 94 cm del suelo.
            exit_y=(a-.75 if idx%2==0 else b+.75)
            corners=[point(q,stop-.22,dest+.94),point(exit_y,stop-.22,dest+.94),
                     point(exit_y,stop-1.34,dest+.94)]
            _line(corners,g,'innerrail',.033,8)
            for pp in corners:
                g.rod('beam',pp-UP*.965,pp,.021)
            # Pavés alto, remetido en su cerco. Filtra luz fría desde el exterior.
            # Las ocho piezas no dan una vista directa a la calle ni al césped.
            left=q-.83
            glass_z=ceil_z-.846
            wall('jamb',left-.04,q+.87,stop-.096,stop,glass_z-.058,glass_z+.452)
            for col in range(8):
                for row in range(2):
                    y=left+col*.208
                    h=glass_z+row*.196
                    wall('glassblock' if (col+row+idx)%7 else 'glassold',
                         y,y+.19,stop-.112,stop-.091,h,h+.175)
            wall('skirting',a,b,stop-.036,stop,dest+.05,dest+1.053)
            wall('jamb',a,b,stop-.039,stop,dest+1.056,dest+1.12)
            wall('slab',a-.05,b+.05,mouth,span+.32,ceil_z,top)
            wall('jamb',a+.03,b-.03,mouth+.14,span+.31,ceil_z-.026,ceil_z+.015)
            wall('basement',a,b,span+.3,stop+.04,ceil_z,ceil_z+.15)
            wall('slab',a-.05,b+.05,mouth-.053,mouth+.16,ceil_z-.055,top+.81)
            wall('lip',a-.09,b+.09,mouth-.10,mouth+.22,top+.78,top+.87)
            # A plano de paso las dos jambas son verticales, y los pretiles
            # exteriores terminan a la altura de la primera huella.
            for side,sgn in ((a,1),(b,-1)):
                left,right=sorted((side-sgn*.041,side+sgn*thick))
                end=stop-1.33 if (idx%2==0)==(sgn>0) else stop
                wall('slab',left,right,-.19,mouth+.10,(z0-.40,dest-.08),(z0+.06,z0+1.14))
                wall('lip',left-.012,right+.012,-.18,mouth+.07,
                     (z0+.052,z0+1.13),(z0+.114,z0+1.192))
                wall('slab',left,right,mouth-.04,span+.32,dest-.1,top)
                wall('basement',left,right,span+.29,end,dest-.12,ceil_z)
                # Un pequeño retranqueo deja a la vista el espesor del jambaje.
                inner=side+sgn*thick
                k,l=sorted((inner,inner+sgn*.019))
                wall('gallery',k,l,mouth+.16,end,dest-.1,ceil_z)
                # Guardapolvo cerámico y pintura del zócalo en pendiente.
                k,l=sorted((inner+sgn*.019,inner+sgn*.038))
                wall('skirting',k,l,begin,last,(z0-.07,dest-.07),(z0+.78,dest+.78))
                wall('nosings',k,l,begin,last,(z0+.78,dest+.78),(z0+.833,dest+.833))
                wall('skirting',k,l,last,end,dest-.045,dest+.78)
                wall('jamb',k,l,last,end,dest+.78,dest+.833)
                wall('lip',left-.01,right+.01,mouth-.068,mouth+.033,z0-.32,top+.02)
                # Quitamiedos de coronación y pasamanos descendente independiente.
                edge=side+sgn*.046
                rail0=point(edge,mouth+.094,top+.73)
                rail1=point(edge,span-.06,top+.73)
                g.rod('paint',rail0,rail1,.035)
                g.rod('paint',rail1-UP*.758,rail1,.035)
                g.rod('steel',rail0-UP*.33,rail1-UP*.33,.024)
                p=point(edge,-.07,z0+.10)
                h=point(edge,mouth,z0+1.19)
                g.rod('paint',p,p+UP*.73,.033)
                g.rod('paint',p+UP*.73,h+UP*.73,.033)
                low=side+sgn*(thick+.092)
                floor=point(low,.055,z0-.005)
                g.rod('beam',floor,floor+UP*.935,.026)
                trace=[point(low,d,h+.935) for d,h in ((.055,z0),(begin,z0),
                        (last,dest),(stop-1.32,dest))]
                _line(trace,g,'innerrail',.034,8)
                for v0 in trace[:2]:
                    g.rod('innerrail',v0-UP*.032,v0+UP*.029,.038,8)
                for j in range(1,n,4):
                    p=point(low,begin+(j-.5)*tread,z0-j*rise)
                    g.rod('beam',p,p+UP*(.935+.5*rise),.023)
            # Dintel y placa esmaltada apoyada sobre dos pletinas del pretil.
            p0,p1=point(a,mouth-.052,top+.308),point(b,mouth-.052,top+.308)
            edge=(p1-p0).normalized()*(-self.s)
            normal=edge.cross(UP)
            mid=(p0+p1)*.5
            w=(p1-p0).length+.21
            axes=_axes(normal)
            g.box('beam',mid+normal*.045,(w,.912,.11),axes)
            g.sign(13,mid+normal*.109,(w-.044,.876,.04),axes,'paint')
            for f in (-1,1):
                for h in (-.338,.338):
                    stud=mid+edge*(f*(w/2-.115))+UP*h+normal*.126
                    g.rod('steel',stud,stud+normal*.027,.019,6)
            # Soportes bajo el voladizo y luminaria estanca sobre el desembarco.
            for t in (mouth+.24,span-.11):
                wall('jamb',a+.05,b-.05,t,t+.14,ceil_z-.087,ceil_z+.015)
            f=point(q,span+.50,ceil_z-.038)
            g.box('beam',f,(1.04,.087,.226),axes)
            g.box('opaline',f-UP*.057,(.96,.046,.164),axes)
            # Si la salida queda a la izquierda, las flechas de los dos
            # sentidos cambian de mano al invertir el eje longitudinal.
            arrow_side=self.s if idx%2==0 else -self.s
            centre=point(q,stop-.05,max(dest+2.03,z0+.37))
            g.box('exit',centre,(1.03,.263,.063),axes)
            self.text('SORTIDA','ivory',centre+normal*.034-edge*arrow_side*.098,
                      normal,.64,.123)
            tip=centre+normal*.043+edge*arrow_side*.447
            g.rod('ivory',tip-edge*arrow_side*.168,tip,.012,5)
            for dz in (-.054,.054):
                g.rod('ivory',tip-edge*arrow_side*.061+UP*dz,tip,.012,5)

    def structure(self):
        g=self.parts['Pórticos y vigas']
        h=self.parts['Fachada y accesos']
        sign=self.s
        # Rib lines avoid the voids for terrace exits.
        spans = ([-37.5,-33,-27,-23,-16,-13.1,-6.2,0,6.2,13.1,16,23,27,33,37.5]
                 if self.south else [-37.5,-36.95,-36.35,-35.75,-35.1,-29.5,-25,-19,-14.1,
                                     -8.1,-3.2,3.2,8.1,14.1,19,25,29.5,35.1,35.75,36.35,36.95,37.5])
        for q in spans:
            p=lambda t,z : self.p(q,self.depth*t,z)
            # Las zancas siguen tanto las mesetas como la excepción de la
            # cabina. Una viga recta de extremo a extremo rompería las huellas.
            platform=self.south and -10.5<q<4.5
            levels=[(0.,-.035)]
            for row in sorted(self.passes):
                if platform and row>33:
                    break
                levels.extend(((self.d(row-1)/self.depth,self.z(row-1)-.67),
                               (self.d(row)/self.depth,self.z(row-1)-.64)))
            if platform:
                levels.append((self.d(34)/self.depth,self.z(33)-.61))
            levels.append((1.,(self.z(33) if platform else self.top)-.61))
            for (d0,h0),(d1,h1) in zip(levels,levels[1:]):
                g.girder('slab',p(d0,h0),p(d1,h1),.39,.64)
            for t in (.56,.938):
                z=next(a+(b-a)*(t-i)/(j-i) for (i,a),(j,b) in zip(levels,levels[1:]) if i<=t<=j)
                z+=.08
                pt=p(t,0)
                g.box('slab',pt+UP*(z/2-.08),(.49,.54,z+.16))
                g.box('slab',pt+UP*.18,(.69,.75,.43))
                g.box('stain',pt+UP*.06,(.74,.78,.12))
            g.girder('slab',p(.53,self.top*.5-.44),p(.98,self.top*.5-.44),.32,.44)
        for i,(a,b) in enumerate(zip(spans,spans[1:])):
            for frac,z in ((.936,self.top-.90),(.56,self.top*.53-.53),(.94,self.top*.5-.4)):
                if frac==.56 and any(a<q<b for _,_,q in self.portals):
                    continue
                if self.south and a<4.5 and b>-10.5:
                    z=min(z,self.z(33)-.63)
                g.girder('slab',self.p(a,self.depth*frac,z),self.p(b,self.depth*frac,z),.34,.56)
            self.patch(g,'slab',a,b,self.depth*.91,self.depth*.984,self.top*.5-.13,self.top*.5-.13,.22)
            # Dark passage openings, light metal fences and gates.
            d=self.depth*.935
            left,right=self.p(a,d,0),self.p(b,d,0)
            v=(right-left).normalized()
            w=(right-left).length
            axis=(v,UP,v.cross(UP))
            mid=(left+right)*.5
            outside=axis[2]*sign
            access=not self.south and i in (5,9,15)
            if self.south and i not in (0,1,12,13):
                h.girder('slab',left+UP*.22,right+UP*.22,.29,.44)
                for t in _range(.07,.93,int(w/.28)):
                    r=left.lerp(right,t)
                    h.rod('beam',r+UP*.39,r+UP*2.65,.018,4)
                h.girder('beam',left+UP*2.65,right+UP*2.65,.087,.09)
                h.girder('beam',left+UP*1.21,right+UP*1.21,.046,.064)
            elif access:
                h.box('blue',mid+UP*1.45,(w-.2,2.9,.13),axis)
                h.box('beam',mid+UP*2.93,(w,.22,.4),axis)
                h.box('brick',mid+UP*3.54,(w,1.03,.21),axis)
                h.box('blue',mid+UP*3.55+outside*.14,(1.31,.83,.12),axis)
                self.text({5:'15',9:'17',15:'19'}[i],'white',mid+UP*3.55+outside*.21,outside,.88,.56)
                for t in _range(.05,.95,18):
                    r=left.lerp(right,t)+outside*.092
                    h.rod('indigo',r,r+UP*2.8,.023,4)
            else:
                h.box('brick',mid+UP*1.72,(w,3.44,.21),axis)
                h.box('slab',mid+UP*.32+outside*.05,(w,.7,.2),axis)
                h.box('beam',mid+UP*3.72,(w,.6,.11),axis)
                for j in range(3):
                    h.box('steel',mid+UP*(3.53+j*.19)+outside*.09,(w,.04,.1),axis)
            if not self.south:
                h.girder('beam',left+UP*4.8,right+UP*4.8,.12,.09)
                for t in _range(.04,.96,17):
                    q=left.lerp(right,t)
                    h.rod('steel',q+UP*4,q+UP*4.85,.018,5)
        # Boundary walls close the small voids between different stadium sections.
        for q,offset in ((-37.5,.105),(37.5,-.105)):
            for i in range(self.n):
                z=self.z(i)
                self.patch(h,'slab',min(q,q+offset),max(q,q+offset),self.d(i),self.d(i+1),z+.13,z+.13,(0,0))
            pts=[self.p(q,self.d(i),self.z(i)+1.02) for i in range(0,self.n+1,2)]
            _line(pts,h,'paint',.036)
            for pt in pts:
                h.rod('paint',pt-UP*.96,pt,.031)

    def flag(self, base, i, senyera=False):
        """Tela bajo su peso. Las jarcias van a dos ojos y un herraje inferior."""
        g=self.parts['Banderas y drizas']
        p=base+UP*(7.68+.17*sin(i))
        g.rod('steel',base-UP*.36,p+UP*.25,.058,9,.033)
        g.rod('gold',p+UP*.25,p+UP*.35,.053,8,.027)
        # La brisa común encuentra remolinos detrás de cada bastidor.
        heading=.33+.19*sin(2.16*i)
        wind=V((sin(heading),cos(heading),0))
        normal=UP.cross(wind)
        height=1.25+.08*cos(i*1.73)
        for dz in (0,-height):
            g.rod('paint',p+UP*dz,p+UP*dz+wind*.094,.015)
        g.rod('paint',p+wind*.075,base+wind*.05,.007,5)
        g.rod('beam',base+UP*.3,base+UP*.83,.077)
        nu,nv=38,18
        pts=[]
        start=len(g.v)
        for j in range(nv+1):
            v=j/nv
            for k in range(nu+1):
                t=k/nu
                fold=.136*sin(8.7*t+2.15*v+i)+.061*sin(19*t-2.1*v+i*.83)
                hem=.021*sin(37*t+13*v+i)
                reach=t*(1.94+.19*cos(i*1.15))*(1-.065*v)
                droop=(.51+.28*sin(i*1.82))*t**1.24
                shape=(.72+.28*v)*t**.51
                pts.append(p+wind*(.081+reach)+normal*shape*(fold+hem)
                           -UP*(v*height+droop+shape*.095*sin(7*t+i+v)))
        g.v.extend(pts)
        for j in range(nv):
            mat=('roig' if (j//2)%2 else 'groc') if senyera else ('mar' if (j//6)%2==0 else 'sal')
            for k in range(nu):
                a=start+j*(nu+1)+k
                g.smooth_ids.append(len(g.f))
                g.f.append((a,a+1,a+nu+2,a+nu+1))
                g.m.append(g.channels.setdefault(mat,len(g.channels)))
        _line([pts[j*(nu+1)] for j in range(nv+1)],g,'sal',.013,5)
        _line(pts[-nu-1:],g,'sal',.005,4)

    def north_panels(self):
        g=self.parts['Bastidores de publicidad']
        # En la vista de 1997, entre Iberia y Puma queda un segundo marcador.
        # El último cartel (Dani) es aproximadamente una vez y media más ancho.
        positions=self.divide(-37.43,37.43,self.depth-.11,29)
        pnts=positions[:27:2]+[positions[-1]]
        for i,(a,b) in enumerate(zip(pnts,pnts[1:])):
            pa=self.p(a,self.depth-.11,self.top+3.16)
            pb=self.p(b,self.depth-.11,self.top+3.16)
            mid=(pa+pb)*.5
            w=(pb-pa).length
            normal=(pb-pa).normalized().cross(UP)
            axes=_axes(normal)
            if i!=7:
                g.sign(i if i<7 else i-1,mid,(w-.045,2.98,.153),axes)
            else:
                g.box('back',mid-UP*.536,(w-.045,1.91,.21),axes)
                g.box('dark',mid-UP*.36+normal*.11,(w-.22,1.22,.044),axes)
                for j in range(11):
                    g.box('beam',mid+UP*(.184-.109*j)+normal*.132,(w-.23,.017,.03),axes)
                self.text('Caixa Tarragona','white',mid-UP*1.208+normal*.11,normal,w*.78,.28)
                medal=mid+UP*.892
                g.box('beam',medal-normal*.056,(1.7,1.36,.204),axes)
                self.badge(g,medal-UP*.149+normal*.062,normal,.632,False)
            for dz in (-1.533,1.533):
                g.box('beam',mid+UP*dz,(w,.088,.208),axes)
            # Cada paño cuenta con canales posteriores y tornillería en las esquinas.
            for t in (.017,.5,.983):
                p=pa.lerp(pb,t)-normal*.131
                g.box('beam',p-UP*.97,(.085,5.11,.117),axes)
                foot=self.p(a+(b-a)*t,self.depth-.065,self.top-.073)
                g.rod('beam',foot,p+UP*1.47,.045)
                g.rod('steel',foot,p-UP*1.07,.037)
                if i!=7:
                    for z in (-1.356,1.356):
                        v=p+UP*z+normal*.205
                        g.rod('steel',v,v+normal*.015,.022,6)
            if i in (1,3,4,5,6,8,9,10,11,12,13):
                self.flag(pa-normal*.132-UP*2.76,i,i in (5,10))
        # El pretil real sigue la curva incluso detrás de un cartel plano.
        xs=self.divide(-37.5,37.5,self.depth-.22,104)
        for a,b in zip(xs,xs[1:]):
            pa=self.p(a,self.depth-.24,self.top+.66)
            pb=self.p(b,self.depth-.24,self.top+.66)
            g.girder('wall',pa,pb,.22,.81)
        # Dos salidas de ventilación sobre la fila de pasos.
        for yc in (-11.05,11.05):
            d=self.d(28)
            for j in range(4):
                y=yc+(j-1.5)*1.32
                p=self.p(y,d-.195,self.z(28)+.118)
                n=(self.p(y+.3,d,0)-self.p(y-.3,d,0)).normalized().cross(UP)
                ax=_axes(n)
                g.box('slab',p,(1.335,.52,.65),ax)
                g.box('dark',p+n*.326,(1.211,.317,.041),ax)
                g.box('lip',p+UP*.27,(1.34,.08,.78),ax)
                for z in (-.083,.028,.13):
                    g.box('beam',p+n*.36+UP*z,(1.226,.026,.071),ax)

    def badge(self,g,p,n,scale,letters=True):
        """Emblema de 1995–2005, trazado en relieve según la lámina del club."""
        u=UP.cross(n)
        def v(x,y,d):
            return p+scale*(u*x+UP*y+n*d)
        if 'escudo azul' not in self.mats:
            for key,tone in (('azul','007CC2'),('oro','F8C92F'),('rojo','D83229')):
                m=bpy.data.materials.new('Gols · Escudo de 1995 · '+key)
                m.use_nodes=True
                m.diffuse_color=col=_rgb(tone)
                bs=m.node_tree.nodes.get('Principled BSDF')
                bs.inputs['Base Color'].default_value=col
                bs.inputs['Roughness'].default_value=.53
                self.mats['escudo '+key]=m
        radius=.663
        for mat,r,ofs in (('escudo rojo',1,.045),('white',radius,.055)):
            g.rod(mat,p,p+n*(ofs*scale),r*scale,80)
        sl=(u+UP).normalized()
        cross=n.cross(sl)
        # Corte normalizado perpendicular a las franjas en la referencia.
        # Con radio interior 1, cada franja ocupa 0,42 y cada blanco 0,18.
        for off in (-.6,0,.6):
            for j in range(16):
                y0=radius*(off-.21+.42*j/16)
                y1=radius*(off-.21+.42*(j+1)/16)
                a,b=(sqrt(radius**2-y*y) for y in (y0,y1))
                ring=[p+scale*(sl*x+cross*y+n*.054) for x,y in ((-a,y0),(a,y0),(b,y1),(-b,y1))]
                g.prism('escudo azul',ring,[v+n*.006*scale for v in ring])
        for side in (-1,1):
            g.rod('escudo oro',v(side*.834,0,.044),v(side*.834,0,.058),.041*scale,16)
        if letters:
            for text,sgn,arc in (('RCD ESPANYOL',1,1.29),('DE BARCELONA',-1,1.30)):
                for a,c in zip(_range(-arc,arc,len(text)-1),text):
                    if c==' ': continue
                    label=_caption(self.col,self.mats['escudo oro'],c,
                        v(.830*sin(a),sgn*.830*cos(a),.047),n,.154*scale,.178*scale)
                    label.rotation_euler=Matrix((u*cos(a)-UP*sgn*sin(a),u*sgn*sin(a)+UP*cos(a),n)).transposed().to_euler()
                    label.data.offset=.019
                    self.labels.append(label)
        # Cuatro lóbulos abiertos, casquete rojo, cinco florones y orbe central.
        # La silueta se ensancha por encima de la base de la corona.
        for i in range(4):
            centre=(i-1.5)*.197
            outer=abs(centre)>.2
            apex=1.422 if outer else 1.487
            bend=.113 if outer else .048
            sg=-1 if centre<0 else 1
            def lobe(t,h):
                half=.103+.086*sin(t*pi*.84)
                return centre+sg*bend*t+h*half,1.06+t*(apex-1.06)
            for j in range(10):
                t0,t1=.783*j/10,.783*(j+1)/10
                corners=[lobe(t,h) for t,h in ((t0,-1),(t0,1),(t1,1),(t1,-1))]
                g.prism('escudo rojo',[v(x,y,.02) for x,y in corners],
                        [v(x,y,.042) for x,y in corners])
            pts=[v(*lobe(t,-1),.063) for t in _range(0,1,9)]
            x0,y0=lobe(1,-1)
            x1,y1=lobe(1,1)
            pts.extend(v((x0+x1)/2-(x1-x0)*.5*cos(a),y0+.107*sin(a),.063)
                       for a in _range(0,pi,14)[1:-1])
            pts.extend(v(*lobe(t,1),.063) for t in _range(1,0,9))
            # Moldura continua: no dejar costuras entre los tramos del arco.
            ring=[]
            faces=[]
            for k,pt in enumerate(pts):
                tangent=(pts[min(k+1,len(pts)-1)]-pts[max(0,k-1)]).normalized()
                across=n.cross(tangent)
                for h in range(10):
                    theta=h*pi/5
                    ring.append(pt+.053*scale*(across*cos(theta)+n*sin(theta)))
                    if k:
                        a,b=(k-1)*10+h,(k-1)*10+(h+1)%10
                        faces.append((a,b,b+10,a+10))
            g.smooth_ids.extend(range(len(g.f),len(g.f)+len(faces)))
            g.part('escudo oro',ring,faces)
        for i in range(-2,3):
            y=1.034+.033*(2-abs(i))
            g.rod('escudo oro',v(i*.197,y,.02),v(i*.197,y,.119),.091*scale,18)
        g.rod('escudo oro',v(0,1.644,.031),v(0,1.644,.1),.087*scale,16)
        g.box('escudo oro',v(0,1.762,.05),(.04*scale,.215*scale,.042*scale),_axes(n))
        g.box('escudo oro',v(0,1.822,.05),(.134*scale,.038*scale,.041*scale),_axes(n))

    def scoreboard(self):
        g=self.parts['Marcador · tablero y cabina']
        d=self.d(34)
        base=self.z(33)
        x=self.p(0,d,0).x-.19
        norm=-X_AXIS
        right=-Y_AXIS
        # Concrete platform recessed into the upper bank.
        for q1,q2 in zip(_range(-10.5,4.5,15), _range(-10.5,4.5,15)[1:]):
            self.patch(g,'slab',q1,q2,d,self.depth-.19,base,base,.44)
        for q in (-10.5,4.5):
            self.patch(g,'slab',q-.075,q+.075,d,self.depth,base+.16,self.top+.11,(base-.19,base-.19))
        # Dark panel, with louvres and an unlit screen for the quiet daytime view.
        w,h=11.4,5.75
        z=base+1.12+h/2
        front=V((x,.58,z))
        axes=_axes(norm)
        g.box('back',front-norm*.48,(w+.24,h+.26,.93),axes)
        g.box('dark',front,(w,h,.06),axes)
        # Visualizador de lámparas apagado: 98 módulos cuadrados reemplazables,
        # cada uno con una matriz 8 × 8 y viseras que recortan el sol de tarde.
        board=self.parts['Marcador · módulos y lámparas']
        dx,dy=w/14,h/7
        for row in range(7):
            for col in range(14):
                loc=front+UP*((row-3)*dy)+right*((col-6.5)*dx)
                board.box('back',loc+norm*.046,(dx-.015,dy-.015,.038),axes)
                board.box('dark',loc+norm*.07,(dx-.054,dy-.052,.015),axes)
                for sy in range(8):
                    line=loc+UP*((sy-3.5)*(dy-.055)/8)
                    board.box('back',line+UP*.043+norm*.103,(dx-.048,.009,.061),axes)
                    for sx in range(8):
                        bulb=line+right*((sx-3.5)*(dx-.060)/8)
                        board.rod('amber',bulb+norm*.076,bulb+norm*.094,.031,6,.024)
                for sign in (-1,1):
                    bolt=loc+right*sign*(dx*.5-.026)+UP*(dy*.5-.034)
                    board.rod('beam',bolt+norm*.057,bolt+norm*.082,.012,6)
        for sign in (-1,1):
            g.box('beam',front+right*sign*(w*.5+.041)+norm*.041,(.082,h+.18,.135),axes)
            g.box('beam',front+UP*sign*(h*.5+.044)+norm*.048,(w+.22,.092,.163),axes)
        for j in range(9):
            p=front+right*((j/8-.5)*w)-norm*.54
            leg=p-UP*(h/2+1.12)
            g.box('beam',p-UP*(h/2+.64),(.16,1.46,.2),axes)
            g.box('steel',leg+UP*.03,(.34,.065,.42),axes)
            for a in (-1,1):
                for b in (-1,1):
                    nut=leg+right*(a*.137)+norm*(b*.165)
                    g.rod('beam',nut,nut+UP*.092,.021,6)
            g.box('beam',p-norm*.56,(.09,h+.24,.18),axes)
        # Buckler header visible on photographs from June 1997.
        head=front+UP*(h*.5+.85)
        g.box('indigo',head-norm*.3,(w+.24,1.63,.68),axes)
        for t in (-.79,.79):
            g.box('white',head+UP*t+norm*.064,(w+.25,.064,.09),axes)
        g.sign(14,head+norm*.048,(w+.12,1.53,.043),axes,'indigo')
        cabin=V((x+.30,-8.93,base+3.98))
        g.box('wall',cabin-norm*2.1,(6.46,7.96,4.2),axes)
        g.box('lip',cabin-norm*2.1+UP*4.03,(6.96,.24,4.95),axes)
        g.box('glass',cabin+UP*2.54+norm*.03,(5.66,1.56,.08),axes)
        for u in _range(-2.83,2.83,5):
            g.box('beam',cabin+UP*2.54+right*u+norm*.11,(.074,1.68,.12),axes)
            for sign in (-1,1):
                g.box('seal',cabin+UP*2.54+right*(u+sign*.046)+norm*.077,(.018,1.56,.045),axes)
        g.box('lip',cabin+UP*1.665+norm*.11,(5.94,.091,.378),axes)
        for k in range(4):
            a=cabin+UP*(3.738-.095*k)+norm*.114
            g.box('stain',a,(6.55,.036,.16),axes)
        # Canalón, abrazaderas y bajante exterior del cuarto de señales.
        plumb=cabin+right*3.30-norm*3.69
        g.rod('steel',plumb-UP*3.93,plumb+UP*4.05,.069,10)
        for dh in (-3.36,-.18,2.96):
            g.rod('beam',plumb+UP*dh,plumb+UP*(dh+.056),.081,10)
        g.girder('steel',plumb+UP*3.94,plumb+UP*3.94-right*6.61,.14,.14)
        for zc in (1.72,3.34):
            g.box('beam',cabin+UP*zc+norm*.1,(5.83,.09,.22),axes)
        self.badge(g,cabin+norm*.017-UP*.61,norm,1.133)
        # The aerial shows the roof of the operator room and its service stair.
        for k in range(16):
            g.box('beam',cabin-norm*4.52+UP*(-3.75+k*.51),(.68,.044,.074),axes)
        for t in (-.34,.34):
            g.box('steel',cabin-norm*4.52+right*t,(.05,8.62,.064),axes)
        g.box('slab',cabin-norm*4.33-UP*3.77,(6.7,.28,1.04),axes)
        for u in (-6.5,-3.5,-.5,2.5,5.5):
            pole=cabin+UP*4.2-norm*2.4+right*u
            g.rod('paint',pole-UP*8.18,pole+UP*6.1,.054,8,.037)
            g.rod('steel',pole+UP*6.1,pole+UP*6.18,.052,8)
            g.rod('paint',pole-X_AXIS*.068-UP*6.3,pole-X_AXIS*.068+UP*5.94,.007,4)
            g.rod('beam',pole-UP*8.18,pole-UP*7.65,.12,8)
            if abs(u)>3.0:
                g.rod('steel',pole-UP*4.2,pole-UP*4.2-right*u,.041,6)
        for a,b in [(-37,-11),(5,37)]:
            for q in _range(a,b,13):
                p=self.p(q,self.depth-.13,self.top+1.31)
                g.rod('beam',p-UP,p+UP*.55,.032)
            for q0,q1 in zip(_range(a,b,4),_range(a,b,4)[1:]):
                p0=self.p(q0,self.depth-.13,self.top+1.31)
                p1=self.p(q1,self.depth-.13,self.top+1.31)
                g.rod('beam',p0-UP,p0+UP*1.03,.045)
                g.girder('beam',p0-UP*.45,p1-UP*.45,.09,.08)
                g.girder('beam',p0+UP*.42,p1+UP*.42,.09,.08)
        for k,q in enumerate((-22,-16,15,21)):
            p=self.p(q,self.depth-.12,self.top+1.43)
            t=self.p(q+1,self.depth,0)-self.p(q-1,self.depth,0)
            n=-t.normalized().cross(UP)
            for j in (-3.65,0,3.65):
                r=p+_axes(n)[0]*j-n*.11
                g.rod('beam',r-UP*1.46,r+UP*.56,.042,6)
            g.sign((15,16,14,17)[k],p,(8.3,1.11,.14),_axes(n))

    def towers(self):
        for side in (-1,1):
            name='Torre · '+('lateral' if side>0 else 'tribuna')
            g=self.parts[name+' · cercha']
            lamps=self.parts[name+' · proyectores']
            x,y=(72.1,50.8) if self.south else (66.75,49.15)
            origin=V((self.s*x,side*y,0))
            forward=(-origin).normalized()
            tangent=UP.cross(forward)
            z0=25.15 if self.south else 25.65
            n=17
            half=.73
            def pt(i,j,z):
                radius=half*(1.12-.12*z/z0)
                return origin+UP*z+radius*(i*tangent+j*forward)
            square=[(-1,-1),(1,-1),(1,1),(-1,1)]
            for i,j in square:
                g.rod('steel',pt(i,j,0),pt(i,j,z0),.092,8,.073)
                g.box('slab',pt(i,j,.45),(.57,.57,.93))
                g.box('beam',pt(i,j,.92),(.41,.41,.11))
            for level in range(n):
                z=z0*level/n
                top=z0*(level+1)/n
                for idx,(i,j) in enumerate(square):
                    k,l=square[(idx+1)%4]
                    g.rod('steel',pt(i,j,z),pt(k,l,z),.042,6)
                    g.rod('steel',pt(i,j,z),pt(k,l,top),.038,6)
                    if level%4==0:
                        g.rod('steel',pt(k,l,z),pt(i,j,top),.027,6)
            # Dos pequeños proyectores auxiliares fijados a la celosía.
            for side_lamp in (-1,1):
                elbow=pt(side_lamp,1,z0*.735)
                end=elbow+tangent*(.56*side_lamp)
                g.rod('steel',elbow,end,.037)
                aim=(forward-UP*.73+tangent*side_lamp*.19).normalized()
                lamps.rod('beam',end-aim*.13,end+aim*.21,.084,10,.183)
                lamps.rod('lamp',end+aim*.21,end+aim*.238,.164,10)
            # Vertical inspection ladder and safety cradle.
            for t in (-.23,.23):
                p=origin+t*tangent-forward*.79
                g.rod('beam',p,p+UP*z0,.035)
            for zv in _range(.3,z0,78):
                p=origin+UP*zv-forward*.79
                g.rod('beam',p-tangent*.245,p+tangent*.245,.017,5)
            for zv in _range(3,z0-.35,14):
                pts=[origin+UP*zv-forward*(.82+.51*sin(t))+tangent*(.49*cos(t)) for t in _range(0,pi,8)]
                _line(pts,g,'steel',.017,5)
            axis=(tangent,UP,forward)
            p=origin+UP*z0
            g.box('beam',p-UP*.04,(6.14,.16,2.07),axis)
            for s in (-1,1):
                g.rod('steel',p-UP*1.68,p+tangent*s*2.78,.082)
                g.rod('steel',p-UP*1.68,p+tangent*s*1.67,.067)
            for h in (0.,1.03,2.08,3.12,4.10):
                g.box('steel',p+UP*h,(6.15,.075,.92),axis)
            for t in _range(-3,3,6):
                for u in (-.45,.45):
                    g.box('steel',p+UP*2.04+tangent*t+forward*u,(.065,4.17,.065),axis)
            for t in _range(-3,3,8):
                g.rod('steel',p+t*tangent-forward*.97,p+t*tangent-forward*.97+UP*1.08,.024)
            for z in (.51,1.08):
                g.rod('steel',p-tangent*3-forward*.97+UP*z,p+tangent*3-forward*.97+UP*z,.02)
            # Three banks of six individual HPI-style fittings plus top row.
            for row in range(4):
                for i in range(6):
                    if row==3 and i in (0,5):
                        continue
                    loc=p+tangent*(i-2.5)+UP*(.57+row*1.015)
                    direction=(forward-UP*(.58-.09*row)+tangent*(i-2.5)*.087).normalized()
                    lamps.rod('beam',loc-direction*.31,loc+direction*.31,.18,14,.393)
                    lamps.rod('steel',loc+direction*.30,loc+direction*.36,.405,14)
                    # Aro de retención, reflector escalonado y lente central.
                    for k,(depth,r,mat) in enumerate(((.361,.354,'alum'),(.367,.289,'lamp'),(.373,.196,'alum'),(.381,.106,'bulb'))):
                        lamps.rod(mat,loc+direction*(depth-.009),loc+direction*depth,r,16,r*.95)
                    for sign in (-1,1):
                        pivot=loc+tangent*sign*.298
                        lamps.rod('steel',pivot,pivot-UP*.492,.023,6)
                        lamps.rod('beam',pivot-tangent*.044,pivot+tangent*.044,.042,7)
                    lamps.rod('beam',loc-tangent*.316-UP*.491,loc+tangent*.316-UP*.491,.032,6)
                    lamps.box('back',loc-direction*.33,(.34,.28,.19),axis)

    def build(self):
        self.tiers()
        self.tunnels()
        self.structure()
        if self.south:
            self.scoreboard()
        else:
            self.north_panels()
        self.towers()
        for name,batch in self.parts.items():
            batch.finish(self.name+' · '+name,self.col,self.mats)


def build():
    """Generate both ends and the four corner masts, with no scene reset."""
    parent=bpy.data.collections.new('Fondos · Sarrià')
    bpy.context.scene.collection.children.link(parent)
    mats=_palette()
    ends=[_End(s,parent,mats) for s in (-1,1)]
    for end in ends:
        end.build()
    bpy.context.view_layer.update()
    for end in ends:
        for label in end.labels:
            lo,hi=V(label.bound_box[0]),V(label.bound_box[6])
            w,h=label['zona_rotulo']
            sx,sy=w/max(abs(hi.x-lo.x),.01),h/max(abs(hi.y-lo.y),.01)
            label.scale=(min(sx,1.38*sy),min(sy,1.65*sx),1)
            del label['zona_rotulo']
    return parent
