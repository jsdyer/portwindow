import {ports, regularCharge} from '../pilotage.mjs';

const el = id => document.getElementById(id);
const dollars = new Intl.NumberFormat('en-CA',{style:'currency',currency:'CAD',maximumFractionDigits:0});
const cash = value => dollars.format(value);
const fields = ['length','breadth','depth','gt'];
const requested = new URLSearchParams(location.search).get('port');
let selected = Object.hasOwn(ports,requested) ? requested : 'HAL';

const buttons = new Map();
for (const [code,rate] of Object.entries(ports)) {
  const button = document.createElement('button');
  const label = document.createElement('span');
  label.textContent = rate.name;
  button.append(label,document.createElement('strong'));
  button.setAttribute('aria-controls','receipt');
  button.onclick = () => { selected=code; draw(); };
  el('bars').append(button);
  buttons.set(code,button);
}
for (const preset of el('presets').children) {
  preset.onclick = () => {
    preset.dataset.size.split(' ').forEach((v,i)=>{ el(fields[i]).value=v; });
    draw();
  };
}

function draw() {
  const ship = Object.fromEntries(fields.map(id=>[id,el(id).valueAsNumber]));
  const trips = Number(el('trips').value);
  for (const preset of el('presets').children)
    preset.setAttribute('aria-pressed',Object.values(ship).join(' ')===preset.dataset.size);
  const results = Array.from(buttons.keys(),code=>[code,regularCharge(ship,ports[code],trips)]);
  const invalid = results.some(([,r])=>!r);
  el('bars').hidden=el('receipt').hidden=invalid;
  if (invalid) {
    el('message').textContent='Enter positive measurements and a positive whole number for GT.';
    return;
  }
  const max = Math.max(...results.map(([,r])=>r.total));
  for (const [code,r] of results) {
    const button=buttons.get(code);
    button.setAttribute('aria-pressed',code===selected);
    button.lastChild.textContent=cash(r.total);
    button.style.setProperty('--width',100*r.total/max+'%');
  }
  const r = new Map(results).get(selected);
  const rate = ports[selected];
  el('message').textContent=rate.name+' · '+cash(r.total)+(trips===2?' for both trips':' one way')+' before extras';
  el('place').textContent=rate.name+' · '+cash(r.oneWay);
  const lines=[
    'Multiply length × breadth × depth and divide by 283.17. This ship measures '+r.units.toFixed(2)+' pilotage units.',
    'Compare the dimensions charge ('+cash(r.dimensions)+' at $'+rate.unit.toFixed(2)+' per unit) with the tonnage charge ('+cash(r.tonnage)+' at $'+rate.gt.toFixed(3)+' per GT). Keep the larger amount.',
    'Add the basic '+cash(rate.basic)+' to get '+cash(r.calculated)+'. The port minimum is '+cash(rate.minimum)+'. '+(r.calculated<rate.minimum?'The minimum applies.':'The calculated charge applies.')
  ];
  el('math').replaceChildren(...lines.map(text=>{
    const item=document.createElement('li');
    item.textContent=text;
    return item;
  }));
  el('schedule').href='../?port='+selected;
  el('schedule').textContent='Check schedule coverage for '+rate.name+' →';
}
el('calculator').addEventListener('input',draw);
draw();
el('calculator').hidden=false;

function showNightExample() {
  el('penalty').textContent=Number(el('revised').value)<510
    ? '$941 extra. This second change still puts arrival before 8:30 am.'
    : '$0 under the night change rule. The revised arrival qualifies for the exception.';
}
el('revised').onchange=showNightExample;
showNightExample();
el('night').hidden=false;
