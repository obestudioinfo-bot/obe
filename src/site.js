// Shreeji Greens website: page behaviour, floor explorer and the bridge to the 3D tour (main.js).
const $=i=>document.getElementById(i),calm=matchMedia('(prefers-reduced-motion:reduce)').matches;
/* Fill these in when ready. Each line appears on the site only once it has a value. */
const C={phone:'+91 98197 54238',whatsapp:'+91 98197 54238',email:'',office:'',rera:''};
/* 17'6 is shown as 17′6″ */
const feet=t=>String(t).replace(/(\d+)'(\d+)/g,'$1′$2″');
const put=(id,v,h)=>{if(!v)return;const e=$(id);e.textContent=v;if(h)e.href=h;e.parentElement.hidden=false},num=v=>v.replace(/[^\d+]/g,'');
put('c-phone',C.phone,'tel:'+num(C.phone));put('c-wa',C.whatsapp,'https://wa.me/'+num(C.whatsapp).replace('+',''));put('c-mail',C.email,'mailto:'+C.email);put('c-office',C.office);put('c-rera',C.rera);

/* ---- live 3D: prepared quietly after the page has loaded, runs only while it is open full screen ---- */
const HOURS=[7.6,18.42,20],box=$('tour3d');let engine=null,E=null,queued=null,hour=HOURS[0];
const tour={time(h){hour=h},
load(){return engine??=import('./main.js').then(m=>m.start({host:box,hour,describe:(f,k)=>{const o=on(k,f);return o&&{type:o.t,area:o.a,floor:nth(f)+' floor'}},onClose:tour.close,onLost:()=>{tour.close();E=null;alertBar('The 3D view was stopped by your browser. Reload the page to start it again.')},onAsk:(f,k)=>{tour.close();floor=f;cur=k;type='';show();ask()}})).then(e=>{E=e;return e}).catch(e=>{console.error(e);engine=null;box.classList.remove('full','wait');document.documentElement.classList.remove('touring');throw e})},
async open(what){const back=document.activeElement;tour.back=back;box.classList.add('full','wait');document.documentElement.classList.add('touring');box.setAttribute('role','dialog');box.setAttribute('aria-modal','true');box.setAttribute('aria-label','3D tour');try{const e=await tour.load();if(!box.classList.contains('full'))return;box.classList.remove('wait');e.enter(hour);const [a,b,c]=what.split(':');if(a==='flat')e.openFlat(+b,c);else if(a==='lobby')e.openLobby(+b,c);else if(a==='floor')e.showFloor(+b);else if(a==='level')e.showFloor(b);else if(a==='spot')e.goSpot(b);else e.showTower()}catch{alertBar('The 3D tour could not open on this device. The floor plans below have every layout and size.')}},
close(){if(!box.classList.contains('full'))return;box.classList.remove('full','wait');for(const a of ['role','aria-modal','aria-label'])box.removeAttribute(a);document.documentElement.classList.remove('touring');E?.leave();tour.back?.focus({preventScroll:true})}};
const alertBar=t=>{let e=$('no3d');if(!e){e=document.createElement('p');e.id='no3d';e.className='note';e.setAttribute('role','status');$('sky').after(e)}e.textContent=t};
document.addEventListener('click',e=>{const a=e.target.closest('[data-3d]');if(a){e.preventDefault();tour.open(a.dataset['3d'])}});
/* phones and data-saver visitors load the 3D only when they ask for it */
if(!matchMedia('(pointer:coarse)').matches&&!navigator.connection?.saveData){const go=()=>setTimeout(()=>(window.requestIdleCallback||setTimeout)(()=>tour.load().catch(()=>{})),2500);document.readyState==='complete'?go():addEventListener('load',go)}
for(const ev of ['pointerover','touchstart','focusin'])document.addEventListener(ev,e=>{if(e.target.closest?.('[data-3d],#f-3d,#f-lob')&&!navigator.connection?.saveData)tour.load().catch(()=>{})},{passive:true});

/* ---- morning, dusk and night pictures ---- */
const skies=[...$('sky').querySelectorAll('img')],times=[...$('sky').querySelectorAll('button')];let at=0;
const light=i=>{at=i;tour.time(HOURS[i]);skies.forEach((m,j)=>m.classList.toggle('on',j===i));times.forEach((b,j)=>b.setAttribute('aria-pressed',j===i))};
var auto=calm?0:setInterval(()=>{light((at+1)%3)},5000);
light(0);times.forEach((b,i)=>b.onclick=()=>{clearInterval(auto);light(i)});

/* ---- garden story ---- */
const G=[
['pool','Swim above <i>the street</i>','Palms and a timber deck line the pool on the podium.',[['Swimming pool',"17'6 × 32'3"],['Kids’ pool',"17'6 × 11'6"],['Pool deck','']],'Swimming pool'],
['garden','A <i>lawn</i> to share','The lawn runs between the wings, with a jogging track around it and a stage at one end.',[['Lawn',"29'6 × 68'0"],['Stage',"26'9 × 12'0"],['Zula court',"26'9 × 14'6"],['Multipurpose hall',"13'6 × 53'6"],['Jogging track','']],'Lawn'],
['temple','Quiet <i>corners</i>','A temple and fish pond sit beside the play area, so grandparents and children share the evening.',[['Temple',''],['Kids’ play area',"29'6 × 25'0"],['Senior citizens’ area',"20'3 × 25'0"],['Meditation area',"26'9 × 15'6"],['Fish pond',"26'9 × 13'9"]],'Temple and play area'],
['aerial','Room to <i>play</i>','Courts sit at ground level behind the building, away from the road.',[['Multipurpose court','Ground level'],['Box cricket turf','Ground level'],['Parking','Ground, 1st and 2nd floors']],'Sports']];
$('steps').innerHTML=G.map(g=>`<div class="step"><img src="./assets/${g[0]}.webp" loading="lazy" alt="${g[1].replace(/<.?i>/g,'')}"><div><p class="tag">${g[4]}</p><h2>${g[1]}</h2><p class="lead">${g[2]}</p><ul>${g[3].map(r=>`<li>${r[0]}<b>${feet(r[1])}</b></li>`).join('')}</ul><a class="see" href="#tour" data-3d="spot:${g[0]}">See it in 3D</a></div></div>`).join('');

/* ---- floor explorer, from the sale plan dated 18-08-2026 ----
   x: box on the drawing [left, top, right, bottom]; t: type; a: marked area; r: rooms; w: toilets
   f3: third floor [area, main terrace sq ft]; f18: top floor [area, bedroom replaced by a 140 sq ft terrace] */
const L='Living',D='Dining',K='Kitchen',B='Bedroom',T1='1 BHK',T2='2 BHK',T25='3 BHK small',T3='3 BHK large',TT='1 BHK with terrace';
const mid=d=>[[L,"15'0 × 10'0"],[D,d+" × 8'3"],[K,"10'0 × 7'0"],[B,"11'0 × 10'0"],[B,"10'0 × 9'0"]],road=[[L,"10'0 × 18'3"],[D,"10'3 × 3'6"],[K,"7'6 × 10'0"],[B,"10'0 × 12'0"],[B,"9'0 × 10'0"]],
one=k=>[[L,"13'0 × 9'0"],[K,k],[B,"10'0 × 9'0"]],arm=(d,k)=>[[L,"10'0 × 15'6"],[D,d],[K,k],[B,"10'0 × 11'0"],[B,"9'0 × 10'0"]];
const F={
A01:{x:[780,995,944,1278],t:T2,a:1120,r:mid("3'0"),f18:975},
A02:{x:[946,995,1110,1278],t:T2,a:1120,r:mid("3'0"),f3:[1765,535],f18:975},
A03:{x:[948,1280,1130,1506],t:T1,a:755,r:one("10'0 × 7'0"),f3:[1275,360]},
A04:{x:[948,1508,1130,1735],t:T1,a:755,r:one("10'0 × 7'0"),f3:[1290,360]},
A05:{x:[924,1736,1210,1945],t:T2,a:1265,r:road,f3:[1460,165]},
A06:{x:[641,1736,922,1945],t:T2,a:1295,r:road,f3:[1485,160]},
A07:{x:[310,1736,639,1945],t:T3,a:1650,r:[[L,"10'0 × 18'3"],[D,"4'0 × 10'3"],[K,"8'0 × 10'0"],[B,"10'0 × 12'0"],[B,"10'0 × 11'0"],[B,"10'0 × 10'0"]],w:3,f3:[1790,80]},
A08:{x:[310,1472,537,1690],t:T2,a:1150,r:arm("4'0 × 7'9","10'0 × 7'0")},
A09:{x:[539,1472,817,1690],t:T2,a:1190,r:arm("7'9 × 3'0","7'0 × 10'0"),f18:1015},
B01:{x:[539,307,817,520],t:T2,a:1195,r:arm("7'9 × 3'0","7'0 × 10'0"),f18:1025},
B02:{x:[310,295,537,520],t:T2,a:1195,r:arm("4'0 × 7'9","10'0 × 8'0")},
B03:{x:[510,52,672,264],t:T1,a:765,r:[[L,"9'0 × 14'0"],[K,"9'0 × 6'0"],[B,"9'0 × 10'0"]],f3:[815,35]},
B04:{x:[674,60,940,264],t:T2,a:1120,r:[[L,"9'0 × 16'0"],[D,"10'3 × 3'0"],[K,"7'0 × 9'0"],[B,"9'3 × 11'0"],[B,"9'0 × 9'0"]],f3:[1305,140]},
B05:{x:[942,60,1210,262],t:T25,a:1430,r:[['Living and dining',"10'0 × 22'3"],[K,"7'0 × 9'0"],[B,"10'3 × 11'0"],[B,"9'0 × 12'3"],[B,"8'0 × 9'0"]],f3:[1490,60]},
B06:{x:[948,265,1130,488],t:T1,a:745,r:one("10'0 × 6'6"),f3:[1270,355]},
B07:{x:[948,490,1130,712],t:T1,a:745,r:one("10'0 × 6'6"),f3:[1255,355]},
B08:{x:[946,714,1110,995],t:T2,a:1130,r:mid("4'0"),f3:[1765,535],f18:985},
B09:{x:[780,714,944,995],t:T2,a:1130,r:mid("4'0"),f18:985}};
let floor=12,type='',cur='A07';
const nth=n=>n+(n===3?'rd':'th'),refuge=(f=floor)=>f===8||f===13;
/* what a flat is on the chosen floor, or null when that floor does not have it */
function on(k,fl=floor){const f=F[k];if(!f)return null;const o={t:f.t,a:f.a,r:f.r,w:f.w||2,img:'typ'};
if(fl===3){if(!f.f3)return null;o.a=f.f3[0];o.r=[...f.r,['Main terrace',f.f3[1]+' sq ft']];o.img='f3'}
if(refuge(fl)&&(k==='A04'||k==='B06'))return null;
if(fl===18&&f.f18){o.a=f.f18;o.t=TT;o.w=1;o.img='f18';o.r=f.r.filter((_,j)=>j!==3).concat([['Terrace','140 sq ft']])}
return o}
const pc=v=>(v*100).toFixed(2)+'%';
$('plan').insertAdjacentHTML('beforeend',Object.entries(F).map(([k,f])=>{const [a,b,c,d]=f.x;return `<button data-k="${k}" style="--vl:${pc((a-300)/920)};--vt:${pc((b-45)/1910)};--vw:${pc((c-a)/920)};--vh:${pc((d-b)/1910)};--hl:${pc((1955-d)/1910)};--ht:${pc((a-300)/920)};--hw:${pc((d-b)/1910)};--hh:${pc((c-a)/920)}"><span>${k}</span></button>`}).join(''));
const keys=Object.keys(F),flats=[...$('plan').querySelectorAll('button')];
function show(){const live=keys.filter(k=>on(k)),types=[T1,TT,T2,T25,T3].filter(t=>live.some(k=>on(k).t===t));
if(type&&!types.includes(type))type='';
const fit=k=>on(k)&&(!type||on(k).t===type);if(!fit(cur))cur=live.find(fit);
$('o-fl').textContent=nth(floor)+' floor';$('fl').value=floor;$('fl').setAttribute('aria-valuetext',nth(floor)+' floor');
$('tabs').innerHTML=['',...types].map(t=>`<button data-t="${t}" aria-pressed="${t===type}">${t||'All '+live.length+' homes'}</button>`).join('');
const p=floor===3?'f3':refuge()?'ref':floor===18?'f18':'typ';for(const o of 'hv'){const u=`./assets/plans/${p}-${o}.webp`;if(!$('p-'+o).src.endsWith(u.slice(1)))$('p-'+o).src=u}
for(const b of flats){const k=b.dataset.k,o=on(k);b.hidden=!o;b.setAttribute('aria-pressed',k===cur);b.classList.toggle('off',!!o&&!fit(k));if(o)b.setAttribute('aria-label',`Flat ${k}, ${o.t}, ${o.a.toLocaleString('en-IN')} square feet`)}
$('p-note').textContent=floor===3?'The garden floor. Homes here have open terraces, the largest 535 sq ft.':refuge()?'This floor includes a fire refuge area in each wing, so it has 16 homes.':floor===18?'The top floor. Six homes have a 140 sq ft terrace in place of a second bedroom.':'Wing A is nearest the road. Wing B is farther back.';
if(![3,11,13,18].includes(floor))$('p-note').textContent+=` In 3D this plan is shown on the ${nth(refuge()?13:11)} floor.`;
const o=on(cur);$('f-img').src=`./assets/plans/${o.img}-${cur}.webp`;$('f-img').alt='Layout of flat '+cur;$('f-name').textContent=`${o.t}, flat ${cur}`;$('f-area').textContent=o.a.toLocaleString('en-IN')+' sq ft';
$('f-rooms').innerHTML=[...o.r,[o.w>1?'Toilets':'Toilet',o.w]].map(r=>`<div><dt>${r[0]}</dt><dd>${feet(r[1])}</dd></div>`).join('')}
$('fl').oninput=e=>{floor=+e.target.value;show()};
$('tabs').onclick=e=>{const b=e.target.closest('button');if(b){type=b.dataset.t;show()}};
$('plan').onclick=e=>{const b=e.target.closest('button');if(!b)return;cur=b.dataset.k;if(type&&on(cur).t!==type)type='';show();const r=$('flat').getBoundingClientRect();if(r.top>innerHeight*.72)$('flat').scrollIntoView({block:innerWidth>820?'end':'start'})};
$('f-3d').onclick=()=>tour.open(`flat:${floor}:${cur}`);$('f-lob').onclick=()=>tour.open(`lobby:${floor}:${cur[0]}`);
const ask=()=>{const o=on(cur);$('v-topic').value=o.t;$('v-msg').value=`I am interested in flat ${cur} on the ${nth(floor)} floor (${o.a.toLocaleString('en-IN')} sq ft).`;$('contact').scrollIntoView();$('v-name').focus({preventScroll:true})};
$('f-ask').onclick=ask;

const menu=o=>{$('nav').classList.toggle('open',o);$('menu').setAttribute('aria-expanded',o);$('menu').textContent=o?'Close':'Menu'};
$('menu').onclick=()=>menu(!$('nav').classList.contains('open'));$('nav').onclick=e=>{if(e.target.closest('a'))menu(false)};
const now=new Date();$('v-day').min=[now.getFullYear(),String(now.getMonth()+1).padStart(2,'0'),String(now.getDate()).padStart(2,'0')].join('-');
show();
/* Connect this handler to your CRM or email service before launch. */
/* the request opens WhatsApp with everything filled in; the visitor presses send there */
$('visit').onsubmit=e=>{e.preventDefault();const v=i=>$(i).value.trim(),d=v('v-day'),day=d?new Date(d+'T00:00').toLocaleDateString('en-IN',{weekday:'long',day:'numeric',month:'long',year:'numeric'}):'',
text=['Hello, I would like to visit Shreeji Greens.','Name: '+v('v-name'),'Phone: '+v('v-phone'),'Preferred day: '+day,'Interested in: '+v('v-topic'),'Budget: '+v('v-budget'),v('v-msg')&&'Message: '+v('v-msg')].filter(Boolean).join('\n'),url='https://wa.me/'+num(C.whatsapp).replace('+','')+'?text='+encodeURIComponent(text);
const s=$('said'),a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener';a.textContent='Open WhatsApp';s.textContent='Your request is ready in WhatsApp. Press send there to finish. If it did not open, use this link: ';s.append(a);s.hidden=false;window.open(url,'_blank','noopener')};
