// Keep rules independent from the costume. All attack durations are game seconds.
function starterGame(D, models) {
  const [hull,pearl,ink,light] = D.colors;
  const reef=D.world==='reef', orbit=D.world==='orbit';
  const sky = reef ? [['#0b344f','#79d9d0'],['#291d57','#d4939a'],['#150f39','#6889bd']]
    : orbit ? [['#040824','#686598'],['#290e34','#de837a'],['#080c28','#427ca3']]
    : [['#734889','#ffd196'],['#55378a','#fab6e9'],['#271533','#e6846c']];
  const regions = sky.map(([top,hor],i)=>({
    region:'r'+i, skyTop:top,skyHorizon:hor,skyBottom:ink,ground:ink,ground2:top,particleColor:i===1?hull:light,
    sun:i===1?'#ffefcb':'#fff4e1',light:1.53,fogNear:39,fogFar:151,clouds:orbit?0:reef?.19:.54
  }));
  const environment = {
    ...regions[0],vista:{focus:.5}, skyBottom:ink, sunDir:[-.29,.23,-1],hemiSky:'#e5f1ff',hemiGround:'#8193ad',
    groundType:reef?'water':orbit?'solid':'clouds', groundY:-12, particles:orbit?'stars':reef?'snow':'petals',
    particleCount:146,particleSize:.137,roadStyle:orbit?'metal':reef?'tiles':'planks',roadRough:reef?.36:.55,
    road:reef?'#34616d':orbit?'#444464':'#743a4d',roadTile:ink,roadLine:reef?'#578a90':orbit?'#8384a9':'#aa5c73',
    roadEdge:ink,bridge:ink,rail:pearl,railPost:hull,railGlow:light,
    far:[{kind:reef?'spire':orbit?'mesa':'mount',color:sky[0][0],base:sky[0][1],count:21,h:[38,126],x:[65,237]}],
    props:regions.map(({region},i)=>({model:models.scenery(i),regions:[region],every:41,span:164,
      x:[5.4,13],y:[-3.4,-1.3],scale:[1.64,2.48],rotY:false,stagger:14}))
  };

  const enemies = [
    {desc:'結隊出現，發射直線彈。',ttk:.53, speed:2.35,behavior:'walk',attack:{type:'shoot',every:3,dmg:4,speed:12}},
    {desc:'緩慢游移，蓄力後射出三道扇形彈。',ttk:.76,speed:1.8,behavior:'zigzag',attack:{type:'spread',count:3,every:3.7,spread:.23,dmg:3,speed:11}},
    {desc:'突然加速，橫移躲開衝撞。',ttk:.65,speed:2.7,behavior:'dash',attack:{type:'charge',every:3.7,range:29,dur:.82,dmg:6}},
    {desc:'護盾可以擊碎，留意拋射落點。',ttk:1.06,speed:1.4,shield:{hp:.33,color:'#fcbd70'},rank:'重裝',attack:{type:'lob',every:3.5,radius:1.55,dmg:7}},
    {desc:'會瞬移到別處，從新位置連發兩次。',ttk:.82,speed:2.2,blink:{every:3.7,dist:3.1},attack:{type:'shoot',count:2,every:2.9,dmg:4,speed:14}},
    {desc:'有減傷裝甲，會替附近的敵人修復。',ttk:.97,speed:1.6,armor:.16,heal:{pct:10,every:5,radius:4.5},rank:'支援',attack:{type:'slash',width:2.4,every:3.9,speed:11,dmg:6}}
  ].map((e,i)=>{
    const fx=['#ff7355','#ed8aff','#ff8d75','#ff9447','#fd5097','#db82ff'][i];
    return {id:'e'+i,name:D.enemies[i],model:models.foe(i),fly:true,flyH:1.34,radius:.76,damage:8+i,score:10+4*i,
      size:i===3?1.24:1.05,fx,...e,attack:{windup:.52,color:fx,...e.attack}};
  });
  const tactics=['橫移避開瞄準彈，看準震波的缺口。','離開落點紅圈，往沒有標記的半邊移動。','先清掉援兵，在大範圍攻擊前保留大招。'];
  const bosses = [
    ['bullets','zone','wave','barrage'],
    ['meteor','lane','sweep','bullets','wave'],
    ['summon','charge','barrage','zone','cross','meteor']
  ].map((attacks,i)=>({
    id:'b'+i,name:D.bosses[i],model:models.foe(i+6),desc:D.bossForms[i]+'。'+tactics[i],
    fly:true,flyH:[2.7,3.04,3.15][i],radius:1.16,size:2.72+.19*i,ttk:[11,13,16][i],shield:.32+.035*i,
    dmg:10+i*2,score:6000+2300*i,reward:15+6*i,attacks,atkEvery:2.3-.19*i,combo:.14+.065*i,
    minion:'e0',summonN:2,atkColor:['#ff615a','#ff81e8','#ff6d43'][i],shieldColor:light,
    fx:reef?'sonic':orbit?'orb':'petal'
  }));
  fitGateRoster(enemies,{sphere:12,tube:9});
  fitGateRoster(bosses,{sphere:16,tube:13});

  const stages = D.regions.map((name,i)=>({
    name,env:regions[i],length:[475,550,615][i],boss:bosses[i].id,reward:'core'+i, intro:tactics[i],
    story:{title:name,faction:D.bosses[i],text:D.landmarks[i]+'就在前方。'+tactics[i]},
    enemies:[{e0:4,e1:1.2},{e0:2,e1:2,e2:2,e3:.65},{e0:1,e1:1,e2:1.6,e3:1,e4:1.6,e5:.8}][i],
    waves:{every:[3.25,3.06,2.96][i],size:[2,3],patterns:[{cluster:4,column:2,line:1},{cluster:3,column:2,line:1,v:1},{cluster:3,line:1,v:2,pincer:1,swarm:1}][i]},
    hp:[1,.97,.93][i],dmg:[.75,.81,.94][i],gates:{negChance:.18+i*.075,every:73},
    events:[...(i?[{at:.29,type:i===1?'swarm':'ambush',size:1.27}]:[]),
      {at:.47,type:'treasure'},{at:.71,type:'elite',enemy:'e'+(i*2+1),rank:D.enemies[i*2+1]+'隊長'},
      {at:.88,type:'rest',dur:4}]
  }));
  const colors=['#8eeaff','#ff9352','#cf8aff'];
  const core = (i)=>[
    {s:'torus',d:[.46,.095],c:hull,m:'metal'},
    {s:['octa','dodeca','ico'][i],d:[.34,.39,.27],c:colors[i],m:'crystal'},
    ...[-1,1].map(x=>({s:'octa',p:[x*.468,0,0],d:[.133,.221,.19],c:pearl}))
  ];
  const weapons = [
    {tag:'減速',desc:'使敵人減速 35%',dmg:1.04,slow:{pct:.35,dur:1.6}},
    {tag:'灼燒',desc:'兩秒內追加 40% 傷害',dmg:.9,burn:{pct:.4,dur:2}},
    {tag:'傳導',desc:'跳向附近兩個目標',dmg:.7,chain:{n:2,range:5,falloff:.55}}
  ].map((w,i)=>({...w,id:'w'+i,name:D.weapons[i],iconModel:core(i),color:colors[i],aim:'forward',rate:1,spread:.06,levelDmg:.15,
    model:[{s:['octa','sphere','octa'][i],d:[.127,.089,.546],seg:8,c:colors[i],e:1},{s:'octa',p:[0,0,.27],d:[.054,.047,.441],c:pearl,e:1}]}));
  const gates = [
    ['編隊','squadAdd',[1,1,2],2.5,'#43d6ff'],['火力','damage',[5,6,8],1.4,'#ffad63'],
    ['射速','fireRate',[4,5,6],1.1,'#7dffb0'],['射程','rangeAdd',[2,2.5,3],1.25,'#afbaff'],
    ['修復','healPct',[6,8],.35,'#99ffaf',{minDist:145}],['分裂','split',[1],.32,'#ff9ee8',{minStage:1,neg:false}],
    ['環衛','orbit',[1],.4,'#9ff0ff',{minDist:133,neg:false}],['增援','squadMul',[1.5],.26,'#ffd656',{minStage:2}]
  ].map(([label,op,values,weight,color,rest])=>({id:'g_'+op,label,op,values,weight,color,...rest}));
  gates.push({id:'g_core',op:'item',cat:'gear',weight:.36,minDist:115},
    ...weapons.map(w=>({id:'g_'+w.id,label:'換裝',op:'weapon',weapon:w.id,weight:.16,minDist:175})));
  const upgrades = [
    ['快速裝填','射速 +12%','fireRate',12],['集中打擊','火力 +15%','damage',15],
    ['緊急修復','生命回復 25%','healPct',25],['增援',D.unit+' +3','squadAdd',3],
    ['穿透','穿透 +1','pierce',1,'rare'],['分裂','命中後分裂','split',1,'epic'],
    ['環衛','攔截近身敵彈','orbit',1,'rare'],['強化武器','目前武器提升一級','weaponLv',1,'rare']
  ].map(([name,desc,op,value,rarity='common'])=>({id:'u_'+op,name,desc,op,value,rarity,weight:rarity==='common'?2:1}));
  const items = [
    ['冷凝片','射程 +1 m','rangeAdd',1],['動力爐','火力 +5%','damage',5],['脈衝晶體','射速 +6%','fireRate',6]
  ].map(([name,desc,op,v],i)=>({id:'core'+i,name,desc,ops:[[op,v]],model:core(i),cat:'gear',rarity:['common','rare','epic'][i]}));

  const [speed,hp,scale] = {easy:[10,145,1.1],normal:[10.5,125,1],hard:[11,110,.94]}[D.pace];
  return {
    meta:{id:D.gameId,title:D.title,titleEn:D.titleEn,subtitle:D.mission,tagline:'拖曳或 A / D 橫移 · Space '+D.special,
      lang:'zh-Hant',avatar:D.title[0],currency:D.currency,codexUnit:'件'},
    style:{studio:1,heroFit:2.45,edgeShield:true,shading:'pbr',detail:1,bloom:.21,exposure:.9,env:.67,
      grade:{sat:1.08,con:1.04,vig:.17},camera:{landscape:[6.8,9.25,-12],portrait:[10,11.1,-16]}},
    palette:{bg:ink,accent:hull,accent2:light,danger:'#ff565a'},
    strings:{start:'出發',quota:'擊破',quotaHint:'再擊破幾名敵人，首領就會現身',cultivation:'經驗',pick:'選擇強化',
      bossIncoming:'首領現身',treasure:'補給',ult:D.special,orbit:'環衛',armor:'減傷',loop:'再巡',loopChapter:'再巡 {n}'},
    howto:['左右拖曳或按 A / D 移動，自動向前發射。三種武器分別能減速、灼燒或連鎖命中。',
      '射擊數字門會增加數值。選擇正數增加編隊與火力，射程門讓你提早開火，修復門回復生命。',
      '敵人發光代表即將攻擊。持續橫移，別讓敵人從兩側溜走，否則會扣除生命或失守。',
      '達成擊破目標後挑戰首領。先破盾，再集中火力。躲開紅圈，從震波缺口穿過。',
      '穿過核心門收集裝備，在圖鑑換裝。大招蓄滿按空白鍵或點擊右下按鈕。'],
    story:{prologue:{title:D.mission,text:D.opening},epilogue:{title:'任務完成',text:D.ending}},
    balance:{speed,playerHp:hp,waveScale:scale,damage:10,fireRate:3.4,range:24,maxSquad:24,loopFrom:1,leakLimit:13,leakDecay:9,
      bossWaveMul:8,atkRangePad:8,dmgGrowth:.1,atkGrowth:.06,stageHeal:.36,collideMul:.7,enemyHoming:.75,
      curve:[1,2.2,3.8],growth:1.12,loopHp:1.05,ttkScale:.85,gateStepTime:1},
    realm:{names:['見習','熟練','王牌'],layers:3,layerNames:[' I',' II',' III']},
    player:{name:D.hero,desc:D.equipment,model:models.player,scale:1.03},
    unit:{name:D.unit,desc:'跟隨編隊自動射擊',counter:'員',formation:'ring',spacing:1.18,scale:.79,model:models.unit},
    weapons,projectile:{flash:light,model:weapons[0].model},ultimate:{name:D.special,color:light,dmgMul:43,bossPct:.12},
    enemies,bosses,gates,upgrades,stages,environment,gateStyle:{model:models.gate},
    audio:{root:orbit?147:reef?174:247,scale:reef?[0,2,5,7,9]:orbit?[0,3,5,7,10]:[0,2,4,7,9],
      tempo:orbit?128:reef?97:119,wave:reef?'sine':'triangle',prog:[0,3,4,0]},
    itemCats:[{id:'gear',name:'核心'}],items,drops:{elite:.32,boss:1,treasure:1},
    shop:[{id:'hull',name:'強化外殼',desc:'生命上限 +10',op:'maxHp',value:10,cost:[60,150,250,395]},
      {id:'pack',name:'整備編隊',desc:'起始編隊 +1',op:'startSquad',value:1,cost:[120,300,620]},
      {id:'fire',name:'升級火力',desc:'火力 +4%',op:'damage',value:4,cost:[80,150,260,420,650]}]
  };
}
