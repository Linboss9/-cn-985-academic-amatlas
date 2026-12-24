// National academic distinctions: only positive, sourced records. No keyword scan
// of narrative, mentors, candidate lists, provincial grants, or general youth awards.
export const HONOR_LABELS=Object.freeze({academician:'两院院士',cas:'中国科学院院士',cae:'中国工程院院士',nsfc_a:'国家杰青（A类）',changjiang:'长江学者'});
const SUPPLEMENTAL={
 'lzu-huangjianping':[{kind:'cas',label:'中国科学院院士',year:'2021',source_url:'https://casad.cas.cn/ysxx2022/ysmd/dxb/202201/t20220111_4821773.html',source_title:'中国科学院院士简介：黄建平',retrieved_at:'2026-12-24'}],
 'bnu-chenmufa':[{kind:'cas',label:'中国科学院院士',year:'2003',source_url:'https://www.casad.cas.cn/ysxx2022/ysmd/sxwl/200906/t20090624_1792079.html',source_title:'中国科学院院士简介：陈木法',retrieved_at:'2026-12-24'}],
 'fdu-penghuisheng':[
  {kind:'cas',label:'中国科学院院士',year:'2023',source_url:'https://polymer.fudan.edu.cn/ca/51/c31403a641617/page.htm',source_title:'复旦大学高分子科学系：彭慧胜',retrieved_at:'2026-12-24'},
  {kind:'nsfc_a',label:'国家杰出青年科学基金',year:'2012',source_url:'https://polymer.fudan.edu.cn/ca/51/c31403a641617/page.htm',source_title:'复旦大学高分子科学系：彭慧胜',retrieved_at:'2026-12-24'},
  {kind:'changjiang',label:'长江学者特聘教授',year:'2014',source_url:'https://polymer.fudan.edu.cn/ca/51/c31403a641617/page.htm',source_title:'复旦大学高分子科学系：彭慧胜',retrieved_at:'2026-12-24'}
 ]
};
const records=v=>Array.isArray(v)?v:[];
const year=v=>/^\d{4}$/.test(String(v??''))?String(v):null;
const asText=v=>typeof v==='string'?v.trim():'';
const sourceFor=(p,r)=>records(p.sources).find(s=>s.url===r.source_url&&(!r.source_id||[s.id,s.source_id].includes(r.source_id)));
const sourceAllowed=s=>s&&['official_public_body_read','official_academy_biography_read','independent_offline_review_of_collector_reader_evidence'].includes(s.evidence_status);
const nsfcNames=new Set(['国家杰出青年科学基金','国家杰出青年科学基金获得者','国家青年科学基金A类','国家青年科学基金（A类）','青年科学基金项目（A类）','国家自然科学基金青年科学基金项目（A类）']);
const cjNames=new Set(['长江学者特聘教授','长江学者讲座教授','长江学者青年学者','青年长江学者']);
const academyName={'中国科学院':'cas','中国工程院':'cae'};
const academyLabel={cas:'中国科学院院士',cae:'中国工程院院士'};
const https=url=>{try{return new URL(url).protocol==='https:'||new URL(url).protocol==='http:'}catch{return false}};
export function honorRecords(p){
 const out=[],add=(r)=>{if(!r||!['cas','cae','nsfc_a','changjiang'].includes(r.kind)||!https(r.source_url)||!r.label)return;const key=r.kind+'|'+r.label;if(!out.some(x=>x.kind+'|'+x.label===key))out.push(r)};
 const from=(r,kind,label,y)=>{const s=sourceFor(p,r);if(!sourceAllowed(s))return;add({kind,label,year:year(y),source_url:r.source_url,source_title:s.title||'公开学术来源',retrieved_at:s.retrieved_at||null})};
 for(const r of records(p.academic_honors)){
  // Future collection: explicit categories, subtype, exact source and positive verification.
  if(r?.verification_status!=='verified_award')continue;
  const s=sourceFor(p,r);if(!s||!r.source_id)continue;
  if(['cas','cae'].includes(r.kind)&&r.label===academyLabel[r.kind]||
     r.kind==='nsfc_a'&&nsfcNames.has(r.label)||
     r.kind==='changjiang'&&cjNames.has(r.label))
     add({kind:r.kind,label:r.label,year:year(r.year),source_url:r.source_url,source_title:s.title||'公开学术来源',retrieved_at:s.retrieved_at||null});
 }
 for(const r of records(p.appointments)){
  const k=academyName[r.institution],title=asText(r.title);
  if(k&&['院士','当选院士'].includes(title))from(r,k,academyLabel[k],r.source_date||r.start);
  else for(const [kind,label] of Object.entries(academyLabel))if(title.split(/[、；;]/).map(s=>s.trim()).includes(label))from(r,kind,label,null);
  if(cjNames.has(title))from(r,'changjiang',title,r.start);
 }
 for(const r of records(p.source_honorary_observations)){
  const k=academyName[r.institution];if(k&&r.recognition==='院士')from(r,k,academyLabel[k],r.source_date);
 }
 for(const r of records(p.honors))if(nsfcNames.has(r.name))from(r,'nsfc_a',r.name,r.year);
 for(const r of records(p.research_projects))if(nsfcNames.has(r.name)&&['主持','获资助','负责人','PI'].includes(r.role))from(r,'nsfc_a',r.name,r.year);
 for(const r of SUPPLEMENTAL[p.person_id]||[])add(r);
 return out;
}
export function matchesHonor(p,kind){return !kind||honorRecords(p).some(r=>kind==='academician'?['cas','cae'].includes(r.kind):r.kind===kind)}
