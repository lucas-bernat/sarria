"""Materiales de superficie de Can Ràbia. Proyección en metros sobre las piezas reales.

Los mapas de Poly Haven CC0 se incrustan en el .blend. La escala del relieve
se expresa en metros. El desgaste grande y el pequeño tienen ejes distintos.
"""
from pathlib import Path
import bpy

CARPETA = Path(__file__).resolve().parents[1] / 'assets' / 'superficies'
# Nombre, metros por baldosa, reflectancia lineal media en los canales del escaneado.
DATOS = {
 'corteza': ('bark_platanus',1.3,(.255,.222,.154)),
 'grada': ('concrete_floor_worn_02', 2.05, (.213,.147,.095)),
 'viga': ('concrete_wall_006', 2.50, (.108,.083,.059)),
 'hormigon': ('concrete_wall_004', 2.3, (.18,.165,.125)),
 'pulido': ('concrete_floor_worn_001', 3.0, (.096,.092,.087)),
 'paso': ('cracked_concrete_02', 2.6, (.116,.092,.073)),
 'suciedad': ('dirty_concrete', 3.4, (.258,.231,.203)),
 'revoque': ('plastered_wall_02', 2.26, (.502,.46,.38)),
 'chapa': ('rusty_painted_metal', 2.2, (.171,.046,.025)),
 'ladrillo': ('brick_wall_001', 3.25, (.141,.074,.042)),
 'rasilla': ('terracotta_floor_tiles', 2.4, (.074,.018,.009)),
 'via': ('asphalt_02', 3.45, (.11,.106,.095)),
 'losas': ('square_concrete_pavers', 1.82, (.212,.135,.084)),
 'arido': ('gravel_road', 2.25, (.206,.108,.049)),
}
MAT = {}
def familia(asset, fac, milimetros, etiquetas):
    for e in etiquetas.split('|'):
        MAT[e]=(asset, fac, milimetros)

familia('corteza',.83,8.0,'Tronco')
familia('grada',.87,4.6,'Hormigón visto|Grada de pie|Cemento|Cemento gastado|Piedra gastada')
familia('paso',.80,3.8,'Peldaño|Peldaños|Escalón|Solera|Hormigón de los fosos')
familia('viga',.87,6,'Pórticos|Contrahuella|Viga|Junta y patina')
familia('pulido',.85,2.2,'Canto|Canto pulido|Piedra|Losas')
familia('revoque',.97,2.6,'Enfoscado|Revoco|Cal|Ocre|Arena|Marrón')
familia('hormigon',.81,2.0,'Chapa|Cubierta|Alero')
familia('ladrillo',.92,8.5,'Ladrillo|Obra vista|Fábrica cerámica')
familia('rasilla',.73,4.7,'Terrado')
familia('via',.82,6.0,'Asfalto|Garaje')
familia('via',.42,.37,'Línea')
familia('losas',.86,8.2,'Acera')
familia('suciedad',.79,6,'Pavimento')
familia('arido',.88,6.4,'Albero|Tierra')
familia('chapa',.32,1.02,'Portón|Hierro|Cerrajería|Pasamanos|Esmalte claro|Forja|Acero pavonado|Galvanizado')
_cache={}


def imagen(tag, tipo):
    nombre=DATOS[tag][0]+'_'+tipo+'.jpg'
    if nombre in _cache:
        return _cache[nombre]
    f=CARPETA/nombre
    if not f.is_file() and tipo=='Rough':
        return None
    img=bpy.data.images.load(str(f), check_existing=True)
    if tipo!='Diffuse':
        img.colorspace_settings.name='Non-Color'
    img.pack()
    img.filepath='//assets/superficies/'+nombre
    _cache[nombre]=img
    return img


