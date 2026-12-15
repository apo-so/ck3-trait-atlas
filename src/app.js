(async function unpackAtlas(){
 'use strict';
 const loading=document.getElementById("opening");
 function bin(s){
  if(Uint8Array.fromBase64)return Uint8Array.fromBase64(s);
  const a=atob(s),v=new Uint8Array(a.length);
  for(let i=0;i<a.length;i++)v[i]=a.charCodeAt(i);
  return v
 }
 try{
  if(typeof DecompressionStream!=="function")throw Error('此浏览器不支持本地解压，请用新版 Edge 或 Chrome 打开。');
  const dataNode=document.getElementById('reader-data');
  const packet=new Blob([bin(dataNode.textContent)]).stream().pipeThrough(new DecompressionStream('gzip'));
  const {data,images,extra,tips}=await new Response(packet).json();
  const raw=JSON.parse(document.getElementById('reader-art').textContent);
  dataNode.remove();document.getElementById('reader-art').remove();
  const urls=[],icons=Object.create(null);
  function url(i){
   if(urls[i])return urls[i];
   return urls[i]='data:image/webp;base64,'+raw[i]
  }
  for(const [k,i]of Object.entries(images)){
   Object.defineProperty(icons,k,{enumerable:true,get:()=>url(i)})
  }
  function originalPanel(){return extra.replace(/@art-(\d+)@/g,(_,i)=>'data:image/webp;base64,'+raw[+i])}
  startAtlas(data,icons,originalPanel,tips);
  document.documentElement.dataset.opened="yes";
  performance.mark('atlas-readable');loading.remove()
 }catch(e){
  loading.hidden=false;loading.style.animation='none';
  loading.textContent='图鉴打开失败。'+(e.message||'请重新获取完整的 HTML 文件。');
  console.error(e)
 }
})();
function startAtlas(db,art,readLegacy,tipTable){
'use strict';


const {A,M,B,C,P,S,O}=db,{T,D,F,R,L,G,H}=B,$=s=>document.getElementById(s),E=Object.entries,V=Object.values,K=Object.keys,uniq=a=>[...new Set(a.filter(Boolean))],esc=a=>String(a??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const cats={personality:'性格',education:'教育',childhood:'童年',congenital:'先天',physical:'身体',lifestyle:'生活方式',health:'健康',commander:'将领',fame:'名声',court_type:'宫廷类型',other:'其他'};
const $all=(s,root=document)=>[...root.querySelectorAll(s)],sortcn=(a,b)=>a.localeCompare(b,'zh-CN');
const options=(arr,k)=>arr.map(([v,n])=>'<option value="'+esc(v)+'"'+(String(v)===String(k)?' selected':'')+'>'+esc(n)+'</option>').join('');
const pic=(src,cl='ico')=>art[src]?'<img alt="" class="'+cl+'" src="'+art[src]+'">':'';
const glyph=(n,s)=>'<span data-tip="'+esc(n)+'" class="gloss" tabindex="0">'+s+'</span>';
const badge=s=>'<span class="chip">'+s+'</span>',red=s=>'<span class="loss">'+s+'</span>',green=s=>'<span class="gain">'+s+'</span>';
const sec=(title,body,extra='',cl='')=>body?'<section class="paper '+cl+'"><div class="bar"><h2>'+title+'</h2>'+extra+'</div><div class="inside">'+body+'</div></section>':'';
const hint=s=>'<p class="hint">'+s+'</p>', fold=(t,h,o=false)=>h?'<details '+(o?'open':'')+'><summary>'+t+'</summary>'+h+'</details>':'';
const control=(k,v)=>'<div class="pair"><span>'+k+'</span><strong>'+v+'</strong></div>';
const r5=v=>Math.round(v*1000000)/1000000,sgn=n=>(n>0?'+':'')+r5(n);
const eq=(n,op,a)=>({'>=':n>=a,'>':n>a,'<':n<a,'<=':n<=a,'=':n===a,'!=':n!==a})[op];
const group={},opposites={},catalog=K(A),trDefs={},freq={},sourceType=k=>T[k]||D[k]?'r':'c';
const relKeys=new Set(['same_opinion','same_opinion_if_same_faith','opposite_opinion']);
const scaled={
 monthly_income_per_stress_level_mult:['stress','每月收入','monthly_income_mult'],diplomacy_per_prestige_level:['fame','外交','diplomacy'],martial_per_prestige_level:['fame','军事','martial'],intrigue_per_prestige_level:['fame','谋略','intrigue'],learning_per_prestige_level:['fame','学识','learning'],prowess_per_prestige_level:['fame','勇武','prowess'],prowess_per_stress_level:['stress','勇武','prowess'],stress_loss_per_prestige_level:['fame','压力减少值','stress_loss_mult'],knight_effectiveness_per_prowess:['prowess','骑士战斗力'],knight_effectiveness_per_dread:['dread','骑士战斗力'],men_at_arms_maintenance_per_dread_mult:['dread','兵士维护费','men_at_arms_maintenance_mult'],monthly_prestige_gain_per_dread_add:['dread','威望','monthly_prestige']};
const factors={fame:['威望等级',5],stress:['压力等级',3],dread:['恐怖值',100],prowess:['勇武',100]};
Object.assign(B.dlc,{khans_of_the_steppe:'草原可汗',roads_to_power:'权力之路',hybridize_culture:'融合文化',silk_and_silver:'丝绸与白银',the_fate_of_iberia:'伊比利亚的命运',royal_court:'宫廷显赫'});
const start='lifestyle_traveler',chooseID=()=>Object.hasOwn(A,location.hash.slice(1))?location.hash.slice(1):start;
const defaults=()=>({c:'italian',r:'roman_rite',age:30,sex:'m',dread:0,stress:0,prowess:10,fame:1,same:false,dyn:false,shared:false,opposite:false,judge:'',sea:false,liege:'',place:'',add:[],remove:[]});
let year='1066',packs=new Set(K(B.dlc)),id=chooseID(),ctx=defaults(),xp={},state,env,tab='all',chosenFx='',search='',filter='',extra='',saved=[],opened=new Set(),highlight='',cmpHelp='';
// Shared bookmark and rite resolution from the faith atlas.
const dates={867:'867.1.1',1066:'1066.9.15',1178:'1178.10.1'},dateN=s=>s.split('.').reduce((n,x)=>100*n+Number(x),0);
function resolve(){
 const on=k=>!k||packs.has(k);
 const expand=v=>uniq([...v.t,...v.switch.map(([flag,a,b])=>on(flag)?a:b)]);
 const f={},l={},until=dateN(dates[year]);
 for(const [k,v] of E(F))f[k]={relig:v.parent,main:v.main,head:v.head,history:[],rules:{},rites:[],future:H.find(h=>h.id===k&&h.created==='yes'&&dateN(h.date)>until)?.date};
 for(const [k,v] of E(L))l[k]={faith:v.parent,ten:expand(v),doc:v.d,enabled:v.create,history:[]};
 for(const h of H){
  if(dateN(h.date)>until)continue;
  const a=f[h.id];a.history.push(h);
  if(h.main)a.main=h.main;
  if(h.head)a.head=h.head;
  for(const s of ['known','permitted','prohibited'])for(const t of h[s])if(T[t]&&on(T[t].dlc))a.rules[t]=s;
  for(const r of h.rites){
   const b=l[r.id];b.faith=h.id;
   if(r.enabled)b.enabled=r.enabled==='yes';
   const setup=r.sets.find(([flags])=>flags.every(on));if(setup){b.ten=setup[1];b.dated=h.date}
   b.history.push([h.date,r.src])
  }
 }
 for(const [k,b] of E(l)){
  const a=f[b.faith];a.rites.push(k);b.relig=a.relig;
  b.main=a.main===k;b.active=b.enabled&&!a.future&&!L[k].hist;
 }
 function assign(religion,faith,rite){
  const sets={},src={},duplicates=[];
  function add(list,origin,policy){
   const local={};
   for(const x of list){
    const g=D[x].grp;
    if(policy==='empty'&&sets[g])continue;
    if(local[g]&&local[g]!==x)duplicates.push([g,local[g],x]);
    local[g]=x;sets[g]=x;src[g]=origin
   }
  }
  add(R[religion].d,'宗教');
  if(rite)add(L[rite].d,'礼仪');
  if(faith)add(F[faith].d,'信仰',rite?'empty':'override');
  for(const [g] of duplicates){delete sets[g];delete src[g]}
  return {values:sets,sources:src,docs:V(sets),duplicates}
 }
 for(const [k,b] of E(l))Object.assign(b,assign(b.relig,b.faith,k));
 for(const [k,a] of E(f)){
  if(a.main&&l[a.main].faith!==k)a.main='';
  if(!a.main&&!a.future&&a.rites.length===1){a.main=a.rites[0];a.infer=true;l[a.main].main=true}
  const b=l[a.main];a.ten=b?b.ten:a.future?[]:expand(F[k]);
  Object.assign(a,assign(a.relig,k,a.main));
  for(const t of a.ten)delete a.rules[t];
  a.rites.sort((x,y)=>Number(y===a.main)-Number(x===a.main))
 }
 return {F:f,L:l};
}

function environment(c){
 const culture=C[c.c],rite=state.L[c.r],faith=state.F[rite?.faith];
 const preset=new Set([...(culture?.base||[]),...(culture?.alt||[]).map(([flag,a,b])=>packs.has(flag)?a:b),...rite?.ten.filter(t=>!T[t].dlc||packs.has(T[t].dlc))||[],...rite?.docs||[]].filter(Boolean));
 const selected=new Set([...preset,...c.add]);for(const t of c.remove)selected.delete(t);
 const params=new Set(K(P).filter(t=>P[t].some(s=>selected.has(s))));
 return {culture,rite,faith,preset,selected,params}
}
function refresh(){state=resolve();env=environment(ctx)}
const fmt=(k,v)=>M[k].yes?(v?'是':'否'):sgn(v)+M[k].u;
const value=(k,v)=>'<b class="val '+(v===0?'zero':v*(M[k].rev?-1:1)>0?'gain':'loss')+'">'+fmt(k,v)+'</b>';
const xpAt=(k,h)=>xp[k]?.[h]||0;
function testRules(z,k,where='self',logic='AND'){
 const find=(list,key)=>list.find(x=>x[0]===key)?.[2],c=where==='liege'?(C[ctx.liege]||env.culture):env.culture;
 if(z.some(([q])=>q==='trigger_if')){
  for(const [name,,parts] of z){
   if(!name.startsWith('trigger_'))continue;
   if(name==='trigger_else'||testRules(find(parts,'limit')||[],k,where))return testRules(parts.filter(r=>r[0]!=='limit'),k,where)
  }
  return true
 }
 const r=z.map(([n,op,v])=>{
  if(n==='has_trait_xp'){
   const [,sig,val]=v.find(a=>a[0]==='value'),track=find(v,'track')||A[k].tracks[0]?.k;
   return eq(xpAt(k,track),sig,Number(val))
  }
  if(n==='exists')return v==='this'||!!env.rite;
  if(n==='has_trait')return k===v;
  if(n==='NOT')return !testRules(v,k,where,'OR');
  if(n==='AND'||n==='OR')return testRules(v,k,where,n);
  if(n==='is_female'||n==='is_male'||n==='is_adult')return (n==='is_adult'?ctx.age>=16:n==='is_male'?ctx.sex==='m':ctx.sex==='f')===(v==='yes');
  if(n==='has_innovation')return ctx.sea;
  if(n==='has_cultural_pillar')return c?.base.includes(v);
  if(n==='religion_tag')return env.rite?.relig===v;
  if(n==='geographical_region')return ctx.place===v;
  if(n==='has_title')return ctx.caliph;
  if(n==='has_government')return ctx.wander;
  if(Array.isArray(v))return testRules(v,k,n.startsWith('top_liege')?'liege':where);
  if(n==='faith')return env.rite?.faith===v.replace('faith:','');
  if(n==='faith.religion')return !!env.rite&&env.rite.relig===F[v.split(':')[1]?.split('.')[0]]?.parent;
  return false
 });
 return logic==='OR'?r.some(Boolean):r.every(Boolean)
}
const variant=(rows,k)=>rows.find(([t])=>testRules(t,k))?.[1]||rows[0]?.[1]||'';
const name=k=>variant(A[k].names,k)||A[k].n;
const description=k=>variant(A[k].desc,k);
const icon=(k,cls='ico')=>pic(variant(A[k].ico,k),cls);
const link=(k,s)=>'<a class="taglink" data-trait="'+k+'" href="#'+k+'">'+icon(k,'tiny')+esc(s||name(k))+'</a>';
const groupOf=k=>group[A[k].group]||[k];
const allSteps=v=>v.tracks.flatMap(t=>t.steps.map((step,i)=>({...step,h:t.k,track:t.n,level:i+1})));
const conditions=v=>[...v.more,...allSteps(v).flatMap(s=>s.more.map(row=>({...row,at:s.at,h:s.h,track:s.track})))];
const mapped=m=>scaled[m]?.[2]&&M[scaled[m][2]]?scaled[m][2]:['child_health','elderly_health'].includes(m)?'health':m;
const possible=v=>uniq([...v.fx,...allSteps(v).flatMap(s=>s.fx),...conditions(v).flatMap(b=>b.fx)].map(([k])=>k));
const status=v=>v.tracks.length?'经验':v.group?'分级':v.meta.genetic==='yes'?'先天':v.more.length?'条件':'';
for(const k of catalog){
 const v=A[k];
 if(v.group)(group[v.group]??=[]).push(k);
 v.branches=conditions(v);v.keys=possible(v);v.skeys=uniq([...v.branches.map(b=>b.p),...v.op.map(b=>b.parameter)].flatMap(p=>P[p]||[]));
 v.special=JSON.stringify([v.names,v.ico,v.desc]);
 v.by=factorList(v);
 v.keywords=[k,v.n,v.base,gradeOf(v),v.assignment?'随机获得 '+v.assignment:'',v.evaluations?.includes(1)?'美德 角色虔诚 宗教狂热封臣好感':'',v.evaluations?.includes(-1)?'罪恶 角色虔诚 宗教狂热封臣好感':'',...v.names.map(x=>x[1]),...v.tracks.map(x=>x.n),...v.keys.map(n=>M[n].n),...v.flags.map(x=>x[1]),...v.skeys.map(x=>S[x]),cats[v.category]].join(' ').toLowerCase();
 for(const m of uniq(v.keys.map(mapped)))(freq[m]??=[]).push(k)
}
for(const g of V(group))g.sort((a,b)=>A[a].level-A[b].level);
for(const k of catalog){
 const v=A[k];
 opposites[k]=uniq([...v.opp.flatMap(i=>A[i]?[i]:group[i]||[]),...catalog.filter(t=>A[t].opp.includes(k)||(v.group&&A[t].opp.includes(v.group)))]).filter(i=>i!==k);
}
function factorList(v){return uniq(v.keys.map(k=>scaled[k]?.[0]))}
function compute(k,override={}){
 const v=A[k],result={},log={},used=new Set(),extra=[];
 function add(rows,from){
  for(const [m,raw]of rows){
   let q=m,n=raw,via=from,matched=true;
   if(m==='child_health'||m==='elderly_health'){
    matched=m==='child_health'?ctx.age<16:ctx.age>=50;via+=' · '+(m==='child_health'?'未满 16 岁':'50 岁起');q='health'
   }
   if(scaled[m]){
    const [unit,,key]=scaled[m];
    n=r5(raw*ctx[unit]);via+=' · '+factors[unit][0]+' '+ctx[unit]+' × '+fmt(m,raw);q=mapped(m)
   }
   if(relKeys.has(m)){
    matched=m==='opposite_opinion'?ctx.opposite:ctx.shared&&(m!=='same_opinion_if_same_faith'||ctx.same);
    via+=' · '+M[m].n
   }
   if((relKeys.has(m)||m==='child_health'||m==='elderly_health'||scaled[m]))extra.push({m,q,raw,n,via,matched});
   if(!matched)continue;
   result[q]=M[q].yes?1:r5((result[q]||0)+n);
   (log[q]??=[]).push({via,n})
  }
 }
 function apply(stage,from){
  add(stage.fx,from);
  for(const b of stage.more)if(env.params.has(b.p)){
   const providers=P[b.p].filter(s=>env.selected.has(s));
   used.add(b.p);
   add(b.fx,from+' · '+providers.map(s=>S[s]).join(' / '))
  }
 }
 apply(v,'基础');
 for(const st of allSteps(v)){
  const level=override[st.h]??xpAt(k,st.h);
  if(level>=st.at)apply(st,st.track+' '+st.at)
 }
 return {result,log,extra,used}
}
const effectLabel=m=>scaled[m]?.[1]||M[m].n;
const effectLink=m=>'<button class="fx" data-fx="'+m+'">'+esc(effectLabel(m))+' <small>↗</small></button>';
const nice=(m,n)=>'<span class="inline">'+esc(M[m].n)+' '+value(m,n)+'</span>';
const visible=m=>!M[m].hidden&&!M[m].ai;
const rawFX=rows=>rows.filter(([m])=>visible(m)).map(([m,n])=>nice(m,n)).join('　');
function stageDiff(k,track,target){
 const x=compute(k).result,y=compute(k,{[track]:target}).result;
 return uniq([...K(x),...K(y)]).map(m=>[m,r5((y[m]||0)-(x[m]||0))]).filter(([m,n])=>visible(m)&&n)
}
const vals=rows=>rows.map(([m,n])=>'<span class="inline">'+esc(effectLabel(m))+' '+value(m,n)+'</span>').join('　');

const pick=(key,label,rows,cur=ctx[key])=>'<label class="field"><span>'+label+'</span><select aria-label="'+label+'" data-input="'+key+'">'+options(rows,cur)+'</select></label>';
const toggle=(key,label)=>'<label class="check"><input type="checkbox" data-input="'+key+'" '+(ctx[key]?'checked':'')+'>'+label+'</label>';
const intfield=(key,n,min,max)=>'<label class="field row"><span>'+n+'</span><input type="number" data-num="'+key+'" min="'+min+'" max="'+max+'" value="'+ctx[key]+'"></label>';
const radio=(key,items)=>'<div class="segments">'+items.map(([v,n])=>'<button data-'+key+'="'+v+'" class="'+(ctx[key]===v?'on':'')+'">'+esc(n)+'</button>').join('')+'</div>';
const scenario=()=>[env.culture?.n||'无文化预设',L[ctx.r]?.n||'无礼仪预设',ctx.sex==='m'?'男':'女',ctx.age+' 岁',ctx.add.length+ctx.remove.length?'自选 '+(ctx.add.length+ctx.remove.length)+' 项':''].filter(Boolean).join(' · ');
const cite=(b)=>P[b.p]?.map(k=>S[k]).join(' / ')||'';
const enough=(b,k=id)=>!b.at||xpAt(k,b.h)>=b.at;
function sourcePanel(v,type){
 const ids=v.skeys.filter(k=>sourceType(k)===type);
 if(!ids.length)return '';
 return '<div class="part"><div class="heading">'+(type==='c'?'文化传统与支柱':'信条与教义')+'<small>可多选</small></div>'+ids.map(t=>{
  const sel=env.selected.has(t),lines=v.branches.filter(b=>P[b.p].includes(t)),record=uniq(lines.map(b=>b.at?b.track+' '+b.at:'持有时')),
  key=env.preset.has(t)?'原配':sel?'自选':'';
  return '<label class="cond '+(sel?'checked':'')+'"><input type="checkbox" data-src="'+t+'" '+(sel?'checked':'')+'><span><b>'+esc(S[t])+'</b>'+(key?'<small>'+key+'</small>':'')+(record.length?'<em>'+esc(record.join(' · '))+'</em>':'')+'</span></label>'
 }).join('')+'</div>'
}
const cxOptions=E(C).sort((a,b)=>sortcn(a[1].n,b[1].n)).map(([k,v])=>[k,v.n]);
const riteOptions=()=>E(state.L).map(([k,v])=>[k,L[k].n+' · '+F[v.faith].n+(v.active?'':'（模板）')]).sort((a,b)=>sortcn(a[1],b[1]));
function context(){
 const v=A[id],cult=[['','无文化预设'],...cxOptions],rites=riteOptions();
 const metrics=v.by.map(unit=>intfield(unit,factors[unit][0],0,factors[unit][1])).join('');
 const rel=v.keys.some(k=>relKeys.has(k)),relop=rel||v.op.length||v.evaluations;
 let special='';
 if(v.special.includes('top_liege'))special+=pick('liege','最高领主文化',[['','按本人文化'],...cxOptions]);
 if(v.special.includes('innovation_longboats'))special+=toggle('sea','文化已发现长船');
 if(v.special.includes('has_title'))special+=toggle('caliph','持有逊尼派哈里发头衔');
 if(v.special.includes('has_government'))special+=toggle('wander','无地冒险者政体');
 if(v.special.includes('geographical_region'))special+=pick('place','所在区域',[['','其他地区'],['world_europe','欧洲'],['world_africa','非洲'],['world_india','印度'],['world_asia_china','中国'],['world_asia_japan','日本'],['world_asia_korea','朝鲜半岛'],['world_asia_southeast','东南亚'],['ghw_region_caucasus','高加索']]);
 const changes=ctx.add.length+ctx.remove.length;
 $('context').innerHTML='<div class="bar"><h2>角色条件</h2><button class="quiet" data-action="reset">重置</button></div><div id="settings">'+
 '<div class="intro">'+radio('sex',[['m','男性'],['f','女性']])+intfield('age','年龄',0,140)+metrics+special+'</div>'+
 '<div class="part">'+pick('c','文化',cult)+pick('r','信仰礼仪',[['','无礼仪预设'],...rites])+
 (env.rite&&!env.rite.active?hint('所选礼仪为模板，当前开局未必存在。'):'')+
 (env.rite?.duplicates?.length?hint('该礼仪存在同组教义冲突，冲突组未计入。'):'')+
 (changes?'<button class="clearOpts" data-action="clearExtra">撤销 '+changes+' 项自选，恢复原配</button>':'')+'</div>'+
 sourcePanel(v,'c')+sourcePanel(v,'r')+
 (relop?'<div class="part"><div class="heading">观察者与角色</div>'+
 (v.op.length||v.evaluations?pick('judge','观察者礼仪',[['','跟随角色礼仪'],...rites]):'')+
 ((v.op.some(x=>x.same_faith)||v.keys.includes('same_opinion_if_same_faith'))?toggle('same','两人信仰相同'):'')+(v.op.some(x=>x.same_dynasty)?toggle('dyn','两人属于同一宗族'):'')+
 (v.op.some(x=>x.ignore_opinion_value_if_same_trait)||v.keys.some(t=>t.startsWith('same_opinion'))?toggle('shared','对方也有这项特质'):'')+
 (v.keys.includes('opposite_opinion')?toggle('opposite','对方持有相反特质'):'')+'</div>':'')+
 '<div class="part">'+hint('按原版预设载入。勾选可试算叠加，同一条件有多个来源只触发一次。自选组合不校验游戏内取得资格。')+
 fold('扩展与功能 · '+packs.size+'/'+K(B.dlc).length,E(B.dlc).map(([key,n])=>'<label class="check"><input type="checkbox" data-pack="'+key+'" '+(packs.has(key)?'checked':'')+'>'+esc(n)+'</label>').join(''),opened.has('packs')).replace('<details ','<details data-fold="packs" ')+'</div><button data-action="detail" class="settingsBack">查看当前效果 ↑</button></div>'
}
function trackText(t){
 const base=esc(t.d).replaceAll('\n','<br>');
 return base+(t.k==='caravaneer'?'<p class="ruleNote">年度被动经验 · 角色为成年商人政体统治者，至少一条贸易路线已维持 <b>'+db.merchant.months+' 个月</b>，且该路线停靠至少 <b>'+db.merchant.markets+' 个市场</b>。</p>':'')
}
function trackBox(k,t){
 const xp=xpAt(k,t.k),lv=t.steps.filter(s=>xp>=s.at).length,next=t.steps[lv],marks=uniq(['0',...t.steps.map(s=>String(s.at)),'100']).map(Number);
 const threshold=next?stageDiff(k,t.k,next.at):[];
 return '<article class="track" data-track="'+t.k+'"><div class="trackHead"><strong>'+glyph('h/'+k+'/'+t.k,esc(t.n))+'</strong><small>等级 '+lv+' / '+t.steps.length+'</small>'+
 '<div class="spin"><button aria-label="'+t.n+'减少经验" data-delta="-1" '+(!xp?'disabled':'')+'>−</button><input aria-label="'+t.n+'经验" type="number" min="0" max="100" data-track-n="'+t.k+'" value="'+xp+'"><button aria-label="'+t.n+'增加经验" data-delta="1" '+(xp>=100?'disabled':'')+'>＋</button></div></div>'+
 '<div class="rail"><input type="range" min="0" max="100" value="'+xp+'" aria-label="'+t.n+'进度" data-slide="'+t.k+'" style="--v:'+xp+'%"><div class="ticks">'+marks.map(x=>'<button data-pt="'+x+'" class="'+(xp===x?'current':xp>x?'past':'')+'" style="--p:'+x+'%" data-tip="e/'+k+'/'+t.k+'/'+x+'">'+x+'</button>').join('')+'</div></div>'+
 '<div class="next">'+(next?'<small>再获 <b>'+(next.at-xp)+'</b> 经验 · '+next.at+' 档新增</small><div>'+(vals(threshold)||'当前条件下无新增数值')+'</div>':'<small class="gain">已到最高档 · 含之前各档</small><div>'+vals(stageDiff(k,t.k,0).map(([m,n])=>[m,-n]))+'</div>')+'</div></article>'
}
function trackSection(k){
 const v=A[k];if(!v.tracks.length)return '';
 const rows=v.tracks.map(t=>trackBox(k,t)).join('');
 const grid=v.tracks.map(t=>'<div class="levelGroup"><div class="heading">'+esc(t.n)+'<small>'+xpAt(k,t.k)+' 经验</small></div><div class="trackText">'+trackText(t)+'</div>'+
 t.steps.map((s,i)=>'<div class="step"><button data-set="'+t.k+'" data-at="'+s.at+'" class="'+(xpAt(k,t.k)>=s.at?'on':'')+'">'+s.at+' 经验</button><div><b>等级 '+(i+1)+'</b>　'+(rawFX(s.fx)||'查看下方条件')+s.more.map(b=>direct.rule(k,v.branches.find(row=>row.line===b.line),true)).join('')+'</div></div>').join('')+'</div>').join('');
 return sec('特质经验','<div class="tracks '+(v.tracks.length===1?'one':'')+'">'+rows+'</div>'+fold('查看经验路线与逐档新增效果',grid,opened.has('levels')).replace('<details ','<details data-fold="levels" '),'<div class="barButtons"><button class="quiet" data-max="0">清零</button><button class="quiet" data-max="100">全部满级</button></div>','tracksPanel')
}
function benefits(k,current){
 const a=A[k],{result,log,extra,used}=current;
 const data=E(result).filter(([m])=>visible(m)).sort(([m],[n])=>rank(m)-rank(n));
 const rows=data.map(([m,n])=>{
  const lines=log[m],many=lines.length>1;
  return '<div class="statRow '+(chosenFx===m?'active':'')+'" data-stat="'+m+'"><div>'+effectLink(m)+(many||lines[0].via!=='基础'?'<small>'+lines.map(r=>esc(r.via)+(many?' '+fmt(m,r.n):'')).join(' ＋ ')+'</small>':'')+'</div><span data-tip="v/'+m+'" tabindex="0">'+value(m,n)+'</span></div>'
 }).join('');
 const linear=direct.extras(k,extra);
 const more=E(result).filter(([m])=>!visible(m)).map(([m,n])=>control(effectLink(m),value(m,n))).join('');
 const flags=uniq(a.flags.map(x=>x[1])).map(t=>'<li>'+esc(t)+'</li>').join('');
 return sec('当前效果',(rows?'<div class="totals">'+rows+'</div>':hint('当前条件下没有独立的常规数值修正。'))+
 (flags?'<ul class="bullets">'+flags+'</ul>':'')+
 (linear?'<div class="calc">'+linear+'</div>':'')+
 fold('隐藏修正与电脑角色倾向',more,opened.has('ai')).replace('<details ','<details data-fold="ai" '),
 '<small>'+data.length+' 项 · '+used.size+' 组条件生效</small>','resultPanel')
}
const priorities=['diplomacy','martial','stewardship','intrigue','learning','prowess','health','character_travel_speed_mult','character_travel_safety_mult','trade_capacity_mult','trade_competitiveness_mult'];
function rank(k){let i=priorities.indexOf(k);return i<0?100:i}
function conditionRows(k){return direct.branches(k)}

/* 一人按所属礼仪取持有者修正，另一人按自己的礼仪给出好感。 */
const vows=db.reading.virtues, settings=db.reading.base, oldRoman=db.reading.roman;
function gradeOf(v){
 if(v.meta.group_equivalence){
  if(['depressed','lunatic','possessed'].includes(v.meta.group_equivalence))return v.meta.genetic==='yes'?'遗传型':'后天型';
  return ''
 }
 return v.level?'第 '+v.level+' 级':''
}
function acquired(v,mini=false){
 if(!v.assignment)return '';
 const h='<p>参与随机分配时，角色的文化须有至少一个省份属于以下地形之一。</p><strong>'+esc(v.assignment)+'</strong><p class="muted-rule">这项限制只管随机获得。已持有特质时，按各项效果指定的地形生效。</p>';
 return mini?hint('随机获得 · 角色文化须有 '+esc(v.assignment)+' 中至少一种地形的省份。'):sec('随机获得条件',h,'','r1 receive')
}
function newLedger(rid,judge){
 const rite=state.L[rid],hits=new Map(), ranked=new Map(),limit=settings.MAX_VIRTUES_SINS;
 const changing=!judge&&[...ctx.add,...ctx.remove].some(t=>D[t]||T[t]);
 const fixed=rid==='roman_rite'&&String(year)==='1066'&&!changing&&packs.size===K(B.dlc).length;
 if(!rite)return {hits,ranked,fixed:false,rid:''};
 const faith=state.F[rite.faith],chosen=judge?new Set([...rite.ten.filter(t=>!T[t]?.dlc||packs.has(T[t].dlc)),...rite.docs]):env.selected;
 function from(t,type,mult){
  if(!vows[t])return;
  const v=R[t]||T[t]||D[t],src=(v.grp?G[v.grp].n+' · ':'')+v.n;
  for(const [key,sign,base,scale] of vows[t]){
   if(!hits.has(key))hits.set(key,[]);
   hits.get(key).push({key,sign,base,scale,ratio:mult,weight:r5(base*mult),src,kind:type,token:t})
  }
 }
 from(rite.relig,'宗教',1);
 for(const t of chosen){if(T[t])from(t,'核心信条',settings.SPIRITUAL_FULFILLMENT_MULT_CORE_TENET);if(D[t])from(t,'教义',1)}
 for(const [t,y] of E(faith.rules))if(y==='permitted'&&!chosen.has(t)&&(judge||!ctx.remove.includes(t))&&(!T[t]?.dlc||packs.has(T[t].dlc)))from(t,'允许信条',settings.SPIRITUAL_FULFILLMENT_MULT_PERMITTED_TENET);
 const best=[];
 for(const [k,list] of hits){
  list.sort((a,b)=>b.weight-a.weight);
  const h=list[0],conflict=list.some(z=>z.weight===h.weight&&(z.sign!==h.sign||z.scale!==h.scale));
  best.push({...h,group:A[k]?.group||k,conflict})
 }
 for(const sign of [1,-1]){
  const rows=best.filter(t=>t.sign===sign).sort((a,b)=>b.weight-a.weight);
  const seen=new Map();
  for(const x of rows)if(!seen.has(x.group))seen.set(x.group,x.weight);
  const weights=Array.from(seen.values());
  for(const x of rows){
   const before=weights.filter(w=>w>x.weight).length, boundary=weights.filter(w=>w>=x.weight).length;
   const tie=before<limit&&boundary>limit;
   ranked.set(x.key,{...x,slot:before+1,active:before<limit,uncertain:tie||x.conflict})
  }
 }
 return {hits,ranked,fixed,rid}
}
let observedEnv,holderLedger,judgeLedger,ledgerKey='';
function ledger(other){
 const key=ctx.r+'|'+ctx.judge;
 if(observedEnv!==env||ledgerKey!==key){
  observedEnv=env;ledgerKey=key;holderLedger=newLedger(ctx.r,false);
  judgeLedger=ctx.judge?newLedger(ctx.judge,true):holderLedger;
 }
 return other?judgeLedger:holderLedger
}
function decision(k,book){
 const hit=book.ranked.get(k),ref=book.fixed?oldRoman[k]:null;
 if(ref)return {status:ref[0],scale:1,weight:ref[1],source:ref[2],mode:'实机',info:'1066 年罗马礼 · 玛蒂尔达局'};
 if(book.fixed)return {status:0,mode:'实机',info:'罗马礼本局的美德与罪恶名单中没有此项。'};
 if(!book.rid)return {status:0,mode:'未选',info:'选择礼仪后可查看其评价。'};
 if(!hit)return {status:0,mode:'试算',info:'此礼仪下没有把该特质列为美德或罪恶的来源。'};
 const label=hit.src+' · '+hit.kind;
 if(hit.uncertain&&hit.active)return {status:0,mode:'同权重',tie:true,info:'存在同权重竞争，不能仅凭权重确定最终效果。'};
 if(!hit.active)return {status:0,mode:'试算',info:'候选权重 '+hit.weight+'，在前 '+settings.MAX_VIRTUES_SINS+' 组之外。'};
 return {status:hit.sign,scale:hit.scale,weight:hit.weight,source:label,mode:'试算',info:'按候选权重与来源倍率试算'}
}
function finalVow(k){
 const a=ledger(false),b=ledger(true),mine=decision(k,a),watch=b===a?mine:decision(k,b),
  left=L[a.rid]?.n||'无礼仪',right=L[b.rid]?.n||'无礼仪',
  sign=mine.status,patron=sign===1?settings.virtue:settings.sin,fx=[];
 if(watch.status)fx.push([right+'好感',r5((watch.status===1?settings.VIRTUOUS_TRAIT:settings.SINFUL_TRAIT)*watch.scale),'']);
 if(sign){
  fx.push(['虔诚',r5(patron.monthly_piety*mine.scale),'／月']);
  fx.push(['宗教狂热封臣好感',r5(patron.zealot_opinion*mine.scale),''])
 }
 return {mine,watch,fx,left,right,hits:a.hits.get(k)||[]}
}
const signedVal=n=>n>0?'+'+n:n<0?'−'+(-n):'0';
function displayVow(q){return q.status===1?'美德':q.status===-1?'罪恶':q.tie?'同权重竞争':q.mode==='未选'?'未选礼仪':'未列入'}
function virtueLine(fx){
 return fx.map(([name,n,u])=>'<div><span>'+esc(name)+'</span><b class="'+(n>0?'positive':'negative')+'">'+signedVal(n)+u+'</b></div>').join('')
}
function vowData(k,mini=false){
 if(!A[k].evaluations)return '';
 const {mine,watch,fx,left,right,hits}=finalVow(k),m=displayVow(mine);
 if(mini&&!fx.length&&!mine.tie)return '';
 const active=mine.status!==0;
 let h='<div class="r1 belief"><div class="arow"><strong>'+esc(left)+' · '+m+'</strong><small>'+(mine.mode==='实机'?'1066 实机':mine.mode==='试算'?'配置试算':mine.mode)+'</small></div>';
 if(active)h+='<div class="muted-rule">'+esc(mine.source)+' · '+m+'权重 '+mine.weight+'</div>';
 else h+='<div class="muted-rule">'+esc(mine.info)+'</div>';
 if(ctx.judge)h+='<div class="muted-rule">观察者 · '+esc(right)+' · '+displayVow(watch)+'（'+(watch.mode==='实机'?'实机名单':'试算')+'）</div>';
 if(fx.length)h+='<div class="rgrid">'+virtueLine(fx)+'</div>';
 if(mini)return h+'</div>';
 if(fx.length)h+='<p class="muted-rule">礼仪好感由观察者决定。虔诚与宗教狂热封臣好感由角色自己的礼仪决定。'+(A[k].op.length?'领主是否视为罪行另看下方的关系判定。':'')+'</p>';
 if(!mine.status&&mine.mode==='未选')h+='<p class="muted-rule">选择角色的信仰礼仪后显示相关修正。</p>';
 if(!mine.status&&!watch.status&&!hits.length&&!ctx.judge)h+='<small>其他礼仪的评价可能不同。</small>';
 if(hits.length){
  h+='<details class="rule-details"><summary>查看权重来源 · '+hits.length+' 项</summary>'+
  hits.map(x=>'<div class="litrow"><div class="descline"><b>'+esc(x.src)+' · '+x.kind+'</b><span>'+(x.sign===1?'美德':'罪恶')+' '+x.base+' × '+x.ratio+' = '+x.weight+'</span></div><small>来源效果倍率 ×'+x.scale+'</small></div>').join('')+
  '<p class="muted-rule">同一特质只取最高权重的来源。同组占一位，美德、罪恶各保留至多 '+settings.MAX_VIRTUES_SINS+' 组。权重用于入选与灵性满足，不逐项累加好感或虔诚。</p>'+
  (mine.mode==='实机'?'<p class="muted-rule">上方按 1066 年罗马礼实机显示。展开的配置值可能与该局最终入选来源、权重或倍率不同。</p>':'<p class="muted-rule">按本页礼仪、信条与教义估算。未输入存档个人信条与运行时变化。</p>')+'</details>'
 }
 return h+'</div>'
}
function faithDetails(k){return sec('礼仪与灵性满足',vowData(k),'','vows')}
function beliefCompare(k){
 if(!A[k].evaluations)return '';
 const d=finalVow(k);
 return d.left+' · '+displayVow(d.mine)+'　'+d.fx.map(t=>t[0]+' '+signedVal(t[1])+t[2]).join('，')
}


function observer(k){
 const rows=A[k].op;if(!rows.length)return '';
 const judge=ctx.judge?state.L[ctx.judge]:null;
 const src=judge?new Set([...judge.docs,...judge.ten]):env.selected;
 const reasons={imprisonment_reason:'囚禁理由',execute_reason:'处决理由',revoke_title_reason:'剥夺头衔理由',banish_reason:'驱逐理由'};
 return sec('他人如何看待你',rows.map((o,i)=>{
  const param=o.parameter,links=P[param]||[],religious=!param||(o.check_missing==='yes')!==links.some(t=>src.has(t));
  const req=uniq([links.length?(o.check_missing?'未采用 ':'')+links.map(t=>S[t]).join(' 或 '):'',o.female_only?'角色为女性':'',o.male_only?'角色为男性':'',o.same_faith?'信仰相同':'',o.same_dynasty?'同一宗族':'']);
  const ok=religious&&(!o.same_faith||ctx.same)&&(!o.same_dynasty||ctx.dyn)&&(!o.male_only||ctx.sex==='m')&&(!o.female_only||ctx.sex==='f');
  const z=O[o.opinion_modifier],skip=o.ignore_opinion_value_if_same_trait&&ctx.shared;
  const body='<div class="ruleTop"><b>'+esc(req.join(' · ')||'持有该特质')+'</b></div><div>好感 '+(ok&&skip?'0（双方都有该特质）':sgn(z.value))+(z.extra.length?'　'+z.extra.map(t=>reasons[t]).join('、'):'')+'</div>'+
   (o.ignore_opinion_value_if_same_trait?hint('双方都有该特质时免除好感修正'+(z.extra.length?'，惩罚理由仍保留。':'。')):'');
  return direct.observerRow(o,i,ok,body)
 }).join('')+hint('按观察者礼仪逐条判断。不同理由分别列出，不把这些数值加到角色自身属性。'),'<small>'+esc(L[ctx.judge||ctx.r]?.n||'无预设')+'</small>')
}
function recordInfo(v){
 const m=v.meta,pairs=[];
 const put=(k,x)=>{if(x!==undefined&&x!=='')pairs.push(control(k,esc(x)))};
 if(m.minimum_age||m.maximum_age)put('年龄范围',(m.minimum_age||'0')+' 岁'+(m.maximum_age?' 至 '+m.maximum_age+' 岁':'起'));
 if(m.valid_sex)put('性别限制',m.valid_sex==='male'?'男性':'女性');
 if(m.shown_in_ruler_designer==='no')put('统治者设计器','不显示');
 else put('设计器花费',(m.ruler_designer_cost||0)+' 点');
 if(m.genetic==='yes')put('先天特质','按遗传机制判定');
 if(m.birth)put('未遗传时的出生概率',m.birth+'%');
 if(m.random_creation)put('随机创建概率',m.random_creation+'%');
 if(m.inherit_chance){put('单亲遗传概率',m.inherit_chance+'%');put('双亲均持有时',(Number(m.both_parent_has_trait_inherit_chance)||r5(100-(100-m.inherit_chance)**2/100))+'%')}
 if(m.parent_inheritance_sex)put('遗传来源',({male:'父亲',female:'母亲',all:'父母'})[m.parent_inheritance_sex]);
 for(const [key,txt]of [['inheritance_blocker','继承限制'],['claim_inheritance_blocker','宣称继承限制']])if(m[key])put(txt,({dynasty:'阻止宗族内继承',secular:'仅来自同信仰神权制神职人员',all:'禁止继承',none:'无'})[m[key]]);
 for(const [key,txt,n]of [['incapacitating','统治','需要摄政'],['can_have_children','生育','无法生育'],['disables_combat_leadership','指挥','不能担任将领'],['immortal','寿命','永生'],['clergy','身份','神职人员'],['culture_succession_prio','继承排序','符合对应文化规则时优先按长幼排序']])if(m[key])put(txt,n);
 if(m.shown_in_encyclopedia==='no')put('游戏百科','默认隐藏');
 return '<div class="facts">'+pairs.join('')+'</div>'
}
function relations(k){
 const v=A[k],families=opposites[k],same=groupOf(k).filter(t=>t!==k);
 const comps=E(v.compat).filter(([t])=>A[t]).map(([t,x])=>{const n=Number(String(x).replace(/^@(pos|neg)_compat_(low|medium|high)$/,(all,dir,b)=>({low:5,medium:15,high:30})[b]*(dir==='pos'?1:-1)));return Number.isFinite(n)?link(t,name(t)+' '+sgn(n)):''}).join('');
 return sec('获取与关联',recordInfo(v)+(families.length?'<h3>相反特质</h3><div class="links">'+families.map(t=>link(t)).join('')+'</div>':'')+
 (same.length?'<h3>同组特质</h3><div class="links">'+same.map(t=>link(t)).join('')+'</div>':'')+
 fold('特质相容性 · '+E(v.compat).length,comps?hint('用于特质相容性判定，与角色好感分开。')+'<div class="links">'+comps+'</div>':'')+
 fold('原版文件与标识','<div class="source">common/traits/00_traits.txt · 第 '+v.line+' 行<br>'+k+'<br>Build '+db.build+
 (v.flags.length?'<br>标记　'+v.flags.map(([f])=>esc(f)).join(' / '):'')+'</div>'),'<small>原版定义</small>')
}
function artFor(v,k){
 if(k==='lifestyle_traveler')return 'travel';
 if(k==='lifestyle_hunter')return 'wood';
 return ({lifestyle:'camp',commander:'steppe',health:'heal',childhood:'wood',congenital:'wood',physical:'camp',fame:'steppe'})[v.category]||'court'
}
function hero(k){
 const v=A[k],g=groupOf(k),c=cats[v.category],curr=name(k);
 const more=uniq([v.base,...v.names.map(t=>t[1])]).filter(n=>n!==curr);
 const dyn=more.length?glyph('names/'+k,'另有 '+more.length+' 种称谓'):'';
 const warn=uniq([v.meta.minimum_age>ctx.age?'年龄低于 '+v.meta.minimum_age+' 岁':'',v.meta.maximum_age&&ctx.age>Number(v.meta.maximum_age)?'超过定义年龄':'',v.meta.valid_sex==='male'&&ctx.sex==='f'?'限男性':'',v.meta.shown_in_encyclopedia==='no'?'游戏百科默认隐藏':'']);
 return '<section class="hero" style="--art:var(--'+artFor(v,k)+')"><div class="heroTop"><div class="emblem" data-trait="'+k+'" tabindex="0">'+icon(k,'mainIcon')+'</div><div class="headCopy">'+
 '<div class="crumb">'+esc(c)+'特质'+(gradeOf(v)?' · '+gradeOf(v):'')+(v.tracks.length?'　·　'+v.tracks.length+' 条经验路线':v.group?'　·　同组 '+g.length+' 项':'')+'</div><h2 tabindex="0" data-trait="'+k+'">'+esc(curr)+'</h2>'+(dyn?'<div class="aliases">'+dyn+'</div>':'')+'</div><button class="gold" data-action="pin">＋ 加入对比</button></div>'+
 '<p>'+esc(description(k))+'</p>'+(warn.length?'<div class="notice">'+warn.join('　·　')+'。按持有时试算。</div>':'')+
 (g.length>1?'<div class="grade">'+g.map(x=>'<a data-trait="'+x+'" href="#'+x+'" class="'+(x===k?'now':'')+'">'+A[x].level+'　'+esc(name(x))+'</a>').join('')+'</div>':'')+'</section>'
}
function panel(){
 const k=id,v=A[k];document.title=name(k)+' · CK3 特质图鉴';
 $('where').textContent=name(k)+' ↑';
 $('detail').innerHTML=hero(k)+trackSection(k)+benefits(k,compute(k))+acquired(v)+faithDetails(k)+conditionRows(k)+observer(k)+relations(k)
}
function detailRows(k){
 const v=A[k],arr=E(compute(k).result).filter(([m])=>visible(m));
 return '<div class="ttTitle">'+icon(k,'tipIcon')+'<div><strong>'+esc(name(k))+'</strong><small>'+cats[v.category]+'特质'+(gradeOf(v)?' · '+gradeOf(v):'')+'</small></div></div>'+
 '<div class="ttScroll">'+arr.map(([m,n])=>control(esc(effectLabel(m)),value(m,n))).join('')+
 v.flags.filter(([,t])=>t).map(([,t])=>'<div>· '+esc(t)+'</div>').join('')+
 (v.tracks.length?'<div class="ttTracks">'+v.tracks.map(t=>'<div>'+glyph('h/'+k+'/'+t.k,esc(t.n))+'　'+xpAt(k,t.k)+' / 100</div><div class="meter"><i style="width:'+xpAt(k,t.k)+'%"></i>'+t.steps.map((s,i)=>'<em data-tip="e/'+k+'/'+t.k+'/'+s.at+'" style="left:'+s.at+'%">'+(i+1)+'</em>').join('')+'</div>').join('')+'</div>':'')+
 acquired(v,true)+vowData(k,true)+
 '<p class="flavor">'+esc(description(k))+'</p></div>'
}
function tooltip(code){
 const [kind,k,h,at]=code.split('/');
 if(kind==='a')return detailRows(k);
 if(kind==='names')return '<strong>原版称谓</strong><p>'+esc(uniq([A[k].base,...A[k].names.map(x=>x[1])]).join('、'))+'</p>'+hint('随人物条件或经验变化，搜索任一名称均可找到。');
 if(kind==='v'){
  const cur=compute(id);if(!cur.log[k])return '';
  return '<strong>'+effectLabel(k)+'　'+value(k,cur.result[k])+'</strong><div class="ttScroll">'+cur.log[k].map(x=>control(esc(x.via),value(k,x.n))).join('')+'</div>'
 }
 if(kind==='h'||kind==='e'){
  const t=A[k].tracks.find(t=>t.k===h),s=t.steps.find(s=>s.at===+at);
  return '<strong>'+esc(t.n)+'　'+xpAt(k,h)+' / 100</strong>'+'<div class="trackText">'+trackText(t)+'</div>'+
  (s?'<p>需要 '+s.at+' 经验 · 本档新增</p>'+rawFX(s.fx)+s.more.map(b=>hint(esc(cite(b))+'　'+rawFX(b.fx))).join('')+(s===t.steps[0]?'':hint('先前各档继续生效。')):hint('点击数字可直接切换经验。'))
 }
 return ''
}


const predicates={xp:['有经验路线',v=>v.tracks.length],group:['分级特质',v=>v.group],culture:['文化有影响',v=>v.branches.some(b=>b.type==='c')],faith:['礼仪有影响',v=>v.op.length||v.evaluations||v.branches.some(b=>b.type==='r')],dyn:['动态称谓',v=>v.names.length>1],meter:['随数值变化',v=>v.by.length],op:['关系判定',v=>v.op.length],hidden:['百科隐藏',v=>v.meta.shown_in_encyclopedia==='no']};
const lead=[start,'calm','brave','greedy','intellect_good_3','lifestyle_merchant','lifestyle_hunter','lifestyle_mystic','pilgrim','ill','witch','tourney_participant','education_diplomacy_5'];
const order=uniq([...lead.filter(k=>A[k]),...catalog]);
function directory(){
 const isFx=tab==='effects';
 $('listName').textContent=isFx?'效果反查':'特质目录';
 $('query').value=search;
 $('cat').innerHTML=options([['','全部分类'],...E(cats).map(([k,n])=>[k,n+' · '+catalog.filter(i=>A[i].category===k).length]).filter(([k])=>catalog.some(i=>A[i].category===k))],filter);
 $('cond').innerHTML=options([['','全部特性'],...E(predicates).map(([i,[n,fn]])=>[i,n+' · '+catalog.filter(k=>fn(A[k])).length])],extra);
 const all=K(freq).filter(k=>visible(k)||chosenFx===k).sort((a,b)=>sortcn(M[a].n,M[b].n));
 $('reverse').innerHTML=isFx?'<select aria-label="反查效果" id="targetFx">'+options([['','请选择效果'],...all.map(k=>[k,M[k].n+'　'+freq[k].length+' 项'])],chosenFx)+'</select>':'';
 $all('[data-nav]').forEach(x=>x.classList.toggle('on',x.dataset.nav===tab));
 results()
}
function results(){
 const word=search.trim().toLowerCase(),isFx=tab==='effects'&&chosenFx;
 const found=order.filter(k=>{
  const v=A[k];
  return (!isFx||freq[chosenFx].includes(k))&&(!filter||filter===v.category)&&(!extra||predicates[extra][1](v))&&(!word||v.keywords.includes(word))
 });
 if(word)found.sort((a,b)=>Number(name(b).includes(word))-Number(name(a).includes(word)));
 if(isFx)found.sort((a,b)=>Number(A[b].fx.some(r=>r[0]===chosenFx))-Number(A[a].fx.some(r=>r[0]===chosenFx)));
 $('num').textContent=found.length+' 项';
 $('list').innerHTML=found.map(k=>{
  const v=A[k],active=k===id,meta=uniq([cats[v.category],gradeOf(v),v.tracks.length?v.tracks.length+' 条路线':'',v.branches.length?'条件加成':'',v.meta.shown_in_encyclopedia==='no'?'隐藏':'']);
  let second=meta.join(' · ');
  if(isFx){
   const b=compute(k).result,match=b[chosenFx];
   second=match===undefined?'需满足条件或经验':M[chosenFx].n+' '+fmt(chosenFx,match)
  }
  return '<a class="item '+(active?'active':'')+'" href="#'+k+'" data-trait="'+k+'" '+(active?'aria-current="page"':'')+'>'+icon(k).replace('<img ','<img loading="lazy" decoding="async" ')+'<span><b>'+esc(name(k))+'</b><small>'+esc(second)+'</small></span><i>›</i></a>'
 }).join('')||'<div class="empty">没有符合当前筛选的特质。<button class="quiet" data-action="clear">清除筛选</button></div>'
}
function redraw({scroll=false,rail=false}={}){
 const top=$('settings')?.scrollTop||0,left=$('list').scrollTop;
 refresh();directory();panel();context();
 $('settings').scrollTop=top;$('list').scrollTop=left;
 if(rail){
  const el=$('list').querySelector('.active');if(el)$('list').scrollTop=Math.max(0,el.offsetTop-45)
 }
 if(scroll){if(innerWidth>880)window.scrollTo(0,0);else $('detail').scrollIntoView({block:'start'})}
}
function resetFilter(){search=filter=extra=chosenFx='';tab='all'}
function go(k,historyEntry=true){
 direct.reset();
 if(!A[k])return;
 if(historyEntry&&id!==k)history.pushState(null,'','#'+k);
 if(id!==k){opened.delete('levels');opened.delete('ai')}
 id=k;redraw({scroll:true,rail:true})
}
function popup(n,h,cls=''){
 $('dlgName').textContent=n;$('dlg').innerHTML=h;$('pop').className=cls;
 if(!$('pop').open)$('pop').showModal();$('dlg').scrollTop=0
}
function snapshot(){
 const {result}=compute(id);
 return {id,faithLine:beliefCompare(id),n:name(id),ico:variant(A[id].ico,id),result,desc:description(id),at:year+' · '+scenario(),xp:A[id].tracks.map(t=>t.n+' '+xpAt(id,t.k)).join('　'),changes:uniq([...ctx.add.map(t=>'＋'+S[t]),...ctx.remove.map(t=>'−'+S[t]),...A[id].by.map(t=>factors[t][0]+' '+ctx[t])]).join(' · '),settings:{ctx:structuredClone(ctx),xp:{...xp[id]},year,packs:[...packs]}}
}
function counters(){$('cmpCount').textContent=saved.length?saved.length+'/2':''}
function compare(){
 const cur=snapshot();
 if(!saved.length){saved=[cur];counters()}
 const a=saved[0],b=saved[1]||cur;
 const diff=JSON.stringify(a.settings)!==JSON.stringify(b.settings)||a.id!==b.id;
 const cell=(x,i)=>'<div><div class="cmpName">'+pic(x.ico,'tipIcon')+'<b>'+esc(x.n)+'</b></div><small>'+(i&&!saved[1]?'当前试算':'已保存')+' · '+esc(x.at)+'</small><div>'+esc(x.xp)+'</div><small>'+esc(x.changes)+'</small>'+(x.faithLine?'<p>'+esc(x.faithLine)+'</p>':'')+(i&&!saved[1]?'':'<button class="quiet" data-load="'+i+'">恢复这组条件</button>')+'</div>';
 const rows=uniq([...K(a.result),...K(b.result)]).filter(visible).map(m=>{
  const x=a.result[m],y=b.result[m],delta=r5((y||0)-(x||0));
  return '<tr class="'+(x!==y?'diff':'')+'"><td>'+esc(effectLabel(m))+'</td><td>'+(x===undefined?'—':value(m,x))+'</td><td>'+(y===undefined?'—':value(m,y))+'</td><td>'+(M[m].yes?(x===y?'—':x?'失去':'获得'):delta?value(m,delta):'—')+'</td></tr>'
 }).join('');
 popup('并排对比','<div class="pad">'+(!diff?hint('已保留第一组。关闭后调整经验、角色条件或选择其他特质，再点「加入对比」。'):'')+
 '<div class="cmp">'+cell(a,0)+cell(b,1)+'</div><table><thead><tr><th>常规效果</th><th>左侧</th><th>右侧</th><th>右侧变化</th></tr></thead><tbody>'+rows+'</tbody></table>'+
 hint('空白项按零计算差值。表内比较常规数值。礼仪评价单列在两侧身份下，惩罚理由和特殊规则在详情查看。')+
 '<div class="actions"><button data-action="unpin">清空对比</button><button data-action="replace">用当前值替换右侧</button><button data-action="close">返回继续选择</button></div></div>','wide')
}
function stash(){
 const cur=snapshot();
 if(!saved.length){saved.push(cur);counters();showNotice('已保留 '+cur.n+'。调整条件或选择另一特质，再加入对比。')}
 else{saved[1]=cur;counters();compare()}
}
function showNotice(s){
 document.getElementById('toast')?.remove();
 const el=document.createElement('div');el.id='toast';el.setAttribute('role','status');el.textContent=s;document.body.append(el);setTimeout(()=>el.remove(),3200)
}
function help(){
 popup('数据与试算范围','<div class="pad help"><h3>从效果选择条件</h3><p>在「条件加成」行应用条件，缺经验时只补到该档。多个来源可点名称，或按「选择传统」等按钮定位到角色条件。点已选名称取消，点「撤销」恢复上一次操作。好感、年龄与数值加成也可从对应行调整。</p><h3>按角色查看</h3><p>默认角色为 30 岁男性、意大利文化、罗马礼，扩展开启。可在角色条件里载入其他预设或直接增减相关传统、教义和信条。未读取存档。文化按原版文化定义，信仰和礼仪按所选开局历史载入，部分历史、事件与未启用模板也可浏览。</p><h3>特质经验</h3><p>每条路线分开计 0–100 经验。达到门槛时累加该档与此前各档。按数字跳到指定门槛，悬停查看分档效果。同组教育、伤势和先天特质只取选中的一级。可保留同一特质的两组条件作对比。</p><h3>效果口径</h3><p>显示该特质本身的贡献。同名修正按原版修正键合并，条件按来源生效。每级或每点加成为输入值乘系数。未满 16 岁按儿童，50 岁起按老年试算。先天特质按原版遗传机制处理，出生基础概率与实际遗传概率有区别。</p><p>仅对明确的特质字段、文化和礼仪参数、好感规则进行试算。性格相容性、隐藏与电脑角色倾向单列。自选组合不等同于游戏内可取得的组合。外部事件、特殊人物变量、完整的遗传过程和引擎最终结算未模拟。</p><h3>来源</h3><p>本机 Build '+db.build+' · 原版特质 '+db.proof.count+' 项，'+db.proof.tracks+' 条路线，'+db.proof.steps+' 个经验档。'+db.proof.culture+' 段文化修正，'+db.proof.rite+' 段礼仪修正，'+db.proof.opinion+' 条条件好感规则。图标、界面纹理和简中原文来自游戏文件，部分名称及单位由图鉴整理。原版窗口同场景实测另行记录。</p></div>')
}
function changeXP(h,val,partial=false){
 direct.reset();
 const n=Math.max(0,Math.min(100,Math.round(Number(val)||0)));
 (xp[id]??={})[h]=n;
 if(partial){
  const track=$all('[data-track]').find(x=>x.dataset.track===h);
  track.querySelector('[data-track-n]').value=n;track.querySelector('[data-slide]').style.setProperty('--v',n+'%');
  const current=A[id],route=current.tracks.find(t=>t.k===h),tmp=document.createElement('div');tmp.innerHTML=trackBox(id,route);
  track.querySelector('.next').innerHTML=tmp.querySelector('.next').innerHTML;
  track.querySelector('.trackHead small').textContent=tmp.querySelector('.trackHead small').textContent;
  $('detail').querySelector('.hero').outerHTML=hero(id);
  $('detail').querySelector('.resultPanel').outerHTML=benefits(id,compute(id));
  return
 }
 const scrollY0=window.scrollY;
 panel();results();$('where').textContent=name(id)+' ↑';window.scrollTo(0,scrollY0)
}
// Row actions are intentions. Their only inputs are the live role controls and trait XP.
const direct=(()=>{
 const history=[],maxHistory=30;
 let focus=null;
 const nextKey=(el)=>el.closest('[data-goal]')?.dataset.goal;
 const byKey=key=>$('detail').querySelector('[data-goal="'+key+'"]');
 const stamp=()=>JSON.stringify([id,year,[...packs],ctx,xp[id]||{}]);
 const last=()=>history.length&&history.at(-1).after===stamp()?history.at(-1):null;
 const shown=rows=>rows.filter(([m])=>visible(m));
 const tag=(text,cl='')=>'<span class="need '+cl+'">'+esc(text)+'</span>';
 const joined=arr=>arr.filter(Boolean).join(' · ');
 const typeName=keys=>keys.every(k=>D[k])?'教义':keys.every(k=>T[k])?'信条':keys.every(k=>sourceType(k)==='c')?'传统':'来源';
 const covers=(set,p)=>P[p]?.some(k=>set.has(k));
 const pathLabel=b=>b.h?b.track+' '+b.at+' 经验':'';
 const srcLabel=k=>S[k]||D[k]?.n||'';
 function replacement(keys){
  if(keys.length!==1||!D[keys[0]])return '';
  const t=keys[0],old=[...env.selected].find(k=>k!==t&&D[k]?.grp===D[t].grp);
  return old?'将替换「'+srcLabel(old)+'」':''
 }
 function rowLabel(b){
  return (shown(b.fx).length?shown(b.fx):b.fx).map(([m,n])=>M[m].n+' '+fmt(m,n)).join('、')
 }
 function branchPlan(k,b){
  const all=P[b.p],selected=all.filter(s=>env.selected.has(s)),need=!selected.length,raise=!enough(b,k);
  const live=!need&&!raise,choice=need&&all.length>1;
  return {all,selected,need,raise,live,choice,replace:need?replacement(all):'',goal:rowLabel(b),xp:raise?pathLabel(b):''}
 }
 function feedback(key){
  const h=last();
  if(!h||h.key!==key)return '';
  return '<div class="applied" role="status"><span>'+esc(h.note)+(h.summary?'<small>'+esc(h.summary)+'</small>':'')+'</span><button class="quiet" data-do="undo">撤销</button></div>'
 }
 function button(label,mode='apply',style=''){
  return '<button type="button" data-do="'+mode+'" class="apply '+style+'">'+label+'</button>'
 }
 function rule(k,b,small=false){
  const key=(small?'s':'b')+b.line,plan=branchPlan(k,b),{selected,all,need,raise,live,choice}=plan;
  const op=choice?'选择'+typeName(all):need?'应用条件':'升至 '+b.at;
  const action=live?'<span class="onFlag">✓ 已生效</span>':button(op,choice?'choose':'apply',choice?'locate':'');
  const lead=shown(b.fx).length?shown(b.fx):b.fx;
  const fx=lead.map(([m,n])=>'<span class="unitGain">'+(small?effectLink(m).replace('data-fx=','data-step-fx='):effectLink(m))+' '+value(m,n)+'</span>').join('');
  const subtotal=live?compute(k).result:{};
  const rollup=lead.filter(([m,n])=>live&&mapped(m)===m&&!scaled[m]&&!M[m].yes&&subtotal[m]!==undefined&&subtotal[m]!==n);
  const total=rollup.length?'<div class="groupTotal">'+rollup.map(([m])=>esc(effectLabel(m))+'合计 '+value(m,subtotal[m])).join('　')+'</div>':'';
  const group=all.length>1;
  const source=group?'<span class="miniTitle">'+(need?'任选一项':'任一即可')+'</span>'+all.map(s=>{
   const on=env.selected.has(s);
   return '<button class="optionTag '+(on?'picked':'')+'" type="button" data-do="source" data-option="'+s+'" aria-pressed="'+on+'">'+(on?'✓ ':'')+esc(S[s])+'</button>'
  }).join(''):'<button class="optionTag '+(need?'':'picked')+'" type="button" data-do="source" data-option="'+all[0]+'" aria-pressed="'+(!need)+'" aria-label="'+(need?'采用':'取消采用')+esc(S[all[0]])+'">'+(need?'缺 ':'✓ ')+esc(S[all[0]])+'</button>';
  const visibleReplace=plan.replace||(need&&all.some(k=>D[k])?uniq(all.map(k=>replacement([k]))).join('，'):'');
  const tip=visibleReplace?'<small class="warn">'+esc(visibleReplace)+'</small>':'';
  const xpTag=b.h?tag(raise?b.track+' '+xpAt(k,b.h)+' → '+b.at+' 经验':b.track+' ≥ '+b.at+' 经验',raise?'':'ok'):'';
  const off=live&&all.length===1?'<button type="button" class="miniRemove" data-do="source" data-option="'+selected[0]+'">取消采用</button>':'';
  return '<div data-goal="'+key+'" data-branch="'+b.p+'" class="linePick '+(live?'live ':'')+(small?'compact ':'')+(lead.some(([m])=>mapped(m)===chosenFx)?'matched':'')+'">'+
   '<div class="pickRow"><div class="pickBody"><div class="rewards">'+(b.h?'<small class="tierLabel">本档</small>':'')+fx+'</div><div class="requirements">'+source+xpTag+'</div>'+tip+total+'</div><div class="pickOps">'+action+off+'</div></div>'+feedback(key)+'</div>'
 }
 function branches(k){
  const rows=A[k].branches;if(!rows.length)return '';
  const grouped=uniq(rows.map(b=>b.p)).flatMap(p=>rows.filter(t=>t.p===p));
  const n=rows.filter(b=>env.params.has(b.p)&&enough(b,k)).length;
  return sec('条件加成',grouped.map(b=>rule(k,b)).join(''),'<small>'+n+' / '+rows.length+' 条已计入合计</small>','conditionPanel')
 }
 function extras(k,extra){
  const combined=new Map();
  for(const x of extra){
   const v=combined.get(x.m);
   if(v){v.n=r5(v.n+x.n);v.raw=r5(v.raw+x.raw)}
   else combined.set(x.m,{...x})
  }
  return [...combined.values()].map(x=>{
   const scale=scaled[x.m],key='x'+x.m;
   if(scale)return '<div class="linePick measured" data-goal="'+key+'"><div class="pickRow"><div class="pickBody">'+esc(M[x.m].n)+' '+value(x.m,x.raw)+' × '+ctx[scale[0]]+' = '+value(x.q,x.n)+'</div>'+button('调整'+factors[scale[0]][0],'number','locate')+'</div>'+feedback(key)+'</div>';
   const p=extraPlan(x.m);
   if(!p)return '';
   return '<div class="linePick measured '+(x.matched?'live':'')+'" data-goal="'+key+'"><div class="pickRow"><div class="pickBody">'+nice(x.m,x.raw)+'<div class="requirements">'+tag(p.text,x.matched?'ok':'')+'</div>'+(!x.matched&&p.warning?'<small class="warn">'+esc(p.warning)+'</small>':'')+'</div>'+(x.matched?'<span class="onFlag">✓ 已计入</span>':button('应用条件'))+'</div>'+feedback(key)+'</div>'
  }).join('')
 }
 function extraPlan(m){
  const diff=(vars,text,warning='')=>({vars,text,warning});
  if(m==='elderly_health')return diff({age:50},'年满 50 岁',ctx.age+' 岁 → 50 岁');
  if(m==='child_health')return diff({age:15},'未满 16 岁',ctx.age+' 岁 → 15 岁');
  if(m==='opposite_opinion')return diff({opposite:true,shared:false},'对方持有相反特质',ctx.shared?'将取消「对方也有这项特质」':'');
  if(m==='same_opinion'||m==='same_opinion_if_same_faith'){
   const same=m==='same_opinion_if_same_faith';
   return diff({shared:true,opposite:false,...(same?{same:true}:{})},'对方也有这项特质'+(same?' · 信仰相同':''),ctx.opposite?'将取消「对方持有相反特质」':'')
  }
 }
 function observerPlan(o){
  const judge=ctx.judge?state.L[ctx.judge]:null;
  const set=judge?new Set([...judge.docs,...judge.ten]):env.selected;
  const positive=o.check_missing!=='yes',all=P[o.parameter]||[];
  const need=!!o.parameter&&positive!==!!covers(set,o.parameter);
  const vars={},missing=[];
  if(need)missing.push((positive?'缺 ':'移除 ')+all.map(s=>S[s]).join(' 或 '));
  if(o.female_only&&ctx.sex!=='f'){vars.sex='f';missing.push('改为女性')}
  if(o.male_only&&ctx.sex!=='m'){vars.sex='m';missing.push('改为男性')}
  if(o.same_faith&&!ctx.same){vars.same=true;missing.push('信仰相同')}
  if(o.same_dynasty&&!ctx.dyn){vars.dyn=true;missing.push('同一宗族')}
  const chooseJudge=need&&!!judge;
  const replace=need&&positive&&!judge?replacement(all):'';
  return {need,all,positive,vars,missing,chooseJudge,replace}
 }
 function observerRow(o,i,ok,body){
  const key='o'+i,p=observerPlan(o),act=p.chooseJudge?button('选择观察者礼仪','judge','locate'):button('应用条件');
  return '<div data-goal="'+key+'" class="rule opRow '+(ok?'met':'')+'"><div class="pickRow"><div class="pickBody">'+body+
   (ok?'':'<div class="requirements">'+p.missing.map(n=>tag(n)).join('')+'</div>')+
   (p.replace?'<small class="warn">'+esc(p.replace)+'</small>':'')+'</div>'+(ok?'<span class="onFlag">✓ 已生效</span>':act)+'</div>'+feedback(key)+'</div>'
 }
 function clearFocus(){
  focus=null;
  $('selectorNote')?.remove();
  $all('.guided,.targetField,.isGoal').forEach(n=>n.classList.remove('guided','targetField','isGoal'));
  $all('[data-suggest]').forEach(n=>{n.textContent=n.dataset.suggest;delete n.dataset.suggest;n.disabled=false});
 }
 function reset(){
  clearFocus();history.length=0;
  $all('.applied').forEach(n=>n.remove())
 }
 function returnTo(target,spot,focusButton=false){
  const node=byKey(target);
  if(!node)return;
  const pad=innerWidth<=880?63:24;
  const pos=Math.max(pad,Math.min(spot,innerHeight-node.offsetHeight-30));
  window.scrollBy(0,node.getBoundingClientRect().top-pos);
  node.classList.add('ping');
  setTimeout(()=>node.classList.remove('ping'),1500);
  if(focusButton)node.querySelector('[data-do]')?.focus({preventScroll:true})
 }
 function cancel(){
  if(!focus)return;
  const {key,spot}=focus;
  clearFocus();returnTo(key,spot,true)
 }
 function point(key,spot,kind,choices,goal,description,field){
  clearFocus();
  const isSource=kind==='choose',num=kind==='number';
  const fields=isSource?choices.map(k=>$('settings').querySelector('[data-src="'+k+'"]')):[field];
  if(!fields.length||!fields.every(Boolean))return;
  focus={key,spot,kind,choices,field};
  byKey(key)?.classList.add('isGoal');
  const lead=fields[0].closest('label'),part=lead.parentElement;
  if(isSource){
   part.classList.add('guided');
   for(const input of fields)input.closest('label').classList.add('targetField')
  }else lead.classList.add('targetField');
  const note=document.createElement('div');note.id='selectorNote';note.setAttribute('role','status');
  note.innerHTML='<div><strong>'+esc(goal)+'</strong><button class="quiet" data-do="cancel">取消</button></div><p>'+esc(description)+'</p>';
  if(isSource)part.querySelector('.heading').after(note);else lead.before(note);
  const scroller=$('settings');
  if(innerWidth<=880){
   window.scrollBy(0,note.getBoundingClientRect().top-64)
  }else scroller.scrollTop+=note.getBoundingClientRect().top-scroller.getBoundingClientRect().top-10;
  fields[0].focus({preventScroll:true});
  if(num)field.select()
 }
 function update(key,spot,mutate){
  const before=stamp(),start=compute(id).result;
  const prev=structuredClone({ctx,xp:xp[id]||{}});
  clearFocus();
  const note=mutate();
  refresh();
  if(before===stamp()){redraw({});returnTo(key,spot);return}
  const current=compute(id).result;
  const targets=key.startsWith('x')?[mapped(key.slice(1))]:(A[id].branches.find(b=>b.line===+key.slice(1))?.fx||[]).map(([m])=>mapped(m));
  const summary=uniq([...targets,...K(current),...K(start)]).filter(m=>visible(m)&&current[m]!==start[m])
   .map(m=>effectLabel(m)+' '+(m in start?fmt(m,start[m]):'无')+' → '+(m in current?fmt(m,current[m]):'无'));
  if(history.length&&!lastAt(before))history.length=0;
  history.push({key,prev,after:stamp(),note,summary:summary.slice(0,4).join('　')+(summary.length>4?' 等 '+summary.length+' 项':'')});
  if(history.length>maxHistory)history.shift();
  redraw({});returnTo(key,spot)
 }
 function lastAt(sig){return history.at(-1)?.after===sig}
 function applyBranch(key,spot,chosen,sourceClick=false){
  const b=A[id].branches.find(b=>b.line===+key.slice(1));if(!b)return;
  const p=branchPlan(id,b);
  if(!chosen&&p.choice){
   point(key,spot,'choose',p.all,p.goal,'从下方高亮的 '+p.all.length+' 项中选一项'+(p.raise?'，同时调至'+p.xp:'')+'。选好后返回本行。');
   return
  }
  const selected=chosen||p.all[0],remove=sourceClick&&env.selected.has(selected);
  update(key,spot,()=>{
   const notes=[];
   if(p.need||chosen){
    const swap=replacement([selected]);
    srcToggle(selected,!remove);
    notes.push((remove?'已取消 ':'已采用 ')+S[selected]+(swap?'，'+swap.replace('将替换','已替换'):''))
   }
   if(p.raise&&!remove){
    (xp[id]??={})[b.h]=b.at;
    notes.push(b.track+'升至 '+b.at+' 经验')
   }
   return joined(notes)
  })
 }
 function activateObserver(key,spot,observer){
  const o=A[id].op[+key.slice(1)],p=observerPlan(o);
  if(p.chooseJudge&&!observer){
   const allowed=K(state.L).filter(x=>{const r=state.L[x];return p.positive===!!covers(new Set([...r.ten,...r.docs]),o.parameter)});
   const field=$('settings').querySelector('[data-input=judge]');
   const same=(!!covers(env.selected,o.parameter)===p.positive);
   if(same)allowed.unshift('');
   point(key,spot,'judge',allowed,'观察者礼仪','选择带 ✓ 的礼仪，或改为跟随角色后再应用。'+(K(p.vars).length?'同步调整 '+p.missing.slice(1).join('、'):'') ,field);
   for(const option of field.options){
    option.dataset.suggest=option.textContent;
    if(allowed.includes(option.value))option.textContent='✓ '+option.textContent;
    else if(option.value)option.disabled=true
   }
   return
  }
  update(key,spot,()=>{
   if(observer)ctx.judge=observer.value;
   else if(p.need)for(const s of p.all)srcToggle(s,p.positive);
   Object.assign(ctx,p.vars);
   return '已应用 '+joined([observer?'观察者 · '+(L[observer.value]?.n||'跟随角色礼仪'):'',...p.missing.slice(observer?1:0)])
  })
 }
 function change(el){
  if(!focus)return false;
  const {key,spot,kind,choices,field}=focus;
  if(kind==='choose'&&el.checked&&choices.includes(el.dataset.src)){
   applyBranch(key,spot,el.dataset.src);return true
  }
  if(kind==='judge'&&field===el){
   if(choices.includes(el.value))activateObserver(key,spot,el);
   else if(!el.value)update(key,spot,()=>{ctx.judge='';return '已跟随角色礼仪，可继续应用本行条件'});
   else el.value=ctx.judge;
   return true
  }
  if(kind==='number'&&field===el){
   const prop=field.dataset.num,n=Math.max(+field.min,Math.min(+field.max,Math.round(+field.value||0)));
   update(key,spot,()=>{ctx[prop]=n;return factors[prop][0]+'已改为 '+n});return true
  }
  return false
 }
 function click(el){
  const d=el.dataset,key=nextKey(el);
  if(d.do==='cancel'){cancel();return}
  if(!key)return;
  const spot=byKey(key).getBoundingClientRect().top;
  if(d.do==='undo'){
   const prev=last();if(!prev||prev.key!==key)return;
   history.pop();clearFocus();ctx=prev.prev.ctx;xp[id]=prev.prev.xp;
   redraw({});returnTo(key,spot);return
  }
  if(key[0]==='b'||key[0]==='s')applyBranch(key,spot,d.option,d.do==='source');
  else if(key[0]==='o')activateObserver(key,spot);
  else if(key[0]==='x'){
   const m=key.slice(1);
   if(scaled[m]){
    const prop=scaled[m][0];
    point(key,spot,'number',[],M[m].n,'修改'+factors[prop][0]+'后按回车或移出输入框。',$('settings').querySelector('[data-num="'+prop+'"]'));return
   }
   const {vars,text}=extraPlan(m);
   update(key,spot,()=>{Object.assign(ctx,vars);return '已应用 '+text})
  }
 }
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&focus&&!$('pop').open){e.preventDefault();cancel()}});
 return {branches,rule,extras,observerRow,change,click,reset,clearFocus}
})();


