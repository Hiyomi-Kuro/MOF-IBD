from pathlib import Path
import hashlib,csv
from workspace_paths import PROJECT_ROOT
root=PROJECT_ROOT
items=[
('01_科研文献/综合文献数据库.xlsx','八表本地文献数据库'),
('01_科研文献/综合文献数据库.xlsx.inspect.ndjson','工作簿结构检查记录'),
('03_UPA分子研究/UPA完整分子分析.md','UPA结构与理化分析'),
('03_UPA分子研究/UPA稳定性与材料响应兼容性报告.md','UPA强制应力与相容性方案'),
('03_UPA分子研究/UPA_RDKit_descriptors.json','RDKit描述符结果'),
('03_UPA分子研究/UPA_RDKit_descriptors.csv','RDKit描述符CSV'),
('03_UPA分子研究/UPA_conformer_dimensions.csv','构象尺寸数据'),
('03_UPA分子研究/UPA_neutral_free_base_lowest_MMFF94s.sdf','最低能构象SDF'),
('03_UPA分子研究/UPA_2D.png','UPA二维分子结构图'),
('04_MOF_MCOF/candidate_materials.csv','MOF/MCOF候选材料表'),
('04_MOF_MCOF/结构文件/CIF/MOF-808_COD-4121463.cif','公开MOF-808结构文件'),
('04_MOF_MCOF/结构文件/CIF/MOF-808_COD-4121463_audit.json','CIF基础解析记录'),
('05_载药计算/UPA_MOF孔道匹配报告.md','孔窗匹配报告'),
('05_载药计算/pore_match_screen.csv','孔窗筛查输出'),
('09_候选材料筛选/五种候选体系.md','候选材料分析'),
('09_候选材料筛选/TOP3推荐方案.md','TOP3方案'),
('09_候选材料筛选/创新性分析.md','创新性与可证伪假设'),
('09_候选材料筛选/candidate_score_sensitivity.csv','序数评分及权重敏感性'),
('10_最终科研成果/TOP1研究方案/UPA_MOF_MCOF_Hydrogel完整研究设计.md','TOP1研究设计'),
('10_最终科研成果/完整研究报告/MOF_IBD完整科研报告.md','综合科研报告'),
('99_执行报告/阶段1_本地文献整合.md','阶段文献整合'),
('99_执行报告/最终执行报告.md','执行报告'),
('00_项目管理/环境与复现说明.md','环境及复现说明'),
('README.md','项目说明'),
('07_科研代码/scripts/build_literature_data.py','工作簿数据生成脚本'),
('07_科研代码/scripts/build_literature_workbook.mjs','工作簿生成脚本'),
('07_科研代码/scripts/pore_match_screen.py','孔窗筛查脚本'),
('07_科研代码/scripts/candidate_score_sensitivity.py','候选评分脚本')]
out=[]
for rel,desc in items:
 p=root/rel
 if not p.exists():
  out.append([desc,rel,'MISSING','','']);continue
 b=p.read_bytes();out.append([desc,rel,len(b),hashlib.sha256(b).hexdigest().upper(),str(p)])
manifest=root/'99_执行报告'/'交付物清单.csv'
with manifest.open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['交付物','相对路径','字节数','SHA256','绝对路径']);w.writerows(out)
print('deliverables',len(out),'missing',sum(x[2]=='MISSING' for x in out),'manifest',manifest)
