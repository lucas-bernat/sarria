"""Turismos de contexto para Barcelona, 1996–97.

Proporciones inspiradas en familias de la época. Las matrículas son ficticias,
con el formato provincial anterior a la banda europea. Los coches se orientan
hacia +X. Se construyen once mallas para instanciarlas en toda la ciudad.
"""
from math import cos, sin, pi, sqrt

from mathutils import Vector

# Largo, ancho, alto, batalla, radio rodadura, extremos de cristales a la altura
# de cintura, finales del techo, puertas laterales por costado y color.
_MODELOS = (
    (3.81,1.64,1.42,2.44,.282,-1.65,.89,-1.26,.29,2,'e5e0d3'),  # Ibiza II
    (3.48,1.50,1.43,2.16,.266,-1.60,.77,-1.45,.34,1,'c1bbaf'),  # Marbella
    (3.71,1.58,1.37,2.42,.276,-1.61,.87,-1.29,.30,1,'af3131'),  # 205
    (4.32,1.66,1.42,2.47,.295,-1.53,.91,-.97,.22,2,'38475d'),   # Toledo I
    (4.41,1.71,1.41,2.67,.304,-1.57,.94,-1.08,.24,2,'24433d'),  # 405
    (3.98,1.67,1.42,2.47,.286,-1.75,.92,-1.37,.27,2,'a0afb8'), # Golf II
    (3.71,1.60,1.40,2.47,.279,-1.62,.83,-1.29,.29,2,'246052'),  # Clio I
    (4.25,1.69,1.40,2.50,.295,-1.45,.86,-1.01,.21,2,'7a2633'),  # Córdoba
    (3.65,1.59,1.40,2.37,.273,-1.58,.82,-1.26,.32,1,'d6c8a5'), # AX
    (4.02,1.68,1.39,2.57,.288,-1.71,.92,-1.23,.20,1,'345888'), # 306
    (4.32,1.66,1.42,2.47,.295,-1.53,.91,-.97,.22,2,'191c20'),   # Taxi
)
_TAU=pi*2


