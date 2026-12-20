/*
 * Reinterpretación de los anuncios de Mitre y de Gol Sud a partir de fotos de los
 * últimos partidos. Los originales de imprenta y la vista CAD no están disponibles.
 * Trabajo vectorial propio, familias locales de macOS. No se descarga ninguna imagen.
 * Regeneración opcional desde la raíz: node model/rotulos_goles.cjs
 * Las posiciones del rótulo se definen en píxeles, con el origen arriba a la izquierda.
 */
const {can,c,TAU,white,paper,ink,blue,red,save,rect,line,poly,path,ellipse,dot,ring,text,star,logoCaixa,logoOpel,disc,puma,dani,write}=require('./tinta.cjs').sheet(4,5,1024,512);
const navy='#113774', shadow='#202331', golden='#e9b745', orange='#db6c1f';
const bserif='bold 185px "Times New Roman"', slab='190px Impact', heavy='192px "Arial Black"';
const nord=(i,bg,fn)=>save(()=>{
  c.translate(i%4*1024+12,Math.floor(i/4)*512+6);
  rect(-12,-6,1024,512,bg);fn();
});
const sud=(i,bg,fn)=>save(()=>{
  c.translate(i%2*2048+16,2048+Math.floor(i/2)*256+8);
  rect(-16,-8,2048,256,bg);fn();
});
function doubleRule(col,th=6){
  for(let y of [25,475])line(12,y,988,y,col,th)
}
function swash(x,y,s){
  save(()=>{c.translate(x,y);c.scale(s,s);
   path('M0 28 C82 60 117 63 171 41 C228 22 272 2 350 21 C269 10 221 40 174 54 C98 80 62 58 0 28Z',white);
  });
}
nord(0,'#b71c29',()=>{
  text('Coca-Cola',505,235,855,239,'#741927','italic 181px "Brush Script MT"',.13,8);
  text('Coca-Cola',496,224,855,239,white,'italic 181px "Brush Script MT"',.13,7);
  swash(48,300,2.42);
  path('M66 387 Q190 340 348 395 L427 431 Q223 338 66 387Z',white);
});
nord(1,'#145496',()=>{
  line(32,48,968,48,'#c4d5dd',5);line(32,452,968,452,'#c4d5dd',5);
  text('R.C.D.',500,145,399,93,white,bserif);
  text('ESPANYOL',500,310,844,149,white,bserif,0,2);
});
nord(2,'#b71e30',()=>{
  star(202,242,150,8,golden,.29);disc(202,242,77,'#b71e30');star(202,242,67,6,white,.14);
  text('Caixa de',619,161,494,108,white,bserif);
  text('Sabadell',628,311,620,139,white,bserif);
});
nord(3,'#275b71',()=>{
  rect(-12,275,1024,239,'#1c212a');
  path('M86 158 Q207 35 323 170 Q287 273 235 213 L133 126 L93 180Z',white);
  path('M123 157 L217 238 L191 248 Q141 235 123 157Z',golden);
  text('VIATGES',498,382,790,138,white,bserif,.09,2);
  path('M348 207 Q570 93 762 115 C618 121 503 172 348 217Z',golden);
  path('M371 232 Q567 153 734 138 Q574 163 370 239Z',white);
  path('M685 117 L795 99 L853 44 L875 46 L848 91 L913 81 Q934 80 941 88 Q923 105 907 107 L847 124 L816 179 L795 185 L802 132 L724 145 L688 131Z',white);
});
nord(4,'#f5efdf',()=>{
  doubleRule('#8e653e',5);
  save(()=>{c.translate(176,230);
    path('M-8 -42 Q-32 -118 -100 -130 Q-115 -55 -31 -39 Q-88 -36 -111 -9 Q-60 27 -20 -11 L-15 22 L10 23 L5 -55 Q66 -58 95 -128 Q45 -162 -8 -42Z','#4f6d45');
    for(let y=0;y<4;y++)for(let x=0;x<4-y;x++)disc((x-(3-y)*.5)*37,y*34+16,20,'#905644');
  });
  text('CAVA',609,242,624,176,'#614435',bserif,0,2);
  line(282,369,924,369,'#b29a65',6);
  poly([[607,356],[633,369],[607,384],[581,369]],'#ae854e');
});
nord(5,'#9a2624',()=>{
  doubleRule('#dbba77',4);
  text('CAFÈS',499,109,473,117,white,'bold 178px Georgia',0,2);
  text('Saula',507,318,715,241,'#5f2025',slab,0,2.4);
  text('Saula',499,309,714,240,'#edc77f',slab,0,2.4);
});
nord(6,'#f6f2e6',()=>{
  // Siglas inclinadas, fuselaje con la corona y las dos franjas cálidas.
  save(()=>{c.translate(386,55);c.transform(1,0,-.40,1,0,0);
    rect(49,18,63,210,'#b32a26');
    path('M124 18 L236 18 Q291 19 291 68 Q291 102 265 111 Q297 119 300 162 Q300 228 236 228 L124 228 Z','#b32a26');
    path('M165 56 H212 A21 21 0 0 1 212 98 H165Z M165 139 H218 A23 23 0 0 1 218 185 H165Z','#f6f2e6');
    rect(48,113,250,12,'#efb521');rect(48,95,240,10,'#e67827');
    for(let i=0;i<3;i++)ellipse(169+i*26,-9,19,13,null,'#c99b4d',5);
    line(151,4,235,4,'#c99b4d',6);
  });
  text('IBERIA',499,368,785,146,'#af2024','bold 190px "Helvetica Neue"',.39,5.1);
});
nord(7,'#121618',()=>{
  text('PUMA',427,356,708,220,white,slab,0,5);
  puma(503,31,1.08,.92);
});
nord(8,'#0c283a',()=>{
  path('M70 291 Q268 172 452 253 Q595 316 723 169 Q611 365 445 294 Q280 231 70 291Z','#338698');
  text('Movi',330,244,456,156,'#3e9ecc','185px "Times New Roman"',.16,3);
  text('Star',714,238,370,153,'#69b983','italic 185px "Times New Roman"',.075,3);
  star(925,180,43,4,'#70c193',.27);
});
nord(9,'#edcd52',()=>{
  path('M449 55 H568 V139 Q564 182 506 205 Q448 181 449 139Z','#b52c20');
  line(510,74,510,169,'#efcf68',10);line(475,109,545,109,'#efcf68',9);
  text('SANTA LUCÍA',499,297,876,126,'#a92521',bserif,0,2);
  line(200,411,795,411,'#b14728',5);
});
nord(10,'#f0ede1',()=>{
  ellipse(503,263,456,182,null,'#b12928',9);
  ellipse(503,263,443,169,null,'#b12928',3);
  text('Ferrex',513,245,703,185,'#b92325','italic bold 193px Georgia',.07,3);
  star(184,120,32,4,'#b92325',.27);
});
nord(11,'#f5efe0',()=>{
  text('CEVASA',484,197,754,130,'#194175','bold 193px Georgia',.14,2.3);
  for(let y of [321,356,383])line(167,y,844,y,'#2b4f75',y===321?10:4);
});
nord(12,white,()=>{dani(12,0,970,488)});
// Copia de reserva para las bocas de 3:1, aligerada para la lectura a distancia.
nord(13,white,()=>{dani(12,0,970,488)});
nord(14,white,()=>{});nord(15,white,()=>{});
sud(0,'#123a77',()=>{
  line(8,8,2007,8,white,6);line(8,232,2007,232,white,6);
  line(8,8,8,232,white,6);line(2007,8,2007,232,white,6);
  ellipse(228,119,119,100,'#e0be65',white,4);
  ellipse(228,119,102,87,'#c94b32',white,4);
  ellipse(228,119,79,69,'#174275',golden,6);
  for(let i=0;i<8;i++){
    const a=i*TAU/8;
    ellipse(228+89*Math.cos(a),119+77*Math.sin(a),5,4,white);
  }
  text('B',229,121,85,94,white,bserif,.04);
  text('Buckler',1126,128,1395,173,'#081b3c',bserif,.09,4);
  text('Buckler',1118,122,1395,173,white,bserif,.09,4);
});
sud(1,'#f0d15f',()=>{
  logoOpel(408,120,1.03,ink);
  text('OPEL',1208,122,1098,168,ink,'bold 185px "Helvetica Neue"',0,4);
});
sud(2,'#133b70',()=>{
  text('Auto-Reprís',1007,122,1610,160,white,'bold 180px "Helvetica Neue"',.145,3);
  for(let y of [16,225])line(20,y,1996,y,'#a4b4c6',3);
});
sud(3,white,()=>{dani(420,3,1170,231)});
write('assets/pintura-goles-97.jpg');
