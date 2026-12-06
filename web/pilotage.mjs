// Atlantic Pilotage Authority, 1 June 2026. Table 1 and Appendix B.
// One ordinary, self-propelled ship, one pilot, one way. CAD throughout.
export const ports = {
  HAL: {name:'Halifax', minimum:2400, basic:1051, unit:4.30, gt:0.024},
  SJN: {name:'Saint John', minimum:2205, basic:1217, unit:5.83, gt:0.021},
  SYD: {name:'Sydney (Zone A)', minimum:4114, basic:2537, unit:9.16, gt:0.021},
  CHT: {name:'Charlottetown', minimum:1273, basic:411, unit:4.04, gt:0.020}
};

export function regularCharge({length,breadth,depth,gt}, rate, trips) {
  if (![length,breadth,depth,gt].every(x=>Number.isFinite(x) && x>0) ||
      !Number.isSafeInteger(gt) || ![1,2].includes(trips)) return null;
  const units = length*breadth*depth/283.17;
  const dimensions = units*rate.unit;
  const tonnage = gt*rate.gt;
  const calculated = rate.basic + Math.max(dimensions,tonnage);
  const oneWay = Math.max(rate.minimum,calculated);
  if (!Number.isFinite(oneWay*trips)) return null;
  return {units,dimensions,tonnage,calculated,oneWay,total:oneWay*trips};
}