def materiales(mat,M):
    for i,row in enumerate(_MODELOS):
        key='Laca de turismo '+str(i)
        m=mat(key,row[-1],.245,0.,.25 if i not in (0,1,2,10) else .09)
        p=m.node_tree.nodes['Principled BSDF']
        p.inputs['Coat Weight'].default_value=.48
        p.inputs['Coat Roughness'].default_value=.15
    for key,c,r,metal in [
        ('Goma negra','1d2023',.78,.0),('Moldura','25292b',.54,.07),
        ('Junta','13171b',.65,.05),('Parrilla','0e1315',.49,.11),
        ('Llanta','b5b5ae',.32,.66),('Aro','777c80',.37,.7),
        ('Cromado','cfcebf',.19,.84),('Óptica','dce0d7',.19,.42),
        ('Piloto','a40e16',.2,.28),('Ámbar','e98219',.27,.25),
        ('Taxi libre','3e9b57',.32,.18),('Taxi amarillo','edb323',.26,.1),
        ('Placa blanca','e4e2d5',.35,.12),('Vidrio de coche','263745',.17,.43)]:
        m=mat(key,c,r,0.,metal)
        M[key]=m
        p=m.node_tree.nodes['Principled BSDF']
        if key in ('Piloto','Ámbar','Óptica','Taxi amarillo','Vidrio de coche'):
            p.inputs['Coat Weight'].default_value=.65
            p.inputs['Coat Roughness'].default_value=.10
    mat('Rejilla de faro','8c9493',.22,0.,.66)
    mat('Paño de asiento','504d4a',.93,25.)
    mat('Tapicería interior','323238',.87,36.)
    # La chapa cierra el hueco del motor. El cristal fino deja ver la otra
    # ventanilla, los reposacabezas y el salpicadero en la zona de sombra.
    for name,weight in [('Vidrio de coche',.44),('Óptica',.53)]:
        nt=M[name].node_tree
        shader=nt.nodes['Principled BSDF']
        out=nt.nodes['Material Output']
        trans=nt.nodes.new('ShaderNodeBsdfTransparent')
        trans.location=(285,-85)
        trans.inputs[0].default_value=(.85,.92,.94,1.) if name=='Vidrio de coche' else (.96,.96,.94,1.)
        mix=nt.nodes.new('ShaderNodeMixShader')
        mix.location=(502,126);out.location=(771,141)
        mix.inputs[0].default_value=weight
        nt.links.new(shader.outputs[0],mix.inputs[1])
        nt.links.new(trans.outputs[0],mix.inputs[2])
        nt.links.new(mix.outputs[0],out.inputs['Surface'])
    nt=M['Vidrio de coche'].node_tree
    facing=nt.nodes.new('ShaderNodeLayerWeight')
    facing.location=(-640,245)
    ramp=nt.nodes.new('ShaderNodeValToRGB')
    ramp.location=(-378,253)
    ramp.color_ramp.elements[0].color=(.085,.127,.154,1.)
    ramp.color_ramp.elements[1].color=(.008,.016,.022,1.)
    nt.links.new(facing.outputs['Facing'],ramp.inputs[0])
    uv=nt.nodes.new('ShaderNodeTexCoord')
    uv.location=(-876,-81)
    z=nt.nodes.new('ShaderNodeSeparateXYZ')
    z.location=(-665,-80)
    nt.links.new(uv.outputs['Generated'],z.inputs[0])
    tint=nt.nodes.new('ShaderNodeValToRGB')
    tint.location=(-450,-120)
    tint.color_ramp.elements[0].position=.54
    tint.color_ramp.elements[0].color=(.29,.35,.34,1)
    tint.color_ramp.elements[1].position=.83
    tint.color_ramp.elements[1].color=(1.13,1.14,1.22,1)
    nt.links.new(z.outputs['Z'],tint.inputs[0])
    shade=nt.nodes.new('ShaderNodeMixRGB')
    shade.location=(-116,220)
    shade.blend_type='MULTIPLY'
    shade.inputs[0].default_value=1.
    nt.links.new(ramp.outputs[0],shade.inputs[1])
    nt.links.new(tint.outputs[0],shade.inputs[2])
    nt.links.new(shade.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color'])


def _mix(a,b,t):
    return a+(b-a)*t


def _grid(b,rows,mat,flip=False,smooth=False):
    """A shared grid lets the lacquer catch smooth reflections across the panels."""
    n=len(rows[0])
    polys=[]
    for j in range(len(rows)-1):
        for i in range(n-1):
            a=j*n+i
            f=(a,a+1,a+1+n,a+n)
            polys.append(f[::-1] if flip else f)
    if smooth:
        b.smooth.append((len(b.f),len(b.f)+len(polys)))
    b.faces([tuple(p) for row in rows for p in row],polys,mat)


def _oval(b,x,y,z,w,h,d,mat,corner=.023):
    """Small convex lens or fascia, facing along X, with turned corners."""
    r=min(corner,w*.475,h*.475)
    ring=[]
    for j,(sy,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for i in range(3):
            a=(j+i*.5)*pi/2
            ring.append((sy*(w*.5-r)+r*cos(a),sz*(h*.5-r)+r*sin(a)))
    n=len(ring)
    points=[(x+u,y+dy*f,z+dz*f) for u,f in ((-d/2,.92),(0.,1.),(d/2,.92))
            for dy,dz in ring]
    polys=[tuple(reversed(range(n))),tuple(range(2*n,3*n))]
    for j in range(2):
        for i in range(n):
            a=j*n+i
            k=j*n+(i+1)%n
            polys.append((a,k,k+n,a+n))
    b.smooth.append((len(b.f)+2,len(b.f)+len(polys)))
    b.faces(points,polys,mat)


def _rod(b,a,c,r,tag):
    b.stick(a,c,r,tag,5)


def _wheel(b,x,s,w,r,design):
    y=w-.041
    n=24
    # The tread, bead and sidewall are separate shoulders of a turned section.
    profile=[(-.164,.67),(-.171,.88),(-.155,.968),(-.137,1.),(-.039,1.),
             (-.014,.973),(.002,.91),(.009,.765),(.004,.68),(-.012,.592)]
    rings=[[(x+r*f*cos(i*_TAU/n),s*(y+off),r+r*f*sin(i*_TAU/n))
            for i in range(n+1)] for off,f in profile]
    _grid(b,rings,'Goma negra',s>0,True)
    def disk(dx,dz,depth,end,radius,tag,steps=12):
        b.stick((x+dx,s*(y+depth),r+dz),(x+dx,s*(y+end),r+dz),radius,tag,steps)
    disk(0,0,-.165,-.017,r*.728,'Junta',20)
    disk(0,0,-.020,.005,r*.666,'Llanta',24)
    disk(0,0,.004,.008,r*.577,'Aro',20)
    disk(0,0,.008,.012,r*.54,'Llanta',20)
    holes=(8,12,7,9,10)[design%5]
    for i in range(holes):
        a=i*_TAU/holes
        disk(r*.427*cos(a),r*.427*sin(a),.011,.014,r*(.079 if holes>9 else .094),'Moldura',6)
    disk(0,0,.012,.019,r*.246,'Llanta',14)
    for i in range(4):
        a=i*pi/2+.32
        disk(.042*cos(a),.042*sin(a),.019,.022,.008,'Junta',6)
    disk(0,0,.019,.023,.023,'Aro',9)


# Segment coordinates for plates and the unlit roof sign. No external font.
_GLYPHS={
    'B':'0345210,78','R':'034,01287,65','P':'4301287','L':'0345',
    'T':'012,164','A':'30125,78','X':'05,23','I':'012,164,345',
    'K':'03,27,75','M':'30625','-':'78',
}
# Left, centre and right anchors at the cap height, baseline and half-height.
_ANCHORS=((0,1),(.5,1),(1,1),(0,0),(.5,0),(1,0),(.5,.5),(0,.5),(1,.5))
_DIGITS=('0125430','125','01287345','0128543,78','078,25','1078543','1034587',
         '0125','0125430,78','0125870')
_GLYPHS.update({str(i):v for i,v in enumerate(_DIGITS)})


def _letters(b,word,x,z,s,w,h):
    step=w/len(word)
    for i,c in enumerate(word):
        for stroke in _GLYPHS[c].split(','):
            for first,second in zip(stroke,stroke[1:]):
                u,v=_ANCHORS[int(first)]
                U,V=_ANCHORS[int(second)]
                p=(i+.16+u*.68)*step-w*.5
                q=(i+.16+U*.68)*step-w*.5
                a=Vector((x,s*p,z+h*(v-.5)))
                d=Vector((x,s*q,z+h*(V-.5)))
                vec=(d-a).normalized()
                offset=Vector((0.,-vec.z,vec.y))*h*.066
                b.faces([a-offset,d-offset,d+offset,a+offset],[(0,1,2,3) if s>0 else (3,2,1,0)],'Junta')


class _Auto:
    def __init__(self,idx,b):
        self.i=idx
        self.b=b
        length,width,self.h,wb,self.r,self.rear,self.front,self.back,self.fore,self.doors,_=_MODELOS[idx]
        self.w=width/2
        self.l=length/2
        self.x0=-wb*.5+.045
        self.x1=wb*.5+.045
        self.paint='Laca de turismo '+str(idx)
        self.taxi=idx==10
        self.sedan=idx in (3,4,7,10)
        self.arch=self.r+.053

    def breadth(self,x):
        d=max(0.,(abs(x)-(self.l-.27))/.27)
        return self.w*(1.-.135*d**2)

    def belt(self,x):
        if x<self.rear:
            return .911-(self.rear-x)*.059
        if x<self.front:
            return _mix(.911,.862,(x-self.rear)/(self.front-self.rear))
        drop=(.118,.039,.084,.068,.107,.044,.118,.105,.072,.126,.068)[self.i]
        return .862-drop*((x-self.front)/(self.l-self.front))**1.45

    def lower(self,x):
        dx=min(abs(x-self.x0),abs(x-self.x1))
        return .191+(.159+self.r*1.13)*sqrt(max(0.,1.-(dx/self.arch)**2))

    def side(self,x,z,s,off=0.):
        c=max(0.,.42-z)/.23
        d=max(0.,z-.68)/.24
        return (x,s*(self.breadth(x)*(1.-.073*c*c-.034*d*d)+off),z)

    def body(self):
        b=self.b
        stations=[-self.l+self.l*2*i/36 for i in range(37)]
        stations+=[self.rear,self.front]
        for j in (-1,1):
            stations.extend(j*(self.l-v) for v in (.024,.071,.128,.205))
        for x in (self.x0,self.x1):
            stations.extend(x+self.arch*cos(i*pi/18) for i in range(19))
        stations=sorted(set(round(v,6) for v in stations))
        def section(x):
            low,z=self.lower(x),self.belt(x)
            def line(s):
                pts=[self.side(x,_mix(low,z,q),s) for q in (0.,.13,.35,.63,.88,1.)]
                pts.insert(0,(x,s*(self.breadth(x)-.135),low+.009))
                pts.append((x,s*self.breadth(x)*.925,z+.027))
                pts.append((x,s*self.breadth(x)*.76,z+.043))
                return pts
            return line(-1)+[(x,0.,z+.062)]+line(1)[::-1]
        rows=[section(x) for x in stations]
        _grid(b,rows,self.paint,True,True)
        for s,row in [(-1,rows[0]),(1,rows[-1])]:
            b.faces(row,[tuple(range(len(row))) if s<0 else tuple(reversed(range(len(row))))],self.paint)
        b.box(0.,0.,.224,2*self.l-.18,self.w*1.36,.105,'Junta')
        for s in (-1,1):
            for center in (self.x0,self.x1):
                _wheel(b,center,s,self.w,self.r,self.i)
                # Rolled return of the fender and the dark inner liner.
                lip=[]; shadow=[]
                for j in range(21):
                    t=pi-j*pi/20
                    x=center+self.arch*cos(t)
                    z=self.lower(x)
                    p=self.side(x,z,s,.003)
                    q=self.side(x+.016*cos(t),z+.018*sin(t),s,.004)
                    lip.append([p,q])
                    shadow.append([(x,s*(self.w-.164),.20),(x,s*(self.w-.164),z+.02)])
                _grid(b,lip,self.paint,s<0,True)
                _grid(b,shadow,'Junta',s<0)

    def glazing(self,t,v,s,off=0.):
        x=_mix(_mix(self.rear,self.front,t),_mix(self.back,self.fore,t),v)
        z=_mix(_mix(.938,.889,t),self.h-.076,v)+.008*sin(pi*t)
        width=_mix(self.w*.928,self.w*.764,v)+.017*sin(v*pi)
        return (x,s*(width+off),z)

    def cabin(self):
        b=self.b
        b.box(.0,0.,.819,2.4,self.w*1.71,.094,'Tapicería interior')
        b.box(self.front-.205,0.,.907,.342,self.w*1.63,.081,'Moldura')
        for y in (-.367,.367):
            _oval(b,-.21,y,.906,.502,.349,.16,'Paño de asiento',.073)
            _oval(b,-.255,y,1.163,.259,.168,.138,'Tapicería interior',.044)
            _oval(b,-.872,y,1.028,.323,.156,.137,'Paño de asiento',.069)
            for m in (-.057,.057):
                _rod(b,(-.246,y+m,1.016),(-.255,y+m,1.134),.009,'Acero')
        for k in range(18):
            def rim(a):
                return (.454-.075*sin(a),-.364+.161*cos(a),.984+.138*sin(a))
            _rod(b,rim(k*_TAU/18),rim((k+1)*_TAU/18),.018,'Moldura')
        b.box(self.fore-.02,0.,self.h-.166,.043,.197,.055,'Moldura')
        ts=[0.,.071,.086,.293,.313,.334,.36,.511,.537,.555,.823,.923,.941,1.]
        heights=(0.,.055,.083,.35,.69,.89,.923,1.)
        for s in (-1,1):
            for i,(a,d) in enumerate(zip(ts,ts[1:])):
                for j,(z0,z1) in enumerate(zip(heights,heights[1:])):
                    # Painted roof rails and A/C posts surround black rubber seals.
                    mat='Vidrio de coche'
                    if i in (0,12) or j in (0,6):
                        mat=self.paint
                    elif i in (1,11) or j in (1,5):
                        mat='Junta'
                    elif (self.doors==2 and i in (7,8)) or (self.doors==1 and i in (4,5)):
                        mat='Moldura'
                    elif self.doors==2 and self.sedan and i==4:
                        mat='Junta'
                    _grid(b,[[self.glazing(t,v,s) for t in (a,d)] for v in (z0,z1)],mat,s>0)
            sill=[self.glazing(t,0.,s) for t in ts]
            _grid(b,[[(x,y*.994,z-.03) for x,y,z in sill],sill],self.paint,s>0)
            # Gutter retains the strong dark edge visible on small 1990s hatchbacks.
            _rod(b,self.glazing(0.,1.,s),self.glazing(1.,1.,s),.009,'Moldura')
        for s in (-1,1):
            def face(u,v,offset=0.):
                end=self.front if s>0 else self.rear
                top=self.fore if s>0 else self.back
                x=_mix(end,top,v)+s*(.047*(1.-u*u)+offset)
                w=_mix(self.w*.928,self.w*.764,v)+.017*sin(v*pi)
                z=_mix(.889 if s>0 else .938,self.h-.076,v)+.049*(1.-u*u)
                return (x,u*w,z)
            us=(-1.,-.955,-.926,-.66,-.33,0.,.33,.66,.926,.955,1.)
            # Return of the cowl beneath both pieces of curved glass.
            ends=[face(u,0.) for u in us]
            _grid(b,[[(x-s*.012,y,z-.047) for x,y,z in ends],ends],self.paint,s<0,True)
            for j,(v0,v1) in enumerate(zip(heights,heights[1:])):
                for i,(u0,u1) in enumerate(zip(us,us[1:])):
                    mat='Vidrio de coche'
                    if i in (0,9) or j in (0,6):mat=self.paint
                    elif i in (1,8) or j in (1,5):mat='Junta'
                    _grid(b,[[face(u,v) for u in (u0,u1)] for v in (v0,v1)],mat,s<0)
            if s>0:
                for k in (-.46,.37):
                    _rod(b,face(k-.29,.116,.008),face(k+.33,.14,.008),.007,'Goma negra')
            elif not self.sedan:
                _rod(b,face(-.21,.105,.011),face(.48,.31,.011),.009,'Goma negra')
        def roof(u,t):
            return (_mix(self.back,self.fore,t)+.047*(1.-u*u)*(2*t-1),
                    u*self.w*.764,self.h-.076+.049*(1.-u*u)+.027*sin(pi*t)*(1.-u*u))
        _grid(b,[[roof(i/6.,j/7.) for i in range(-6,7)] for j in range(8)],self.paint,True,True)
        if self.i in (0,1,3,5,6,8):
            root=Vector(roof(.32,.91))
            _rod(b,root,root+Vector((-.23,0.,.31)),.0045,'Goma negra')
        if self.taxi:
            _oval(b,-.18,0.,self.h+.048,.398,.115,.167,'Taxi amarillo',.021)
            _oval(b,-.18,.214,self.h+.046,.065,.093,.142,'Taxi libre',.017)
            _letters(b,'TAXI',-.094,self.h+.045,1,.286,.073)

    def doors_and_trim(self):
        b=self.b
        for s in (-1,1):
            # Base of the glazing, pressed waistline and ventilation deflector.
            _rod(b,self.glazing(.01,.023,s,.005),self.glazing(.98,.023,s,.005),.009,'Junta')
            xfront=self.front-.132
            xback=(self.x0+.17 if self.doors==2 else -.56)
            divider=_mix(self.rear,self.front,.536 if self.doors==2 else .331)
            divisions=(xback,divider,xfront) if self.doors==2 else (divider,xfront)
            for j,(a,d) in enumerate(zip(divisions,divisions[1:])):
                def panel(t,v):
                    edge=a+(.242*(1.-v)**1.8 if self.doors==2 and j==0 else 0.)
                    x=_mix(edge,d,t)
                    z=_mix(.25,self.belt(x)-.014,v)
                    return self.side(x,z,s,.008)
                # The yellow Barcelona taxi doors follow the side curvature,
                # including the clearance cutback at the rear wheel.
                if self.taxi:
                    _grid(b,[[panel(t,v) for t in (0.,.33,.66,1.)] for v in
                             (0.,.15,.34,.55,.76,.86,1.)],'Taxi amarillo',s>0,True)
                for t in (0.,1.):
                    last=None
                    for k in range(10):
                        p=list(panel(t,k/9.))
                        p[1]+=s*.003
                        if last:_rod(b,last,p,.0048,'Junta')
                        last=p
                _rod(b,panel(0.,0.),panel(1.,0.),.006,'Moldura')
                handle_x=a+.146
                hz=self.belt(handle_x)-.115
                _,hy,_=self.side(handle_x,hz,s,.016)
                b.box(handle_x,hy,hz,.181,.019,.044,'Junta')
                b.box(handle_x,hy+s*.014,hz+.006,.145,.024,.024,'Moldura')
                _rod(b,(handle_x-.067,hy,hz-.028),(handle_x-.067,hy+s*.017,hz-.028),.011,'Cromado')
            # The protective strip stops just before the wheel cut-outs.
            for a,d in [(-self.l+.186,self.x0-self.arch-.015),
                        (self.x0+self.arch+.016,self.x1-self.arch-.015),
                        (self.x1+self.arch+.012,self.l-.184)]:
                if d-a>.035:
                    b.box((a+d)*.5,s*(self.w+.008),.503,d-a,.031,.059,'Moldura')
                    if self.sedan:
                        b.box((a+d)*.5,s*(self.w+.025),.511,d-a,.005,.009,'Aro')
            for a,d in zip((self.rear,divider,xfront),(divider,xfront,self.l-.266)):
                if d>a:
                    _rod(b,self.side(a,self.belt(a)-.045,s,.007),
                         self.side(d,self.belt(d)-.045,s,.007),.005,self.paint)
            x=self.front-.342
            y=s*(self.w+.084)
            _rod(b,self.glazing(.846,.124,s), (x,y,.988),.026,'Moldura')
            _oval(b,x,y,.997,.185,.121,.122,'Moldura',.036)
            _oval(b,x-.060,y,.999,.154,.088,.013,'Aro',.023)
            # Panel break where the bonnet ends at the wings.
            def bonnet(t):
                x=_mix(self.front+.048,self.l-.058,t)
                factor=_mix(.761,.69,t)
                z=self.belt(x)+.043+.019*(.76-factor)/.76
                return (x,s*self.breadth(x)*factor,z+.001)
            for j in range(8):
                _rod(b,bonnet(j/8),bonnet((j+1)/8),.0037,'Junta')
            # Fender-mounted repeater light and small sidewall rubbing lip.
            x=self.x1-.16
            b.box(x,s*(self.w+.004),.736,.087,.014,.033,'Ámbar')
            b.box(.046,s*(self.w-.037),.229,self.x1-self.x0-self.arch*2,.043,.057,'Moldura')

    def facework(self):
        b=self.b
        for s in (-1,1):
            def fascia(y,z,w,h,d,tag,q=.015,rounding=.019):
                _oval(b,s*(self.l+q),y,z,w,h,d,tag,rounding)
            # Bumpers have distinct lower valance, rubbing strip and flush end caps.
            bumper='Moldura' if self.i in (0,1,2,6,8) else self.paint
            fascia(0.,.398,1.93*self.w,.226,.134,bumper,-.003,.065)
            fascia(0.,.468,1.91*self.w,.079,.076,'Goma negra',.044,.032)
            for side in (-1,1):
                b.box(s*(self.l-.117),side*(self.w-.042),.453,
                      .282,.092,.119,'Moldura')
            fascia(0.,.604,1.77*self.w,.177,.027,'Moldura',.006)
            if s>0:
                full=self.i in (1,5)
                width=(1.82 if full else .838)*self.w
                fascia(0.,.693,width,.201 if full else .157,.045,'Parrilla',.026)
                strips=4 if full else 3
                for j in range(strips):
                    slat=self.paint if self.i in (2,4,6,9) else ('Aro' if j==2 else 'Moldura')
                    fascia(0.,.640+j*.042,width*.988,.022 if slat==self.paint else .014,.015,
                           slat,.052,.006)
                fascia(0.,.320,self.w*.96,.069,.036,'Parrilla',.065)
                fascia(0.,.706,.072,.068,.019,'Cromado',.067)
                fascia(0.,.706,.05,.042,.012,'Moldura',.08)
            else:
                fascia(0.,.721,self.w*.90,.128,.026,self.paint,.021)
                fascia(0.,.748,.072,.041,.012,'Cromado',.04)
                _rod(b,(-self.l+.16,-.49,.221),(-self.l-.08,-.49,.221),.031,'Aro')
                _rod(b,(-self.l-.08,-.49,.221),(-self.l-.082,-.49,.221),.023,'Parrilla')
            for direction in (-1,1):
                y=direction*self.w
                lamp_h=.143 if self.i in (0,3,4,5,7,10) else .18
                center=(.677 if self.i in (0,4,6,7,9) else .696) if s>0 else .682
                if s>0 and self.i==5:
                    for a,r in ((.72,.093),(.45,.078)):
                        for d,outer,rad,m in ((.043,.070,r+.015,'Moldura'),(.068,.075,r,'Cromado'),
                                              (.074,.081,.9*r,'Óptica')):
                            b.stick((self.l+d,y*a,center),(self.l+outer,y*a,center),rad,m,18)
                    fascia(y*.716,.455,.17,.061,.035,'Ámbar',.085)
                    continue
                if s>0:
                    radius=.061 if self.i in (0,6,7,9) else .014
                    if self.i in (2,4,9):lamp_h=.134
                    fascia(y*.65,center,.491*self.w,lamp_h+.027,.052,'Junta',.023,radius)
                    fascia(y*.607,center,.385*self.w,lamp_h,.058,'Óptica',.047,radius)
                    fascia(y*.837,center,.102*self.w,lamp_h,.059,
                           'Óptica' if self.i in (0,7,9) else 'Ámbar',.036,radius)
                    # Reflectores, lámpara central y vidrio estriado del bloque óptico.
                    fascia(y*.607,center,.356*self.w,lamp_h*.88,.009,'Rejilla de faro',.046)
                    for u in (.52,.676):
                        yc=y*u
                        b.stick((self.l+.044,yc,center),(self.l+.065,yc,center),
                                .058,'Cromado',16,.049)
                        b.stick((self.l+.061,yc,center),(self.l+.071,yc,center),
                                .02,'Placa blanca',12,.011)
                    for j in range(-9,10):
                        b.box(self.l+.077,y*(.607+.0187*j),center,.0025,.0023,lamp_h-.025,'Rejilla de faro')
                    for z0 in (-.036,-.031,.031,.036):
                        b.box(self.l+.078,y*.607,center+z0,.002,.332*self.w,.002,'Cromado')
                    fascia(y*.742,.337,.162,.061,.016,'Óptica' if self.sedan else 'Parrilla',.067,.013)
                elif self.i in (1,6,8):
                    fascia(y*.771,.691,.171,.291,.061,'Moldura',.022,.026)
                    for h,m in ((.613,'Piloto'),(.693,'Óptica'),(.769,'Ámbar')):
                        fascia(y*.771,h,.146,.073,.033,m,.052,.012)
                else:
                    fascia(y*.65,center,.49*self.w,lamp_h+.027,.052,'Junta',.01)
                    fascia(y*.607,center,.357*self.w,lamp_h,.063,'Piloto',.025)
                    fascia(y*.837,center,.102*self.w,lamp_h,.06,'Ámbar',.02)
                    fascia(y*.504,center+.028,.135,.049,.01,'Óptica',.058,.006)
                    fascia(y*.647,center-.012,self.w*.36,.009,.006,'Moldura',.059,.004)
            # The plate is offset from the bumper. White finish without EU band.
            fascia(0.,.538,.492,.13,.037,'Junta',.081,.015)
            fascia(0.,.539,.469,.112,.019,'Placa blanca',.104,.009)
            reg='B-%04d-%s'%(1243+763*self.i,('LT','PK','RL','TK','PP','RT','PT','PL','KL','LR','TR')[self.i])
            _letters(b,reg,s*(self.l+.115),.539,s,.428,.076)

    def build(self):
        self.body()
        self.cabin()
        self.doors_and_trim()
        self.facework()
        return self.b


def crear(idx,Mesh):
    """0–9 civilian cars, 10 a black-and-yellow Barcelona taxi. Local X forward."""
    class CarMesh(Mesh):
        def __init__(self):
            super().__init__()
            self.smooth=[]

        def obj(self,*args,**kwargs):
            o=super().obj(*args,**kwargs)
            smooth=[False]*len(self.f)
            for a,b in self.smooth:
                smooth[a:b]=[True]*(b-a)
            o.data.polygons.foreach_set('use_smooth',smooth)
            o.data.update()
            return o

    return _Auto(idx,CarMesh()).build()
