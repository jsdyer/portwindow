import test from 'node:test';
import assert from 'node:assert/strict';
import {ports,regularCharge} from '../web/pilotage.mjs';
const ship={length:300,breadth:36,depth:20,gt:110000};
test('same hull across Table 1 ports, with two separate passages',()=>{
  for (const [id,cost] of Object.entries({HAL:4331.01,SJN:5664.08,SYD:9524.18,CHT:3492.68})) {
    const r=regularCharge(ship,ports[id],2);
    assert.equal(+r.oneWay.toFixed(2),cost);
    assert.equal(r.total,2*r.oneWay);
  }
});
test('minimum, tonnage and a new custom rate each work',()=>{
  assert.equal(regularCharge({length:110,breadth:18,depth:8,gt:8000},ports.HAL,1).total,2400);
  assert.equal(regularCharge({...ship,gt:160000},ports.HAL,1).total,4891);
  assert.equal(regularCharge(ship,{minimum:1,basic:20,unit:1,gt:0.02},1).total,2220);
});
test('reject incomplete or impossible quantities',()=>{
  for (const patch of [{depth:NaN},{breadth:0},{length:-1},{gt:0.5}])
    assert.equal(regularCharge({...ship,...patch},ports.HAL,1),null);
});
