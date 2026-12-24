import {UNIVERSITIES} from '../universities.js?v=admin-20261225';
import {escapeHtml as esc,safeUrl} from '../model.js?v=admin-20261225';
import {CATEGORIES,withEducation,filterRecords,csvValue} from './admin-model.js?v=admin-20261225';
const $=s=>document.querySelector(s),name=id=>UNIVERSITIES.find(u=>u.id===id)?.name||id;
const source=s=>s&&safeUrl(s.url)?`<a class="source" href="${esc(safeUrl(s.url))}" target="_blank" rel="noopener noreferrer">${esc(s.title)} ↗</a>`:'<span class="source">暂未核实来源</span>';
const opt=(k,v)=>`<option value="${esc(k)}">${esc(v)}</option>`;
function card(r){return `<article class="admin-card" id="${esc(r.id)}"><div class="label-row"><span class="tag">${esc(CATEGORIES[r.category])}</span><span class="tag ${withEducation(r)?'verified':'unknown'}">${withEducation(r)?'有公开学历':'学历待补'}</span></div><h3>${esc(r.name)}</h3><p class="meta">${esc(name(r.school_id))} · ${esc(r.campus)} · ${esc(r.department)}</p><p class="role">${esc(r.role)}</p><p class="admin-note">${esc(r.role_date||'日期未披露')} · ${esc(r.role_date_type)}（不等同实时在岗核验）</p>${source(r.role_source)}
<details><summary>查看教育与职业背景</summary><h4>大学阶段教育</h4>${r.education.length?`<ul>${r.education.map(e=>`<li>${esc([e.date||'日期未披露',e.stage,e.institution||'院校未披露',e.field].filter(Boolean).join(' · '))}${e.note?`<small>（${esc(e.note)}）</small>`:''}</li>`).join('')}</ul>${source(r.education_source)}`:'<p class="admin-note">尚无已核实的公开学历记录。</p>'}<h4>职业履历</h4>${r.career.length?`<ul>${r.career.map(e=>`<li>${esc(e.date||'日期未披露')} · ${esc(e.text)}</li>`).join('')}</ul>${source(r.career_source)}`:'<p class="admin-note">尚待核实。</p>'}<p class="admin-note">${esc(r.notes||'')} · 来源检索日期：${esc(r.retrieved_at||'未单独记录')}</p></details></article>`}
let data,rows=[];
function draw(){rows=filterRecords(data.records,{school:$('#school').value,category:$('#category').value,coverage:$('#coverage').value,q:$('#search').value});$('#count').textContent=`行政人员 · ${rows.length} 份`;$('#results').innerHTML=rows.length?`<div class="admin-cards">${rows.map(card).join('')}</div>`:'<div class="empty">当前没有匹配的已核实记录。<br><small>该学校或岗位尚待补采，不代表无人任职。</small></div>';$('#export').disabled=!rows.length;}
try{
 const r=await fetch('records.json',{cache:'no-store'});if(!r.ok)throw Error('行政数据暂不可用');data=await r.json();
 if(data.schema_version!==1||!Array.isArray(data.records))throw Error('行政数据格式不匹配');
 const records=data.records,covered=new Set(records.map(r=>r.school_id)).size;
 $('#overview').innerHTML=`<span><strong>39</strong>所目标高校</span><span><strong>${covered}</strong>所已收录行政资料</span><span><strong>${records.length}</strong>份岗位档案</span><span><strong>${records.filter(withEducation).length}</strong>份有公开学历</span>`;
 $('#school').innerHTML=opt('','全部学校')+UNIVERSITIES.map(u=>opt(u.id,u.name)).join('');
 $('#category').innerHTML=opt('','全部部门类型')+Object.entries(CATEGORIES).map(([k,v])=>opt(k,v)).join('');
 $('#school-nav').innerHTML=UNIVERSITIES.filter(u=>records.some(r=>r.school_id===u.id)).map(u=>`<a class="org-link" href="?school=${esc(u.id)}">${esc(u.name)} · ${records.filter(r=>r.school_id===u.id).length}</a>`).join('');
 const params=new URLSearchParams(location.search);if(UNIVERSITIES.some(u=>u.id===params.get('school')))$('#school').value=params.get('school');
 $('#filters').addEventListener('submit',e=>e.preventDefault());$('#filters').addEventListener('input',draw);$('#reset').onclick=()=>{for(const id of ['school','category','coverage','search'])$('#'+id).value='';draw()};
 $('#export').onclick=()=>{let head=['姓名','学校','校区','部门','职务','来源日期','日期口径','职务来源','教育背景','教育来源','职业履历','职业来源','说明'];let values=rows.map(r=>[r.name,name(r.school_id),r.campus,r.department,r.role,r.role_date,r.role_date_type,r.role_source.url,r.education.map(e=>[e.date,e.stage,e.institution,e.field,e.note].filter(Boolean).join(' ')).join('；'),r.education_source?.url,r.career.map(e=>[e.date,e.text].filter(Boolean).join(' ')).join('；'),r.career_source?.url,r.notes]);const url=URL.createObjectURL(new Blob(['\ufeff'+[head,...values].map(row=>row.map(csvValue).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='行政人员筛选结果.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
 draw();
}catch(e){$('#overview').textContent='行政资料暂未加载，请稍后刷新。';$('#results').textContent=e.message;$('#export').disabled=true;}