function srcToggle(t,checked){
 const toggled=(s,on)=>{
  ctx.add=ctx.add.filter(x=>x!==s);ctx.remove=ctx.remove.filter(x=>x!==s);
  if(on!==env.preset.has(s))ctx[on?'add':'remove'].push(s)
 };
 if(checked&&D[t])for(const x of env.selected)if(x!==t&&D[x]?.grp===D[t].grp)toggled(x,false);
 toggled(t,checked)
}
const tipStack=[];let delay,closing,holdPress,ignoreTap,pending;
function hide(depth=0){clearTimeout(delay);clearTimeout(closing);pending=null;while(tipStack.length>depth){const t=tipStack.pop();t.el.removeAttribute('aria-describedby');t.box.remove()}}
const hit='[data-tip],[data-trait]';
function tips(el,held=false){
 if(!el?.isConnected)return;
 const parent=el.closest('.tip'),level=parent?tipStack.findIndex(t=>t.box===parent)+1:0;
 if(tipStack[level]?.el===el)return;
 const code=el.dataset.tip||'a/'+el.dataset.trait,h=tooltip(code);
 if(!h)return;
 hide(level);
 const box=document.createElement('div');box.className='tip';box.dataset.code=code;box.id='info-'+level;box.setAttribute('role','tooltip');box.innerHTML=h;
 document.body.append(box);el.setAttribute('aria-describedby',box.id);tipStack.push({el,box});
 const r=el.getBoundingClientRect(),w=box.offsetWidth,bh=box.offsetHeight;
 let left=r.right+7,y=r.top-7;
 if(left+w>innerWidth-10)left=r.left-w-7;
 if(left<9){left=Math.min(innerWidth-w-10,Math.max(9,r.left));y=r.bottom+6+bh<=innerHeight?r.bottom+6:r.top-bh-6}
 box.style.left=Math.round(left)+'px';box.style.top=Math.round(Math.max(9,Math.min(innerHeight-bh-9,y)))+'px';
 if(held)box.classList.add('held')
}
document.addEventListener('pointerover',e=>{
 if(e.pointerType==='touch'||$('pop').open)return;
 clearTimeout(closing);const el=e.target.closest(hit),parent=e.target.closest('.tip');
 if(el&&pending===el)return;
 clearTimeout(delay);pending=el;
 if(el)delay=setTimeout(()=>tips(el),parent?240:160);
 else if(tipStack.length){const depth=parent?tipStack.findIndex(x=>x.box===parent)+1:0;closing=setTimeout(()=>hide(depth),180)}
});
document.addEventListener('pointerout',e=>{if(!e.relatedTarget&&e.pointerType!=='touch'){clearTimeout(delay);closing=setTimeout(()=>hide(),160)}});
document.addEventListener('focusin',e=>{if(e.target.matches(':focus-visible')&&e.target.matches(hit))tips(e.target)});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&tipStack.length){e.preventDefault();hide(tipStack.length-1)}});
document.addEventListener('pointerdown',e=>{
 ignoreTap=null;const el=e.target.closest(hit);
 if(!e.target.closest('.tip'))hide();
 if(e.pointerType==='touch'&&el)holdPress=setTimeout(()=>{ignoreTap=el;tips(el,true)},450)
},true);
for(const evt of ['pointercancel','pointerup'])document.addEventListener(evt,()=>clearTimeout(holdPress),true);
document.addEventListener('contextmenu',e=>{if(ignoreTap)e.preventDefault()});
window.addEventListener('scroll',e=>{if(!e.target.closest?.('.tip')){clearTimeout(holdPress);hide()}$('top').hidden=window.scrollY<520},true);
window.addEventListener('resize',()=>hide());


