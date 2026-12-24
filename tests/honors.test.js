import {test} from 'node:test';
import assert from 'node:assert/strict';
import {honorRecords,matchesHonor} from '../site/honors.js';
import {matches} from '../site/model.js';
import {readAtlasFile} from './atlas-test-io.js';
const db=readAtlasFile(new URL('../site/atlas.json',import.meta.url));
const p=id=>db.people.find(p=>p.person_id===id);
test('verified honors are source-linked and count distinct teacher profiles',()=>{
 for(const id of ['nudt-lixiang','nudt-lidongxu','buaa-guolin','buaa-energy-power-chenmaozhang','zju-wuhanming','lzu-huangjianping','bnu-chenmufa','fdu-penghuisheng'])assert(matchesHonor(p(id),'academician'),id);
 for(const id of ['nju-chengxin','nju-chenpengfei','nju-chenyang','sdu-chenfeng','fdu-penghuisheng'])assert(matchesHonor(p(id),'nsfc_a'),id);
 assert(matchesHonor(p('nju-chenpengfei'),'changjiang'));
 assert(matchesHonor(p('fdu-penghuisheng'),'changjiang'));
 for(const person of db.people)for(const r of honorRecords(person))assert(r.source_url.startsWith('http'));
});
test('school, keyword and degree filters combine with honors',()=>{
 assert(matches(p('nju-chengxin'),{school:'nju',honor:'nsfc_a',q:'程鑫'},db.org_units));
 assert(!matches(p('nju-chengxin'),{school:'thu',honor:'nsfc_a'},db.org_units));
 assert(!matches(p('nju-chengxin'),{school:'nju',honor:'academician'},db.org_units));
 assert(matches(p('fdu-penghuisheng'),{honor:'cas'}));
 assert(!matches(p('fdu-penghuisheng'),{honor:'cae'}));
 assert(matches(p('zju-wuhanming'),{honor:'cae'}));
});
test('candidate, mentor, provincial or B-class grant, participation and unsourced records are excluded',()=>{
 const source={id:'1',url:'https://example.edu.cn/profile',evidence_status:'official_public_body_read'};
 const r={source_id:'1',source_url:source.url};
 const person={name:'test',sources:[source],mentors:[{title:'中国科学院院士'}],appointments:[{...r,institution:'中国科学院',title:'院士候选人'}],research_projects:[{...r,name:'江苏省杰出青年科学基金',role:'主持'},{...r,name:'青年科学基金项目（B类）',role:'主持'},{...r,name:'国家杰出青年科学基金',role:'参与'}],honors:[{name:'国家杰出青年科学基金获得者'}]};
 assert.deepEqual(honorRecords(person),[]);
 assert(!matches(person,{honor:'academician'}));
 assert(!matches(person,{honor:'nsfc_a'}));
 assert(matches(person,{}));
});
test('new typed records require affirmative verification, source and exact subtype',()=>{
 const url='https://example.edu.cn/profile';
 const r={kind:'changjiang',label:'长江学者讲座教授',year:2018,source_id:'s',source_url:url,verification_status:'verified_award'};
 const person={sources:[{id:'s',url}],academic_honors:[r,{...r,kind:'cas',label:'中国科学院院士候选人'},{...r,kind:'cae',label:'中国工程院院士',verification_status:'pending'}]};
 assert.deepEqual(honorRecords(person).map(r=>r.label),['长江学者讲座教授']);
});
