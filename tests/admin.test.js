import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {UNIVERSITIES} from '../site/universities.js';
import {CATEGORIES,filterRecords,withEducation,csvValue} from '../site/admin/admin-model.js';
const d=JSON.parse(fs.readFileSync(new URL('../site/admin/records.json',import.meta.url),'utf8')),rs=d.records;
test('unique sourced role records reference known schools and categories',()=>{
 assert.equal(d.schema_version,1);
 assert.equal(new Set(rs.map(r=>r.id)).size,rs.length);
 for(const r of rs){assert(UNIVERSITIES.some(u=>u.id===r.school_id));assert(Object.hasOwn(CATEGORIES,r.category));assert(r.name&&r.department&&r.role&&r.role_date_type);assert(/^https:\/\//.test(r.role_source.url));assert(/^\d{4}-\d{2}-\d{2}$/.test(r.retrieved_at));for(const [k,s] of [['education','education_source'],['career','career_source']]){assert(Array.isArray(r[k]));if(r[k].length)assert(/^https:\/\//.test(r[s].url));}assert(!Object.keys(r).some(k=>/phone|address|family|email|birth/i.test(k)))}
});
test('school, category, exact role and education coverage combine',()=>{
 assert.deepEqual(filterRecords(rs,{school:'thu',category:'teaching'}).map(r=>r.name),['刘毅']);
 assert.deepEqual(filterRecords(rs,{school:'hit',category:'research',coverage:'role-only'}).map(r=>r.name),['苗勃然']);
 assert.deepEqual(filterRecords(rs,{q:'瓦赫宁根'}).map(r=>r.name),['刘毅']);
 assert.equal(filterRecords(rs,{school:'zju'}).length,0);
 assert.equal(filterRecords(rs,{coverage:'education'}).length,rs.filter(withEducation).length);
 assert.equal(filterRecords(rs,{}).length,rs.length);
});
test('CSV values escape formulas and quotation marks',()=>{assert.equal(csvValue('=SUM(1)'),'"\'=SUM(1)"');assert.equal(csvValue('a"b'),'"a""b"')});
