/* Original stylized character kit. Descriptors only; no Three.js / browser globals required. */
function createGateHero(spec = {}) {
  const o = {kind:'sword',armor:'#245d65',dark:'#15283d',trim:'#c8a45b',cloth:'#8c293d',light:'#b3fff0',pose:false,...spec};
  if(o.kind==='sword') return createJadeRider(o);
  const metal=(c,more={})=>({c,m:'metal',rough:.43,metal:.58,...more});
  const plate=(pts,p,depth,c,more={})=>({s:'extrude',pts,p,depth,bevel:.025,...metal(c),...more});
  const edge=(pts,c=o.trim,r=.012,more={})=>({s:'tube',pts,d:[r],...metal(c),...more});
  const box=(d,p,c,more={})=>({s:'box',d,p,rd:.04,...metal(c),...more});
  const gem=(p,size=.1)=>({s:'octa',d:[size,size*1.35,size*.5],p,...metal(o.light,{m:'jade',rough:.2,metal:.12})});
  const finger=(x,y,z,r=0)=>({s:'capsule',d:[.027,.1],p:[x,y,z],r:[r,0,0],...metal(o.dark)});
  const hand=[box([.15,.16,.12],[0,-.44,0],o.dark),...[-.05,0,.05].map(x=>finger(x,-.55,-.01))];
  const arm=(side)=>({s:'group',p:[side*.34,1.45,0],r:o.pose?(side>0?[-35,-15,-53]:[28,0,18]):[-8,0,side*-13],a:o.pose?null:{swing:[7,0,3],f:2},c:[
    {s:'capsule',d:[.09,.35],p:[0,-.15,0],c:o.dark,m:'cloth',rough:.9},
    box([.21,.23,.22],[0,-.3,0],o.armor),edge([[-.1,-.35,-.13],[0,-.4,-.14],[.1,-.35,-.13]]),...hand]});
  const leg=(side)=>({s:'group',p:[side*.16,.78,0],r:o.pose?[side>0?-22:15,0,side*5]:[0,0,0],c:[
    {s:'capsule',d:[.115,.4],p:[0,-.15,0],c:o.dark,m:'cloth',rough:.9},
    box([.22,.29,.23],[0,-.28,0],o.armor),gem([0,-.23,-.13],.055),
    box([.24,.2,.34],[0,-.52,-.06],o.dark),edge([[-.11,-.43,-.23],[0,-.39,-.25],[.11,-.43,-.23]])]});
  const shoulder=side=>({s:'group',p:[side*.34,1.5,0],r:[0,0,side*-12],c:[
    plate([[-.18,.02],[-.15,.19],[.04,.26],[.27,.15],[.2,-.12],[.02,-.19]], [0,0,0],.32,o.trim),
    plate([[-.13,.03],[-.1,.14],[.04,.2],[.21,.12],[.15,-.07],[.02,-.12]],[0,.01,-.04],.32,o.armor),
    plate([[-.13,.03],[-.1,.14],[.04,.2],[.21,.12],[.15,-.07],[.02,-.12]],[0,.01,.07],.26,o.armor),
    {s:'sphere',d:[.16,.12,.17],p:[.02,.06,0],...metal(o.armor)},
    edge([[-.08,.12,-.23],[.02,.05,-.23],[.13,.12,-.23]],o.trim,.008)]});
  const torso=[
    box([.48,.56,.32],[0,1.22,0],o.dark),
    plate([[-.26,.2],[-.14,.28],[.14,.28],[.26,.2],[.19,-.22],[0,-.31],[-.19,-.22]],[0,1.22,-.14],.14,o.trim),
    plate([[-.2,.17],[-.12,.22],[.12,.22],[.2,.17],[.14,-.18],[0,-.24],[-.14,-.18]],[0,1.22,-.24],.08,o.armor),
    {s:'sphere',d:[.19,.22,.11],p:[0,1.24,-.26],...metal(o.armor)},
    gem([0,1.35,-.39],.10),box([.53,.11,.37],[0,.99,0],o.trim),gem([0,.99,-.22],.075),
    ...[-1,1].map(side=>plate([[-.1,.08],[.13,.04],[.19,-.36],[0,-.43],[-.15,-.24]],[side*.22,.85,0],.15,o.dark,{r:[0,side*-15,side*-15]})),
    ...[-1,1].map(side=>plate([[-.06,.1],[.07,.09],[.12,-.4],[0,-.48],[-.08,-.38]],[side*.11,.88,-.22],.025,'#e4ddc8',{m:'cloth',rough:.9})),
    // A large, readable back emblem on the cloak is retained at gameplay scale.
    {s:'group',p:[0,1.46,.2],a:{swing:[7,0,5],f:1.5},c:[
      {s:'cloth',d:[.54,1.03],flare:1.24,curve:.25,fold:.05,p:[0,0,.07],c:o.armor,m:'cloth',rough:.88},
      edge([[-.24,-.04,.09],[-.32,-.5,.23],[-.24,-1,.36]],o.trim,.014,{mx:1}),gem([0,-.34,.2],.15)]}
  ];
  const head=[
    {s:'sphere',d:[.37,.36,.34],p:[0,1.94,0],seg:40,...metal(o.dark)},
    plate([[-.31,.05],[-.2,.13],[0,.1],[.2,.13],[.31,.05],[.29,-.13],[0,-.3],[-.29,-.13]],[0,1.95,-.23],.11,o.trim),
    plate([[-.27,.03],[-.16,.09],[0,.06],[.16,.09],[.27,.03],[.24,-.11],[0,-.25],[-.24,-.11]],[0,1.95,-.31],.07,o.dark),
    plate([[-.23,.015],[-.04,-.035],[-.07,-.09],[-.2,-.06]],[0,1.98,-.36],.018,o.light,{e:.8,bevel:.006,m:'glow',mx:1}),
    plate([[-.07,.13],[0,.24],[.07,.13],[0,0]],[0,2.15,-.29],.04,o.trim),gem([0,2.28,-.34],.09),
    ...[-.2,0,.2].map(x=>edge([[x*.4,2.28,-.06],[x*.8,2.25,.2],[x,2.08,.32]],o.trim,.009)),
    box([.13,.25,.15],[.34,1.9,.01],o.armor,{mx:1,r:[0,0,12]}),
    plate([[-.25,.15],[0,.25],[.25,.15],[.2,-.12],[0,-.22],[-.2,-.12]],[0,1.98,.26],.1,o.dark),
    edge([[-.21,2.12,.33],[0,2.2,.34],[.21,2.12,.33]],o.trim,.014),
    edge([[-.18,1.94,.34],[0,1.86,.37],[.18,1.94,.34]],o.trim,.012)
  ];
  if(o.kind==='space') head.push({s:'torus',d:[.37,.035],p:[0,1.94,0],r:[90,0,0],...metal(o.trim)},
    box([.12,.2,.14],[.42,1.95,0],o.armor,{mx:1}),{s:'tube',pts:[[.4,2,.02],[.45,2.25,.04],[.43,2.4,.02]],d:[.015],c:o.trim});
  if(o.kind==='candy') head.push(...[-1,0,1].map(x=>({s:'sphere',d:[.19,.2,.22],p:[x*.19,2.3,.01],c:'#fff0da',m:'cloth',rough:.92})),box([.54,.12,.5],[0,2.22,0],o.trim));
  const scarf=[{s:'torus',d:[.21,.075],p:[0,1.62,0],c:o.cloth,m:'cloth',rough:.9},
    {s:'group',p:[-.14,1.63,.08],a:{swing:[6,6,10],f:1.7},c:[
      plate([[0,.06],[-.26,.13],[-.58,.06],[-.92,.17],[-1.02,.06],[-.7,-.05],[-.42,-.1],[-.1,-.04]],[0,0,0],.018,o.cloth,{m:'cloth',rough:.95}),
      edge([[-.05,0,-.025],[-.42,-.04,-.025],[-.7,.01,-.025]],o.trim,.008)]}];
  const weapon=o.kind==='space'?[box([.15,.2,.7],[.42,1,-.28],o.dark),box([.07,.08,.34],[.42,1,-.78],o.trim)]:
    [{s:'cyl',d:[.1,.1,.6],p:[.45,.98,-.15],r:[65,0,0],c:'#b77b48',m:'wood'},box([.15,.09,.7],[0,1.1,.25],o.trim,{r:[0,0,-25]})];
  const backpack=o.kind==='space'?[box([.38,.42,.24],[0,1.3,.3],o.armor),...[-1,1].map(x=>({s:'cyl',d:[.09,.1,.35],p:[x*.22,1.24,.35],...metal(o.trim)})),box([.18,.08,.02],[0,1.36,.44],o.light,{e:.4})]:[];
  return [leg(-1),leg(1),...torso,arm(-1),arm(1),shoulder(-1),shoulder(1),...head,...scarf,...weapon,...backpack];
}
if (typeof window !== 'undefined') window.GateCharacterKit = {createHero:createGateHero};

