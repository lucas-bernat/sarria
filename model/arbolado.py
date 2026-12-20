"""Plátanos de alineación de Barcelona, en metros. Cinco mallas reutilizables.

Interpretación de verano para la Sarrià de 1997. No consta un censo de la
posición, la poda, los alcorques ni el tamaño de cada árbol en la fecha de la recreación.
La corteza de «Tronco» la aporta el módulo de superficies de la ciudad.
"""
from math import cos, sin, pi, sqrt
from random import Random

from mathutils import Vector

_UP = Vector((0., 0., 1.))
_TAU = 2*pi
_VERDES = (
    ('Hoja de umbría', '33452a'),
    ('Hoja de interior', '445a2e'),
    ('Hoja adulta', '597035'),
    ('Hoja soleada', '6b813b'),
    ('Brote de plátano', '859845'),
    ('Hoja seca', '998249'),
)


def materiales(mat, M):
    """Use barrio.mat to register materials. No bitmaps or alpha cards needed."""
    mat('Ramilla', '69563a', .84, 6.)
    mat('Poda', '90775a', .93, 8.)
    mat('Nudo', '483d30', .94, 5.)
    mat('Tierra de alcorque', '64513f', .91, 15.)
    mat('Rejilla de alcorque', '45443b', .61, 4., .33)
    for tag,h in _VERDES:
        leaf = mat(tag,h,.67)
        M[tag] = leaf
        tree = leaf.node_tree
        link = tree.links.new

        def node(kind,x,y):
            n=tree.nodes.new('ShaderNode'+kind)
            n.location=(x,y)
            return n

        shader=tree.nodes['Principled BSDF']
        shader.location=(55,210)
        shader.inputs['IOR'].default_value=1.42
        shader.inputs['Specular IOR Level'].default_value=.29
        position=node('NewGeometry',-1480,350)
        cloud=node('TexNoise',-1230,400)
        cloud.inputs['Scale'].default_value=1.43
        cloud.inputs['Detail'].default_value=3.
        cloud.inputs['Roughness'].default_value=.6
        link(position.outputs['Position'],cloud.inputs[0])
        obj=node('ObjectInfo',-1170,65)
        blend=node('MixRGB',-906,334)
        blend.inputs[0].default_value=.21
        link(cloud.outputs['Fac'],blend.inputs[1])
        link(obj.outputs['Random'],blend.inputs[2])
        pigment=node('ValToRGB',-710,325)
        link(blend.outputs[0],pigment.inputs[0])
        for stop,at,mult in zip(pigment.color_ramp.elements,(.18,.82),
                                ((.56,.65,.71),(1.45,1.35,1.14))):
            stop.position=at
            stop.color=tuple(leaf.diffuse_color[j]*mult[j] for j in range(3))+(1.,)
        # The underside is paler. Let light through the leaf, not through gaps
        # in a billboard. The individual lobes cast the silhouettes.
        verso=node('MixRGB',-359,336)
        verso.blend_type='MULTIPLY'
        link(position.outputs['Backfacing'],verso.inputs[0])
        link(pigment.outputs[0],verso.inputs[1])
        verso.inputs[2].default_value=(1.09,1.15,1.25,1)
        link(verso.outputs[0],shader.inputs['Base Color'])
        light=node('BsdfTranslucent',32,-286)
        link(verso.outputs[0],light.inputs['Color'])
        scatter=node('MixShader',373,195)
        scatter.inputs[0].default_value=.27
        link(shader.outputs[0],scatter.inputs[1])
        link(light.outputs[0],scatter.inputs[2])
        output=tree.nodes['Material Output']
        output.location=(604,198)
        link(scatter.outputs[0], output.inputs[0])


def _radial(a):
    return Vector((cos(a),sin(a),0.))


def _tube(mesh,pts,radii,n,tag='Tronco',flute=.033,phase=0.):
    """Connected rings with a transported frame. No hard seams between segments."""
    vertices=[]
    faces=[tuple(reversed(range(n)))]
    axis=None
    for j,(p,r) in enumerate(zip(pts,radii)):
        d=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized()
        if axis is None:
            axis=d.orthogonal().normalized()
        else:
            axis=(axis-d*axis.dot(d)).normalized()
        side=d.cross(axis)
        for i in range(n):
            a=i*_TAU/n
            rib=1.+flute*(cos(4*a+phase+.12*j)+.52*sin(7*a+.09*j))
            vertices.append(tuple(p+(axis*cos(a)+side*sin(a))*(r*rib)))
            if j:
                a=(j-1)*n+i
                b=(j-1)*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
    faces.append(tuple(range(len(vertices)-n,len(vertices))))
    mesh.faces(vertices,faces,tag)