def material(mat, tag, fac, mm):
    t=mat.node_tree
    p=t.nodes.get('Principled BSDF')
    if not p: return
    # Sólo se conservan los valores base de los materiales puramente constructivos.
    es_barrio=mat.name.startswith('BCN ·')
    metal=tag=='chapa'
    obra=tag in ('hormigon','viga','grada','paso','pulido','revoque','suciedad')
    if not (es_barrio or mat.name.startswith(('Gols ·','Sarrià ·','Campo ·'))):return
    if not es_barrio and mat.name.endswith((' · Ocre',' · Cal',' · Arena')): return
    base=tuple(mat.diffuse_color[:3])
    # El cajeado y las texturas impresas los conserva el material de su fabricante.
    if p.inputs[0].is_linked and p.inputs[0].links[0].from_node.type not in {'VALTORGB','MIX_RGB','MIX'}: return
    for n in list(t.nodes):
        if n.type not in ('BSDF_PRINCIPLED','OUTPUT_MATERIAL'):
            t.nodes.remove(n)
    p.location=(490,130); t.nodes.get('Material Output').location=(850,130)
    L=t.links.new
    def crear(tipo,xy,lab):
        n=t.nodes.new('ShaderNode'+tipo); n.location=xy; n.label=lab; return n
    def entrada(socket,v):
        if isinstance(v,(float,int,tuple,list)): socket.default_value=v
        else: L(v,socket)
    def mezcla(a,b,f,modo,xy,lab):
        n=crear('MixRGB',xy,lab); n.blend_type=modo
        for i,v in enumerate((f,a,b)):entrada(n.inputs[i],v)
        return n.outputs[0]
    def vector(a,b,modo,xy):
        n=crear('VectorMath',xy,'Metros de obra'); n.operation=modo
        L(a,n.inputs[0]); entrada(n.inputs[1],b)
        return n.outputs[0]
    def mapa(i,uv,xy):
        n=crear('TexImage',xy,'Fotogrametría · '+i.name);n.image=i
        n.projection='BOX';n.projection_blend=.135; n.interpolation='Linear'
        L(uv,n.inputs[0]);return n.outputs[0]
    def ruido(uv,scale,xy,lab,detail=4):
        n=crear('TexNoise',xy,lab)
        L(uv,n.inputs[0]); n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=detail; n.inputs['Roughness'].default_value=.71
        return n.outputs['Fac']
    def curva(x,lo,hi,lv,hv,xy,lab):
        n=crear('ValToRGB',xy,lab); L(x,n.inputs[0])
        a,b=n.color_ramp.elements; a.position=lo;b.position=hi
        a.color=(lv,lv,lv,1);b.color=(hv,hv,hv,1)
        return n.outputs[0]
    c=crear('TexCoord',(-2400,250),'Ejes locales de la pieza')
    g=crear('NewGeometry',(-2400,-230),'Orientación del paramento')
    length=DATOS[tag][1]
    uv=vector(c.outputs['Object'],(1/length,)*3,'MULTIPLY',(-2080,520))
    color=mapa(imagen(tag,'Diffuse'),uv,(-1750,600))
    altura=mapa(imagen(tag,'Displacement'),uv,(-1750,260))
    rugosidad=imagen(tag,'Rough')
    # Ajuste del albedo normalizado. Conservamos una parte de la tonalidad del material real.
    r,gc,b=DATOS[tag][2]; y=sum((r,gc,b))/3
    gain=.85 if tag in ('grada','viga','paso') else .95
    if es_barrio and tag in ('suciedad','revoque','rasilla','via','ladrillo'): gain=.72
    if tag=='chapa':
        tinte=(.90,.85,.73)
    else:
        tinte=(1.,.997,.99)
    coef=tuple(gain*tinte[i]*base[i]/(v*.82+y*.18) for i,v in enumerate((r,gc,b)))+(1.,)
    scan=mezcla(color,coef,1.,'MULTIPLY',(-1370,581),'Reflectancia calibrada')
    value=mezcla((*base,1.),scan,fac,'MIX',(-1090,581),'Pigmento')
    # Escorrentías verticales en los alzados y diferencias de exposición entre tramos.
    largo=vector(g.outputs['Position'],(2.5,2.5,.21),'MULTIPLY',(-2000,-400))
    var=ruido(largo,.86,(-1680,-330),'Lluvia y polvo')
    grande=ruido(g.outputs['Position'],.126,(-1700,-770),'Envejecimiento a escala de fachada',5)
    amp=.44 if tag in ("arido","rasilla","via") else (.32 if obra else .16)
    macro=curva(grande,.285,.685,1.-amp,1.+amp*.47,(-1280,-740),'Pátina desigual')
    value=mezcla(value,macro,1.,'MULTIPLY',(-806,570),'Exposición de los materiales')
    if obra or metal or tag in ('ladrillo','rasilla'):
        escala=curva(var,.26,.65,.43 if obra else .63,1.1,(-1280,-340),'Diferencias de humedad')
        z=crear('SeparateXYZ',(-2050,-1090),'Superficie horizontal')
        L(g.outputs['Normal'],z.inputs[0])
        sl=crear('Math',(-858,-499),'Lluvia en las paredes');sl.operation='MULTIPLY_ADD';sl.use_clamp=True
        L(z.outputs[2],sl.inputs[0]);sl.inputs[1].default_value=-.74;sl.inputs[2].default_value=.88
        value=mezcla(value,escala,sl.outputs[0],'MULTIPLY',(-500,570),'Lavado vertical')
    if obra or tag in ('ladrillo','rasilla'):
        # En las piezas salientes, el contacto se marca antes del albedo difuso.
        oc=crear('AmbientOcclusion',(-220,540),'Humedad en las uniones')
        oc.inputs['Distance'].default_value=.7 if es_barrio else .38
        oc.samples=2;oc.only_local=es_barrio
        L(value,oc.inputs[0])
        value=mezcla(value,oc.outputs['Color'],.58,'MIX',(67,479),'Depósitos')
    rough=p.inputs['Roughness'].default_value
    if rugosidad:
        r0=mapa(rugosidad,uv,(-1700,1035))
        val=mezcla((rough,)*3+(1.,),r0,.41,'MIX',(-799,990),'Respuesta especular')
        L(val,p.inputs['Roughness'])
    else:
        r0=curva(var,.29,.695,max(.17,rough-.18),min(.95,rough+.1),(-722,-790),'Rugosidad')
        L(r0,p.inputs['Roughness'])
    L(value,p.inputs['Base Color'])
    # El relieve fino no cambia los gálibos ni las alturas de escalón medidas.
    bump=crear('Bump',(24,-250),'Relieve medido en milímetros')
    bump.inputs['Strength'].default_value=.67
    bump.inputs['Distance'].default_value=mm/1000
    L(altura,bump.inputs['Height'])
    L(bump.outputs[0],p.inputs['Normal'])


def aplicar():
    _cache.clear()
    for m in list(bpy.data.materials):
        if not m.use_nodes:continue
        key=m.name.split(' · ')[-1]
        if key in MAT:
            material(m,*MAT[key])
    bpy.context.scene['Superficies']='14 materiales base CC0 · Poly Haven. Relieve y distribución independientes de las dimensiones del modelo.'
