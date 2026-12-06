# 文献审计与加工输入

此目录保存题录校对、Crossref/PubMed 元数据、文献与 PDF 配对清单、Markdown 库存、文献工作簿输入和加工摘要。原始论文 PDF 仍以 `01_科研文献/` 与 `UPA/pdf/` 中的版本为准。

可再生成的 PDF 纯文本缓存已按逐篇来源 PDF SHA-256 核对后，移至 `.tmp/清理归档_2026-10-27/90_临时文件/pdf_text/`。需要重建时运行 `07_科研代码/scripts/audit_local_literature.py`；新运行日志和文本输出进入 `.tmp/runs/`。

文献工作簿的加工输入由 `07_科研代码/scripts/build_literature_data.py` 读取。本目录中的记录是题录/加工数据，不是新的实验结果。
