import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const html=readFileSync(process.argv[2]||'index.html','utf8');
function section(from,to){
 const start=html.indexOf(from),end=html.indexOf(to,start+1);
 assert(start>=0&&end>start,'Calendar section not found: '+from);
 return html.slice(start,end);
}
const context=vm.createContext({location:{search:''},URLSearchParams});
vm.runInContext(section('const TET_DATES=','function applyFestivalSeason()')+
 section('function getVietnamWallClockDate(','function showTreeFallback'),context,{timeout:1000});
const result=vm.runInContext("JSON.stringify(Object.values(TET_DATES).map(day=>{const d=new Date(day+'T12:00:00');return {day,lunar:getLunarDate(d),theme:getFestivalSeason(d).id}}))",context,{timeout:5000});
const dates=JSON.parse(result);
assert.equal(dates.length,15);
for(const {day,lunar,theme} of dates){
 assert.equal(lunar.day,1,day);assert.equal(lunar.month,1,day);
 assert.equal(lunar.leap,0,day);assert.equal(theme,'tet',day);
}
const cases=[
 ['2026-02-17','lunar-1-1'],['2026-03-03','lunar-15-1'],
 ['2026-04-26','lunar-10-3'],['2026-05-31','lunar-15-4'],
 ['2026-06-19','lunar-5-5'],['2026-08-27','lunar-15-7'],
 ['2026-09-25','lunar-15-8'],['2027-01-30','lunar-23-12'],
 ['2026-12-25','fixed-12-25'],['2027-01-01','fixed-01-01']
];
for(const [day,expected] of cases){
 const actual=vm.runInContext("getCalendarOccasion(new Date("+JSON.stringify(day+'T12:00:00')+"))?.id",context,{timeout:1000});
 assert.equal(actual,expected,day);
}
assert.equal(vm.runInContext("getLunarDate(new Date('2025-08-08T12:00:00')).leap",context),1);
assert.equal(vm.runInContext("getCalendarOccasion(new Date('2025-08-08T12:00:00'))",context),null);
assert.equal(vm.runInContext("getFestivalSeason(new Date('2026-02-19T12:00:00')).id",context),'tet');
assert.notEqual(vm.runInContext("getFestivalSeason(new Date('2026-02-20T12:00:00')).id",context),'tet');
assert.equal(vm.runInContext("getVietnamWallClockDate(new Date('2026-12-24T17:05:00Z')).getDate()",context),25);
console.log('Passed: 15 Tet dates, 10 holiday dates, leap-month, season boundary and Vietnam time-zone checks.');