# The two smaller lobes, two main lateral lobes and terminal lobe meet at a
# lifted midrib. x goes from the petiole to the tip. y spans the two halves.
_NEAR = ((0.,0.),(.155,-.408),(.29,-.285),(.58,-.544),(.545,-.192),
         (.735,-.214),(1.,0.),(.735,.214),(.545,.192),(.58,.544),
         (.29,.285),(.155,.408))
_FAR = ((0.,0.),(.42,-.56),(.60,-.22),(1.,0.),(.60,.22),(.42,.56))
_FACES_NEAR = ((0,1,2,12),(2,3,4,12),(4,5,6,12),(6,7,8,12),
               (8,9,10,12),(10,11,0,12))
_FACES_FAR = ((0,1,2,6),(2,3,6),(3,4,6),(4,5,0,6))


class _Tree:
    def __init__(self,idx,mesh):
        self.mesh=mesh
        self.near=idx<2
        self.rng=Random(970621*37+idx*3613)
        self.r=self.rng.uniform
        self.angle=self.r(0.,_TAU)
        self.sway=_radial(self.angle)*self.r(.065,.238)
        self.extent=(1.,.95,1.04,.91,1.)[idx]
        self.rise=(.07,-.18,.02,.24,-.16)[idx]
        self.outline,self.faces=(_NEAR,_FACES_NEAR) if self.near else (_FAR,_FACES_FAR)

    def leaf(self,base,a,height,tone):
        r=self.r
        length=r(.137,.242) if self.near else r(.194,.315)
        width=length*r(.83,1.14)
        slope=r(-.68,.48)+height*.13
        tilt=r(-.89,.89)
        front=_radial(a)*cos(slope)+_UP*sin(slope)
        across=_radial(a+pi*.5)
        up=front.cross(across)
        side=across*cos(tilt)+up*sin(tilt)
        up=front.cross(side)
        # Lenticular blade with a small twist and a bent outer tip. All faces
        # share the same midrib. Lighting varies naturally with each branch.
        twist=r(-.31,.31)
        drop=r(.05,.275)
        xaxis=front*length
        yaxis=side*width
        normal=up*length
        vs=[tuple(base+xaxis*x+yaxis*y+normal*(twist*x*y-drop*x*x-.11*abs(y)))
            for x,y in self.outline]
        vs.append(tuple(base+xaxis*.43+normal*.051))
        pick=tone+self.rng.choice((-1,0,0,0,1))
        hue=5 if self.rng.random()<.015 else min(4,max(0,pick))
        self.mesh.faces(vs,self.faces,_VERDES[hue][0])

    def spray(self,start,tip,aspect,level):
        """Alternating leaves along a shoot, with different exposure per group."""
        r=self.r
        self.mesh.stick(start,tip,.0058,'Ramilla',3,.0018)
        tone=min(4,max(0,round(1.93+level*.94+r(-1.,.91))))
        count=self.rng.randrange(6,9) if self.near else self.rng.randrange(4,6)
        for i in range(count):
            t=(i+r(.34,.9))/count
            a=aspect+(1 if i%2 else -1)*r(.69,1.88)+.41*t
            self.leaf(start.lerp(tip,t),a,level,tone)

    def cluster(self,branch,point,aspect,level):
        """Shoots broaden at the outside of the crown, leaving air between boughs."""
        r=self.r
        ray=_radial(aspect)
        cross=_radial(aspect+pi*.5)
        count=7 if self.near else 5
        radius=r(.67,.94)
        for i in range(count):
            phase=i*2.39996+aspect
            h=2*(i+.53)/count-1
            radius_xy=radius*sqrt(max(0.,1.-h*h))
            delta=(ray*cos(phase)+cross*sin(phase))*radius_xy+_UP*(h*radius*.97)
            root=branch.lerp(point,r(.38,.88))
            apex=point+delta*r(.81,1.14)
            knee=root.lerp(apex,.51)+cross*r(-.14,.14)+_UP*r(-.085,.096)
            _tube(self.mesh,[root,knee,apex],[.014,.009,.004],4,'Ramilla',0.)
            for j in range(3):
                a=aspect+phase+2.094*j+r(-.65,.65)
                twig_start=knee.lerp(apex,(j+.12)/3.)
                offset=_radial(a)*r(.225,.47)+_UP*r(-.275,.36)
                twig_end=twig_start+offset+delta*.225
                self.spray(twig_start,twig_end,a,level+h*.43)

    def leader(self,base,az,index):
        r=self.r
        ray=_radial(az)
        cross=_radial(az+pi*.5)
        tip=self.sway+ray*r(1.04,1.56)+_UP*r(3.52,4.21)
        mid=base.lerp(tip,.52)+ray*.14+cross*r(-.16,.16)
        end=tip+cross*r(-.13,.13)+_UP*.155
        _tube(self.mesh,[base,mid,tip,end],[.122,.091,.099,.068],
              10 if self.near else 7,phase=az)
        self.mesh.stick(end,end+_UP*.007,.060,'Poda',9,.054)
        # Long limbs start at last winter's cuts. Different lengths preserve
        # the flattened lower canopy of a street tree pruned for traffic.
        for i in range(6):
            a=az+(1 if i%2 else -1)*r(.109,.49)
            z=(3.88,4.24,4.88,5.27,5.86,6.38)[i]+r(-.32,.32)+self.rise
            radius=(2.15,2.18,2.27,1.96,1.60,.89)[i]*r(.80,1.10)*self.extent
            if i==5 and index%2==0:
                radius*=.51
            point=_radial(a)*radius+_UP*z+self.sway*1.47
            start=mid.lerp(end,r(.48,.95))
            kink=start.lerp(point,.48)+cross*r(-.21,.21)+_UP*r(-.20,.11)
            _tube(self.mesh,[start,kink,point],[r(.041,.061),.029,.010],
                  6 if self.near else 4,phase=a)
            self.cluster(kink,point,a,(z-5.2)*.7)

    def pit(self):
        # The sidewalk elevations vary. The low edge disappears where the
        # pavement is already raised, with the trunk continuing through it.
        n=40
        offset=self.angle
        soil=[(.0,.0,.061)]
        soil.extend(tuple(_radial(offset+i*_TAU/n)*.611+_UP*self.r(.018,.022))
                    for i in range(n))
        self.mesh.faces(soil,[(0,i+1,1+(i+1)%n) for i in range(n)],'Tierra de alcorque')
        chain=[(.421,.027),(.421,.046),(.445,.046),(.445,.034),
               (.598,.034),(.598,.05),(.625,.05),(.638,.034),(.638,-.006)]
        # Two iron rings with open rays and soil visible between them.
        rings=[tuple(_radial(offset+i*_TAU/n)*rad+_UP*h)
               for rad,h in chain for i in range(n)]
        faces=[]
        for j in range(len(chain)-1):
            for i in range(n):
                if j==3 and i%2:
                    continue
                a=j*n+i
                b=j*n+(i+1)%n
                faces.append((a,a+n,b+n,b))
        self.mesh.faces(rings,faces,'Rejilla de alcorque')
        if self.near:
            for i in range(7):
                angle=offset+i*2.4
                p=_radial(angle)*self.r(.29,.399)+_UP*.051
                f=_radial(angle-.4)*.093
                w=_radial(angle+1.17)*.042
                self.mesh.faces([p-w,p-f,p+w,p+f,p+_UP*.009],
                                [(0,4,1),(1,4,2),(2,4,3),(3,4,0)],'Hoja seca')

    def build(self):
        r=self.r
        root=Vector((0.,0.,0.))
        size=r(.93,1.08)
        trunk=[root-_UP*.075,root+_UP*.055,self.sway*.09+_UP*.476,
               self.sway*.46+_UP*1.16,self.sway*.93+_UP*1.92,
               self.sway+_UP*2.31,self.sway*1.17+_UP*2.63]
        _tube(self.mesh,trunk,[size*x for x in (.339,.29,.222,.186,.178,.20,.147)],
              26 if self.near else 13,'Tronco',.057,self.angle)
        # Radial buttress roots and scars from the removed lower limbs.
        for j in range(6):
            ray=_radial(self.angle+j*pi/3+r(-.24,.24))
            _tube(self.mesh,[trunk[2]+ray*.129,root+ray*.232+_UP*.149,root+ray*r(.39,.57)-_UP*.045],
                  [.075,.094,.045],6)
        for i in range(3):
            a=self.angle+i*2.4
            start=trunk[3].lerp(trunk[5],r(.06,.91))
            ray=(_radial(a)+_UP*r(.16,.79)).normalized()
            end=start+ray*r(.245,.273)
            size=r(.039,.084)
            self.mesh.stick(start,end,size*1.38,'Tronco',10,size)
            self.mesh.stick(end,end+ray*.012,size*1.04,'Nudo',11,size*.92)
            self.mesh.stick(end+ray*.012,end+ray*.014,size*.77,'Poda',10,size*.67)
        for i in range(6):
            a=self.angle+i*_TAU/6.+r(-.24,.24)
            start=trunk[4].lerp(trunk[6],r(.38,.98))
            self.leader(start,a,i)
        if self.near:
            self.pit()
        return self.mesh


def crear(idx,Mesh):
    """Return barrio.Mesh with two close and three middle/distant tree archetypes."""
    class TreeMesh(Mesh):
        def obj(self,*args,**kwargs):
            # Smooth the bark only. End cuts and the pleats of the lamina
            # need their own normals. Leave the shared city mesh class intact.
            tree=super().obj(*args,**kwargs)
            wood={self.slots['Tronco'],self.slots['Ramilla']}
            smooth=[i in wood and len(face)==4 for i,face in zip(self.mi,self.f)]
            tree.data.polygons.foreach_set('use_smooth',smooth)
            tree.data.update()
            return tree

    return _Tree(idx,TreeMesh()).build()
