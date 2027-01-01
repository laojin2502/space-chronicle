(() => {
'use strict';
const d=window.SPACE_DATA, $=id=>document.getElementById(id);
if(!d){$('notice').textContent='数据文件缺失，无法展示排行榜。';return;}
const country={'United States (unconfirmed)':'美国（国籍待确认）',Ukraine:'乌克兰',Czechoslovakia:'捷克斯洛伐克',Poland:'波兰','East Germany':'东德',Bulgaria:'保加利亚',Hungary:'匈牙利',Vietnam:'越南',Cuba:'古巴',Mongolia:'蒙古',Romania:'罗马尼亚','Saudi Arabia':'沙特阿拉伯',Netherlands:'荷兰',Mexico:'墨西哥',Syria:'叙利亚',Afghanistan:'阿富汗',Kazakhstan:'哈萨克斯坦',Austria:'奥地利',Belgium:'比利时',Switzerland:'瑞士',Slovakia:'斯洛伐克','South Africa':'南非',Israel:'以色列',Brazil:'巴西',Sweden:'瑞典',Malaysia:'马来西亚','South Korea':'韩国',Belarus:'白俄罗斯',Denmark:'丹麦','United Arab Emirates':'阿联酋',Australia:'澳大利亚',Egypt:'埃及',Portugal:'葡萄牙','Antigua and Barbuda':'安提瓜和巴布达',Pakistan:'巴基斯坦',Turkey:'土耳其',Malta:'马耳他',Norway:'挪威',Paraguay:'巴拉圭','New Zealand':'新西兰',Nigeria:'尼日利亚','Saint Kitts and Nevis':'圣基茨和尼维斯',Cyprus:'塞浦路斯',China:'中国',Russia:'俄罗斯','Soviet Union':'苏联','United States':'美国',Canada:'加拿大',Japan:'日本',France:'法国',Germany:'德国',Italy:'意大利','United Kingdom':'英国',India:'印度',Spain:'西班牙'};
const state={Active:'现役',Retired:'退役',Deceased:'已故',Unknown:'未知', 'In Space':'在轨'};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const cn=s=>country[s]||s||'未知', dt=s=>new Date(s).toISOString().replace('T',' ').slice(0,19)+' UTC';
const n=(s,dec=3)=>Number.isFinite(s)?(s/86400).toLocaleString('zh-CN',{minimumFractionDigits:dec,maximumFractionDigits:dec}):'—';
const baseline=Date.parse(d.updated), personalBase=Date.parse(d.personalUpdated||d.updated), personalVerified=Date.parse(d.personalVerified||d.updated), isSeed=d.kind==='seed';
const maxAge=48*3600*1000;
function elapsed(){return Math.max(0,Math.min(Date.now(),personalVerified+maxAge)-personalBase)/1000}
function total(a){return a.seconds+(a.inSpace?elapsed():0)}
function format(s){s=Math.max(0,Math.floor(s));return [Math.floor(s/86400),Math.floor(s/3600)%24,Math.floor(s/60)%60,s%60]}
function time(s){const [day,h,m,sec]=format(s);return day+' 天 '+[h,m,sec].map(x=>String(x).padStart(2,'0')).join(':')}
function name(a){return a.zh?'<span class="name">'+esc(a.zh)+'</span><span class="en">'+esc(a.name)+'</span>':'<span class="name">'+esc(a.name)+'</span>'}
const sortRank=()=>{const list=d.astronauts.map(a=>({...a,live:total(a)})).sort((a,b)=>b.live-a.live||a.name.localeCompare(b.name));let rank=1;return list.map((a,i)=>{if(i&&a.live!==list[i-1].live)rank=i+1;return {...a,rank,position:i};});};
function crewSeconds(a){return Math.max(0,(Math.min(Date.now(),baseline+maxAge)-Date.parse(a.start))/1000)}
function crewCard(a){return '<article class="crew"><div class="crewhead"><span class="live"><span class="dot"></span>最近核验在轨</span><span class="tag">'+esc(a.station||cn(a.nation))+'</span></div><h3>'+name(a)+'</h3><div class="mission">'+esc(a.mission||'任务未识别')+' · '+esc(cn(a.nation))+'</div><div class="duration" data-start="'+esc(a.start)+'">'+time(crewSeconds(a))+'</div><p class="mission">发射 '+esc(dt(a.start))+'</p></article>'}
function status(a){return a.inSpace?'<span class="live">● 在轨</span>':esc(state[a.status]||a.status||'未知')}
function rankClass(i){return 'rank'+(i<=3?' toprank':'')}
function prediction(a,ranked){if(!a.inSpace||a.rank<=1)return '—';const b=ranked.slice(0,a.position).reverse().find(x=>x.live>a.live);if(!b)return '—';if(b.inSpace)return '相邻人员在轨';const sec=b.live-a.live;if(sec<0)return '—';return '约 '+new Date(Date.now()+sec*1000).toISOString().slice(0,10)+'（'+Math.ceil(sec/86400)+' 天）';}
const nations=[...new Set(d.astronauts.map(a=>a.nation))].sort((a,b)=>cn(a).localeCompare(cn(b),'zh'));$('nation').innerHTML+=[...nations].map(v=>'<option value="'+esc(v)+'">'+esc(cn(v))+'</option>').join('');
let currentPage=1;const pageSize=50;
function renderRank(){const ranked=sortRank();let list=ranked.filter(a=>(!$('nation').value||a.nation===$('nation').value)&&[a.name,a.zh,cn(a.nation),a.nation].join(' ').toLowerCase().includes($('query').value.trim().toLowerCase()));if($('order').value==='flights')list.sort((a,b)=>b.flights-a.flights||a.rank-b.rank);const max=ranked[0]?.live||1;const pages=Math.max(1,Math.ceil(list.length/pageSize));currentPage=Math.min(currentPage,pages);const shown=list.slice((currentPage-1)*pageSize,currentPage*pageSize);$('rank-prev').disabled=currentPage<=1;$('rank-next').disabled=currentPage>=pages;$('rank-page').textContent=currentPage+' / '+pages;$('rankbody').innerHTML=shown.map(a=>'<tr><td class="'+rankClass(a.rank)+'">'+a.rank+'</td><td>'+name(a)+'</td><td>'+esc(cn(a.nation))+'</td><td><span class="num">'+n(a.live)+'</span><div class="bar"><i style="width:'+Math.min(100,a.live/max*100)+'%"></i></div></td><td>'+esc(a.flights)+'</td><td>'+status(a)+'</td></tr>').join('')||'<tr><td colspan="6" class="empty">未找到匹配人员</td></tr>';
$('rankcount').textContent='筛选结果 '+list.length+' 人 / 全部 '+d.astronauts.length+' 人 · 本页 '+shown.length+' 人';$('stat-record').textContent=n(max,2);$('stat-record-name').textContent=(ranked[0]?.zh||ranked[0]?.name||'')+' · 天';
const chinese=ranked.filter(a=>a.nation==='China');
$('cn-count').textContent=chinese.length;
$('cn-flights').textContent=chinese.reduce((sum,a)=>sum+a.flights,0);
const cnActive=chinese.filter(a=>a.inSpace).length;
$('cn-status').textContent=cnActive+' / '+(chinese.length-cnActive);
$('cn-days').textContent=n(chinese.reduce((sum,a)=>sum+a.live,0),2);
let domesticRank=1;
$('chinabody').innerHTML=chinese.map((a,i)=>{if(i&&a.live!==chinese[i-1].live)domesticRank=i+1;return '<tr><td class="'+rankClass(domesticRank)+'">'+domesticRank+'</td><td class="muted">'+a.rank+'</td><td>'+name(a)+'</td><td class="num">'+n(a.live)+'</td><td>'+esc(a.flights)+'</td><td>'+(a.inSpace?'<span class="live">● 在轨</span>':'<span class="muted">已返回</span>')+'</td><td>'+esc(prediction(a,ranked))+'</td></tr>';}).join('')||'<tr><td colspan="7" class="empty">暂无已收录人员</td></tr>';
const history=d.countryHistory;
if(!history||!history.rows?.length){$('countrybody').innerHTML='<tr><td colspan="6" class="empty">完整国家统计尚未接入</td></tr>';return;}
const cbase=Date.parse(history.updated);
const countryVerified=isSeed?baseline:cbase;
const delta=Math.max(0,Math.min(Date.now(),countryVerified+maxAge)-cbase)/1000;
const countries=history.rows.map(v=>({...v,live:v.seconds+(v.active||0)*delta})).sort((a,b)=>b.live-a.live);
const maxCountry=countries[0]?.live||1;
$('countrybody').innerHTML=countries.map((v,i)=>'<tr><td class="'+rankClass(i+1)+'">'+(i+1)+'</td><td class="name">'+esc(v.nation==='Russia'?'俄罗斯（含前苏联）':cn(v.nation))+'</td><td>'+esc(v.count)+'</td><td>'+esc(v.flights??'—')+'</td><td>'+esc(v.active??0)+'</td><td class="num countrybar">'+n(v.live,2)+'<div class="bar"><i style="width:'+(v.live/maxCountry*100)+'%"></i></div></td></tr>').join('');

}
function tick(){const now=Date.now();$('clock').textContent=new Date(now).toISOString().slice(11,19);document.querySelectorAll('[data-start]').forEach(el=>el.textContent=time(Math.max(0,(Math.min(now,baseline+maxAge)-Date.parse(el.dataset.start))/1000)));const stale=now-baseline>maxAge||now-personalVerified>maxAge;
$('notice').textContent=(isSeed?'原型数据：国家及个人统计均采用全量历史数据。':'自动采集数据：Jonathan’s Space Report 与 The Space Devs。')+(stale?' 数据已超过48小时未更新，计时推算暂停，请核验任务状态。':' 任务状态按最近核验时间展示，飞行时长为本地动态推算。')+' 最近更新 '+dt(d.updated);
renderRank();}
$('stat-crew').textContent=d.current.length;$('stat-flight').textContent=d.flights.length?n(Math.max(...d.flights.map(a=>a.seconds)),2):'—';$('stat-count').textContent=d.countryHistory?.rows.reduce((s,v)=>s+v.count,0)??'—';$('stat-coverage').textContent=d.countryHistory?'自1961年起 · 已飞行人员':'完整国家数据未接入';
$('ranking-meta').textContent='全量历史名录 '+d.astronauts.length+' 人 · 自1961年起 · 筛选保留世界排名 · 数据基准 '+dt(d.personalUpdated||d.updated);
$('china-meta').textContent='自2003年首次载人航天起，全体已进入太空的中国航天员，包括当前在轨及已返回地球人员。数据基准 '+dt(d.personalUpdated||d.updated)+'。';
$('flight-meta').textContent='静态历史纪录快照 · '+d.flightUpdated+' · 暂未接入完整自动更新';
$('country-meta').textContent=d.countryHistory?d.countryHistory.definition+' 数据基准：'+dt(d.countryHistory.updated)+'；表中累计时间含在轨人员动态推算（超过核验时间48小时后停止）。':'完整国家数据未接入。';
$('crewbody').innerHTML=d.current.map(crewCard).join('');$('chinacrew').innerHTML=d.current.filter(a=>a.nation==='China').map(crewCard).join('');
$('flightbody').innerHTML=d.flights.map((a,i)=>'<tr><td class="'+rankClass(i+1)+'">'+(i+1)+'</td><td>'+name(a)+'</td><td>'+esc(cn(a.nation))+'</td><td class="num">'+n(a.seconds)+'</td></tr>').join('');
$('source-list').innerHTML=d.sources.filter(s=>/^https:\/\//.test(s.url)).map(s=>'<li><a href="'+esc(s.url)+'" target="_blank" rel="noopener noreferrer">'+esc(s.name)+'</a></li>').join('');
$('footer-update').textContent='数据更新时间 '+dt(d.updated);
document.querySelectorAll('[data-tab]').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('[data-tab]').forEach(x=>x.classList.toggle('active',x===b));document.querySelectorAll('.section').forEach(x=>x.classList.toggle('active',x.id===b.dataset.tab));}));
['query','nation','order'].forEach(id=>$(id).addEventListener(id==='query'?'input':'change',()=>{currentPage=1;renderRank();}));$('rank-prev').addEventListener('click',()=>{currentPage=Math.max(1,currentPage-1);renderRank();});$('rank-next').addEventListener('click',()=>{currentPage++;renderRank();});tick();setInterval(tick,1000);
})();

