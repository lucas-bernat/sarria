/*
 * Pintura original para la maqueta de Sarrià. No usa imágenes ni fuentes descargadas.
 * Los dibujos evocan las fotografías de 1996 y 1997. No son originales de imprenta.
 * El JPEG final está incluido en assets. No hace falta Node para construir la escena.
 * Para rehacerlo: Node, @napi-rs/canvas y las familias indicadas (macOS).
 * Ejecutar desde la raíz: node model/rotulos_campo.cjs
 */
const { createCanvas, Path2D } = require('@napi-rs/canvas');
const fs = require('node:fs');
const cols=4, rows=6, tw=1632, th=288;
const can=createCanvas(cols*tw,rows*th), c=can.getContext('2d');
const TAU=Math.PI*2;
const white='#f4f2e9', paper='#f3ebd7', ink='#18191b', blue='#083474', red='#ce1c26';
const save=fn=>{c.save(); fn(); c.restore()};
const rect=(x,y,w,h,col)=>{c.fillStyle=col; c.fillRect(x,y,w,h)};
function line(x,y,X,Y,col,w){c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);c.lineWidth=w;c.strokeStyle=col;c.stroke()}
function poly(pts,color){c.beginPath();pts.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));c.closePath();c.fillStyle=color;c.fill()}
function path(d,col,stroke,w){
  const p=new Path2D(d);
  if(stroke){c.strokeStyle=stroke;c.lineWidth=w;c.lineJoin='round';c.stroke(p)}
  if(col){c.fillStyle=col;c.fill(p)}
}
function ellipse(x,y,rx,ry,fc,sc,w){c.beginPath();c.ellipse(x,y,rx,ry,0,0,TAU);if(fc){c.fillStyle=fc;c.fill()}if(sc){c.strokeStyle=sc;c.lineWidth=w;c.stroke()}}
const dot=(x,y,r,col)=>ellipse(x,y,r,r,col);
const ring=(x,y,r,col,w)=>ellipse(x,y,r,r,null,col,w);
function text(str,x,y,w,h,color,font="bold 180px Arial",slant=0,lacquer=0){
  save(()=>{
    c.font=font;c.textAlign='left';c.textBaseline='alphabetic';
    const m=c.measureText(str), high=m.actualBoundingBoxAscent+m.actualBoundingBoxDescent;
    c.translate(x,y);c.transform(1,0,-slant,1,0,0);
    c.scale(w/(m.actualBoundingBoxLeft+m.actualBoundingBoxRight),h/high);
    const tx=(m.actualBoundingBoxLeft-m.actualBoundingBoxRight)/2, ty=(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2;
    if(lacquer){c.strokeStyle=color;c.lineWidth=lacquer;c.strokeText(str,tx,ty)}
    c.fillStyle=color;c.fillText(str,tx,ty);
  });
}
const base=(id,col,fn)=>save(()=>{
  c.translate(id%cols*tw+16,Math.floor(id/cols)*th+16);
  rect(-16,-16,tw,th,col);fn();
});
function star(x,y,r,k,color,offset=0){poly(Array.from({length:k*2},(_,i)=>{
  const a=i*Math.PI/k+offset,rad=r*(i%2?.435:1);
  return [x+rad*Math.sin(a),y-rad*Math.cos(a)]
}),color)}
function logoCaixa(x,y,s){
  save(()=>{c.translate(x,y);c.scale(s,s);
    path('M-108 -37 Q-79 -34 -17 -27 Q-24 -81 -15 -109 Q-8 -120 -5 -103 Q-1 -69 11 -38 C31 -42 65 -67 103 -70 Q81 -36 26 -6 C41 19 67 64 67 82 C58 89 16 46 -3 17 L-70 95 C-88 101 -72 49 -30 -7 Q-97 -11 -108 -37Z','#1770bc');
    dot(68,47,23,'#d72426');dot(40,90,14,'#eeb126')})
}
function logoOpel(x,y,s,col){save(()=>{c.translate(x,y);c.scale(s,s);ring(0,0,83,col,16);path('M-141 -25 L-15 -22 L8 1 L131 10 L140 26 L-4 22 L-24 0 L-132 -10Z',col)})}
function disc(x,y,r,col){c.beginPath();c.arc(x,y,r,0,TAU);c.fillStyle=col;c.fill()}
function swoosh(x,y,s,fill,outline,w){save(()=>{c.translate(x,y);c.scale(s,s);path('M0 96 C-12 71 6 28 48 -4 C28 56 47 70 95 62 L365 4 Q364 7 362 8 L90 105 C56 117 14 120 0 96Z',fill,outline,w)})}
// Perfil del fondo oeste, de izquierda a derecha desde el césped.
base(0,'#f4cf4b',()=>{
  rect(-16,6,tw,6,'#df761d');rect(-16,242,tw,7,'#df761d');
  text('SANTA LUCÍA',800,127,1440,193,'#b72519','bold 196px "Times New Roman"',0,2.0);
});
base(1,'#f5efdd',()=>{
  line(0,16,1600,16,'#b7a584',5);line(0,238,1600,238,'#b7a584',5);
  text('VICHY CATALAN',800,132,1498,177,'#252126','bold 194px "Times New Roman"',0,1.6);
});
base(2,white,()=>{
  // Concesionario con emblema de anillo y disco azul.
  path('M80 49 Q120 -3 162 50 L220 145 Q163 232 86 186 L48 119Z','#10754a');
  path('M69 86 Q158 43 182 81 L157 102 Q117 83 65 121Z',white);
  path('M85 133 Q154 91 179 125 L160 146 Q124 117 85 155Z',white);
  text('PANAMOTOR',785,136,1073,130,'#263431','bold 172px "Helvetica Neue"',.15,1);
  ellipse(1450,132,122,70,'#18447c',ink,4);ellipse(1450,132,116,63,null,white,4);
  text('Ford',1453,135,195,92,white,'italic 164px "Brush Script MT"',.12,4);
});
base(3,'#0c2440',()=>{
  path('M249 132 Q411 47 567 111 Q725 180 813 109 Q732 214 583 159 Q447 89 249 132Z','#65aab8');
  text('Movi',573,125,733,159,'#1d93bc','180px "Times New Roman"',.18,2);
  text('Star',1195,124,572,168,'#66a569','italic 180px "Times New Roman"',.06,2.5);
  star(1499,53,37,4,'#72b875',.44);
});
base(4,'#af1926',()=>{
  line(0,15,1600,15,'#efca78',3);line(0,240,1600,240,'#efca78',3);
  star(123,128,106,5,'#f6cd61');star(123,128,75,5,'#f8e594');
  text('Estrella Damm',918,133,1277,160,'#5f1123','bold 180px Georgia',.08,2);
  text('Estrella Damm',911,127,1277,160,white,'bold 180px Georgia',.08,2);
});
base(5,'#10161a',()=>{
  text('PUMA',677,136,905,186,white,'210px Impact',.02,5);
  path('M1169 205 Q1205 165 1235 148 C1291 140 1205 90 1160 60 Q1135 48 1134 22 Q1150 19 1166 41 C1208 83 1225 82 1278 81 Q1308 85 1333 74 L1378 49 L1394 26 L1414 44 L1459 51 L1445 67 L1402 69 L1455 84 L1476 108 L1405 99 L1361 109 Q1311 141 1276 157 L1254 192 L1197 203 L1191 218 L1164 217Z',white)
});
base(6,'#192028',()=>{
  logoCaixa(228,131,.96);
  text('”la Caixa”',958,128,1127,172,white,'bold 200px "Times New Roman"',0,2);
});
base(7,'#f8f6ef',()=>{
  ellipse(175,127,135,84,null,red,15);ellipse(175,125,38,82,null,red,16);ellipse(175,92,117,38,null,red,14);
  text('TOYOTA',968,129,1160,154,red,'176px "Arial Black"',0,1.5);
});
base(8,'#f7d752',()=>{
  logoOpel(295,128,1.03,ink);
  text('OPEL',975,132,985,174,ink,'bold 187px "Helvetica Neue"',-.01,3);
});
base(9,'#b92426',()=>{
  rect(-16,12,tw,5,'#edb1a5');rect(-16,238,tw,5,'#edb1a5');
  text('el Periódico',800,128,1438,180,white,'bold 200px "Times New Roman"',0,2.6)
});
base(10,'#f5f1e6',()=>{
  text('FINISTERRE',763,125,1355,188,'#a6272e','bold 190px "Arial Narrow"',0,3);
  path('M1460 39 L1571 39 L1571 151 L1512 216 L1459 155Z','#a6272e');
  text('F',1513,104,67,93,white,'bold 160px "Times New Roman"');
});
base(11,'#27528d',()=>{
  rect(-16,226,tw,9,'#a3c4d6');
  text('Caixa de Sabadell',800,125,1480,157,white,'bold 200px "Times New Roman"',0,1);
});
base(12,'#18191e',()=>{swoosh(471,22,1.79,white)});
base(13,'#b12728',()=>{
  text('CAIXA DE TERRASSA',799,128,1491,167,white,'185px "Times New Roman"',0,2);
});
base(14,white,()=>{
  path('M414 183 Q633 105 1191 177 Q845 192 465 242Z','#154180');
  text('DANI',800,116,875,156,'#c42c2e','183px Impact',.075,2);
});
base(15,'#edcf69',()=>{
  text('OPEL',181,128,274,113,ink,'bold 150px Arial',0,3);
  logoOpel(446,127,.74,ink);text('MOTOR REPRIS',1066,130,982,157,ink,'160px Impact',0,1)
});
// Últimas dos filas: lona en el césped, tinta tampográfica del balón, parche de la bolsa.
base(16,white,()=>{text('OPEL',684,126,1110,220,ink,'bold 189px Arial',0,5);logoOpel(1371,128,.98,ink)});
base(17,'#17191f',()=>{logoCaixa(235,126,1.07);text('”la Caixa”',957,129,1145,188,white,'bold 193px "Times New Roman"',0,3)});
base(18,white,()=>{});
base(19,white,()=>{});
function arctype(word,x,y,r,start,end,size,col,font='bold 109px Arial'){
  const dir=end>start ? 1 : -1;
  Array.from(word).forEach((ch,i)=>{
    const a=start+(end-start)*(i+.5)/word.length;
    save(()=>{c.translate(x+r*Math.sin(a),y-r*Math.cos(a));c.rotate(a+(dir<0?Math.PI:0));
      c.fillStyle=col;c.font=font;c.textAlign='center';c.textBaseline='middle';c.scale(size/100,size/100);c.fillText(ch,0,0)})
  })
}
save(()=>{
  c.translate(0,th*5);rect(0,0,cols*tw,th,white);
  const x=144,y=144;
  ring(x,y,125,ink,3);ring(x,y,95,ink,2);
  arctype('BALÓN OFICIAL DE LA LFP',x,y,110,-1.49,1.49,17,ink);
  arctype('TEMPORADA 96-97',x,y,110,4.50,1.79,19,ink);
  text('NK',x,87,75,43,ink,'bold 175px Arial');text('850',x,143,91,43,ink);text('GEO',x,199,112,43,ink);
  const palette=['#be2328','#ec8b29','#eec51e','#0a8e44','#1067ad','#182f75','#b63b90'];
  for(let j=0;j<7;j++){
    const start=j*TAU/7-1.4, end=start+TAU/7-.12;
    c.beginPath();c.arc(435,119,96,start,end);c.arc(435,119,52,end-.14,start-.14,true);c.closePath();
    c.fillStyle=palette[j];c.fill();
  }
  disc(435,119,37,'#e2e2dc');ring(435,119,37,ink,2);
  for(let i=0;i<5;i++){const a=i*TAU/5;dot(435+32*Math.cos(a),119+32*Math.sin(a),6,ink)}
  star(435,119,15,5,ink);
  text('LFP',435,248,121,47,ink);
  // Bordado del club, colores noventeros y anagrama de 1995.
  c.translate(576,0);rect(0,0,288,288,'#143669');
  const gold='#cfa650',scarlet='#b52327',ivory='#e6e0cc';
  disc(144,172,110,gold);disc(144,172,104,scarlet);disc(144,172,77,gold);disc(144,172,70,ivory);
  save(()=>{c.beginPath();c.arc(144,172,71,0,TAU);c.clip();c.translate(144,172);c.rotate(-.69);
    for(let i=-2;i<=2;i++)rect(i*43-10.5,-93,21,186,'#1a62a3')});
  arctype('RCD ESPANYOL',144,171,90,-1.61,1.61,20,ivory);
  arctype('DE BARCELONA',144,171,91,4.48,1.80,16,ivory);
  for(let j of [-1,0,1]){ellipse(144+j*35,43,28,19,scarlet,gold,7);ellipse(144+j*35,43,10,16,null,gold,3)}
  path('M87 46 Q144 79 201 46 L187 75 Q144 63 101 75Z',gold);
  line(144,4,144,25,gold,6);line(136,12,152,12,gold,5);
});
// Cuadrante de tampografía. El centro es una proyección ortográfica del balón.
save(()=>{
  c.translate(5148,1164);
  rect(-7,-7,566,566,white);
  swoosh(110,223,.92,ink,'#b6252d',8);
  c.drawImage(can,0,th*5,288,288,216,384,120,120);
  c.drawImage(can,288,th*5,288,288,216,50,120,120);
});
const file='assets/pintura-campo-97.jpg';
// Very slight pigment variation to reduce the solid digital look of large screen prints.
// Transfer bake without outside photos; the panel's larger weathering is in its shader.
const pix=c.getImageData(0,0,can.width,can.height);
let seed=19810782;
for(let i=0;i<pix.data.length;i+=4){
  seed=(Math.imul(1664525,seed)+1013904223)>>>0;
  const grain=(seed/4294967296-.5)*6.1;
  for(let j=0;j<3;j++)pix.data[i+j]+=grain;
}
c.putImageData(pix,0,0);
fs.writeFileSync(file,can.toBuffer('image/jpeg',95));
console.log(file, fs.statSync(file).size, can.width,can.height);
