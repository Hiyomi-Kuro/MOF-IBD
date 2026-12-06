# 候选载荷证据库（Phase 11）

本目录保存 Phase 11 新增的监管标签、指南、临床研究全文/摘要与外部元数据。**本地既有原件不重复复制**；同一 DOI 的论文只在 `01_科研文献/原始20篇IBD文献/`、`UPA/pdf/` 或本目录出现一次。

## 目录

| 目录 | 内容 | 说明 |
|---|---|---|
| [监管标签/](监管标签/) | 7 份 DailyMed SPL XML | Lialda、Uceris 片、budesonide DR 胶囊、RINVOQ、XELJANZ、ZEPOSIA、VELSIPITY |
| [指南/](指南/) | ACG 2025 UC/CD EBGI 页面 HTML | 指南正文可能付费；保存的是可访问的结构化摘要页 |
| [临床研究/](临床研究/) | 4 篇 PMC 开放全文 XML | curcumin 2026 RCT、berberine Meta、berberine/curcumin 微胶囊、dietary polyphenol Meta |
| [外部元数据/](外部元数据/) | `labels.json`、`pubmed_abstracts.json`、PubChem JSON、检索解析 | 冻结的解析结果，便于离线复核 |

## 去重与来源

- 5-ASA/γ-CD-MOF（Si 2025）、curcumin-Zn-MOF（Liang 2026）、quercetin/CD-MOF（Zhao 2025）、UPA/SBA-15（Li 2026）的全文已在 `01_科研文献/` 与 `UPA/pdf/`，**未重复下载**。
- 监管标签来自 DailyMed API（`https://dailymed.nlm.nih.gov/dailymed/services/v2/spls/<setid>.xml`），逐份记录 SHA-256、SPL setid、effectiveTime、DailyMed published date。
- 未访问/未核验：EMA 产品页、NMPA 数据库。**不得用 FDA 标签替代欧盟/中国批准状态。**

## 使用边界

- `ABSTRACT_ONLY` 表示只取得摘要；`FULL_TEXT_OPEN_ACCESS` 表示取得开放全文；`FULL_TEXT_SPL_XML` 表示完整标签 XML。
- 摘要中的数字可用于证据分层，但**不能**当作完整 ITT/PP、亚组、安全性表；缺失字段在 CSV 中为 `NOT_REPORTED_IN_ABSTRACT`。
- 标签适应证以 SPL `indications_full` 为准；指南推荐以 EBGI 摘要页 Table 1/正文为准；两者冲突时并列记录，不互相覆盖。

## 来源登记

所有文件与 URL 的逐项登记见 [`../../05_载药计算/多候选载荷筛选/source_registry.csv`](../../05_载药计算/多候选载荷筛选/source_registry.csv)。
