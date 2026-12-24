# 高校行政人员（独立数据）
本模块从公开大学官方来源整理校级和校区领导、党政综合办公室、教务、人事、科研等职能部门的公开职业履历。学校范围沿用985历史39校；不与教师档案计数相加。优先收录公开负责人并逐批补齐，缺项不推断，不汇总私人联系方式、家庭、未成年经历及其他非职业个人信息。

`records.json` 为本模块唯一数据源，schema_version 1。每个 records 条目具有稳定 id、school_id（沿用 universities.js）、campus、category、department、name、role、role_date、role_date_type、role_source（title/url）、education（stage/institution/field/date/note）、education_source、career（date/text）、career_source、notes 和 retrieved_at。每条任职、教育、职业信息只依据明确对应人的官方来源；来源更新日期、任命日期、公开活动日期分开，未知为 null。教育或履历未核时使用空数组和 null 来源。已有记录先核对身份及职务日期；换岗记录要保留历史口径，不将历史报道当现任认证。多人同名按官方岗位和履历消歧。未来有多个来源时不合并不同人的事实；角色与所链接资料须一致。
