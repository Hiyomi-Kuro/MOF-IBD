# UPA质量平衡代码静态验证记录

日期：2026-10-23（Asia/Singapore）

## 检查内容

未运行单元测试或实验分析。仅解析新增Python文件语法，并检查CLI帮助入口能否导入。

PowerShell命令：

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
python -c "import ast,pathlib; paths=[pathlib.Path(r'07_科研代码/src/mof_ibd/quality_balance.py'),pathlib.Path(r'07_科研代码/scripts/upa_quality_balance.py'),pathlib.Path(r'07_科研代码/tests/test_quality_balance.py')]; [ast.parse(p.read_text(encoding='utf-8'),filename=str(p)) for p in paths]; print('AST_PARSE_OK', len(paths), 'files')"
python '07_科研代码\scripts\upa_quality_balance.py' --help
```

结果：AST解析3个Python文件成功，退出码0；CLI `--help` 导入成功，退出码0。质量守恒、半水合物、LOQ、标准曲线、降解物和误差传播单元测试已新增，但本记录不代表其运行通过。

## SHA-256

以下为静态检查后交付文件的SHA-256，用于核对本次文件版本：

| 文件 | SHA-256 |
|---|---|
| `07_科研代码/src/mof_ibd/quality_balance.py` | `F625E42EEDCF9941E142D2C21DE618719D1DE9684B00042BA41944BA6F4552D8` |
| `07_科研代码/scripts/upa_quality_balance.py` | `6399F2CCB61493EDD786FC0A79A44E9805BC24C43E220BFE108D2866A682733D` |
| `07_科研代码/tests/test_quality_balance.py` | `98C080CC4BFC65818AC9597B0C69CD93C1F14241CF2071112554122E13BAD3D2` |
| `07_科研代码/UPA质量平衡程序说明.md` | `17950C4012568459A85F065CC2B271B4FF4D5D75AA0F28B0046F7E44764B83B6` |
| `07_科研代码/README.md` | `C90489BE79968321624CC4DA66A963F0318F3D3456811D100F594358E4EF6F38` |
| `08_实验研究设计/UPA质量平衡_样本模板.csv` | `ABC810B92DF2E5B51C9B84EFFA2A7ABEEB021C4C7628DC3BF5D5FF54E1AC7BD3` |
| `08_实验研究设计/UPA质量平衡_标准曲线模板.csv` | `4C985590ED6DD305C7F89B44E3E7AF662CC26C6C7B620D8A3C80F2722B61A076` |
| `08_实验研究设计/UPA质量平衡_测量模板.csv` | `159D1143468A4D4FC58AE9680A808F453611277F5C5514BB8C4B6D6FC1AE7457` |

## 后续单元测试运行（2026-10-23）

上面的静态检查记录生成后，已执行 `python -m unittest discover -s '07_科研代码\tests' -p 'test_quality_balance.py' -v`。7 项合成夹具测试全部通过，退出码 0。测试专用 CSV 文件句柄警告已修复；最终全套 26 项项目测试也通过，详见 `07_科研代码/logs/all_unit_tests_final_2026-10-23.log`。连续取样修正的合成测试检查了先前取样量回加、补液药物量扣除、低于LOQ区间和空值拒绝。这些测试仍不代表本项目真实样本已分析或色谱方法已验证。

