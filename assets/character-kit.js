/* Original stylized character kit. Descriptors only; no Three.js / browser globals required. */
function createGateHero(spec = {}) {
  const o = {kind:'sword',armor:'#245d65',dark:'#15283d',trim:'#c8a45b',cloth:'#8c293d',light:'#b3fff0',pose:false,...spec};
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
  if(o.kind==='sword') head.push(plate([[-.03,0],[.03,.14],[.06,.37],[-.02,.52],[-.015,.34],[-.1,.16]],[.29,2.22,0],.09,o.trim,{mx:1}));
  if(o.kind==='space') head.push({s:'torus',d:[.37,.035],p:[0,1.94,0],r:[90,0,0],...metal(o.trim)},
    box([.12,.2,.14],[.42,1.95,0],o.armor,{mx:1}),{s:'tube',pts:[[.4,2,.02],[.45,2.25,.04],[.43,2.4,.02]],d:[.015],c:o.trim});
  if(o.kind==='candy') head.push(...[-1,0,1].map(x=>({s:'sphere',d:[.19,.2,.22],p:[x*.19,2.3,.01],c:'#fff0da',m:'cloth',rough:.92})),box([.54,.12,.5],[0,2.22,0],o.trim));
  const scarf=[{s:'torus',d:[.21,.075],p:[0,1.62,0],c:o.cloth,m:'cloth',rough:.9},
    {s:'group',p:[-.14,1.63,.08],a:{swing:[6,6,10],f:1.7},c:[
      plate([[0,.06],[-.26,.13],[-.58,.06],[-.92,.17],[-1.02,.06],[-.7,-.05],[-.42,-.1],[-.1,-.04]],[0,0,0],.018,o.cloth,{m:'cloth',rough:.95}),
      edge([[-.05,0,-.025],[-.42,-.04,-.025],[-.7,.01,-.025]],o.trim,.008)]}];
  const weapon=o.kind==='space'?[box([.15,.2,.7],[.42,1,-.28],o.dark),box([.07,.08,.34],[.42,1,-.78],o.trim)]:
    o.kind==='candy'?[{s:'cyl',d:[.1,.1,.6],p:[.45,.98,-.15],r:[65,0,0],c:'#b77b48',m:'wood'},box([.15,.09,.7],[0,1.1,.25],o.trim,{r:[0,0,-25]})]:
    [{s:'group',p:[.09,1.2,.28],r:[0,0,-27],c:[
      plate([[-.065,0],[.065,0],[.05,.72],[0,.95],[-.05,.72]],[0,0,0],.035,'#b8d8df',{m:'silver'}),
      box([.32,.06,.1],[0,-.02,0],o.trim),box([.055,.22,.06],[0,-.15,0],o.cloth),gem([0,-.28,0],.045)]}];
  if(o.kind==='sword') weapon.push({s:'group',p:[0,.1,.3],r:[-90,0,0],c:[
    plate([[-.09,-.6],[.09,-.6],[.075,.8],[0,1.08],[-.075,.8]],[0,0,0],.04,'#c9e4e9',{m:'silver'}),
    box([.38,.06,.08],[0,-.58,0],o.trim),box([.06,.26,.06],[0,-.76,0],o.cloth)]});
  const backpack=o.kind==='space'?[box([.38,.42,.24],[0,1.3,.3],o.armor),...[-1,1].map(x=>({s:'cyl',d:[.09,.1,.35],p:[x*.22,1.24,.35],...metal(o.trim)})),box([.18,.08,.02],[0,1.36,.44],o.light,{e:.4})]:[];
  return [leg(-1),leg(1),...torso,arm(-1),arm(1),shoulder(-1),shoulder(1),...head,...scarf,...weapon,...backpack];
}
if (typeof window !== 'undefined') window.GateCharacterKit = {createHero:createGateHero};
