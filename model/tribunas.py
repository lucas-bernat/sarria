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
  La primera acota los pasillos centrales entre bloques azules de Preferencia.
  La vista próxima de la tribuna opuesta sitúa el rótulo ESPETEC en las bocas
  altas. Las imágenes espanyol170118d.jpg y espanyol170118e.jpg permiten
  identificar DANI en las bocas bajas. No se conoce el inventario de placas.
- Imagen de la tribuna principal vacía, archivo de Estadios de España,
  filas blancas y azules continuas, palcos y pasamanos de las zonas de pie.
- La carcasa, los números de asiento y las señales a pie de calle se modelan
  por analogía con la época. Los rótulos finales se convierten en mallas y
  el .blend no requiere fuentes instaladas.
- Fachada de acceso de Tribuna, fotografía histórica de la colección del
  proyecto. Se conserva la grafía R.C.D. ESPAÑOL de la imagen. No se ha
  podido confirmar que se mantuviera tras el cambio de nombre de 1995.
  La reja es un calado en esmalte marfil. El emblema de 1995–2005 se ha
  utilizado para dar proporción a las tres franjas interiores.

Hipótesis: los espesores, alturas, pórticos y trazado de vomitorios se han
ajustado por proporción. La modulación de los asientos y los rótulos evoca las
fotografías, no constituye inventario exacto de localidades o patrocinadores.
"""
from math import ceil, cos, sin, atan2, pi, hypot
from pathlib import Path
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
_CHAIRS = {}
_LETTERS = {}
_FONTS = {}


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


def _finish(mat, variation, depth, frequency):
    """Physical microtexture. Each linked seat receives world-space UV bleaching."""
    nt=mat.node_tree
    bs=nt.nodes['Principled BSDF']
    def node(kind, x, y):
        obj=nt.nodes.new('ShaderNode'+kind)
        obj.location=(x,y)
        return obj
    link=nt.links.new
    pos=node('NewGeometry',-1280,175).outputs['Position']
    dye=node('TexNoise',-1040,275)
    dye.inputs['Scale'].default_value=frequency
    dye.inputs['Detail'].default_value=5
    dye.inputs['Roughness'].default_value=.74
    link(pos,dye.inputs['Vector'])
    patina=node('ValToRGB',-750,275)
    link(dye.outputs[0],patina.inputs[0])
    c=mat.diffuse_color
    for el,p,f in zip(patina.color_ramp.elements,(.218,.779),(1-variation,1+variation*.57)):
        el.position=p
        el.color=tuple(v*f for v in c[:3])+(1.,)
    link(patina.outputs[0],bs.inputs['Base Color'])
    fine=node('TexNoise',-1000,-160)
    fine.inputs['Scale'].default_value=295 if depth<.0005 else 96
    fine.inputs['Detail'].default_value=3.5
    link(pos,fine.inputs['Vector'])
    bump=node('Bump',-375,-195)
    bump.inputs['Distance'].default_value=depth
    bump.inputs['Strength'].default_value=.47
    link(fine.outputs[0],bump.inputs['Height'])
    link(bump.outputs['Normal'],bs.inputs['Normal'])
    gloss=node('Math',-420,205)
    gloss.operation='MULTIPLY_ADD'
    gloss.inputs[1].default_value=.42
    gloss.inputs[2].default_value=bs.inputs['Roughness'].default_value-.195
    link(dye.outputs[0],gloss.inputs[0])
    link(gloss.outputs[0],bs.inputs['Roughness'])


def _ink(source):
    """Share the artwork and packed images with the goal ends and pitch boards."""
    key=f'pintura-{source}-97.jpg'
    name='Carteles · '+source
    if name in _M:
        return name
    image=bpy.data.images.get(key)
    if image is None:
        root=Path(__file__).resolve().parents[1]
        path=root/'assets'/key
        if not path.is_file() and root.parent.name=='.worktrees':
            path=root.parents[1]/'assets'/key
        image=bpy.data.images.load(str(path),check_existing=True)
        image.pack()
        image.filepath='//assets/'+key
    mat=_surface(name,'EFEDE3',.62)
    nt=mat.node_tree
    tex=nt.nodes.new('ShaderNodeTexImage')
    tex.image=image
    tex.extension='EXTEND'
    tex.location=(-565,265)
    tex.label='Arte de la maqueta · 1997'
    nt.links.new(tex.outputs['Color'],nt.nodes['Principled BSDF'].inputs['Base Color'])
    return name


def _materials():
    _M.clear()
    _CHAIRS.clear()
    _LETTERS.clear()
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
                           ('Perico', ('345899','415F9C','385793','4468AA')),
                           ('Palco', ('3F3734','383033','463A3A','392C2D'))]:
        for n, tone in enumerate(shades):
            mat = _surface(prefix+str(n), tone, .405, .0)
            _finish(mat, .2 if prefix == 'Blanco' else .28, .00038, 4.3)
    for name, code, rough, metal in (
            ('Forja marfil','E8E4CF',.38,.23), ('Canto de letra','314960',.44,.47),
            ('Letras de fachada','F1EFD9',.31,.14), ('Pletina','747B79',.42,.54),
            ('Nervio de ventana','BBB590',.47,.29), ('Cristal azulado','446364',.165,.45),
            ('Tuerca','8B8F86',.42,.66), ('Arandela','515856',.52,.67),
            ('Esmalte','D3CFC2',.31,.09), ('Amarillo vial','DDB857',.67,.02),
            ('Acero pintado','394E61',.475,.29), ('Óxido de hierro','925036',.72,.16),
            ('Fieltro','28231F',.88,.03), ('Ribete','163058',.39,.1),
            ('Burdeos','6B3029',.43,.05), ('Chapa mate','92A1A9',.37,.55),
            ('Taladro','151E22',.71,.1), ('Porcelana','E1DCCF',.28,.10),
            ('Baldosa','8B847B',.66,.02), ('Carpintería','5D6F7C',.47,.58),
            ('Conducto','8A8D81',.52,.49), ('Latón','AE8751',.43,.62),
            ('Aislante','2C3131',.5,.09), ('Hoja de papel','DED2B6',.86,0),
            ('Ladrillo visto','93583B',.79,.0), ('Polvo','756F61',.91,.05)):
        _surface(name,code,rough,metal)
    for key in ('Pasamanos','Portón','Acero pintado','Hierro','Azul','Carpintería',
                'Esmalte','Chapa mate','Ladrillo visto','Baldosa','Conducto','Latón','Visera'):
        _finish(_M[key], .51 if key in ('Portón','Acero pintado','Baldosa','Ladrillo visto') else .32,
                .0019 if key in ('Ladrillo visto','Baldosa') else .00075, 3.)
    for key in ('Vidrio','Ventana','Cristal azulado'):
        shader=_M[key].node_tree.nodes['Principled BSDF']
        shader.inputs['Coat Weight'].default_value=.61
        shader.inputs['Coat Roughness'].default_value=.077
        # Variación con la altura del vidrio, veladuras finas en las aristas.
        nt=_M[key].node_tree
        geo=nt.nodes.new('ShaderNodeTexCoord'); geo.location=(-920,330)
        sep=nt.nodes.new('ShaderNodeSeparateXYZ');sep.location=(-715,335)
        ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.location=(-500,335)
        base=tuple(_M[key].diffuse_color)
        for e,mult in zip(ramp.color_ramp.elements,(.48,1.36)):
            e.color=tuple(mult*c for c in base[:3])+(1.,)
        nt.links.new(geo.outputs['Generated'],sep.inputs[0])
        nt.links.new(sep.outputs[2],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],shader.inputs['Base Color'])
        shader.inputs['Metallic'].default_value=.59
        shader.inputs['Roughness'].default_value=.127
    for key in ('Forja marfil','Letras de fachada','Nervio de ventana'):
        _finish(_M[key],.26,.0007,10.)
        _age(_M[key],.36)
    _M['Visera'].node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = .46
    _M['Visera'].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.48
    _surface('Lente','CDD4CA',.16,.24,glow=.17)
    _surface('Descarga','EBE8DA',.29,.24,glow=.71)
    _surface('Reflector','AFB7B6',.17,.78)
    _surface('Galería','DFE2CD',.27,glow=.45)
    _surface('Salida','E3F2D0',.29,glow=.52)


def _age(m, strength=1, enamel=True):
    """Chipped finish and dirt concentrated near the bottoms of the steel doors."""
    nt=m.node_tree
    link=nt.links.new
    bs=nt.nodes['Principled BSDF']
    def node(kind,x,y):
        n=nt.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        return n
    src=bs.inputs['Base Color'].links[0].from_socket
    xyz=node('NewGeometry',-1580,1020).outputs['Position']
    scale=node('VectorMath',-1360,1090)
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=(1.8,1.8,.82)
    link(xyz,scale.inputs[0])
    worn=node('TexNoise',-1130,1140)
    worn.inputs['Scale'].default_value=12.5
    worn.inputs['Detail'].default_value=6
    worn.inputs['Roughness'].default_value=.76
    link(scale.outputs[0],worn.inputs['Vector'])
    z=node('SeparateXYZ',-1130,765)
    link(xyz,z.inputs['Vector'])
    base=node('MapRange',-910,762)
    base.inputs[1].default_value=-.14
    base.inputs[2].default_value=.42
    base.inputs[3].default_value=.104 if enamel else .054
    base.inputs[4].default_value=0.
    link(z.outputs['Z'],base.inputs[0])
    add=node('Math',-682,1070)
    add.operation='ADD'
    link(worn.outputs['Fac'],add.inputs[0])
    link(base.outputs[0],add.inputs[1])
    chipped=node('ValToRGB',-464,1118)
    link(add.outputs[0],chipped.inputs[0])
    ramp=chipped.color_ramp
    for i,(value,color,alpha) in enumerate(((.50,'817866',0),(.635,'43382D',.12),(.666,'454137',.35),
            (.687,'834B2D' if enamel else '7E7464',.75),(.720,'A17853' if enamel else 'CFC09F',.91),
            (.765,'A6A6A4' if enamel else '817563',1.))):
        e=ramp.elements[i] if i<2 else ramp.elements.new(value)
        e.position=value
        e.color=(*_color(color)[:3],alpha*strength)
    mix=node('MixRGB',-163,828)
    link(chipped.outputs['Alpha'],mix.inputs[0])
    link(src,mix.inputs[1])
    link(chipped.outputs[0],mix.inputs[2])
    link(mix.outputs[0],bs.inputs[0])
    old=bs.inputs['Normal'].links[0].from_socket
    bump=node('Bump',-137,545)
    bump.invert=True
    bump.inputs['Strength'].default_value=.74
    bump.inputs['Distance'].default_value=.0018
    link(old,bump.inputs['Normal'])
    link(chipped.outputs['Alpha'],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])


def _font(style):
    """Use local type outlines. Only the final sign meshes go into the scene."""
    if style in _FONTS:
        return _FONTS[style]
    candidates={
        'rotulo': ('DIN Alternate Bold.ttf','Arial Bold.ttf'),
        'estrecha': ('DIN Condensed Bold.ttf','Arial Narrow Bold.ttf'),
        'cursiva': ('Arial Narrow Bold Italic.ttf','Arial Bold Italic.ttf'),
        'serif': ('Times New Roman Bold.ttf','Georgia Bold.ttf'),
        'anuncio': ('Arial Bold.ttf','Verdana Bold.ttf')}
    root=Path('/System/Library/Fonts/Supplemental')
    for font in candidates.get(style,candidates['anuncio']):
        if (root/font).is_file():
            _FONTS[style]=bpy.data.fonts.load(str(root/font),check_existing=True)
            return _FONTS[style]
    return None


def _finish_signs():
    # Baking the outlines also makes signs portable when opened on other systems.
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    cache={}
    for old,(w,h) in _LETTERS.items():
        c=old.data
        key=(c.body,c.font.name,c.materials[0].name)
        if key not in cache:
            mesh=bpy.data.meshes.new_from_object(old.evaluated_get(deps),depsgraph=deps)
            mesh.name='Letras · '+c.body
            if c.materials[0] == _M['Letras de fachada']:
                mesh.materials.append(_M['Canto de letra'])
                mesh.update()
                for face in mesh.polygons:
                    if face.normal.z<.36:
                        face.material_index=len(mesh.materials)-1
            if not mesh.vertices:
                continue
            lo=Vector(tuple(min(v.co[j] for v in mesh.vertices) for j in range(3)))
            hi=Vector(tuple(max(v.co[j] for v in mesh.vertices) for j in range(3)))
            for v in mesh.vertices:
                v.co-=(hi+lo)*.5
            cache[key]=mesh,hi-lo
        mesh,dims=cache[key]
        target=bpy.data.objects.new('Cartela · '+c.body,mesh)
        old.users_collection[0].objects.link(target)
        target.location=old.location
        target.rotation_euler=old.rotation_euler
        target.scale=(w/max(.01,dims.x),h/max(.01,dims.y),.85)
        bpy.data.objects.remove(old,do_unlink=True)
        bpy.data.curves.remove(c)
    _LETTERS.clear()
    for font in set(_FONTS.values()):
        if not font.users:
            bpy.data.fonts.remove(font)
    _FONTS.clear()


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
        self.smooth = set()
        self.prints = {}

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

    def print_panel(self, source, cell, a,b,d,z1,z2):
        """Apply one panel of the shared atlas to the curved front, preserving handedness."""
        if source=='goles':
            u,v=(cell%4)*1024+12,(cell//4)*512+6
            w,h,W,H=1000,500,4096,2560
        else:
            u,v=(cell%4)*1632+16,(cell//4)*288+16
            w,h,W,H=1600,256,6528,1728
        key=_ink(source)
        index=self.ids.setdefault(key,len(self.ids))
        n=max(1,ceil((b-a)/1.43))
        for i in range(n):
            start=len(self.v)
            lo,hi=i/n,(i+1)/n
            left,right=a+lo*(b-a),a+hi*(b-a)
            self.v.extend([self.pt(left,d,z1),self.pt(right,d,z1),
                           self.pt(right,d,z2),self.pt(left,d,z2)])
            if self.side<0:
                lo,hi=1-lo,1-hi
            uv=[((u+f*w)/W,1-(v+g*h)/H) for f,g in ((lo,1),(hi,1),(hi,0),(lo,0))]
            self.prints[len(self.f)]=uv if self.side>0 else uv[::-1]
            self.f.append((start,start+1,start+2,start+3))
            self.idx.append(index)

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
        if sides >= 7:
            self.smooth.update(range(len(self.f)-sides,len(self.f)))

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
        if self.smooth:
            mesh.polygons.foreach_set('use_smooth', [i in self.smooth for i in range(len(self.f))])
        if self.prints:
            uv=mesh.uv_layers.new(name='Cartelería 1997',do_init=False)
            for idx,coords in self.prints.items():
                for loop,point in zip(mesh.polygons[idx].loop_indices,coords):
                    uv.data[loop].uv=point
        mesh.update()
        obj = bpy.data.objects.new(name,mesh)
        self.group.objects.link(obj)
        if bevel:
            mod = obj.modifiers.new('Aristas matadas','BEVEL')
            mod.width = bevel
            mod.segments = 2
            mod.harden_normals = True
        self.clear()
        return obj

    def label(self, text, mat, x, d, z, w, h, exterior=False, style='anuncio', turn=0):
        curve = bpy.data.curves.new('Rotulación · '+text, type='FONT')
        curve.body, curve.align_x, curve.align_y = text,'CENTER','CENTER'
        curve.size, curve.space_character = 1, 1.02
        curve.resolution_u = 4
        curve.offset = 0
        curve.extrude=.001
        if mat=='Letras de fachada':
            curve.extrude=.102
            curve.bevel_depth=.004
            curve.bevel_resolution=1
            curve.resolution_u=8
        font=_font(style)
        if font:
            curve.font=font
        curve.materials.append(_M[mat])
        obj = bpy.data.objects.new('Cartela · '+text,curve)
        self.group.objects.link(obj)
        x,depth,z = self.pt(x,d,z)
        obj.location = (x,self.side*depth,z)
        angle = atan2(-2*self.side*self.bow*x, EDGE**2)
        obj.rotation_euler = (pi/2, 0, angle + (0 if (self.side>0)!=exterior else pi))
        obj.rotation_euler.z+=turn
        _LETTERS[obj]=(w,h)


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


def _shell(g, center, mat, low, number):
    """Polipropileno prensado. Las dos caras comparten el borde vuelto de la carcasa."""
    # Longitudinal section through the low pans and the separate high-back model.
    top=.548 if low else .751
    profile=[(-.226,.332),(-.231,.346),(-.228,.357),(-.217,.369),(-.188,.377),
             (-.145,.377),(-.072,.363),(.026,.351),(.081,.355),(.112,.365),(.138,.388),
             (.149,.421),(.156,.459),(.174,top-.045),(.178,top-.018),(.184,top-.006),
             (.191,top),(.201,top-.001),(.208,top-.008),(.210,top-.023),(.204,top-.053),
             (.179,.438),(.172,.388),(.151,.359),(.11,.335),(.052,.329),(-.020,.333),
             (-.127,.345),(-.185,.345),(-.202,.335),(-.210,.328),(-.219,.326)]
    widths=(-1.,-.985,-.93,-.82,-.61,-.32,0.,.32,.61,.82,.93,.985,1.)
    def contour(t):
        wing=abs(t)
        out=[]
        for y,h in reversed(profile):
            v=max(0.,min(1.,(h-.39)/(top-.39)))
            tip=max(0.,min(1.,(-y-.155)/.075))
            lip=max(0.,min(1.,(h-top+.069)/.065))
            bend=wing**2*.034+wing**8*.014
            height=h + bend*(1-v) - (.026*wing**2+.036*wing**8)*lip
            height-=.0065*wing**35
            depth=y+tip*(.051*wing**6)-(.043*wing**2+.011*wing**9)*v
            out.append((center+t*(.229-.012*v-.005*tip),depth,height))
        return out
    start=len(g.v)
    for t in widths:
        g.v.extend(contour(t))
    n=len(profile)
    last=start+(len(widths)-1)*n
    g.f.append(tuple(range(start+n-1,start-1,-1)))
    g.f.append(tuple(range(last,last+n)))
    g.smooth.update(range(len(g.f),len(g.f)+last-start))
    for i in range(start,last):
        j=i+1 if (i-start+1)%n else i+1-n
        g.f.append((i,j,j+n,i+n))
    g.idx.extend([g.ids.setdefault(mat,len(g.ids))]*(2+last-start))
    # The narrow ribs stiffen the moulding. Visible in the reverse views.
    for side in (-1,1):
        u=center+.13*side
        g.prism(mat,u-.005,u+.005,[(.102,.339),(.163,.327),(.194,top-.105),
                                  (.174,top-.076),(.153,.393)])
        g.rod('Arandela',(u,-.083,.362),(u,-.083,.378),.010,12)
        g.rod('Tuerca',(u,-.083,.377),(u,-.083,.379),.007,10)
        g.box('Arandela',u-.004,u+.004,-.084,-.082,.37895,.3793)
    g.rod('Taladro',(center,.043,.351),(center,.043,.356),.009,10)
    # Stamped metal tag on the rear. The seat numbers indicate modelling order.
    for side in (-1,1):
        g.rod('Tuerca',(center+side*.033,.201,top-.032),
                      (center+side*.033,.218,top-.032),.0033,6)
    g.box('Esmalte',center-.041,center+.041,.206,.215,top-.050,top-.014)
    for j,digit in enumerate(str(number).zfill(2)):
        u=center+(.5-j)*.018
        z=top-.032
        for k in ('abcdef','bc','abdeg','abcdg','bcfg','acdfg','acdefg','abc','abcdefg','abcdfg')[int(digit)]:
            if k in 'agd':
                dz={'a':.0108,'g':0.,'d':-.0108}[k]
                g.box('Tinta',u-.0058,u+.0058,.2148,.2157,z+dz-.00125,z+dz+.00125)
            else:
                dx=.005 if k in 'fe' else -.005
                dz=.0055 if k in 'bf' else -.0055
                g.box('Tinta',u+dx-.00125,u+dx+.00125,.2148,.2157,z+dz-.0055,z+dz+.0055)


def _seatline(g, rng, a,b,d,z, shade, low):
    """Linked half-rows keep the sculpted profile editable and inexpensive on disk."""
    n=int((b-a)/.497)
    if n<1:
        return 0
    pitch=(b-a)/n
    # Independent steel stems and two real anchors per seat, following the bow.
    for i in range(n):
        x=a+(i+.5)*pitch
        g.box('Arandela',x-.133,x+.133,d-.088,d+.104,z+.002,z+.016)
        g.box('Acero pintado',x-.049,x+.049,d-.012,d+.082,z+.014,z+.318)
        g.box('Hierro',x-.158,x+.158,d-.13,d+.12,z+.302,z+.343)
        for sign in (-1,1):
            v=x+sign*.093
            g.rod('Arandela',(v,d-.017,z+.014),(v,d-.017,z+.020),.024,7)
            g.rod('Tuerca',(v,d-.017,z+.018),(v,d-.017,z+.035),.015,6)
    for start in range(0,n,11):
        count=min(n-start,11)
        xc=a+(start+count*.5)*pitch
        # Reuse the mould, with a short sequence of different blues and whites.
        first=1+start if g.side>0 else n-start-count+1
        key=(shade,low,count,first)
        if key not in _CHAIRS:
            geo=Geo(g.group,1,0)
            for i in range(count):
                _shell(geo,(i-(count-1)/2)*.5,shade+str(rng.randrange(4)),low,first+i)
            obj=geo.flush('Módulo de butacas · '+shade+' · '+str(count))
            _CHAIRS[key]=obj.data
        else:
            obj=bpy.data.objects.new('Butacas · '+shade,_CHAIRS[key])
            g.group.objects.link(obj)
        slope=-2*g.bow*g.side*xc/EDGE**2
        obj.rotation_euler.z=atan2(slope,1)+(pi if g.side<0 else 0)
        obj.scale.x=min(1.067,pitch*2*hypot(slope,1))
        obj.location=(xc,g.side*(d+g.bow*(1-(xc/EDGE)**2)),z)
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
        # La foto de tribuna de 1996 muestra la banda azul sin bocas frontales.
        return gates if east else []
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
        stairs=[(-EDGE+BAY*i,.53) for i in range(1,9)]
        if upper and g.side>0 and index<10:
            stairs += [(-EDGE+BAY*(i+.5),.338) for i in range(0,9,2)]
        elif not upper and g.side<0 and index<9:
            stairs += [(-EDGE+BAY*(i+.5),.338) for i in range(9)]
        for x,half in stairs:
            if any(lo-.5<x<hi+.5 for lo,hi in removed):
                continue
            if index and z-previous>.22:
                g.box('Peldaños',x-half,x+half,d1-(d2-d1)*.43,d1,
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
            # Leave an open reveal, receding stair and landing instead of a dark cap.
            depth=d2-d1
            steps=max(4,round((depth-.48)/.31))
            span=(depth-.48)/steps
            g.box('Solera',a,b,d1-.012,d1+.49,z-.26,z+.004)
            for j in range(steps):
                u=d1+.48+j*span
                level=z-.145*(j+1)
                g.box('Peldaños',a,b,u,u+span,level-.23,level)
                g.box('Piedra gastada',a,b,u-.014,u+.038,level-.047,level+.003)
            g.box('Solera',a,b,d2,d2+1.61,level-.22,level)
            g.box('Interior',a,b,d2+1.56,d2+1.76,level-.22,z2-.18)
            g.box('Portón',a+.08,b-.08,d2+1.49,d2+1.57,level,level+2.18)
            for k in range(9):
                u=a+.14+k*(w-.28)/8
                g.box('Hierro',u-.019,u+.019,d2+1.45,d2+1.51,level+.06,level+2.11)
            g.box('Galería',a+.32,b-.32,d2+1.414,d2+1.456,level+2.21,level+2.275)
            for edge in (a,b):
                g.box('Interior',edge-.082,edge+.082,d1+.24,d2+1.59,level-.23,z+.06)
                v=edge+(.154 if edge==a else -.154)
                g.rod('Pasamanos',(v,d1+.45,z+.9),(v,d2,level+.9),.027,9)
        for edge in (a,b):
            g.prism('Pórticos',edge-.078,edge+.078,[(d1,z-.12),
                     (d2+1.64,z-.47),(d2+1.64,z2+.2),(d2,z2+.24),(d1,z+.33)])
            _run_rail(g,edge,d1,d2,z,z2,.94)
        _rail(g,a-.1,b+.1,d2+.06,z2,.93)
        if upper or (g.side>0 and not tunnel):
            # Hoardings stand on the parapet. The open aperture remains below.
            name='ESPETEC' if upper and g.side>0 else 'DANI'
            g.box('Carpintería',a-.085,b+.085,d2-.056,d2+.024,z2-.16,z2+.762)
            g.box('Marfil',a-.055,b+.055,d2-.066,d2-.055,z2-.127,z2+.734)
            if name=='DANI':
                g.print_panel('goles',13,a-.047,b+.047,d2-.071,z2-.119,z2+.726)
            else:
                g.box('Ribete',a+.041,b-.041,d2-.076,d2-.064,z2-.028,z2+.025)
                g.label(name,'Óxido',x,d2-.085,z2+.349,w*.86,.349,style='cursiva')
            for u in (a+.025,b-.025):
                for h in (z2-.074,z2+.68):
                    g.rod('Tuerca',(u,d2-.067,h),(u,d2-.083,h),.018,6)
        elif tunnel:
            # Slab cheeks with blue skirting, return strip and recessed ceiling tubes.
            for edge in (a,b):
                u=edge+(.084 if edge==a else -.084)
                g.box('Portón',u-.014,u+.014,d1,d2+3.63,.02,.865)
                g.box('Esmalte',u-.02,u+.02,d1,d2+3.63,.783,.826)
            for y in (d2+.49,d2+1.89,d2+3.21):
                g.box('Carpintería',a+.9,b-.9,y-.083,y+.083,2.36,2.48)
                g.box('Galería',a+1.,b-1.,y-.060,y+.06,2.35,2.36)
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
            if (upper and east and i%2==0 and idx<10) or (not east and not upper and idx<9):
                c=(left+right)*.5
                holes.append((c-.365,c+.365))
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
        for i in range(1,360):
            if i%5:
                x=-EDGE+2*EDGE*i/360
                g.rod('Malla',(x,d,z-.11),(x,d,z+2.67),.0058,4)
        for j in range(12):
            h=z+.18+j*.225
            for i in range(24):
                a=-EDGE+EDGE*i/12
                g.rod('Malla',(a,d,h),(a+EDGE/12,d,h),.0065,4)
        # Individual U-shaped bars continue above the first cross aisle.
        for i in range(9):
            u=-EDGE+(i+.5)*BAY
            for idx in range(7,15):
                d,e,z=rows[idx]
                for x in (u-.48,u+.48):
                    points=[(x,d+.083,z),(x,d+.083,z+.716),(x,d+.11,z+.77),
                            (x,d+.17,z+.802),(x,e-.18,z+.802),(x,e-.112,z+.77),
                            (x,e-.075,z+.716),(x,e-.075,z)]
                    for p,q in zip(points,points[1:]):
                        g.rod('Pasamanos',p,q,.023,8)
                    for t in (d+.083,e-.075):
                        g.rod('Arandela',(x,t,z),(x,t,z+.029),.041,8)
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
            # Profiled, translucent fibre sheeting under the west cantilever.
            # Individual folds catch the late light. Transverse mullions remain visible.
            for j in range(72):
                left=a+(b-a)*j/72
                right=a+(b-a)*(j+1)/72
                rise=.017*sin(pi*j*.5)
                end=.017*sin(pi*(j+1)*.5)
                def fold(u,offset):
                    return [g.pt(u,d-2.16,z-.98+offset-.014),g.pt(u,d-.17,z-.76+offset-.014),
                            g.pt(u,d-.17,z-.76+offset),g.pt(u,d-2.16,z-.98+offset)]
                g._ring('Visera',fold(left,rise),fold(right,end))
            _strip(g,a-.043,a+.043,d-2.19,d-.10,z-.944,z-.723,.155,'Hierro')
            _strip(g,a-.064,a+.064,d-2.19,d-.10,z-1.074,z-.854,.025,'Trama')
            for j in range(3):
                yy=d-2.10+j*.85
                level=z-.992+j*.093
                g.box('Trama',a,b,yy-.033,yy+.033,level-.071,level-.015)
                g.rod('Tuerca',(a,yy,level-.18),(a,yy,level-.135),.027,6)
        g.box('Hierro',-EDGE,EDGE,d-2.2,d-2.10,z-1.04,z-.92)
        g.box('Canto',-EDGE,EDGE,d-.34,d-.25,z-.56,z+.33)
    if east:
        panels=[('Marfil','Azul','Caixa de Sabadell'),('Ocre','Tinta','MOTOR REPRIS'),
                ('Marfil','Óxido','DANI'),('Azul','Marfil','Banc Sabadell'),
                ('Marfil','Azul','R.C.D. ESPANYOL'),('Azul','Marfil','Banc Sabadell'),
                # Último partido, 21 de junio de 1997. En la foto de Miguel
                # Moreno se ve el extremo derecho de la visera desde el campo.
                ('Óxido','Marfil','Caixa de Sabadell'),('Verde','Marfil','PECHUGON'),
                ('Marfil','Óxido','DANI')]
    else:
        panels=[('Ocre','Tinta','OPEL  ·  MOTOR REPRIS'),('Marfil','Azul',''),
                ('Óxido','Marfil','CAIXA DE TERRASSA'),('Azul','Marfil','Caixa de Sabadell'),
                ('Marfil','Azul',''),('Verde','Marfil','Gama Jardí'),
                ('Marfil','Azul',''),('Óxido','Marfil','Caixa de Sabadell'),
                ('Ocre','Tinta','OPEL  ·  MOTOR REPRIS')]
        # Label order in the archive runs from Gol Sud to Gol Nord, i.e. -X.
        panels.reverse()
    for i,(bg,fg,name) in enumerate(panels):
        a=-EDGE+BAY*i
        b=a+BAY
        g.box(bg,a+.012,b-.012,d-.392,d-.341,z-.51,z+.31)
        cell={'DANI':14,'MOTOR REPRIS':15,'OPEL  ·  MOTOR REPRIS':15,
              'CAIXA DE TERRASSA':13,'Caixa de Sabadell':11}.get(name)
        if east and name=='PECHUGON':
            g.box('Marfil',a+.13,a+BAY*.70,d-.405,d-.393,z-.42,z+.227)
            g.label('PECHUGON  REI DE LA BONA TAULA','Óxido',a+BAY*.355,d-.425,z-.096,BAY*.662,.517)
            g.box('Marfil',a+BAY*.715,a+BAY*.767,d-.404,d-.393,z-.391,z+.206)
            g.label('A','Verde',a+BAY*.741,d-.426,z-.086,.449,.473)
            g.label('avicosan','Marfil',a+BAY*.883,d-.425,z-.086,BAY*.194,.44,style='serif')
        elif cell is not None and not (cell==11 and bg!='Azul'):
            # Una sola impresión en cada paño de Tribuna. En Preferència se
            # conservan las dos cartelas por módulo que se aprecian en el lateral.
            count=(4 if i==8 else 2) if east else 1
            for j in range(count):
                u=a+(j+.5)*BAY/count
                w=BAY*(1/count if east else .68)-.038
                g.print_panel('campo',cell,u-w/2,u+w/2,d-.397,z-.502,z+.302)
        elif name:
            style='serif' if 'Caixa' in name else 'anuncio'
            g.label(name,fg,(a+b)/2,d-.447,z-.105,BAY*.87,.58,style=style)
        for j in range(5):
            u=a+j*BAY/4
            g.box('Chapa mate',u-.014,u+.014,d-.402,d-.384,z-.51,z+.307)
            for v in (z-.457,z+.257):
                g.rod('Tuerca',(u,d-.417,v),(u,d-.401,v),.012,6)
        for v in (z-.54,z+.308):
            g.box('Chapa mate',a,b,d-.427,d-.35,v,v+.034)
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


def _gate(g,d,a,b):
    """Porcelain enamel, rolled return at the perimeter and external iron latches."""
    x=ENTRY_X
    g.box('Hierro',x-1.91,x+1.91,d+.387,d+.485,3.028,3.881)
    g.box('Esmalte',x-1.894,x+1.894,d+.483,d+.52,3.046,3.864)
    g.box('Ribete',x-1.868,x+1.868,d+.519,d+.537,3.072,3.84)
    g.box('Azul',x-1.831,x+1.831,d+.536,d+.545,3.109,3.803)
    g.label('PREFERÈNCIA','Esmalte',x,d+.551,3.468,3.191,.475,True,'rotulo')
    for v in (x-1.784,x+1.784):
        for h in (3.169,3.749):
            g.rod('Arandela',(v,d+.544,h),(v,d+.559,h),.021,12)
            g.rod('Tuerca',(v,d+.557,h),(v,d+.568,h),.014,6)
    # The gate slides behind the narrow pedestrian leaves. Steel angles, brackets,
    # bottom track, bolts and blue infill panels remain visible at walking height.
    for left,right in ((a,x-1.09),(x+1.09,b)):
        for h in (.086,1.22,2.71):
            g.box('Carpintería',left,right,d+.197,d+.244,h,h+.065)
            g.box('Hierro',left,right,d+.204,d+.249,h,h+.015)
            for j in range(max(1,int((right-left)/.34))):
                v=left+.079+j*.34
                g.rod('Tuerca',(v,d+.242,h+.038),(v,d+.264,h+.038),.013,6)
        g.box('Hierro',left,right,d+.192,d+.226,-.114,-.043)
        g.box('Carpintería',left,right,d+.186,d+.25,2.962,3.009)
    for side in (-1,1):
        u=x+1.053*side
        g.box('Portón',u-.075,u+.075,d+.119,d+.234,-.11,2.741)
        for z in (.226,1.383,2.502):
            g.box('Carpintería',u-.079,u+.079,d+.235,d+.271,z-.073,z+.073)
            for sign in (-1,1):
                g.rod('Tuerca',(u+.056*sign,d+.271,z),(u+.056*sign,d+.289,z),.012,6)
            g.rod('Hierro',(u,d+.302,z-.136),(u,d+.302,z+.136),.034,14)
            g.rod('Tuerca',(u,d+.302,z-.063),(u,d+.302,z+.018),.039,14)
        h=x+side*1.25
        for z in (.865,1.172):
            g.rod('Arandela',(h,d+.177,z),(h,d+.271,z),.044,12)
            g.rod('Carpintería',(h,d+.20,z),(h,d+.367,z),.022,10)
        g.rod('Acero',(h,d+.367,.846),(h,d+.367,1.191),.024,12)
    # A notice board beside the access, proportioned from the late-century format.
    v=x+2.465
    g.box('Carpintería',v-.441,v+.441,d+.256,d+.299,1.102,2.399)
    g.box('Esmalte',v-.419,v+.419,d+.296,d+.308,1.124,2.379)
    g.box('Ribete',v-.39,v+.39,d+.307,d+.313,2.089,2.352)
    g.label('SOCIS','Marfil',v,d+.317,2.217,.501,.149,True,'rotulo')
    for phrase,h,width,size in [('ACCÉS',1.953,.481,.139),('AMB CARNET',1.753,.612,.104),
                                ('R.C.D. ESPANYOL',1.257,.629,.063)]:
        g.label(phrase,'Tinta',v,d+.32,h,width,size,True,'estrecha')
    g.box('Ribete',v-.288,v+.203,d+.312,d+.325,1.471,1.524)
    for direction in (-1,1):
        g.rod('Ribete',(v-.277,d+.32,1.5),(v-.147,d+.32,1.5+direction*.097),.029,8)
    for u in (v-.375,v+.375):
        for z in (1.177,2.315):
            g.rod('Tuerca',(u,d+.31,z),(u,d+.334,z),.013,6)


def _club_crest(g,d):
    """Escudo calado sobre los travesaños de un vano de la galería superior."""
    x,h,y=3.41,14.55,d+.625
    def p(dx,dz,dy=0):
        return x+dx,y+dy,h+dz
    def path(points,r=.036,mat='Forja marfil',dy=0):
        # Sweep one continuous welded rail. No faceted end caps along the bends.
        if len(points)==2:
            g.rod(mat,p(*points[0],dy),p(*points[1],dy),r,12)
            return
        centres=[Vector(g.pt(*p(*q,dy))) for q in points]
        closed=(centres[0]-centres[-1]).length<1.e-5
        if closed:
            centres.pop()
        size=len(centres)
        base=len(g.v)
        n=12
        material=g.ids.setdefault(mat,len(g.ids))
        for i,c in enumerate(centres):
            a=centres[(i-1)%size if closed else max(0,i-1)]
            b=centres[(i+1)%size if closed else min(size-1,i+1)]
            tangent=(b-a).normalized()
            tx=tangent.cross(Vector((0,1,0))).normalized()
            tz=tangent.cross(tx)
            g.v.extend(tuple(c+r*(tx*cos(2*pi*j/n)+tz*sin(2*pi*j/n))) for j in range(n))
        for i in range(size if closed else size-1):
            k=base+i*n
            t=base+((i+1)%size)*n
            for j in range(n):
                f=(j+1)%n
                g.smooth.add(len(g.f))
                g.f.append((k+j,k+f,t+f,t+j))
                g.idx.append(material)
        if not closed:
            g.f.extend((tuple(range(base+n-1,base-1,-1)),tuple(range(base+(size-1)*n,base+size*n))))
            g.idx.extend((material,material))
    def oval(cx,cz,rx,rz,n=56,thick=.034,dy=0):
        path([(cx+rx*cos(2*pi*i/n),cz+rz*sin(2*pi*i/n)) for i in range(n+1)],
             thick,dy=dy)
    def arch(a,b,c,e,r=.041):
        def at(t):
            u=1-t
            return tuple((u**3)*a[i]+3*u*u*t*b[i]+3*u*t*t*c[i]+t**3*e[i]
                         for i in range(2))
        path([at(i/18) for i in range(19)],r)
    # Rear ties and two cleats on each of the existing structural columns.
    for sign in (-1,1):
        post=x+sign*3.41
        for dz in (-.84,1.39):
            z=h+dz
            g.box('Pletina',post-.136,post+.136,d+.277,d+.355,z-.218,z+.218)
            for u in (post-.079,post+.079):
                for height in (z-.147,z+.147):
                    g.rod('Tuerca',(u,d+.351,height),(u,d+.399,height),.023,6)
            ex=(2.045**2-dz**2)**.5
            g.rod('Pletina',(post,d+.341,z),p(sign*ex,dz,-.044),.027,8)
        g.rod('Pletina',p(sign*.975,-1.82,-.027),p(sign*.975,-2.842,-.263),.024,8)
        g.rod('Pletina',p(sign*.99,3.34,-.019),p(sign*.99,4.88,-.318),.019,8)
    # Two uninterrupted circular hoops. The figure in the photograph is open,
    # so the three diagonal fields are traced with pairs of wrought bars.
    outer,inner=2.045,1.452
    oval(0,0,outer,outer,120,.047)
    oval(0,0,inner,inner,96,.042)
    for offset in (-1.085,-.517,-.291,.291,.517,1.085):
        r=(inner**2-offset**2)**.5
        path([((t-offset)*.707107,(t+offset)*.707107) for t in (-r,r)],.026)
    for j in range(12):
        t=j*pi/6
        path([(r*cos(t),r*sin(t)) for r in (inner,outer)],.014,'Pletina',-.043)
    for sign in (-1,1):
        oval(sign*1.735,0,.065,.065,16,.016)
    # The crown is made of paired scrolls with a rolled bead and an open orb.
    for side in (-1,1):
        arch((0,3.245),(.697*side,3.683),(.929*side,3.03),(.441*side,2.272))
        arch((.571*side,3.227),(1.387*side,3.459),(1.33*side,2.82),(.901*side,2.135))
        arch((.10*side,2.208),(.57*side,2.416),(.85*side,2.274),(1.04*side,2.128),.031)
        path([(.915*side,2.037),(.77*side,1.886)],.031)
    for i in range(-2,3):
        oval(.422*i,2.168-.037*i*i,.119,.114,22,.027)
    for dz in (2.023,2.098):
        path([(j*.06,dz-.156*(j/16)**2) for j in range(-16,17)],.035)
    path([(0,2.166),(0,3.391)],.049)
    oval(0,3.497,.141,.141,32,.036)
    path([(0,3.598),(0,3.92)],.04)
    path([(-.133,3.796),(.133,3.796)],.035)
    ob=g.flush('Oeste · Escudo calado, corona y anclajes de Tribuna')
    ob['documentación']='Fotografía histórica de la fachada. Fecha de retirada sin verificar.'


def _club_letters(g,d):
    """Historically lettered open balustrade, supported by the projecting press balcony."""
    g.box('Cemento',-16.26,16.26,d+3.5,d+4.269,7.166,7.465)
    g.box('Canto',-16.31,16.31,d+4.248,d+4.32,7.168,7.518)
    g.box('Pletina',-16.22,16.22,d+4.126,d+4.211,7.493,7.571)
    for i in range(17):
        u=(i-8)*2.012
        g.box('Forja marfil',u-.023,u+.023,d+4.12,d+4.184,7.449,8.462)
        g.box('Pletina',u-.057,u+.057,d+4.097,d+4.218,7.445,7.487)
        if i<16:
            for k in range(1,11):
                v=u+2.012*k/11
                g.rod('Forja marfil',(v,d+4.148,7.544),(v,d+4.148,8.427),.013,7)
    g.box('Forja marfil',-16.164,16.164,d+4.093,d+4.212,8.41,8.482)
    # Individual raised characters follow the radius of the stand. White enamel
    # faces, painted metal returns, two mounting rails and a bolted bracket.
    for z in (7.765,8.344):
        g.box('Canto de letra',-6.99,6.99,d+4.195,d+4.244,z-.037,z+.037)
    letters='R.C.D. ESPAÑOL'
    widths=(1.05,.181,1.08,.181,1.024,.181,.308,.944,1.024,1.033,1.105,1.063,1.114,.893)
    space=.133
    cursor=-(sum(widths)+(len(widths)-1)*space)*.5
    for char,width in zip(letters,widths):
        u=cursor+width/2
        if char!=' ':
            height=.184 if char=='.' else (1.267 if char=='Ñ' else 1.079)
            g.label(char,'Letras de fachada',u,d+4.347,7.586+height/2,
                    width,height,True,'anuncio')
            for h in (7.762,8.34):
                if char!='.' or h<8:
                    g.rod('Pletina',(u,d+4.202,h),(u,d+4.294,h),.037,8)
        cursor+=width+space
    for j in range(9):
        u=(j-4)*3.964
        g.prism('Pórticos',u-.082,u+.082,[(d+3.38,6.512),(d+4.216,7.177),
                                         (d+4.216,7.232),(d+3.38,7.232)])
    ob=g.flush('Oeste · Balcón de Tribuna y soporte del rótulo',.004)
    ob['inscripción']=letters
    ob['documentación']='Grafía de la fotografía de archivo. Vigencia en 1997 sin confirmar.'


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
    for k in range(n+1):
        # The apron is at -0.17 m. Each concrete post has a wider foot on the kerb.
        u=-EDGE+.24+k*width
        g.box('Pórticos',u-.223,u+.223,d-.246,d+.298,-.207,.089)
        g.box('Canto',u-.226,u+.226,d-.247,d+.304,.083,.106)
    for i in range(n):
        a=-EDGE+.24+i*width+.20
        b=a+width-.4
        x=(a+b)/2
        if east and i==3:
            # Chamfered pedestrian gate. Only the two leaves beside it close.
            for lo,hi in ((a,ENTRY_X-1.1),(ENTRY_X+1.10,b)):
                g.box('Portón',lo,hi,d-.06,d+.13,-.14,2.99)
                ribs=max(2,round((hi-lo)/.17))
                for j in range(ribs+1):
                    xx=lo+(hi-lo)*j/ribs
                    g.box('Hierro',xx-.017,xx+.017,d+.128,d+.18,-.12,3.)
                for z in (.16,1.35,2.74):
                    g.box('Acero',lo,hi,d+.17,d+.212,z,z+.052)
            g.box('Hierro',a,b,d-.08,d+.15,2.70,3.14)
            _gate(g,d,a,b)
        elif i%3==0 or i%3==2:
            # The folded bottom rail closes onto a shallow chamfered threshold.
            g.prism('Cemento',a,b,[(d-.18,-.211),(d+.453,-.211),(d+.453,-.158),
                                   (d+.356,-.125),(d-.18,-.125)])
            g.box('Vano',a,b,d-.08,d+.01,-.133,3.12)
            g.box('Portón',a+.063,b-.063,d+.009,d+.14,-.105,2.88)
            for k in range(23):
                xx=a+.104+k*(b-a-.208)/22
                g.box('Hierro',xx-.017,xx+.017,d+.128,d+.173,-.066,2.88)
            for lo,hi in ((a+.062,x-.009),(x+.009,b-.062)):
                g.box('Acero pintado',lo,hi,d+.132,d+.213,-.116,.082)
                g.box('Carpintería',lo,hi,d+.202,d+.223,.057,.084)
                g.box('Hierro',lo,hi,d+.189,d+.219,-.109,-.078)
                for j in range(5):
                    xx=lo+.055+j*(hi-lo-.11)/4
                    g.rod('Tuerca',(xx,d+.212,.014),(xx,d+.228,.014),.0125,6)
            for u in (a+.038,b-.038):
                g.box('Acero pintado',u-.037,u+.037,d+.013,d+.191,-.13,2.967)
                for z in (.263,1.413,2.623):
                    g.box('Acero pintado',u-.067,u+.067,d+.165,d+.218,z-.046,z+.046)
                    g.rod('Carpintería',(u,d+.223,z-.089),(u,d+.223,z+.089),.027,9)
            for z in (.16,1.34,2.74):
                g.box('Acero',a+.03,b-.03,d+.17,d+.215,z,z+.055)
            g.box('Hierro',x-.04,x+.04,d+.18,d+.22,-.114,2.88)
            g.box('Azul',x-.62,x+.62,d+.40,d+.45,3.10,3.94)
            # Exact door numbering in 1997 is unverified. Use period-style
            # signs only for the odd-numbered west frontage visible on the plan.
            if not east and i in (0,2,3,5,6):
                number={0:13,2:11,3:9,5:5,6:3}[i]
                g.label(str(number),'Marfil',x,d+.47,3.53,1.02,.54,True)
            else:
                g.label('ACCÉS','Marfil',x,d+.47,3.53,1.01,.39,True,style='rotulo')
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
            px=a-.11
            g.rod('Conducto',(px,d+.506,-.16),(px,d+.506,h+.74),.079,12)
            for z in (1.,3.72,5.98,8.53,11.19,13.70,16.27):
                g.rod('Carpintería',(px,d+.506,z-.047),(px,d+.506,z+.046),.093,12)
                g.rod('Arandela',(px,d+.158,z),(px,d+.473,z),.026,8)
                g.box('Hierro',px-.137,px+.137,d+.487,d+.521,z-.031,z+.031)
            g.rod('Hierro',(px,d+.506,-.16),(px,d+.506,.67),.088,12)
        for level in (3.44,7.06,10.86):
            for ht in (level-.003,level+.724):
                g.box('Baldosa',a,b,d+.256,d+.286,ht,ht+.052)
            for edge in (a,b):
                g.box('Canto',edge-.051,edge+.051,d+.255,d+.34,level+.055,level+.72)
        for ht in (3.18,7.025):
            g.rod('Aislante',(a-.2,d+.36,ht),(b+.2,d+.36,ht),.018,7)
            for v in (a+.24,x,b-.24):
                g.rod('Trama',(v,d+.216,ht),(v,d+.381,ht),.027,7)
        if i in (2,5,8,11,14):
            for j in range(2):
                zz=3.44+3.62*j
                direct=1 if j==0 else -1
                for k in range(20):
                    xx=x+direct*(k-9.5)*.304
                    z=zz+(k+1)*3.62/20
                    g.box('Cemento',xx-.152,xx+.152,d-2.6,d-.99,z-.31,z)
                for dep in (d-2.57,d-1.04):
                    for up in (.46,.928):
                        g.rod('Hierro',(x-direct*3.04,dep,zz+up),(x+direct*3.04,dep,zz+3.62+up),.032,8)
                    for j in range(21):
                        u=x+direct*(j-10)*.304
                        rise=zz+3.62*j/20
                        g.rod('Hierro',(u,dep,rise-.08),(u,dep,rise+.928),.02,7)
    if not east:
        # Narrow vent visible above the last rows of the uncovered west end.
        g.box('Hierro',-EDGE,EDGE,d-.244,d-.193,h+.17,h+.47)
        for j in range(84):
            x=-EDGE+(j+.5)*EDGE/42
            g.box('Cemento',x-.063,x+.063,d-.26,d-.209,h+.15,h+.53)
    g.box('Pórticos',-EDGE,EDGE,d-.21,d+.26,h-.48,h+1.15)
    g.box('Canto',-EDGE-.06,EDGE+.06,d-.26,d+.32,h+1.15,h+1.23)
    if not east:
        # Two storeys of glazing and closely spaced metal window mullions
        # behind the original wrought-iron rail, reconstructed from the street view.
        for z in (3.8,7.38):
            g.box('Enfoscado',-16.15,16.15,d+.20,d+3.41,z,z+3.57)
            for j in range(22):
                x=(j-10.5)*1.43
                g.box('Nervio de ventana',x-.713,x+.713,d+3.398,d+3.49,z+.172,z+3.281)
                g.box(('Vidrio','Cristal azulado','Ventana','Cristal azulado')[j%4],
                      x-.674,x+.674,d+3.49,d+3.52,z+.231,z+3.216)
                g.box('Nervio de ventana',x-.023,x+.023,d+3.507,d+3.582,z+.204,z+3.272)
                for v in (z+.953,z+2.482):
                    g.box('Nervio de ventana',x-.71,x+.71,d+3.519,d+3.563,v,v+.048)
            g.box('Canto',-16.29,16.29,d+.17,d+3.76,z+3.32,z+3.64)
        for x in (-15.2,-7.6,0,7.6,15.2):
            g.box('Pórticos',x-.32,x+.32,d+2.1,d+2.81,-.19,3.88)
        g.box('Viga',-16.15,16.15,d+.35,d+3.48,3.41,3.83)
    g.flush(('Este' if east else 'Oeste')+' · Fachada porticada y accesos')
    if not east:
        _club_crest(g,d)
        _club_letters(g,d)


def _floodlight(g,x,front,number):
    """A bank of suspended metal-halide luminaires, each aimed down at the pitch.

    Cruces identifies the metal-halide system, not a measured housing drawing.
    Model the visible reflector, yoke, ballast cover, clips and the looping cable.
    """
    beta=.495+.035*cos(number*.83)
    C,S=cos(beta),sin(beta)
    def p(u,v,t):
        return x+u,front+.21-S*v+C*t,22.47+C*v+S*t
    def rim(w,h,t,fillet=.032):
        r=fillet
        return [p(u,v,t) for u,v in ((-w,-h+r),(-w,h-r),(-w+r,h),(w-r,h),
                                      (w,h-r),(w,-h+r),(w-r,-h),(-w+r,-h))]
    g._ring('Carpintería',rim(.361,.345,.041),rim(.242,.217,.451),False)
    g._ring('Trama',rim(.242,.217,.449),rim(.232,.213,.507))
    g._ring('Arandela',rim(.374,.36,.012),rim(.374,.36,.066),False)
    g._ring('Chapa mate',rim(.371,.359,.013),rim(.339,.327,-.008),False)
    g._ring('Aislante',rim(.339,.327,-.008),rim(.32,.31,.003),False)
    g._ring('Reflector',rim(.324,.312,.001),rim(.265,.226,.107),False)
    g._ring('Lente',rim(.265,.226,.108),rim(.129,.104,.213),False)
    g._ring('Reflector',rim(.131,.105,.212),rim(.128,.102,.238))
    for v in (-.197,-.09,.09,.197):
        g.rod('Reflector',p(-.278,v,.092),p(.278,v,.092),.012,8)
    g.rod('Descarga',p(-.225,0,.074),p(.225,0,.074),.027,10)
    for side in (-1,1):
        g.rod('Porcelana',p(side*.224,0,.074),p(side*.298,0,.074),.042,9)
        g.rod('Hierro',p(side*.237,.018,.224),p(side*.411,.018,.224),.069,10)
        g.rod('Tuerca',p(side*.411,.018,.224),p(side*.434,.018,.224),.038,6)
        g.box('Carpintería',x+side*.392-.023,x+side*.392+.023,front+.348,front+.465,22.55,23.154)
        for v in (-.252,.252):
            g.rod('Tuerca',p(side*.353,v,-.007),p(side*.353,v,.028),.014,6)
        for t in (-.194,-.072,.072,.194):
            g.rod('Trama',p(side*.21,t,.512),p(side*.057,t,.512),.013,6)
    g.box('Carpintería',x-.413,x+.413,front+.347,front+.467,23.101,23.155)
    g.box('Acero',x-.064,x+.064,front+.349,front+.461,23.131,23.347)
    cable=[p(.132,-.065,.499),p(.16,-.107,.588),p(.22,-.093,.637),
           p(.303,.003,.636),p(.327,.233,.515),(x+.247,front+.59,23.261)]
    for a,b in zip(cable,cable[1:]):
        g.rod('Aislante',a,b,.013,6)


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
        _floodlight(g,x,front,i)
    # Return rail, anti-slip catwalk, service cable trunk and pendant lights
    # visible from the upper tiers. The near row of floodlights remains unlit.
    _rail(g,-EDGE-.27,EDGE+.27,front+1.064,21.56,.88,'Trama')
    g.box('Carpintería',-EDGE-.24,EDGE+.24,front+.521,front+.723,23.212,23.306)
    for i in range(120):
        x=-EDGE+2*EDGE*i/119
        g.box('Hierro',x-.026,x+.026,front+.16,front+1.09,21.413,21.468)
    for k in range(15):
        x=-EDGE+(k+.5)*EDGE*2/15
        y=48.155
        g.rod('Aislante',(x,y,h(y)-.18),(x,y,20.706),.012,7)
        g.rod('Carpintería',(x,y,20.97),(x,y,20.79),.092,12)
        g.rod('Chapa mate',(x,y,20.827),(x,y,20.753),.181,14)
        g.rod('Galería',(x,y,20.75),(x,y,20.662),.104,14)
        for delta in (-.155,.155):
            g.rod('Aislante',(x+delta,y,20.767),(x+delta*.52,y,20.652),.007,6)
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
    for key in ('Portón','Acero pintado','Hierro','Carpintería','Pasamanos','Azul','Esmalte'):
        _age(_M[key], .96 if key in ('Portón','Hierro') else .62)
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
    _finish_signs()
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
    _age(_M['Pintura de zócalo'],.90,False)
    _age(_M['Revoco de paso'],.68,False)
    _surface('Tubo','FFF2DC',.26,glow=4.7)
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
    g.box('Junta',x-1.10,x+1.10,start,59.006,h0-.144,h0-.012)
    for i in range(5):
        for j in range(10):
            u=x-1.0+i*.4
            v=start+(59.006-start)*j/10
            g.box('Terrazo',u+.002,u+.398,v+.002,v+.400,h0-.034,h0)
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
        for k in range(3):
            y0=y-.082-k*.014
            g.box('Junta',x-.92,x+.92,y0-.007,y0,z,z+.0018)
        joint=x+(-.326 if i%2 else .207)
        g.box('Junta',joint-.002,joint+.002,y-ds,y+.011,z,z+.0018)
        g.box('Canto',x-.889,x+.889,y+.002,y+.005,z-dh+.018,z-dh+.029)
        for sign in (-1,1):
            v=x+.82*sign
            g.box('Baldosa',v-.026,v+.026,y-.238,y-.018,z,z+.003)
            g.rod('Tuerca',(v,y-.164,z+.001),(v,y-.164,z+.007),.013,8)
        if i in (0,ENTRY_STEPS-1):
            g.box('Borde de escalón',x-.914,x+.914,y-.055,y-.009,z+.002,z+.004)
    # Short landing ties into the bowed transversal passage, with a tiny overlap.
    g.box('Terrazo',x-.96,x+.96,front-.052,end-ds+.007,h1-.26,h1-.001)
    for j in range(4):
        y=front+.46+j*.585
        g.box('Solera',x-.87,x+.87,y,y+.008,h1-.001,h1+.0004)
    g.flush('Este · Umbral y 18 peldaños del acceso',.0023)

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
    _inside(g)
    _entry_lamp(g,57.26,2.646,35)
    _entry_lamp(g,54.65,2.721,43)
    _entry_lamp(g,52.02,3.87,52)
    g.flush('Este · Pasillo, zócalo, pasamanos y luminarias',.0017)


def _inside(g):
    """Servicios, flechas de orientación y huellas de uso del paso de Preferència."""
    x=ENTRY_X
    # Conduits rise from a fuse box, branch at junction boxes and feed the lamps.
    for sign in (-1,1):
        u=x+sign*.823
        for delta in (0,.049):
            g.rod('Conducto',(u,58.85,2.277+delta),(u,55.325,2.277+delta),.014,10)
            g.rod('Conducto',(u,55.325,2.277+delta),(u,51.24,4.018+delta),.014,10)
        for d in (58.23,57.26,56.1,54.72,53.18,52.01):
            z=2.293+max(0,55.325-d)*.426
            g.box('Carpintería',u-.02,u+.02,d-.022,d+.022,z-.054,z+.079)
            if d in (57.26,54.72,52.01):
                g.box('Chapa mate',u-.037,u+.037,d-.078,d+.078,z-.079,z+.082)
                g.rod('Aislante',(u,d,z+.061),(u,d,z+.238),.017,9)
                g.rod('Conducto',(u,d,z+.238),(x+sign*.69,d,z+.238),.014,8)
        # Inlaid skirting and a narrow shadow break at the junction with the wall.
        for j in range(8):
            y=55.14+j*.475
            g.box('Baldosa',u+sign*.017-.009,u+sign*.017+.009,y+.003,y+.471,-.126,.007)
        for y in (57.2,55.67):
            g.rod('Tuerca',(u,y,.53),(u-sign*.036,y,.53),.012,8)
        # The enamelled direction boards face the stairs. Seat ranges are estimates.
        mid=56.84 if sign<0 else 52.97
        h=1.651 if sign<0 else 2.76
        u=x+sign*.846
        g.box('Carpintería',u-.018,u+.018,mid-.687,mid+.687,h-.258,h+.258)
        g.box('Esmalte',u-.024,u+.024,mid-.671,mid+.671,h-.237,h+.237)
        face=u-sign*.028
        g.box('Azul',face-.004,face+.004,mid-.64,mid+.64,h-.211,h+.211)
        turn=-sign*pi/2
        g.label('PREFERÈNCIA' if sign<0 else 'GRADERIA','Esmalte',face-sign*.012,
                mid+.144,h,.858,.165,style='rotulo',turn=turn)
        for s in (-1,1):
            g.rod('Esmalte',(face-sign*.012,mid-.541,h),(face-sign*.012,mid-.421,h+s*.104),.024,9)
        g.rod('Esmalte',(face-sign*.012,mid-.533,h),(face-sign*.012,mid-.341,h),.023,9)
        for y in (mid-.623,mid+.623):
            for zh in (h-.193,h+.193):
                g.rod('Tuerca',(face,y,zh),(face-sign*.016,y,zh),.008,7)
    u=x+.813
    g.box('Hierro',u-.066,u+.062,57.609,58.215,1.087,1.94)
    g.box('Chapa mate',u-.082,u-.062,57.63,58.19,1.111,1.914)
    for i in range(7):
        z=1.806-i*.024
        g.box('Hierro',u-.09,u-.079,57.718,58.096,z,z+.009)
    g.rod('Latón',(u-.088,58.092,1.345),(u-.103,58.092,1.345),.026,12)
    for y in (57.768,57.916,58.077):
        g.rod('Conducto',(u,y,1.939),(u,y,2.325),.016,9)
    # A caged emergency fixture is deliberately kept clear of the walking envelope.
    for y,z in ((55.61,2.363),(51.68,4.063)):
        u=x-.764
        g.box('Carpintería',u-.039,u+.055,y-.142,y+.142,z-.087,z+.094)
        g.box('Salida',u-.049,u+.072,y-.121,y+.121,z-.062,z+.067)
        for j in range(5):
            v=y-.114+j*.057
            g.rod('Hierro',(u+.078,v,z-.072),(u+.078,v,z+.077),.005,6)
    # The risers end in closed bends at the concrete. Leave a visible socket.
    for side in (-1,1):
        for delta in (0,.049):
            v=x+side*.823
            z=4.018+delta
            g.rod('Conducto',(v,51.24,z),(v+side*.082,51.188,z+.017),.015,10)
        g.box('Carpintería',v-.026,v+.026,51.19,51.35,3.972,4.106)
    # Thin exposed pipe work descending to the wall on the street side.
    g.rod('Conducto',(x+.851,58.666,.058),(x+.851,58.666,2.453),.022,10)
    for d,z in ((57.26,2.646),(54.65,2.721),(52.02,3.87)):
        for j in range(11):
            u=x-.583+.1166*j
            g.rod('Carpintería',(u,d-.127,z-.134),(u,d+.127,z-.134),.004,7)
        for side in (-1,1):
            g.rod('Carpintería',(x-.6,d+.114*side,z-.132),(x+.6,d+.114*side,z-.132),.006,8)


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