// Small shared vocabulary for heroes, beasts, regalia and scenery.
// All measurements are local to the rig. Front is -Z.
const GateForms = {
  shell:(sections,c,m='metal',extra={})=>({s:'loft',sections,c,m,rough:m==='metal'?.32:undefined,metal:m==='metal'?.58:undefined,...extra}),
  seam:(pts,c,r=.015,extra={})=>({s:'tube',pts,d:[r],c,m:'metal',metal:.57,seg:7,tseg:12,...extra}),
  stone:(p,w,c,extra={})=>({s:'octa',d:[w,w*1.4,w*.67],p,c,m:'jade',...extra}),
  oval:(p,d,c,m='metal',extra={})=>({s:'sphere',p,d,c,m,seg:18,metal:m==='metal'?.54:undefined,...extra}),
  panel:(pts,p,c,extra={})=>({s:'extrude',pts,p,depth:.028,bevel:.009,c,m:'metal',metal:.56,...extra})
};
function createJadeRider(o){
  const {shell,oval,seam,stone,panel}=GateForms;
  const {dark:ink,cloth:red,light:ice}=o, jade=o.armor==='#245d65'?'#198783':o.armor,
    gold=o.trim==='#c8a45b'?'#ffc369':o.trim,hi='#ffedb0',rim='#8f5328',steel='#44526d',deep='#0b1328',cloth='#f4e5bb';
  const pair={mx:1},glint={mx:1,e:1};
  const jewel=(y,z,r)=>[stone([0,y,z],r,gold,{m:'metal',metal:.5}),stone([0,y,z+Math.sign(z)*r*.36],r*.72,'#31d8bf')];
  const crown=[
    // Ribbed dome and overlapping occipital plates follow the curvature of the skull.
    shell([[0,1.59,0,.22,.21],[0,1.72,0,.396,.35],[0,1.98,0,.453,.42,steel],
      [0,2.18,.015,.401,.37],[0,2.32,.05,.285,.24,steel],[0,2.42,.08,.062,.067]],ink,'metal',{flute:.026,lobes:9,seg:54}),
    ...[.32,.8,1.28].map((a,i)=>seam([[.05*Math.sin(a),2.41,.09+.05*Math.cos(a)],
      [.284*Math.sin(a),2.327,.05+.241*Math.cos(a)],[.408*Math.sin(a),2.17,.016+.37*Math.cos(a)],
      [.447*Math.sin(a),2,.425*Math.cos(a)]],i===1?gold:deep,.012,pair)),
    ...[0,1,2].flatMap(i=>{
      const y=1.72+i*.115,z=.395+i*.023;
      const line=[[0,y-.09,z-.02],[.19,y-.04,z-.04],[.36,y+.04,z-.15],[.43,y+.12,.07]];
      return [shell(line.map(([x,h,d],j)=>[x,h+.055,d,.08,.041,j===3?steel:ink]),ink,'metal',{mx:1,axis:[0,1,0]}),seam(line,i===2?gold:'#9f8652',.014,pair)];
    }),
    ...jewel(1.965,.462,.088),
    // Broad roots, recurve and bright tapered tips.
    shell([[.345,1.92,0,.082,.105,rim],[.431,2.084,-.016,.126,.094,gold],[.479,2.225,0,.091,.068,hi],
      [.462,2.332,.03,.061,.044,gold],[.398,2.436,.063,.044,.036],[.374,2.51,.075,.024,.018,hi],[.412,2.61,.079,.004,.004]],gold,'metal',{...pair,seg:10}),
    seam([[.375,1.96,.075],[.475,2.15,.08],[.49,2.26,.076],[.403,2.43,.1]],rim,.011,pair),
    shell([[.31,1.64,-.18,.038,.034],[.379,1.83,-.12,.096,.143],[.387,2.055,-.08,.063,.1]],steel,'metal',pair),
    oval([0,1.954,-.257],[.37,.306,.228],deep,'metal'),
    shell([[0,1.635,-.338,.034,.045],[0,1.74,-.334,.23,.16,steel],[0,1.84,-.332,.309,.155],[0,1.89,-.33,.318,.135]],steel,'metal',{seg:8}),
    seam([[0,1.652,-.373],[.243,1.764,-.381],[.335,1.948,-.312],[.36,2.106,-.264]],gold,.025,pair),
    seam([[0,2.015,-.478],[.128,2.112,-.444],[.305,2.19,-.314],[.395,2.112,-.198]],gold,.034,pair),
    panel([[.038,-.036],[.144,.015],[.26,.054],[.193,-.008],[.093,-.039]],[0,1.973,-.513],ice,{...glint,bevel:.006,r:[0,-14,0]}),
    // Inlaid temple arc, visor cheek plates and split central ridge.
    seam([[.015,2.141,-.434],[.118,2.157,-.411],[.26,2.219,-.309],[.362,2.15,-.23]],hi,.012,pair),
    seam([[0,1.66,-.401],[0,1.732,-.503],[0,1.824,-.493],[0,1.905,-.48]],'#afbed0',.012),
    seam([[.025,1.825,-.497],[.099,1.869,-.483],[.206,1.914,-.426],[.277,1.95,-.36]],deep,.018,pair),
    shell([[0,2.031,-.48,.008,.013],[0,2.155,-.395,.048,.069],[0,2.32,-.197,.031,.021],[0,2.423,.051,.012,.009]],gold,'gold'),
    ...jewel(2.17,-.441,.135)
  ];
  const body=[
    shell([[0,.735,0,.32,.226],[0,1,0,.23,.185],[0,1.36,0,.364,.261,steel],[0,1.57,0,.276,.198]],ink),
    ...[1.09,1.235,1.385].map((y,i)=>seam([[0,y,-.264],[.176,y+.069,-.217],[.305,y+.133,-.123]],i===2?gold:steel,.022,pair)),
    ...jewel(1.355,-.284,.104),
    {s:'torus',d:[.253,.05],p:[0,.983,0],r:[90,0,0],c:red,m:'silk'},...jewel(.975,-.291,.095),
    shell([[.075,.418,-.314,.027,.026],[.137,.55,-.25,.119,.038],[.121,.92,-.189,.092,.039]],cloth,'silk',pair),
    seam([[.043,.552,-.31],[.078,.43,-.33],[.247,.545,-.277],[.227,.882,-.194]],gold,.013,pair),
    ...[0,1].map(i=>shell([[.213,.58+i*.148,0,.201,.239,gold],[.21,.608+i*.148,0,.201,.232],
      [.16,.792+i*.148,0,.144,.19]],ink,'metal',pair)),
    // Wide pauldrons, upturned outside points, engraved trim on both faces.
    shell([[.291,1.524,0,.122,.146],[.393,1.501,0,.188,.218],[.52,1.529,0,.166,.222],[.663,1.648,.01,.072,.134],[.724,1.748,.023,.008,.021]],jade,'jade',{...pair,axis:[0,1,0]}),
    ...[-1,1].flatMap(z=>[
      seam([[.269,1.43,z*.13],[.407,1.347,z*.154],[.586,1.443,z*.167],[.71,1.721,z*.046]],gold,.028,pair),
      seam([[.367,1.511,z*.22],[.468,1.47,z*.221],[.549,1.536,z*.217],[.505,1.569,z*.222]],'#8bd5ab',.013,pair)]),
    shell([[.428,1.617,.011,.091,.11],[.546,1.722,.017,.068,.07],[.579,1.814,.021,.003,.012]],jade,'jade',pair),
    ...[0,1].map(i=>({s:'torus',d:[.295,.091-i*.012],p:[0,1.563+i*.096,0],r:[87,0,i?7:-7],c:red,m:'silk'}))
  ];
  const legs=[-1,1].map(side=>({s:'group',p:[side*.114,.811,side*.142],r:[side*13,side*-15,side*5],a:o.pose?null:{swing:[1,0,1],f:.88,turn:[side*3,-4,-5]},c:[
    shell([[0,-.54,0,.116,.12],[0,-.35,-.024,.121,.125],[0,-.27,-.052,.147,.136,gold],[0,-.234,-.049,.145,.142],[0,.03,0,.128,.118]],ink),
    oval([0,-.557,-.052],[.139,.118,.215],steel),
    shell([[0,-.642,-.065,.126,.194],[0,-.616,-.065,.142,.209],[0,-.596,-.065,.139,.2]],gold),
    stone([0,-.293,-.186],.078,gold)]}));
  const arms=[-1,1].map(side=>({s:'group',p:[side*.397,1.46,0],r:[side>0?30:-19,0,side*(o.pose?61:33)],
    a:o.pose?null:{swing:[4,0,side*3],f:1.3,turn:[side*-12,8,9],cast:side>0?[27,-14,12]:[-11,8,-9]},c:[
    shell([[0,-.49,0,.087,.091],[0,-.44,0,.104,.102,gold],[0,-.405,0,.104,.106],[0,-.28,0,.139,.125,steel],[0,-.26,0,.14,.127,gold],[0,-.224,0,.121,.122],[0,0,0,.104,.103]],ink),
    oval([0,-.535,0],[.106,.12,.102],ink),
    ...[-1,0,1].map(k=>oval([k*.056,-.595,-.054],[.034,.068,.043],steel))
  ]}));
  const back=[
    {s:'group',p:[-.07,1.51,.245],a:{swing:[6,5,4],f:1.18,turn:[3,-18,-10],cast:[-6,0,2],drape:1},c:[
      {s:'cloth',d:[.653,1.084],flare:1.52,curve:.63,fold:.056,c:ink,m:'silk'},
      seam([[.302,-.05,.012],[.376,-.467,.146],[.46,-.915,.481],[.46,-1.045,.66],[.221,-1.098,.692],[0,-1.046,.654]],gold,.021,pair),
      seam([[0,-.735,.38],[.182,-.543,.256],[.239,-.402,.194],[.157,-.388,.169],[.12,-.473,.216]],gold,.018,pair),
      // Embroider the hem in local cloth coordinates so each curl follows the fold.
      ...[0,1].map(i=>{
        const points=[[.02,.96],[.125,.92],[.214,.822],[.292,.833],[.307,.894],[.26,.921],[.239,.89],
          [.267,.877],[.296,.823],[.344,.8],[.381,.83]];
        return seam(points.map(([x,v])=>{
          x-=i*.013; v+=i*.033;
          const u=x/(.653*(1+.52*v))+.5;
          return [x,-v*1.084+Math.cos(u*Math.PI*4)*.035*v*v,.63*v*v+Math.sin(u*Math.PI*6+v*2)*.056*Math.sin(v*Math.PI*.8)+.018];
        }),i?rim:gold,i?.008:.014,{...pair,tseg:28});
      }),
      ...jewel(-.448,.226,.115)
    ]},
    ...[0,1].map(i=>({s:'group',p:[-.19,1.604,.244],a:{swing:[6,8,6],f:1.5,ph:i*1.8,turn:[-7,-22-i*6,-11],cast:[3,-6,8],drape:2},c:[
      shell([[0,0,0,.084,.051],[-.28,.024,.215,.128,.044],[-.56,.066-i*.24,.378,.103,.055],
        [-.79,.03-i*.29,.577,.116,.035],[-1.011+i*.19,.14-i*.32,.693,.088,.033],[-1.247+i*.18,.067-i*.34,.809,.009,.008]],i?'#971935':'#d72c41','silk',{axis:[0,1,0]}),
      seam([[-.57,.03-i*.24,.43],[-.785,-.03-i*.29,.61],[-1.01+i*.19,.067-i*.32,.72]],gold,.011),
      ...(!i?[seam([[-.55,.086,.444],[-.631,.065,.506],[-.725,.093,.566],[-.735,.046,.573],
       [-.701,.025,.553],[-.682,.055,.533],[-.73,.104,.57],[-.786,.093,.616],[-.831,.04,.641]],hi,.012,{tseg:19})]:[])
    ]})),
    // Diagonal scabbard terminates in a visible hilt above the right shoulder.
    {s:'group',p:[.318,1.344,.346],r:[13,0,-42],c:[
      shell([[0,-.977,0,.018,.023,gold],[0,-.866,0,.071,.048],[0,.295,0,.081,.047],[0,.334,0,.084,.052,gold]],jade),
      seam([[0,-.908,.046],[0,-.34,.051],[0,.297,.049]],gold,.013),
      {s:'cyl',d:[.042,.045,.407],p:[0,.55,0],c:red,m:'leather'},
      seam([[-.239,.427,0],[-.134,.344,0],[0,.359,0],[.134,.344,0],[.239,.427,0]],gold,.035),
      stone([0,.359,.038],.061,ice),stone([0,.78,0],.071,gold)
    ]},
    {s:'group',p:[0,.121,.04],r:[-90,0,0],c:[
      panel([[-.214,-.795],[.214,-.795],[.21,1.039],[0,1.536],[-.21,1.039]],[0,0,0],'#cee5fa',{depth:.053}),
      panel([[-.077,-.799],[.077,-.799],[.064,.932],[0,1.212],[-.064,.932]],[0,0,.04],jade),
      seam([[-.33,-.899,0],[-.161,-.751,0],[0,-.805,0],[.161,-.751,0],[.33,-.899,0]],gold,.047),
      {s:'cyl',d:[.058,.062,.43],p:[0,-1.015,0],c:ink,m:'leather'},
      ...jewel(-.816,.072,.108),stone([0,-1.263,0],.083,gold),
      seam([[.134,.7,.04],[.134,-.69,.04],[.211,-1.37,.015]],ice,.014,{...glint,taper:.08})
    ]}
  ];
  return [{s:'group',a:o.pose?null:{bob:.04,f:.88},p:[0,.074,0],c:[...legs,...arms,...body,
    {s:'group',p:[0,1.66,0],a:o.pose?null:{swing:[1.5,3,0],f:.7,turn:[2,-11,5],cast:[4,2,-2]},
     c:[{s:'group',p:[0,-1.66,0],c:crown}]},...back]}];
}

// Apply once at theme construction, retaining shared sub-recipes within each tier.
// Keep authored edges and animations. Only cap dense volumes and curved accents.
function fitGateRoster(defs,limits={}){
  const cache=new WeakMap(),{sculpt=36,sphere=16,tube=12}=limits;
  function fit(p){
    if(cache.has(p))return cache.get(p);
    let q=p;
    if(Array.isArray(p))q=p.map(fit);
    else if(p.s==='group')q={...p,c:fit(p.c)};
    else if(p.s==='sculpt')q={...p,res:Math.min(sculpt,p.res||64)};
    else if(p.s==='sphere')q={...p,seg:Math.min(sphere,p.seg||26)};
    else if(p.s==='tube')q={...p,seg:Math.min(8,p.seg||10),tseg:Math.min(tube,p.tseg||24)};
    else if(p.parts)q={...p,parts:fit(p.parts)};
    cache.set(p,q);
    return q;
  }
  for(const def of defs)if(def.model)def.model=fit(def.model);
}
