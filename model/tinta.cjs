/* Herramientas vectoriales de la rotulación de Sarrià. Node + @napi-rs/canvas. */
const { createCanvas, Path2D } = require('@napi-rs/canvas');
const fs = require('node:fs');
function sheet(cols,rows,tw,th){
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
function dani(x,y,w,h){
  const navy='#113774';
  save(()=>{c.translate(x,y);c.scale(w/1000,h/500);
    // El dibujo de los vomitorios es el de la década de 1990, con cinta y filete bajo.
    path('M55 151 L190 172 L199 350 L55 328Z','#e2a523');
    path('M57 191 L196 213 L204 253 L56 231Z','#b42a27');
    path('M56 275 L195 293 L202 335 L56 315Z','#b42a27');
    path('M106 400 Q461 345 933 387 L940 414 C650 389 398 393 106 421Z',navy);
    text('DANI',529,247,705,333,'#2e354f','200px Impact',.025,5);
    text('DANI',521,239,705,333,'#b5292d','200px Impact',.025,2.5);
    rect(900,99,48,17,'#b5292d');rect(900,130,48,17,'#b5292d');
    rect(900,161,48,17,'#b5292d');
  })
}
function puma(x,y,sx,sy){
  save(()=>{c.translate(x,y);c.scale(sx,sy);
    path('M83 48 L91 25 L106 43 Q140 40 173 61 Q216 88 249 95 Q283 99 300 115 C330 103 329 85 354 73 C383 59 405 59 421 18 Q425 7 435 10 C446 15 440 29 434 40 C414 77 390 69 361 96 Q342 124 317 136 Q323 149 316 166 L354 199 L380 252 L405 271 Q408 286 387 282 L366 273 L332 224 L275 199 L262 177 Q235 174 212 153 L177 140 Q153 128 130 127 L109 126 Q85 132 49 146 L17 146 Q2 142 5 133 Q9 124 26 124 L95 103 L52 104 Q31 107 17 100 L8 89 Q8 76 29 83 L80 82 L68 74 L58 75 Q46 71 52 60 L69 57Z',white);
    path('M294 141 Q330 169 358 164 L397 194 L429 210 Q437 219 427 225 L400 220 L354 192 Q336 193 311 181Z',white);
    disc(72,65,3.2,ink);
  });
}
function write(file){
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
}
return {can,c,TAU,white,paper,ink,blue,red,save,rect,line,poly,path,ellipse,dot,ring,text,base,star,logoCaixa,logoOpel,disc,swoosh,puma,dani,write};
}
module.exports={sheet};
