export const CATEGORIES={leadership:'学校／校区领导',general:'党政综合办公室',teaching:'教务与培养',personnel:'组织人事',research:'科研管理',finance:'财务与资产',student:'学生工作',other:'其他职能部门'};
export const withEducation=r=>Array.isArray(r.education)&&r.education.length>0;
export function filterRecords(records,{school='',category='',coverage='',q=''}={}){
 const word=q.trim().toLowerCase();
 return records.filter(r=>(!school||r.school_id===school)&&(!category||r.category===category)&&(!coverage||(coverage==='education'?withEducation(r):coverage==='role-only'&&!withEducation(r)))&&(!word||[r.name,r.role,r.campus,r.department,...(r.education||[]).flatMap(e=>[e.stage,e.institution,e.field])].join(' ').toLowerCase().includes(word)));
}
export const csvValue=v=>'"'+(String(v??'').replace(/^[=+@\-\t\r]/,m=>"'"+m)).replace(/"/g,'""')+'"';
