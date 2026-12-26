# 批量采集与增量协作 v1

本流程保留现有 canonical 数据、学校分片、网站和 Excel。不重采已核实档案；采集、审查、导入、发布分离。初期只运行单校/院系试点，不把候选名录计入详细档案。

## 采集渠道与使用许可

1. 从学校官网的院系和师资名录发现候选主页，整批读取同模板的公开职业页面；遵守站点条款、robots、合理频率及访问限制。不绕过验证码、登录或付费墙。不收集私人联系方式、家庭、未成年轨迹及全文简历。
2. 优先官方科学院/工程院荣誉名录、院系公告及学位机构记录。第三方数据只作检索索引：逐个确认身份、原始来源、时效、数据使用权。代码许可证不等于数据转载许可。
3. 可参考 [faculty-crawler](https://github.com/fusang991/faculty-crawler)（代码 MIT，数据另需确认条款）、[Teachers-Scraper-Analysis](https://github.com/starrycarrot/Teachers-Scraper-Analysis)、[WHU crawler](https://github.com/Asteroid-ttt/whu_teacher_crawler) 的方法；不直接复制未授权数据或运行陌生代码。OpenAlex/Crossref 用于论文识别，论文署名机构不等于当前人事关系或学位机构。Academic Family Tree 用于师承线索，不直接转载未经核验边。
4. 采集者在本地整理候选清单（姓名、院系、官网 URL、名录来源、检索日期），候选不提交公开档案或计数。直接证据通过人工/Agent 复核后，才进入新增档案增量。未解决争议保留在本地候选队列或提交无个人敏感信息的统计。

## 独立批次文件

每份一个学校，唯一名称 `contributions/batches/<batch_id>.json`。格式：
```json
{
  "format": "academic-atlas-contribution-v1",
  "batch_id": "faculty-batch-pku-20261226-example",
  "school_id": "pku",
  "retrieved_at": "2026-12-26",
  "base_commit": "98c1f02c443125741521734d631e5dea399ab58b",
  "selection": "官方院系及院士名录复核",
  "metrics": {"minutes": 30, "discovered": 20, "reviewed": 10, "pending": 5},
  "org_units": [],
  "people": [],
  "revisions": []
}
```

- `people` 是新增完整 canonical 人物对象（参照最新现有记录），不是候选名录。每个记录的 `data_batch_id` 等于本批 batch_id；所有引用的 source_id/URL 必须对应本人的 sources。未知字段不猜测。跨校同名不是自动合并或新增的依据，而是冲突提示，主维护者判断。
- `org_units` 仅新增必要节点，已有 ID 复用；与最新主库同 ID 不同内容则停止。
- `revisions` 为既有档案补证或纠正，格式 `{"person_id":"...","expected_sha256":"...","replacement":{完整 canonical 记录},"reason":"具体修正依据"}`。SHA256 是当前人物 JSON 的规范化序列（UTF-8、键排序、无空格；见脚本）。不得移动身份、删除人员或覆盖已有证据；跨校任职修正等复杂迁移由主维护者单独审查。修订与新增必须分别复核。
- 每批建议 5–50 条已核实人物，可按院系拆分。统计发现、复核、待核、耗时，不以人数刷榜。数据不得包含不必要的个人联系方式。不得提交抓取网页原文、整篇论文或未授权第三方数据库。
- PR **只添加**独立批次 JSON。不得修改共享 manifest、学校分片、网站、工作簿、脚本、CI、权限或其他人的批次。旧 PR 的合法资料可以迁移到新批次，避免重复提交。每12小时汇总一次。

## 主维护者验证与导入

```sh
python scripts/batch_ingest.py contributions/batches/<batch_id>.json
```

默认只预检，不修改 canonical。预检只做结构、ID、来源引用、敏感字段和本地数据冲突检查，不等价于事实验证。来源需逐条审查；同名候选必须独立处理。发现冲突时不进行部分写入。若多个官方职业来源确认同名而非同一人，维护者可在独立本地审查中通过 Python 调用 `stage(..., reviewed_distinct=[(新增ID, 新增记录摘要, 既有ID, 既有记录摘要)])`，仅对双方精确摘要匹配的逐对裁决生效；贡献批次无此字段，CLI 默认不放行，任一记录变化或出现其他同名均重新复核。主维护者核对 PR 精确 head、完整差异、来源和批准范围，先在隔离工作副本运行预检，再用 `--apply` 导入；只有本地 canonical 数据改变，网站及 Excel 仍须由维护者构建并核验。不得自动运行贡献者代码或直接部署 PR。

```sh
python scripts/batch_ingest.py contributions/batches/<batch_id>.json --apply
```

导入后必须逐项核对新增和修订事实、旧记录未丢失、manifest、现有工作簿补充工作表及站点数据一致性。不要盲目全量覆盖历史工作簿。与主库 SHA 比对后再发布，发生并发更新则重新导入到最新快照。保留回滚点及每批真实成果，发现/复核/发布数量分列。试点先利用官方统一师资系统，实测有效记录/小时和人工复核成本，再扩展其他学校。当前脚本不自动联网抓取，也不会把未经审查的候选直接发布。
