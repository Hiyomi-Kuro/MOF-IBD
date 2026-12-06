# V8｜独立 XLSX 路径与 WASM 缺失诊断

日期：2026-10-24。结论分开记录：**Python/OpenPyXL 受控重导出 `PASS_PYTHON_ALTERNATIVE`**；**原 artifact-tool/WASM 运行环境 `BLOCKED_RUNTIME`**；正式科研工作簿版本不发布，V8 实际源文件只读检查为 `PASS_READ_ONLY`。

## V7 失败边界与当前运行时

V7 日志 `07_科研代码/logs/V7_safe_workbook_builder_attempt.log` 记录 no-render 命令在生成 XLSX 前 exit 1：当前 Codex artifact-tool 依赖缺 `@oai/walnut/wasm/dotnet.runtime.sv8x6wte7f.js`，错误为 `ERR_MODULE_NOT_FOUND`。builder 未进入 workbook build、没有输出文件、没有调用 render，原两本 workbook 未改。V6 旧安全输出曾成功，但不等于 V7 fresh builder 成功。V8 没有再次尝试此 builder，没有下载/复制未知 WASM，也没有修改全局 Node 环境或 PATH。当前 Node `v24.18.0`；Python `3.12.10`；OpenPyXL `3.1.5`。

## V8 实际检查与 Python 临时重导出

源工作簿只读审计命令：

```powershell
$env:PYTHONPATH = (Resolve-Path '.\07_科研代码\environments\python-3.12.10-site-packages').Path + ';' + (Resolve-Path '.\07_科研代码\src').Path
python '.\07_科研代码\scripts\audit_v8_empty_workbooks.py'
```

退出码 0；JSON `07_科研代码/logs/V8_workbook_read_only_audit.json` 状态 `PASS_READ_ONLY`，原件 ZIP/XML 均可读，公式缓存空，输入区空。源 SHA 与 V6/C1 已记录 SHA 完全相同：

| 原始工作簿 | SHA-256 | 工作表 | 公式 | 数据验证 | XML/relationship 文件 |
|---|---|---:|---:|---:|---:|
| `08_实验研究设计/UPA质量平衡空白工作簿.xlsx` | `3b48c99d49f03c88fec746f4ca0dd698904513336fe45e45a39aa88cdeae87ba` | 5 | 3,800 | 11 | 22 |
| `08_实验研究设计/胃肠释放与浸出矩阵.xlsx` | `69bf4f333a3179a922e70d9c8bb3d9d6c8c62928ea54918084246b01300b6b87` | 3 | 0 | 0 | 16 |

另外用现成的 Python 安全重导出脚本在独立临时目录执行：

```powershell
python '.\07_科研代码\scripts\reexport_validated_workbooks.py' --input-dir '.\08_实验研究设计' --output-dir '.\90_临时文件\V8_python_reexport_packagecheck_2026-10-24'
```

退出码 0，脚本报告 `PASS_OPENPYXL_REEXPORT_ONLY`。两个文件先写临时文件，再 ZIP CRC/XML 解析、OpenPyXL 重读、全工作簿单元格/公式/结构快照比较、空白结果/缓存检查，最后原子发布到只含验证副本的 `90_临时文件/V8_python_reexport_packagecheck_2026-10-24/`；源 SHA 前后保持一致。副本 SHA 记录在该目录 `reexport_manifest.json`：

| 独立临时副本 | 输出 SHA-256 | bytes | 工作表/公式 | ZIP/XML |
|---|---|---:|---:|---|
| UPA 质量平衡 | `a9083b968c4d6cc5b684686e4c3fd69a7e074fab8bbe86c026cf39dead79fb2e` | 156,351 | 5 / 3,800 | 临时与发布副本 `PASS`，23 个 XML/relationship 文件 |
| 胃肠释放与浸出 | `500f01fd770e86264cb935ffdb6243379418e17c32b72d187993f32ca5b789c2` | 79,243 | 3 / 0 | 临时与发布副本 `PASS`，17 个 XML/relationship 文件 |

Manifest 的全 workbook snapshot 相等字段均为 true；UPA 原始进样/样本/曲线空白区与公式缓存仍空。它们是 `90_临时文件` 的验证副本，不是 V8 正式发布的科研数据表，也不覆盖历史原件。

## 公式与状态边界

OpenPyXL 保留公式并设置 Excel 打开后重算标志，但它不会计算公式，也不会产生计算缓存。本轮没有 Excel/LibreOffice 公式引擎重算，故不声称完成 spreadsheet-engine calculation。现有独立合成公式回归仍通过：半水合物 389.38→游离碱 380.38 换算，以及 `2/(100+2)×100 = 1.960784…%` 的 DL 真值；这些只在单测内计算，没有写进真实 workbook。

命令日志：`V8_workbook_read_only_audit_command.log`、`V8_python_reexport_validation_command.log`。完整单测还运行了 `test_reexport_preserves_both_stage5_workbooks` 和 `test_independent_synthetic_formula_consistency`；`test_safe_builder_output_matches_existing_workbooks` 因未配置 V6 对照输出目录按原测试设计跳过。V8 另加入重导出时对临时和最终 XLSX 的 ZIP/XML 完整检查。

本轮不生成正式新版本工作簿：独立 Python 路径已在临时验证副本上完整验过；原始空模板仍是权威输入，任何数据填入需由实验室和方法负责人签核。