document.addEventListener('click',e=>{
 if(ignoreTap?.contains(e.target)){e.preventDefault();ignoreTap=null;return}
 if(e.target.closest('.tip'))return;
 hide();const el=e.target.closest('button,a[href^="#"]');if(!el)return;
 const d=el.dataset;
 if(d.do){direct.click(el);return}
 if(d.sex||d.max||d.load||['reset','clearExtra'].includes(d.action))direct.reset();
 else if(!['settings','detail'].includes(d.action))direct.clearFocus();
 if(el.tagName==='A'){e.preventDefault();go(el.hash.slice(1));return}
 if(d.nav){
  if(d.nav==='cmp'){compare();return}
  resetFilter();tab=d.nav;if(tab==='effects')chosenFx=A[id].keys.map(mapped).find(visible)||'diplomacy';
  directory();$('list').scrollTop=0;if(innerWidth<=880)$('catalog').scrollIntoView();return
 }
 if(d.fx||d.stepFx){resetFilter();tab='effects';chosenFx=d.fx||d.stepFx;directory();$('list').scrollTop=0;if(innerWidth<=880)$('catalog').scrollIntoView();return}
 if(d.sex){ctx.sex=d.sex;redraw({});return}
 if(d.pt||d.delta){const h=el.closest('[data-track]').dataset.track;changeXP(h,d.pt??xpAt(id,h)+Number(d.delta));return}
 if(d.set){changeXP(d.set,d.at);return}
 if(d.max){for(const t of A[id].tracks)(xp[id]??={})[t.k]=+d.max;panel();results();return}
 if(d.load){
  const b=saved[d.load];ctx=structuredClone(b.settings.ctx);xp[b.id]={...b.settings.xp};year=b.settings.year;packs=new Set(b.settings.packs);$('year').value=year;
  $('pop').close();go(b.id);return
 }
 switch(d.action){
  case'pin':stash();break;
  case'close':$('pop').close();break;
  case'replace':saved[1]=snapshot();counters();compare();break;
  case'unpin':saved=[];counters();$('pop').close();break;
  case'help':help();break;
  case'clear':resetFilter();directory();$('list').scrollTop=0;break;
  case'clearExtra':ctx.add=[];ctx.remove=[];redraw({});break;
  case'reset':ctx=defaults();packs=new Set(K(B.dlc));redraw({});break;
  case'detail':$('detail').scrollIntoView({block:'start'});break;
  case'catalog':$('catalog').scrollIntoView({block:'start'});break;
  case'settings':$('context').scrollIntoView({block:'start'});break;
  case'top':window.scrollTo(0,0);break;
 }
});
document.addEventListener('toggle',e=>{
 const t=e.target.dataset.fold;if(!t||!e.target.isConnected)return;
 if(e.target.open)opened.add(t);else opened.delete(t)
},true);
document.addEventListener('input',e=>{
 const d=e.target.dataset;
 if(e.target.id==='query'){search=e.target.value;results();$('list').scrollTop=0}
 if(d.slide)changeXP(d.slide,e.target.value,true)
});
document.addEventListener('change',e=>{
 hide();const el=e.target,d=el.dataset;
 if(d.slide||d.trackN){changeXP(d.slide||d.trackN,el.value);return}
 if(el.id==='cat'||el.id==='cond'||el.id==='targetFx'){
  if(el.id==='cat')filter=el.value;else if(el.id==='cond')extra=el.value;else chosenFx=el.value;
  results();$('list').scrollTop=0;return
 }
 if(direct.change(el))return;
 if(el.id==='year'||d.input||d.num||d.src||d.pack)direct.reset();
 if(el.id==='year'){year=el.value;ctx.add=[];ctx.remove=[]}
 else if(d.input){
  ctx[d.input]=el.type==='checkbox'?el.checked:el.value;
  if(d.input==='c'||d.input==='r'){ctx.add=ctx.add.filter(x=>sourceType(x)!==d.input);ctx.remove=ctx.remove.filter(x=>sourceType(x)!==d.input)}
  if(d.input==='shared'&&ctx.shared)ctx.opposite=false;if(d.input==='opposite'&&ctx.opposite)ctx.shared=false
 }else if(d.num)ctx[d.num]=Math.min(+el.max,Math.max(+el.min,Math.round(Number(el.value)||0)));
 else if(d.src)srcToggle(d.src,el.checked);
 else if(d.pack){if(el.checked)packs.add(d.pack);else packs.delete(d.pack);ctx.add=[];ctx.remove=[]}
 else return;
 redraw({})
});
$('query').addEventListener('keydown',e=>{if(e.key==='Enter')$('list').querySelector('a')?.click()});
window.addEventListener('popstate',()=>{hide();resetFilter();go(chooseID(),false)});
for(const k of ['travel','wood','steppe','court','camp','heal','tooltip_frame','tooltip_bg'])document.documentElement.style.setProperty('--'+k,'url('+art[k.startsWith('tooltip')?k:'art-'+k]+')');
$('crest').innerHTML=pic('traits/lifestyle_scholar','seal');
redraw({rail:true});counters();


}
