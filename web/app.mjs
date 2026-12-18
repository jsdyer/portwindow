import {ports as pilotagePorts} from './pilotage.mjs';
import {duration,minutes,dateOnly,selectCalls,bufferWindow,clock,dayStats,exportable,calendar,validateFavourites,upgradeCapture,coverageMessage,emptySchedule,awaitingSchedule,checkLabel} from './model.mjs';
const $=id=>document.getElementById(id),KEY='coolcode:portwindow:favourites';
let previewDays=new Map();
let data,current,favourites=new Set(),limit=60,selected=[],loading=false;
function node(tag,value,cls){const n=document.createElement(tag);if(value!==undefined)n.textContent=value;if(cls)n.className=cls;return n;}
function button(label,fn,cls){const b=node('button',label,cls);b.type='button';b.addEventListener('click',fn);return b;}
function countLabel(n,one,many=one+'s'){return n+' '+(n===1?one:many);}
function say(text){$('status').textContent=text;}
function port(code){return data?.ports.find(p=>p.code===code);}
function when(value){return new Date(value).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'});}
function day(value){return new Date(value+'T12:00:00Z').toLocaleDateString(undefined,{weekday:'short',month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});}
function source(c){const a=node('a',c.page?'Original PDF · page '+c.page+' ↗':'Official schedule ↗');a.href=(c.url||port(c.port).url)+(c.page?'#page='+c.page:'');a.target='_blank';a.rel='noopener';a.className='small';return a;}
function tab(name){for(const v of ['calls','calendar','changes']){$(v).hidden=v!==name;$('tab-'+v).setAttribute('aria-selected',String(v===name));}}
for(const name of ['calls','calendar','changes'])$('tab-'+name).addEventListener('click',()=>tab(name));
function filters(){const from=$('from').value,to=$('to').value;if((from&&!dateOnly(from))||(to&&!dateOnly(to))||(from&&to&&from>to))throw new Error('Choose an ordered range of real calendar dates.');return {port:$('port').value,season:$('season').value,query:$('ship').value,from,to,favourites:$('favourites-only').checked?favourites:null};}
function buffers(){const a=$('after').value,b=$('before').value;if(!a||!b)throw new Error('Enter both planning buffers.');return [Number(a),Number(b)];}
function render(){
 if(!data||loading)return;
 try{
  const published=coverage(),filter=filters();
  $('status').textContent='';selected=selectCalls(data.calls,filter);const [after,before]=buffers();bufferWindow({arrival:'00:00',departure:'24:00'},after,before);
  const ready=selected.filter(exportable).length;
  $('export').disabled=!ready;
  if(selected.length){
   const omitted=selected.length-ready;
   const ships=new Set(selected.map(c=>c.ship)).size,dates=new Set(selected.map(c=>c.date)).size;
   $('result-count').textContent=[
    countLabel(selected.length,'matching schedule entry','matching schedule entries'),
    countLabel(ships,'ship'),countLabel(dates,'date')
   ].join(' · ');
   $('result-count').textContent+=' · '+ready+' available for calendar export'+(omitted?' ('+omitted+' without complete times)':'');
  }else{
   $('result-count').textContent=emptySchedule(published,filter);
  }
  const fragment=document.createDocumentFragment();
  for(const c of selected.slice(0,limit)){
   const article=node('article',undefined,'call-card'),top=node('div',undefined,'call-top');
   const favourite=button(favourites.has(c.id)?'★':'☆',()=>{favourites.has(c.id)?favourites.delete(c.id):favourites.add(c.id);render();say('Favourites changed in this tab. Save to keep them on this device.');},'star');favourite.setAttribute('aria-label','Favourite '+c.ship+' on '+c.date);favourite.setAttribute('aria-pressed',String(favourites.has(c.id)));
   top.append(node('span',day(c.date),'small'),favourite);article.append(top,node('h3',c.ship),node('p',port(c.port).name+' · '+port(c.port).timezone,'small'),node('p',(c.arrival||'Unknown')+' → '+(c.departure||'Unknown'),'times'));
   if(c.departure==='24:00')article.append(node('p','24:00 means midnight at the end of this date.','small'));
   const window=bufferWindow(c,after,before);
   article.append(node('p',window.kind==='unknown'?'Planning window unavailable: one or both times are unknown or do not form a same-day interval.':window.kind==='none'?'No usable time remains with your chosen buffers.':'Your estimate: '+clock(window.start)+'–'+clock(window.end)+' · '+Math.floor(window.minutes/60)+'h '+window.minutes%60+'m','estimate'),source(c));
   fragment.append(article);
  }
  $('call-list').replaceChildren(fragment);$('more').hidden=selected.length<=limit;renderDays();
 }catch(error){selected=[];$('timeline').hidden=true;$('more').hidden=true;$('result-count').textContent=error.message;$('call-list').replaceChildren();$('days').replaceChildren();$('export').disabled=true;say(error.message);}
}
function drawTimeline(){
 const date=$('preview-date').value,calls=previewDays.get(date);
 $('timeline').hidden=!calls;
 if(!calls)return;
 const stats=dayStats(calls),name=port($('port').value).name;
 $('overlap').textContent=name+' · '+(stats.unknown===stats.count?'No complete intervals to compare.':'Peak scheduled overlap of '+stats.peak+' '+(stats.peak===1?'ship':'ships')+'.')+
   (stats.unknown?' Excluded '+stats.unknown+' incomplete '+(stats.unknown===1?'entry.':'entries.'):'');
 const rows=calls.map(c=>{
  const row=node('div',undefined,'berth'),a=source(c);
  a.textContent=c.ship+' ↗';
  a.title='Open published schedule'+(c.page?' on page '+c.page:'');
  row.append(a,node('span',(c.arrival||'Unknown')+' → '+(c.departure||'Unknown')));
  const track=node('div',undefined,'track'),length=duration(c);
  track.setAttribute('aria-hidden','true');
  if(length){
   const bar=node('div');
   bar.style.marginLeft=minutes(c.arrival)/14.4+'%';
   bar.style.width=length/14.4+'%';
   track.append(bar);
  }else track.classList.add('incomplete');
  row.append(track);return row;
 });
 $('berths').replaceChildren(...rows);
 $('day-link').hidden=data!==current;
 $('day-link').href='?'+new URLSearchParams({port:$('port').value,date})+'#timeline';
}
$('preview-date').addEventListener('change',drawTimeline);
function renderDays(){
 const grouped=new Map();for(const c of selected){if(!grouped.has(c.date))grouped.set(c.date,[]);grouped.get(c.date).push(c);}
 const fragment=document.createDocumentFragment(),options=document.createDocumentFragment();
 const previous=$('preview-date').value;
 let busiest='',peak=-1;
 previewDays=grouped;
 for(const [date,calls] of grouped){const stats=dayStats(calls),article=node('article',undefined,'day-card');
  if(stats.peak>peak){peak=stats.peak;busiest=date;}
  options.append(new Option(day(date)+' · '+countLabel(calls.length,'entry','entries'),date));article.append(node('h3',day(date)),node('p',countLabel(stats.count,'entry','entries'),'day-number'),node('p',stats.unknown===stats.count?'No complete intervals to compare.':'Peak timed overlap: '+stats.peak,'small'));
  if(stats.unknown)article.append(node('p',countLabel(stats.unknown,'incomplete interval')+' excluded','small'));
  article.append(button('View this day',()=>{$('from').value=date;$('to').value=date;limit=60;render();tab('calls');}));fragment.append(article);
 }
 $('preview-date').replaceChildren(options);
 $('preview-date').value=grouped.has(previous)?previous:busiest;
 drawTimeline();
 $('days').replaceChildren(fragment);if(!grouped.size)$('days').append(node('p',$('result-count').textContent));
}
function coverage(){
 const p=port($('port').value);if(!p)return;const dates=data.calls.filter(c=>c.port===p.code).map(c=>c.date).sort();
 const published={...p,first_date:dates[0],last_date:dates.at(-1)};
 const note=coverageMessage(published);
 $('coverage-title').textContent=p.name+' · '+(p.season?p.season+' published schedule':'schedule availability');$('coverage-message').textContent=note.text;$('coverage').className='coverage '+note.kind;
 $('coverage-dates').textContent=(p.checked_at?'Schedule last successfully checked '+when(p.checked_at)+'. ':p.availability_checked_at?'Availability page checked '+when(p.availability_checked_at)+'. ':'')+'Latest attempt '+when(p.attempted_at)+'.'+(dates.length?' Coverage: '+dates[0]+' to '+dates.at(-1)+'.':'');
 $('coverage-source').href=p.url;
 const fee=$('pilotage-link');
 fee.hidden=!Object.hasOwn(pilotagePorts,p.code);
 if(!fee.hidden){
  fee.href='./cruise-ship-pilotage-fees/?port='+p.code;
  fee.textContent='Compare '+p.name+' pilotage fees';
 }
 const harbour={HAL:'halifax', VAN:'vancouver'}[p.code];
 const link=$('harbour-observations');
 link.hidden=!harbour;
 if(harbour){
  link.textContent='See observed vessels in '+p.name+' on Harbour Now';
  link.href='https://coolcode.ca/harbournow/?'+new URLSearchParams({harbour});
 }
 return published;
}
function details(){
 const pending=data.ports.filter(awaitingSchedule).length,failures=data.ports.filter(p=>p.status!=='ok').length-pending;
 $('freshness').textContent=countLabel(data.calls.length,'entry','entries')+' · '+data.seasons.join(' & ')+' published years · '+data.ports.filter(p=>p.count).length+'/'+data.ports.length+' ports with rows · '+countLabel(failures,'source failure')+' · '+pending+' awaiting schedules';
 $('stale').hidden=Date.now()-Date.parse(data.checked_at)<72*3600000;
 $('stale').textContent=(data===current?'At least one available port schedule was last checked more than three days ago.':'You are viewing a historical capture.')+' Confirm plans in the official source and with your operator.';
 if(data!==current)$('stale').hidden=false;
 const fragment=document.createDocumentFragment();
 for(const p of data.ports){const row=node('div'),link=node('a',p.name+' official schedule ↗');link.href=p.url;link.target='_blank';link.rel='noopener';row.append(link,node('span',(p.season?p.season+' · ':'')+(p.count?countLabel(p.count,'entry','entries'):'Call count unknown')+' · '+checkLabel(p)+(p.status==='retained'?' · earlier rows shown':'')+(p.edition?' · source edition '+p.edition:''),'small'));fragment.append(row);}
 $('source-links').replaceChildren(fragment);
 $('history-note').textContent='Observation began '+when(data.baseline_at)+'. Showing up to '+data.changes.length+' retained differences. Historical captures retain their original coverage. Date or ship-name changes may appear as a removal and an addition.';
 const changes=document.createDocumentFragment();
 for(const change of data.changes){const c=change.after||change.before,article=node('article',undefined,'change-card');article.append(node('h3',c.ship+' · '+c.port+' · '+c.date),node('p',change.kind+' · detected '+when(change.detected_at),'small'));
  for(const [name,v] of [['Before',change.before],['After',change.after]])if(v)article.append(node('p',name+': '+(v.arrival||'Unknown')+'–'+(v.departure||'Unknown')));
  changes.append(article);
 }$('change-list').replaceChildren(changes);if(!data.changes.length)$('change-list').append(node('p','This is the first capture, or no changes have been observed since it.','empty'));
}
function selectCapture(value){
 data=upgradeCapture(value);const previous=$('port').value || new URLSearchParams(location.search).get('port');const fragment=document.createDocumentFragment();for(const p of data.ports){const option=node('option',p.name+' · '+p.region+(p.season?' · '+p.season:' · '+checkLabel(p)));option.value=p.code;fragment.append(option);}$('port').replaceChildren(fragment);if(data.ports.some(p=>p.code===previous))$('port').value=previous;
 $('port').disabled=false;$('load').disabled=false;const years=document.createDocumentFragment(),all=node('option','All published years');all.value='';years.append(all);for(const year of data.seasons){const option=node('option',String(year));option.value=String(year);years.append(option);}$('season').replaceChildren(years);details();reset();
}
function reset(){$('preview-date').value='';$('season').value=String(port($('port').value)?.season||'');$('ship').value='';$('from').value='';$('to').value='';$('favourites-only').checked=false;limit=60;render();if(selected.length)say('Showing all dates in this capture.');}
async function fetchCapture(path){const r=await fetch(path,{cache:'no-cache'});if(!r.ok)throw new Error('HTTP '+r.status);return upgradeCapture(await r.json());}
for(const id of ['season','ship','from','to','favourites-only','after','before'])$(id).addEventListener('input',()=>{limit=60;render();});
$('port').addEventListener('input',()=>{
 $('preview-date').value='';
 const url=new URL(location.href);url.searchParams.delete('date');url.searchParams.set('port',$('port').value);history.replaceState(null,'',url);
 const year=port($('port').value)?.season;$('season').value=String(year||'');for(const id of ['from','to'])if(year&&$(id).value&&Number($(id).value.slice(0,4))!==year)$(id).value='';limit=60;render();});
$('reset').addEventListener('click',reset);$('more').addEventListener('click',()=>{limit+=60;render();});
$('save').addEventListener('click',()=>{try{validateFavourites([...favourites]);localStorage.setItem(KEY,JSON.stringify([...favourites]));say('Saved '+countLabel(favourites.size,'favourite')+' on this device.');}catch(error){say(error.message);}});
$('load').addEventListener('click',()=>{try{const raw=localStorage.getItem(KEY);if(!raw)throw new Error('No saved favourites on this device.');favourites=validateFavourites(JSON.parse(raw));render();const missing=[...favourites].filter(id=>!data.calls.some(c=>c.id===id)).length;say('Loaded '+countLabel(favourites.size,'favourite')+'.'+(missing?' '+missing+(missing===1?' is':' are')+' absent from this capture and retained for historical comparisons.':''));}catch(error){say(error.message);}});
$('forget').addEventListener('click',()=>{try{localStorage.removeItem(KEY);say('Deleted the saved copy. This tab still has your current favourites.');}catch(error){say(error.message);}});
$('export').addEventListener('click',()=>{try{const result=calendar(selected,data.ports,data.checked_at);if(!result.count)throw new Error('No complete timed intervals can be exported. Unknown times remain unknown.');const url=URL.createObjectURL(new Blob([result.text],{type:'text/calendar;charset=utf-8'})),a=node('a');a.href=url;a.download='portwindow-'+(port($('port').value)?.season||data.seasons.join('-'))+'.ics';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);say('Exported '+countLabel(result.count,'published interval')+'. '+countLabel(result.skipped,'incomplete interval')+' skipped. Your personal buffers are not calendar departure times.');}catch(error){say(error.message);}});
$('capture').addEventListener('change',async()=>{const previous=data;loading=true;$('capture').disabled=true;$('export').disabled=true;try{const path=$('capture').value;if(path==='current')data=current;else{if(!/^history\/[0-9TZ]+\.json$/.test(path)||!current.history.some(h=>h.path===path))throw new Error('Invalid capture path');data=await fetchCapture('./data/'+path);}loading=false;selectCapture(data);}catch(error){loading=false;data=previous;$('capture').value=previous===current?'current':current.history.find(h=>h.checked_at===previous.checked_at)?.path||'current';render();say('Could not load that historical capture. Your previous view is retained.');}finally{$('capture').disabled=false;}});
async function init(){try{current=await fetchCapture('./data/index.json');data=current;for(const h of current.history){const option=node('option',when(h.checked_at)+' · '+(h.seasons||[h.season]).join(', ')+' · '+h.ports.join(', '));option.value=h.path;$('capture').append(option);}$('capture').disabled=false;selectCapture(data);
 const params=new URLSearchParams(location.search),date=params.get('date');
 if(params.has('port')&&!port(params.get('port'))){
  $('coverage-message').textContent='Unknown linked port. Choose a listed port above. '+$('coverage-message').textContent;
  $('coverage').scrollIntoView();
 }else if(date!==null){
  if(dateOnly(date)){
   $('from').value=date;$('to').value=date;render();
   if(!$('timeline').hidden && location.hash==='#timeline')$('timeline').scrollIntoView();
   if(!selected.length)say($('result-count').textContent);
  }else say('The linked date is invalid. Showing all dates for this port.');
 }
 }catch(error){$('freshness').textContent='Schedule capture unavailable. Open the official source links above.';for(const id of ['export','load','capture'])$(id).disabled=true;}}
init();
