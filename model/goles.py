"""Graderíos de pie, marcador y torres de Sarrià hacia 1997. Metros, z=0 en el césped.

Fuentes de forma y proporciones (las fotografías no forman parte de la escena):
* ICGC, ortofoto del 01-06-1994. Fondo de General Mitre más corto que el Sur.
* Cruces, «Estadios sede» (1981), págs. 184–185. Sectores, accesos y reforma.
* Archivo gráfico https://espanaestadios.com/2018/12/10/barcelona-estadi-de-sarria/
  Vistas espanyol040624a, 110724c, 210615e, 170118d y 170118e.
* RTVE, https://img.rtve.es/imagenes/ultimo-partido-oficial-estadio-sarria/1594235427561.jpg

El número de filas, las curvas de enlace, alturas, ubicación de las torres y
circulaciones interiores son aproximaciones. Los rótulos son interpretaciones
tipográficas de anuncios visibles en las fotografías, sin texturas de archivo.
"""
from collections import defaultdict
from math import cos, sin, pi, sqrt, ceil
import bpy
from mathutils import Matrix, Vector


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

    return {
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
        'glass': mk('Cristal de cabina', '293F4A', .18, .48),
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
        self.passes = {15: 1.18, 27: 1.35, 36: .98} if self.south else {12: .92, 27: .86}
        self.width = (self.depth - sum(self.passes.values())) / self.n
        self.rise = .276 if self.south else .248
        self.portals = ([(9, 16, c) for c in (-29, -11.5, 11.5, 29)] +
                        [(23, 30, c) for c in (-30, -19.5, -9, 9, 19.5, 30)]) if self.south else [
                            (11, 19, c) for c in (-30, -20, -10, 0, 10, 20, 30)]
        self.a = [-34.6, -24.1, -14.4, 14.4, 24.1, 34.6] if self.south else [
            -34.3, -24.6, -14.9, -4.9, 4.9, 14.9, 24.6, 34.3]
        self.steps = [self.d(i) for i in range(self.n+1)]
        self.breaks = {*_range(-37.5, 37.5, 50)}
        for _,_,q in self.portals:
            self.breaks.update((q-.83,q+.83))
        for q in self.a:
            self.breaks.update((q-.44,q+.44))
        self.breaks = sorted(self.breaks)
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
        y3 = (54.5 if q<0 else 53.0) if self.south else (51.65 if q<0 else 50.8)
        y1 = 31.3 if self.south else 24.7
        x2 = 80 if self.south else 70.7
        xb = (u**3+3*u*u*t)*self.back+3*u*t*t*x2+t**3*54.8
        yb = (3*u*u*t*y1+(3*u*t*t+t**3)*y3) * (-1 if q<0 else 1)
        return V((self.s*(x0+(xb-x0)*f), q+(yb-q)*f, z))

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
        pts=[self.p(q,d,z) for q in _range(a,b,n)]
        for p in pts:
            g.rod(mat,p,p+UP*height,.033)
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
                if any(lo<=i<hi and abs(q-center)<.83 for lo,hi,center in self.portals):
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
                if not path and b-a>.12:
                    self.patch(details,'lip',a,b,d0-.009,d0+.047,z+.002,z+.002,.032)
                    self.patch(details,'stain',a,b,d0-.003,d0+.009,z-.032,z-.032,.025)
            if self.south and -10.5<q<4.5:
                self.patch(steps,'slab',a,b,self.depth-.32,self.depth,self.top+.03,self.top+.03,self.top-self.z(33)+.17)
            self.patch(steps, 'slab',a,b,self.depth-.2,self.depth-.001,self.top+.49,self.top+.49,.56)
            self.patch(steps, 'lip',a,b,self.depth-.245,self.depth+.05,self.top+.53,self.top+.53,.07)
        # Radial tubular handrails interrupt the banks but leave the aisles open.
        for q in self.a:
            for idx in range(0,self.n,5):
                end=min(idx+4,self.n-1)
                if end<=idx:
                    continue
                left=q+.46
                a=self.p(left,self.d(idx)+.13,self.z(idx))
                b=self.p(left,self.d(end)+.13,self.z(end))
                rail=self.parts['Pasamanos de escalera']
                rail.bent_rail('paint',a,b)
        self.rail(-37.5,37.5,.07,.65,1.02,2,spacing=2.)
        self.rail(-37.5,37.5,self.depth-.1,self.top+.49,.66,2,'beam',2.6)
        for i in self.passes:
            stops=sorted([(-37.5,-37.5),(37.5,37.5)]+[(x-.56,x+.56) for x in self.a]+
                         [(q-.88,q+.88) for lo,hi,q in self.portals if lo<=i<hi]+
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
        g=self.parts['Vomitorios · bocas y pasos']
        rail=self.parts['Barandillas y quitamiedos']
        for lo,hi,q in self.portals:
            a,b=q-.83,q+.83
            d0,d1=self.d(lo),self.d(hi)
            z0=self.z(lo-1)
            # A return wall screens the dog-leg descent under the bank.
            t=min(self.depth-.69,d1+2.3)
            self.patch(g,'slab',a-.08,b+.08,t,t+.18,self.z(hi)+.1,self.z(hi)+.1,(0,0))
            self.patch(g,'stain',a,b,t-.04,t,self.z(hi)-.08,self.z(hi)-.08,(0,0))
            # Exits descend away from pitch towards an undercroft.
            dest=self.top*.5-.13 if lo>20 else .02
            steps=ceil((z0-dest)/.176)
            dd=min(.30,(t-d0-.62)/steps)
            for j in range(steps):
                z=z0-(z0-dest)*j/steps
                self.patch(g,'slab',a,b,d0+j*dd,d0+(j+1)*dd,z,z,.31)
            self.patch(g,'slab',a,b,d0+steps*dd,t,dest,dest,.22)
            for side in (a,b):
                self.patch(g,'slab',side-.074,side+.074,d0,d1,self.z(lo)+.06,self.z(hi)+.13,(z0-.4,0))
                p=self.p(side,d0,z0)
                r=self.p(side,d1,self.z(hi))
                rail.rod('paint',p,p+UP*1.03,.034)
                rail.rod('paint',r,r+UP*1.03,.034)
                for h in (.5,1.03):
                    rail.rod('paint',p+UP*h,r+UP*h,.032)
            h=self.z(hi)
            self.patch(g,'slab',a-.13,b+.13,d1-.3,d1+.07,h+.75,h+.75,1.2)
            self.rail(a,b,d1,h+.74,.41,1,'paint')
            p=self.p(q,d1-.38,h+.21)
            right=(self.p(b,d1,0)-self.p(a,d1,0)).normalized()*(-self.s)
            normal=right.cross(UP)
            if not self.south:
                g.box('white',p,(2.67,.93,.09),_axes(normal))
                self.text('DANI','red',p+normal*.05,normal,1.8,.53,True)

    def structure(self):
        g=self.parts['Pórticos y vigas']
        h=self.parts['Fachada y accesos']
        sign=self.s
        # Rib lines avoid the voids for terrace exits.
        spans = ([-37.5,-33,-27,-23,-16,-13.1,-6.2,0,6.2,13.1,16,23,27,33,37.5]
                 if self.south else [-37.5,-33,-27,-23,-17,-13,-7,-3,3,7,13,17,23,27,33,37.5])
        for q in spans:
            p=lambda t,z : self.p(q,self.depth*t,z)
            g.girder('slab',p(.025,.06),p(1,self.top-.65),.39,.64)
            for t in (.56,.938):
                z=self.top*t-.36
                pt=p(t,0)
                g.box('slab',pt+UP*(z/2-.08),(.49,.54,z+.16))
                g.box('slab',pt+UP*.18,(.69,.75,.43))
                g.box('stain',pt+UP*.06,(.74,.78,.12))
            g.girder('slab',p(.53,self.top*.5-.44),p(.98,self.top*.5-.44),.32,.44)
        for i,(a,b) in enumerate(zip(spans,spans[1:])):
            for frac,z in ((.936,self.top-.90),(.56,self.top*.53-.53),(.94,self.top*.5-.4)):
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
            access=not self.south and i in (2,6,11)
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
                self.text({2:'15',6:'17',11:'19'}[i],'white',mid+UP*3.55+outside*.21,outside,.88,.56)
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

    def north_panels(self):
        g=self.parts['Bastidores de publicidad']
        # The large elevated strip over General Mitre is absent on Gol Sud.
        names=[('Coca-Cola','red','white'),('RCD ESPANYOL','blue','white'),
               ('CAIXA DE SABADELL','white','blue'),('VIATGES','indigo','white'),
               ('CAVA','white','red'),('CAFÈ SAULA','red','white'),
               ('IBERIA','white','red'),('Casademont','indigo','white'),
               ('PUMA','back','white'),('MoviStar','green','white'),
               ('SANTA LUCÍA','yellow','red'),('Ferrex','white','red'),
               ('CEVASA','white','blue'),('DANI','white','red')]
        pnts=_range(-36.7,36.7,len(names))
        for i,(a,b) in enumerate(zip(pnts,pnts[1:])):
            pa=self.p(a,self.depth-.11,self.top+3.05)
            pb=self.p(b,self.depth-.11,self.top+3.05)
            mid=(pa+pb)*.5
            w=(pb-pa).length
            normal=(pb-pa).normalized().cross(UP)
            axes=_axes(normal)
            label,bg,ink=names[i]
            g.box(bg,mid,(w-.08,2.92,.16),axes)
            for dz in (-1.5,1.5):
                g.box('beam',mid+UP*dz,(w,.105,.24),axes)
            for t in (.01,.5):
                p=pa.lerp(pb,t)-normal*.13
                g.box('beam',p-UP*1.35,(.11,5.9,.14),axes)
                g.rod('beam',p-UP*3-normal*.82,p+UP*1.42,.043)
            # Painted graphics vary in weight, line count and placement.
            if i==5:
                self.text('CAFÈ',ink,mid+normal*.092+UP*.67,normal,w*.43,.68)
                self.text('Saula',ink,mid+normal*.092-UP*.36,normal,w*.77,1.3,True)
            elif i==4:
                self.text('CAVA',ink,mid+normal*.092,normal,w*.68,1.20)
            elif i==12:
                self.text(label,ink,mid+normal*.092+UP*.32,normal,w*.76,.84)
                for j in (-.42,-.73):
                    g.box('blue',mid+normal*.10+UP*j,(w*.58,.074,.018),axes)
            else:
                self.text(label,ink,mid+normal*.092,normal,w*.83,
                          1.5 if len(label)<9 else .91,i in (0,6,7,9,13))
            if i in (0,8,13):
                self.labels[-1].data.offset=.009
            if i in (2,4,6,10,12):
                for dz in (-1.24,1.24):
                    g.box(ink,mid+normal*.082+UP*dz,(w-.26,.075,.018),axes)
            # Slender empty flagpoles over the northern billboards.
            if i in (1,3,5,6,7,8,9,11,13):
                foot=pa-normal*.24-UP*2.6
                g.rod('steel',foot,foot+UP*8.48,.056,7,.038)
                g.rod('paint',foot+UP*8.48,foot+UP*8.58,.066,7)
        # Painted walkway band along the top bank, beneath the sign gantry.
        for a,b in zip(pnts,pnts[1:]):
            pa=self.p(a,self.depth-.24,self.top+.66)
            pb=self.p(b,self.depth-.24,self.top+.66)
            g.girder('wall',pa,pb,.22,.81)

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
        for i in range(38):
            g.box('back',front+UP*(-h/2+.08+(h-.16)*i/37)+norm*.048,(w-.08,.025,.055),axes)
        for j in range(11):
            g.box('beam',front+right*((j/10-.5)*w)+norm*.035,(.025,h,.03),axes)
        for j in range(9):
            p=front+right*((j/8-.5)*w)-norm*.54
            g.box('beam',p-UP*(h/2+.64),(.16,1.46,.2),axes)
            g.box('beam',p-norm*.56,(.09,h+.24,.18),axes)
        # Buckler header visible on photographs from June 1997.
        head=front+UP*(h*.5+.85)
        g.box('indigo',head-norm*.3,(w+.24,1.63,.68),axes)
        for t in (-.79,.79):
            g.box('white',head+UP*t+norm*.064,(w+.25,.064,.09),axes)
        self.text('Buckler','white',head+norm*.062+right*.24,norm,8.7,1.26,True)
        cabin=V((x+.30,-8.93,base+3.98))
        g.box('wall',cabin-norm*2.1,(6.46,7.96,4.2),axes)
        g.box('lip',cabin-norm*2.1+UP*4.03,(6.96,.24,4.95),axes)
        g.box('glass',cabin+UP*2.54+norm*.03,(5.66,1.56,.08),axes)
        for u in _range(-2.83,2.83,5):
            g.box('beam',cabin+UP*2.54+right*u+norm*.11,(.074,1.68,.12),axes)
        for zc in (1.72,3.34):
            g.box('beam',cabin+UP*zc+norm*.1,(5.83,.09,.22),axes)
        # Simple round striped badge on the recording booth.
        p=cabin+norm*.01-UP*.55
        for m,r,ofs in (('gold',1.04,.034),('red',.96,.065),('white',.73,.095)):
            g.rod(m,p,p+norm*ofs,r,40)
        for t in (-.47,0,.47):
            hy=sqrt(.69**2-t*t)
            sl=(right+UP).normalized()
            perp=norm.cross(sl)
            g.box('blue',p+norm*.105+perp*t,(2*hy,.21,.024),(sl,perp,norm))
        # Radio booth crown above the round badge, in the scale of the reference.
        for t in (-.54,0,.54):
            loop=[]
            for j in range(13):
                ang=pi*j/12
                loop.append(p+norm*.08+right*(t+.36*cos(ang))+UP*(1.16+.45*sin(ang)-abs(t)*.27))
            _line(loop,g,'gold',.053)
        g.box('red',p+norm*.07+UP*1.025,(1.3,.15,.12),axes)
        g.box('gold',p+norm*.14+UP*1.10,(1.46,.07,.08),axes)
        g.box('gold',p+norm*.08+UP*1.75,(.065,.35,.08),axes)
        g.box('gold',p+norm*.08+UP*1.78,(.19,.062,.08),axes)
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
            g.box('white' if k in (0,3) else 'indigo',p,(8.3,1.11,.14),_axes(n))
            self.text(('OPEL','Auto-Reprís','Buckler','DANI')[k],('back','white','white','red')[k],
                      p+n*.083,n,6.5,.76,True)

    def towers(self):
        for side in (-1,1):
            name='Torre · '+('lateral' if side>0 else 'tribuna')
            g=self.parts[name+' · cercha']
            lamps=self.parts[name+' · proyectores']
            x,y=(72.1,50.8) if self.south else (65.25,48.)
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
                    lamps.rod('lamp',loc+direction*.36,loc+direction*.375,.355,14)
                    lamps.rod('white',loc+direction*.374,loc+direction*.392,.115,10)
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
