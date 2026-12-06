from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[2]
LITERATURE = ROOT / "01_科研文献" / "新增候选材料证据"
PDF_DIR = LITERATURE / "SI"
MD_DIR = LITERATURE / "md"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def match_file(directory: Path, startswith: str, suffix: str) -> Path:
    hits = sorted(p for p in directory.iterdir() if p.is_file() and p.name.startswith(startswith) and p.suffix.lower() == suffix)
    if len(hits) != 1:
        raise RuntimeError(f"Expected one {startswith}*{suffix} in {directory}, found {len(hits)}")
    return hits[0]


def workbook_dois(path: Path) -> set[str]:
    wb = load_workbook(path, read_only=True, data_only=True)
    found: set[str] = set()
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            for value in row:
                if isinstance(value, str):
                    text = value.strip().lower()
                    if "doi.org/" in text:
                        found.add(text.split("doi.org/", 1)[1].split()[0].rstrip(".,);]"))
                    elif text.startswith("10.") and "/" in text:
                        found.add(text.split()[0].rstrip(".,);]"))
    wb.close()
    return found


def write_literature_audit() -> None:
    sources = [
        {
            "id": "LIT01", "doi": "10.3390/cryst10010037", "title": "γ-CD-K晶相与溶剂稳定性（2020）",
            "md": "01_γCDK_晶相与溶剂稳定性_2020.md", "pdf_prefix": "crystals-10-00037-v2",
            "pdf_role": "PRIMARY_RESEARCH_ARTICLE", "pages": 15, "existing_doi": "10.3390/cryst10010037",
            "claim": "Table 1 p.3 对照三份沉积结构/新相的晶胞参数；p.4 说明初始γ-CD α相由水/KOH/甲醇扩散制备，ε/ε·tol由α晶体浸泡DCM/甲苯转化；p.11记载PLATON SQUEEZE与ε·tol甲苯取向无序。",
            "use": "相/客体映射与晶体制备历史；单晶结构不能代替本项目批次PXRD或活化样。",
            "limit": "CIF accession与相名的精确一一对应部分依靠晶胞参数匹配；CCDC网页ZUGDAJ/α-cyclodextrin文字与1967053本地结构元数据仍冲突待核。SQUEEZE客体不可默认质量为零。",
            "evidence": "PRIMARY_EXPERIMENT+SCXRD",
        },
        {
            "id": "LIT02", "doi": "10.1039/D1MA00330E", "title": "MOF-808周期模型（Yang 2021）",
            "md": "02_MOF808_周期性晶体模型_Yang2021.md", "pdf_prefix": "Yang 等 - 2021 - Computational determination",
            "pdf_role": "PRIMARY_RESEARCH_ARTICLE", "pages": 10, "existing_doi": "10.1039/d1ma00330e",
            "claim": "pp.3–5 记载pristine周期模型I–XVIII、sulfated模型A–H/J及不同Zr6节点/甲酸端基；方法为CP2K PBEsol+D3与周期DFT。",
            "use": "为原ZIP中周期几何模型分类并选择模型I进行模型级孔隙计算提供来源。",
            "limit": "理论周期几何不代表实验单晶、活化样或项目批次；Table S1不在本地ZIP，个别编号的端基映射须保持待审。",
            "evidence": "PRIMARY_COMPUTATIONAL_MODEL",
        },
        {
            "id": "LIT03", "doi": "10.1016/j.ijpharm.2016.09.029", "title": "γ-CD-MOF药物吸附规律（Liu 2016）",
            "md": "03_γCDK_药物吸附规律_Liu2016.md", "pdf_prefix": "Liu 等 - 2016 - Optimized synthesis",
            "pdf_role": "PRIMARY_RESEARCH_ARTICLE", "pages": 8, "existing_doi": "10.1016/j.ijpharm.2016.09.029",
            "claim": "p.3 给出药物乙醇溶液批式吸附和洗涤/HPLC流程；pp.6–7报告captopril与多种药物的吸附差异及γ-CD-MOF孔窗/孔腔解释。",
            "use": "用于提出完整母体质量平衡、物理混合及筛选方法控制。",
            "limit": "非UPA数据；不同药物溶解度、形状和氢键不能直接外推到UPA。",
            "evidence": "PRIMARY_EXPERIMENT",
        },
        {
            "id": "LIT04", "doi": "10.1021/acsomega.3c06745", "title": "γ-CD-MOF其他药物装载（Krūkle-Bērziņa 2024）",
            "md": "04_γCDK_实际药物装载与安全性_2024.md", "pdf_prefix": "Kru̅kle-Be̅rziṇa 等 - 2024 - Cyclodextrin",
            "pdf_role": "PRIMARY_RESEARCH_ARTICLE", "pages": 11, "existing_doi": "10.1021/acsomega.3c06745",
            "claim": "pp.2–5 比较carmofur、5-FU、salicylic acid等的γ-CD-K装载/溶剂处理与固态分析；方法之间有加药量文字与表格不完全一致。",
            "use": "提醒固态相/结构会随加载流程变化，应将PXRD与正交分析纳入批次门。",
            "limit": "药物不是UPA；SI未在本地，精确表格补充数据与项目安全结论均不可推定。",
            "evidence": "PRIMARY_EXPERIMENT",
        },
        {
            "id": "LIT05", "doi": "10.1016/j.chroma.2017.01.062", "title": "γ-CD-MOF药物HPLC装载评价（Xu 2017）",
            "md": "05_γCDK_HPLC载药能力评价_2017.md", "pdf_prefix": "Xu 等 - 2017 - Evaluation of drug loading",
            "pdf_role": "PRIMARY_RESEARCH_ARTICLE", "pages": 8, "existing_doi": "10.1016/j.chroma.2017.01.062",
            "claim": "p.3 记载载药、过滤、洗涤、真空干燥与HPLC流程；p.4讨论药物分子尺寸与名义孔窗，p.7报告所测药物间的装载差异。",
            "use": "为方法验证和孔窗仅作筛查提供条件性参考。",
            "limit": "不是UPA；名义孔径和其他分析物保留不能证明UPA几何进入或真实包合。",
            "evidence": "PRIMARY_EXPERIMENT",
        },
        {
            "id": "LIT06", "doi": "10.1002/ijch.70030", "title": "MOF-808常见水相电解质/缓冲液稳定性（Hsieh 2026）",
            "md": "06_MOF808_不同缓冲液稳定性_Hsieh2026.md", "pdf_prefix": "Hsieh 等 - 2026 - Stability of a Zirconium",
            "pdf_role": "PRIMARY_RESEARCH_ARTICLE", "pages": 9, "existing_doi": "10.1002/ijch.70030",
            "claim": "pp.2–7 给出0.1 M电解质/缓冲液浸泡条件、PXRD/BET与离子/配体观察；磷酸盐、碳酸盐、硼酸盐等条件出现明显结构影响。",
            "use": "将候选介质空白挑战与Zr/BTC浸出、处理前后PXRD列为优先门。",
            "limit": "特定合成批次、浓度、时长与洗涤条件；不直接预测胃肠液或本项目批次。",
            "evidence": "PRIMARY_EXPERIMENT",
        },
        {
            "id": "LIT06-SI", "doi": "10.1002/ijch.70030", "title": "Hsieh 2026 supporting information",
            "md": "06_MOF808_不同缓冲液稳定性_Hsieh2026.md", "pdf_prefix": "ijch70030-sup-0001-suppdata-s1",
            "pdf_role": "TRUE_SUPPORTING_INFORMATION", "pages": 15, "existing_doi": "10.1002/ijch.70030",
            "claim": "Supporting Information封面明确标注补充资料；用于补充该论文的图表/实验记录。",
            "use": "只作为Hsieh 2026主论文的补充来源，不计为独立研究或新DOI。",
            "limit": "不构成独立复制实验；不得将图表转化为本项目测量。",
            "evidence": "SUPPLEMENTARY_PRIMARY_DATA",
        },
        {
            "id": "LIT07", "doi": "10.1039/D4QI01366B", "title": "MOF-808的pH稳定性与连接体浸出（Bůžek 2024）",
            "md": "07_MOF808_pH稳定性与配体浸出_2024.md", "pdf_prefix": "Bůžek 等 - 2024 - Zirconium-based",
            "pdf_role": "PRIMARY_RESEARCH_ARTICLE", "pages": 17, "existing_doi": "10.1039/d4qi01366b",
            "claim": "pp.3–5描述水相pH滴定暴露与分析；p.8 Table 2报告MOF-808在该研究条件下随pH提高的BTC释放/转化。",
            "use": "支持在拟用介质做实批次空白浸出/结构完整性测试。",
            "limit": "研究自身活化和溶液条件不同于项目工艺，不能替代实际样品挑战。",
            "evidence": "PRIMARY_EXPERIMENT",
        },
        {
            "id": "LIT08", "doi": "10.1039/C7CC03345A", "title": "功能化CD-MOF结构与CIF（2017）",
            "md": "08_γCD_MOF_功能化结构与CIF_2017.md", "pdf_prefix": None,
            "pdf_role": "NO_LOCAL_PDF; WEB_CAPTURE_MD_ONLY", "pages": None, "existing_doi": "10.1039/c7cc03345a",
            "claim": "本地只有网页MD摘录；本增量审计不从未核PDF的摘要/抓取文字提取结构或性能数值。",
            "use": "保留为待取原文的低置信度备选结构来源，不进入主候选排序或UPA结论。",
            "limit": "缺全文PDF/可验证Supporting Information；不采纳定量或结构主张。",
            "evidence": "WEB_CAPTURE_UNVERIFIED",
        },
        {
            "id": "LIT09", "doi": "10.1039/D1MH01663F", "title": "Fe-terephthalate相空间（Bara 2021）",
            "md": "09_FeMOF_晶相与结构鉴定_2021.md", "pdf_prefix": "Bara 等 - 2021 - Exploring and expanding",
            "pdf_role": "PRIMARY_RESEARCH_ARTICLE", "pages": 10, "existing_doi": "10.1039/d1mh01663f",
            "claim": "原文用于Fe-terephthalate结构/相空间背景；不是本项目三种载体或UPA装载研究。",
            "use": "只作为晶相鉴定方法背景，不提升Fe-MOF或其他候选优先级。",
            "limit": "材料化学与项目候选不同；不用于γ-CD-K/MOF-808孔隙或UPA装载量推断。",
            "evidence": "PRIMARY_STRUCTURE_STUDY",
        },
    ]

    db_path = ROOT / "01_科研文献" / "综合文献数据库.xlsx"
    existing = workbook_dois(db_path)
    fields = ["record_id", "doi", "title", "source_markdown", "source_markdown_sha256", "source_pdf", "source_pdf_role", "source_pdf_bytes", "source_pdf_sha256", "pdf_pages", "page_or_content_locator", "evidence_class", "claim_or_observation", "decision_use", "transfer_limit", "doi_in_existing_workbook", "independent_doi_counted"]
    out_csv = LITERATURE / "V9_增量文献证据.csv"
    with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for src in sources:
            md_path = MD_DIR / src["md"]
            pdf_path = match_file(PDF_DIR, src["pdf_prefix"], ".pdf") if src["pdf_prefix"] else None
            writer.writerow({
                "record_id": src["id"], "doi": src["doi"], "title": src["title"],
                "source_markdown": str(md_path.relative_to(ROOT)), "source_markdown_sha256": sha256(md_path),
                "source_pdf": str(pdf_path.relative_to(ROOT)) if pdf_path else "NONE_LOCAL",
                "source_pdf_role": src["pdf_role"], "source_pdf_bytes": pdf_path.stat().st_size if pdf_path else "",
                "source_pdf_sha256": sha256(pdf_path) if pdf_path else "", "pdf_pages": src["pages"] or "",
                "page_or_content_locator": src["claim"], "evidence_class": src["evidence"],
                "claim_or_observation": src["claim"], "decision_use": src["use"], "transfer_limit": src["limit"],
                "doi_in_existing_workbook": "YES" if src["doi"].lower() in existing else "NO",
                "independent_doi_counted": "YES" if not src["id"].endswith("-SI") else "NO",
            })

    unique_dois = sorted({s["doi"].lower() for s in sources})
    absent_dois = [doi for doi in unique_dois if doi not in existing]
    report = f"""# V9｜新增文献证据审计与材料决策

**范围：** 对本地9份网页Markdown、9份PDF/补充文件按DOI与真实文件内容做增量审计；不改写原MD/PDF或`综合文献数据库.xlsx`。来源逐项与页码、分类、哈希见同目录`V9_增量文献证据.csv`。

## 来源核对与去重

- 9个MD对应9个唯一DOI；逐页检查本地综合文献库后，本组DOI新增条目为 **{len(absent_dois)}** 个（未改写工作簿）。旧工作簿SHA-256：`{sha256(db_path)}`。
- 9份PDF中，8份为研究论文正文，1份（`ijch70030-sup-0001-suppdata-s1.pdf`）由封面确认是真正的Hsieh 2026 Supporting Information；它与主论文共用DOI，不计为另一篇论文。
- `10.1039/C7CC03345A`只有网页MD，没有本地论文PDF；其结构/性能定量主张不纳入本轮证据。
- Yang本地PDF是论文正文；本地ZIP含27个周期CIF，但不含论文引用的Table S1，不能借用未见到的补充表替各模型填端基细节。

## 对候选与实验设计的增量结论

### γ-CD-K

2020原文明确区分“γ-CD组成的α相”与环糊精分子类型，并记载α相经DCM/甲苯浸泡可形成ε/ε·tol等不同单晶相；其中SQUEEZE和甲苯无序态不能当成已活化的空孔模型。CCDC 1967053的晶胞轴置换与论文ε·tol晶胞度量接近，occupancy-weighted整胞C计数为206，和4个γ-CD（C192）+2个甲苯（C14）的模型计数相符，支持“可能为ε·tol”这一结构解释；但本地CIF没有refcode/常用名，用户此前看到的CCDC页面`ZUGDAJ`与“α-cyclodextrin”描述仍未解决，故继续标`METADATA_CONFLICT_PENDING`。论文晶相符号α不能作为α-CD分子身份的证据，也不能据此把该结构归为原始α相。

2024 γ-CD-K研究加载的是carmofur、5-FU、salicylic acid等其他药物，展示加载过程/溶剂可伴随相变化；它提供“同批处理前后PXRD和直接母体分析”的方法依据，不提供UPA载量、安全性或本项目制剂适用性的证据。Liu 2016与Xu 2017的captopril/其他药物吸附和HPLC流程只用于形成可证伪方法，不外推UPA的装载能力。

### MOF-808

Yang 2021的18个pristine与9个sulfated周期CIF是**计算模型集合**。本轮仅对文献中端基定义清楚、模型I能由周期坐标和节点筛查支持的模型做模型级Zeo++与UPA几何；仍待专家复核且未匹配任何项目批次。其余模型逐项保留端基/批次待审状态。

Hsieh 2026不同缓冲/电解质与Bůžek 2024 pH挑战研究共同支持：对拟用液体介质先做真实材料空白稳定性、PXRD及Zr/BTC浸出。两篇的浓度、暴露、洗涤和材料批次各不相同，不能直接代替胃肠模拟液或项目批次实验。

### 其他来源

Fe-terephthalate文献用于结构/相空间方法背景，不据此增加Fe材料排名。功能化CD-MOF的本地资料只有网页MD，维持低置信度候选，不引用未核原文的性能值。

## 实验和材料排序影响

1. 不改变V8竞争假设或首轮组别逻辑；增加真实批次相身份和端基门。
2. γ-CD-K进实验前须由批次PXRD区分原始α相与δ/ε/ε·tol等转化相，记录含水、残余溶剂和活化。甲苯/DCM客体需单独核对，不把单晶结构的去客体假设当成安全口服材料。
3. MOF-808须登记Zr6节点端基/调制剂与活化，做实际介质空白PXRD、BET（如有）与Zr/BTC浸出；PBS/含磷酸盐介质优先作为风险挑战而非默认载药介质。
4. 仍先验证UPA CoA/化学形式、母体专属性分析、无材料全流程回收和质量平衡；其它药物的装载率不能填作UPA数据。
5. SBA-15仍是非MOF对照，孔结构由项目批次吸附测试给出；简单UPA/藻酸盐组仅在Stage 2比较。

## DOI登记

增量唯一DOI：{len(unique_dois)}。其中工作簿已存在：{len(unique_dois)-len(absent_dois)}；本组未命中旧库：{len(absent_dois)}。Hsieh SI不重复计数。

"""
    (LITERATURE / "V9_新增文献证据审计与材料决策.md").write_text(report, encoding="utf-8")


def write_gamma_identity_report() -> None:
    root = ROOT / "04_MOF_MCOF" / "结构文件"
    src = root / "V9_来源审计" / "CCDC"
    ring_counts = {
        accession: json.loads((src / f"{accession}_sugar_ring_audit.json").read_text(encoding="utf-8"))["recognized_glucopyranose_like_six_member_cycles_in_asymmetric_unit"]
        for accession in ("1967053", "1967054", "1967055")
    }
    records = [
        ("1967053.cif", "mof23ktol", "C103 H160 K3 O114; I 2 2 2; 150(1) K", "15 partial-occupancy sites (0.25–1.00); occupancy-weighted cell C206/H342/K6/O228; 6 expanded K sites each have 8 O neighbors <3 Å", "toluene explicitly modeled with alternate orientations plus other unresolved partial solvent sites; PLATON SQUEEZE section", "METADATA_CONFLICT_PENDING"),
        ("1967054.cif", "232", "C24 H41 K0.75 O25 + unassigned solvent; Z=8; I 2 2 2; 170(2) K", "ordered listed sites; four expanded K sites CN4 and two CN8 under <3 Å screen", "PLATON SQUEEZE; guest composition unknown", "AUTO_TECHNICAL_PASS_CHEMISTRY_PENDING"),
        ("1967055.cif", "23ke", "C24 H29 K O23 + unassigned solvent; Z=8; I 4; 170(2) K", "ordered listed sites; all 8 expanded K sites CN6 under <3 Å screen", "PLATON SQUEEZE; guest composition unknown", "AUTO_TECHNICAL_PASS_CHEMISTRY_PENDING"),
    ]
    text = """# V9｜γ-CD-K晶相与糖环身份交叉核验

## 结论

论文中“α相”是γ-环糊精-K框架的**晶体相标签**，并不等于α-环糊精分子。三份新CCDC原件都属于Krūkle-Bērziņa等2020年γ-CD-K溶剂转化晶相研究范围，但三份都不能直接代表初始α相，也不能作为已活化/无客体模型。CCDC 1967053同时保留`METADATA_CONFLICT_PENDING`：本地CIF没有refcode或common name；用户此前见到的CCDC网页`ZUGDAJ`及“α-cyclodextrin”描述，与该CIF和论文相映射存在来源冲突。

## 逐结构审计

| CCDC | 选择的数据块 | CIF原报组成/相信息 | 位点/节点筛查 | 全占位C₅O六元环/ASU | 客体与孔计算门 |
|---|---|---|---|---:|---|
"""
    for name, block, formula, site, guest, status in records:
        ring_count = ring_counts[name[:-4]]
        text += f"| {name[:-4]} | `{block}` | {formula} | {site} | {ring_count} | {guest}; `{status}`，不作定量孔计算。 |\n"
    text += """
### CCDC 1967053与α-cyclodextrin标签

- 本地数据块`mof23ktol`报告经验式`C103 H160 K3 O114`，整胞占位加权组成`C206 H342 K6 O228`；空间群I222，晶胞`15.8765 × 28.1409 × 20.1735 Å`，150(1) K。CIF引用DOI为`10.5517/ccdc.csd.cc240wbd`；关联研究DOI为`10.3390/cryst10010037`。本地文件未给出数据库refcode/常用名称。
- 论文ε·tol表列晶胞轴顺序`15.8765 × 20.1735 × 28.1409 Å`，只是b/c互换，体积相同；论文称ε·tol由γ-CD二聚构筑并含甲苯的50:50取向。CIF C计数可由4个γ-CD的C192加2个甲苯的C14解释，且明示末端“T”位点/甲苯取向；这是强的候选相匹配证据，但不是CCDC accession—refcode映射的权威确认。
- 2020文章Table 1将文章相标签与三份CCDC条目主要按晶胞度量对应：1967054的度量接近ε相，1967053接近ε·tol，1967055接近δ相。该映射来自晶胞/化学内容交叉比对；论文未在该表逐条给出 accession-refcode 的完整证据链。
- “α相”在该文献是γ-CD-K晶体相名称。α-CD与γ-CD分别含6与8个葡萄糖单元。按三份CIF的`_geom_bond`表对全占位C/O共价图检查：1967053非对称单元检出3个完整C5O六元环，因部分占位被排除；1967054与1967055各检出4个。后两者的整胞C192与4个γ-CD（4×C48）相符，循环计数及配方均支持γ-CD构件；但环计数算法不靠局部六元环单独指定整条大环拓扑或CCDC数据库refcode。1967053的占位加权C206与4个γ-CD的C192加2个甲苯的C14相符，仍不能解决网页`ZUGDAJ`/“α-cyclodextrin”条目冲突。此处保留糖环身份/宏环拓扑与refcode人工核验，不把CCDC网页标签静默覆盖。

## 其余两条CCDC条目

1967054与1967055的坐标位点是有序的，但都含PLATON SQUEEZE段，客体溶剂的种类/数量无法从原子位点恢复；不得将未知客体默认为空、删除原子或以假设干质量归一ASA/AV。两者作为已沉积单晶模型可供晶体学对照，不进入本轮严格定量孔隙计算。

1967053有15个部分占位位点、无明确disorder group且含部分溶剂/甲苯取向；一份“对称展开坐标”不是唯一有序框架。不得用某个任选occupancy阈值删除位点来生成伪激活结构。全部三份CIF均保留原字节；自动审计JSON位于`V9_来源审计/CCDC/`，当前状态是结构诊断而非化学人工签核。

## 与实验批次的关系和解除事项

三份晶体来自论文的溶剂处理/单晶分析；论文方法写明起始γ-CD-K α相经二氯甲烷/甲苯浸泡后获得不同转化相。它们不证明项目候选批次经历相同处理，也不等同于原始α相或干燥活化样。实验前须取得实际批次PXRD、含水/残溶与活化日志；对1967053需向CCDC/作者核实ZUGDAJ/α-cyclodextrin网页条目对应信息，并由结构化学研究者确认环糊精共价环单元数和溶剂位点归属。完成前，γ-CD-K的批次匹配及UPA几何路径均为`PENDING`。

## 来源与可复核文件

- 原件登记：`V9_四个新原件来源与SHA256登记.csv`。
- Yang模型登记：`V9_Yang2021_MOF808周期模型清单.csv`。
- 三份机器结构审计：`V9_来源审计/CCDC/1967053_audit.json`、`1967054_audit.json`、`1967055_audit.json`；糖环键图边审计：同目录下三个`*_sugar_ring_audit.json`。
- 原文：`01_科研文献/新增候选材料证据/SI/crystals-10-00037-v2.pdf`，SHA-256 `77243cfd5ef679f1cc7b07a3ebe5dfc2f1ae2f7966fc45ccc310174859c27096`，重点Table 1 p.3、制备p.4、SQUEEZE/ε·tol描述p.11。

"""
    out = root / "V9_γCDK晶相与糖环身份交叉核验报告.md"
    out.write_text(text, encoding="utf-8")


def write_upa_geometry_report() -> None:
    path = ROOT / "05_载药计算" / "V9_ModelI_UPA_geometry_run01" / "upa_v9_geometry_summary.json"
    summary = json.loads(path.read_text(encoding="utf-8"))
    states = summary["states"]
    labels = [("neutral_free_base", "中性游离碱"), ("protonated_N9", "N9候选单质子化态"), ("protonated_N17", "N17候选单质子化态")]
    text = f"""# V9｜UPA在γ-CD-K和MOF-808的几何可达性报告

## 化学身份与计算边界

中性UPA以PubChem CID 58557659异构SMILES为准：`CC[C@@H]1CN(C(=O)NCC(F)(F)F)C[C@@H]1c1cnc2cnc3[nH]ccc3n12`，式`C17H19F3N6O`、InChIKey `WYQFJHHDOKWSHR-MNOVXSKESA-N`。PubChem名称立体编号为(3S,4R)；RDKit在当前canonical原子编号中报告0-based atom 2为S、atom 6为R，两者是不同编号体系的同一立体结构。该异构结构和立体化学核对以[PubChem CID 58557659](https://pubchem.ncbi.nlm.nih.gov/compound/58557659)及项目RDKit记录为依据。

游离碱/半水合物只影响称量换算。本几何模型不额外加入“半个水分子”。N9/N17分别是两个候选单质子化微观态；未跨微观态比较孤立分子的MMFF真空总能量。

状态：`{summary['status']}`。科学范围为周期性MOF-808 Model I的静态刚性框架几何；Model I是来源于Yang 2021的理论周期坐标，不是项目实批次。γ-CD-K的三个CCDC条目因占位/未知SQUEEZE客体/来源身份冲突未通过UPA宿主几何门，所以本轮不对其摆放或路径作数值报告。

## 可复现设置

- 宿主源：Yang 2021模型I，数据块`mof808`，周期三斜胞`25.001, 25.000, 24.997 Å; 59.70°, 59.72°, 59.77°`，312个宿主位点；输入CIF SHA-256 `{summary['host_cif_sha256']}`。
- 原子半径（Å）：宿主H 1.09、C 1.70、O 1.52、Zr 2.00；客体H 1.09、C 1.70、N 1.55、O 1.52、F 1.47。UPA SDF SHA-256 `{summary['guest_sdf_sha256']}`。
- 既有SDF每微观态保留5个构象；每态200个固定随机种子`{summary['random_seed']}`的均匀平移/随机旋转试放。周期三斜距离用Gemmi晶胞转换和27邻胞图像壳处理。仅报告无硬球碰撞姿态的采样计数，不将其称为概率。
- 碰撞半径总和缩放0.90/1.00/1.10作敏感性；路径用8×8×8周期网格，中心间连边按固定最佳采样取向插值，最大平移步长0.5 Å。路径中不旋转UPA；网格不做更细分收敛外推。

## 结果

| UPA状态 | 无碰撞姿态（半径缩放0.90 / 1.00 / 1.10；每态200次） | 周期路径状态（缩放1.00） | 可达网格点/最大周期连通分量 | 端点最小像距 |
|---|---:|---|---:|---:|
"""
    for key, label in labels:
        s = states[key]
        counts = s["no_clash_counts"]
        p = s["path_test_at_scale_1p00"]
        text += f"| {label} | {counts['vdw_scale_0.90']} / {counts['vdw_scale_1.00']} / {counts['vdw_scale_1.10']} | `{p['status']}` | {p['accessible_grid_centers']} / {p['largest_periodic_component_centers']} | {p['path_endpoint_separation_A_minimum_image']:.4f} Å |\n"
    text += """

这些是**有限随机采样的静态硬球无碰撞命中数**和固定取向的周期内几何路径。状态均能找到模型内的周期路径；不能据此说明从真实晶体外表面进入，因为没有有限晶面或孔口边界模型，也未考虑构象柔性、溶剂、宿主柔性、电荷、宿主-客体能量或跨向旋转。

## 输出与解释

`V9_ModelI_UPA_geometry_run01/`保留：运行JSON、每态200条采样CSV、每态best pose SDF、输入拷贝/审计。SDF记录是示例无碰撞构型，不是结合构象。`GEOMETRIC_PATH_IN_MODEL`不等于分子动力学扩散、吸附自由能、装载概率、释放速率或载药实测。未运行γ-CD-K路径，不以Model I结果替代；未建立候选批次对应关系，结论只可标`UPA_GEOMETRY_ONLY`。

后续要做有效的科学复核，应由MOF结构研究者确认Model I末端水/节点化学并用更高分辨率网格/显式取向自由度验证瓶颈；若实际样品与模型不匹配，需用实际批次PXRD和活化模型重新建立宿主。UPA实测载药、回收、稳定性与动物/疗效状态继续未测/NO-GO。

"""
    (ROOT / "05_载药计算" / "V9_UPA在γCDK和MOF808的几何可达性报告.md").write_text(text, encoding="utf-8")


def write_experiment_and_go_reports() -> None:
    experiment = """# V9｜基于实际相与端基的实验方案修订

**状态：** `DESIGN_ONLY`。承接V8第一批UPA预注册；V8原件保留不改。本轮无UPA、载体、PXRD、色谱、浸出或释放实验数据。

## V9新增的前置身份门

### γ-CD-K

1. **实际批次先定相。** 对同一批次记录来源、制备、干基含水、残留溶剂和活化；装载前/空白介质处理后采PXRD并与参考图/实测材料信息匹配。单晶数据中的α是γ-CD-K晶相标签；CCDC 1967053/54/55分别是不同的溶剂转化/溶剂化候选相，不代表原始α相或本项目样品。
2. **客体与残溶分别测。** 若实际制备涉及甲苯或DCM，核实残溶及适用的口服材料要求；不得从ε·tol单晶结构直接删去客体后宣称得到可用的空框架。未知SQUEEZE客体不能按0计。
3. **身份仍有冲突时先暂停该结构解释。** CCDC 1967053的refcode/网页名称和γ-CD环大小未完成权威核实前，不将其作为γ-CD-K原始α相孔道模型；可保留作晶相来源对照，不进入宿主载药几何排名。

### MOF-808

1. 记录制备调节剂、Zr6节点末端的甲酸/羟基/水构成、活化与吸附批次；周期DFT Model I只用于模型层级模拟，不作为实验单晶或真实批次身份。
2. 在拟用装载介质、关键水相/离子强度和含磷酸盐风险介质中先处理空白实际批次；测前后PXRD、质量/含水，条件允许时测N₂吸附；定量液相Zr和BTC/其他连接体。Hsieh 2026与Bůžek 2024给出条件性风险依据，不替代本批次挑战。
3. 若框架解体、浸出或相变超出分析负责人预先冻结的接受范围，停止UPA装载比较并返回介质筛选。

### SBA-15与UPA原料

SBA-15是非MOF对照，按真实批次测干基、孔容/孔径分布与Si浸出，不使用单晶CIF或Zeo++输出代替表征。所有体系均先获得UPA API CoA、批号、游离碱/半水合物形式与assay；按游离碱当量计划投料。

## 维持V8的最小可证伪顺序

**Stage 0**：分析负责人验证UPA母体专属性、降解区分、基质加标、器皿/滤膜、储液稳定、LOQ与固体提取回收；做无材料全流程回收。材料负责人对空白批次相稳定性和浸出签核。任一门未过，不做跨材料装载率排名。

**Stage 1**：保留V8共同工艺可行性约束、无材料UPA、空白材料、干态物理混合和处理装载组。继续三独立工艺区组；分开收集t0 feed、上清、三次洗液、沉淀、滤膜/器皿冲洗和固体直接穷尽提取。按完整UPA母体做全质量平衡；上清减少或直接固体信号只可记作操作性固相保留，标`PORE_INCLUSION_NOT_PROVEN`。

**后续Stage 2/3**：只有Stage 0/1达到预冻结分析、质量平衡、重复性与空白材料稳定门后，才比较UPA/alginate无MOF与三组分配方，再启动GI释放。真实材料和真实培养基的数据独立归档；不得由模型几何推导溶出、细胞或体内表现。

## 本轮改动到预注册表的内容

- 材料批次栏增加`phase_id/PXRD_match`、干基含水、残溶/客体、活化日志、MOF-808节点端基或SBA-15孔结构来源。
- 空白稳定性组在装载前覆盖拟用介质；MOF-808记录Zr/BTC，γ-CD-K记录K/环糊精/溶剂化，SBA-15记录Si。ICP与UPA质量平衡分开。
- 若γ-CD-K实批次相与CIF不匹配，或MOF-808末端模型尚未匹配批次，则只做身份/稳定性准备，不把模型数值计入候选效能排名。
- 不设置没有方法学依据的回收率阈值；分析/材料负责人须在采样前根据真实验证数据冻结阈值和停机范围。

## 保留的明确停止项

缺原料CoA、实际材料批次与相/端基身份、UPA无材料完整回收、空白介质相稳定、真实分析方法及原始文件哈希；质量不闭合或未知峰未处理；任何一项缺失都不得将未测值填0。细胞、动物PK、DSS/TNBS仍`NO-GO`。
"""
    (ROOT / "08_实验研究设计" / "V9_基于实际相与端基的实验方案修订.md").write_text(experiment, encoding="utf-8")

    decision = """# V9｜候选结构证据升级与GO/NO-GO

## 当前阶段判断

| 体系/模型 | V9状态 | 依据 | 尚未通过的证据门 |
|---|---|---|---|
| γ-CD-K CCDC 1967053 | `EXPERIMENTAL_PHASE_MATCH_PENDING`; `NO_GO_FOR_PORE_METRICS` | CIF可读，晶胞/组成与论文ε·tol候选相相符；来源登记含原件与审计JSON | 部分占位、甲苯/未解析溶剂；CCDC refcode/“α-cyclodextrin”标签冲突；非本项目实批次；不做去客体假设 |
| γ-CD-K CCDC 1967054/55 | `EXPERIMENTAL_PHASE_MATCH_PENDING`; `NO_GO_FOR_PORE_METRICS` | 结构位点有序，分别像ε/δ相 | SQUEEZE未知客体导致质量/孔容归一不可靠；未匹配实批次 |
| Yang 2021 MOF-808 Model I | `STRUCTURE_MODEL_READY` / `MODEL_GEOMETRIC_POROSITY`; 专家审查与批次匹配待定 | 具来源的周期DFT CIF、312位点、完整占位；模型I来源支持的节点/端基；Zr–O邻接几何合理；Zeo++原始输出留档 | 理论模型而非单晶/项目批次；Model I节点端基与实际批次未核；`EXPERT_APPROVAL_PENDING`, `BATCH_MATCH_PENDING` |
| UPA@Model I几何 | `UPA_GEOMETRY_ONLY` | 三个微观态多姿态刚性无碰撞放置；各有`GEOMETRIC_PATH_IN_MODEL`周期内路径 | 有限晶面、孔口进入、旋转自由度、能量/溶剂/柔性未模拟；不等于扩散或装载 |
| 项目UPA装载/释放 | `UPA_LOADING_NOT_MEASURED` | 没有实验室原料、仪器数据或制剂记录 | Stage 0 CoA/分析验证、实批次身份与完整质量平衡均待做 |
| SBA-15 | `EXPERIMENTAL_BATCH_PENDING` | 仅作非MOF对照 | 无本地实批次孔结构、Si浸出和UPA数据 |
| UPA/alginate无MOF | `STAGE_2_NOT_STARTED` | 保留为后续简化对照 | Stage 0/1未通过 |

## GO/NO-GO门

| Gate | V9决策 |
|---|---|
| 真实来源文件/自动技术解析 | `GO`：4个新来源原件事件已独立建V9 ledger；ZIP预检、27个CIF成员清单和原件/衍生哈希可追踪；三份CCDC选取含原子坐标块而非首数据块。 |
| γ-CD-K候选孔隙模型 | `NO-GO`：1967053未解占位/客体/身份冲突，1967054/55含未知SQUEEZE溶剂。 |
| MOF-808周期理论模型 | `GO_MODEL_ONLY`：仅允许Yang Model I做来源明确、端基模型有论文支持的几何孔隙计算；不转化为实批次结论。 |
| UPA宿主内部几何 | `GO_MODEL_ONLY`：Model I静态pose与周期路径测试已完成；只表示刚性周期模型中找到几何构型/路由。 |
| 跨材料UPA载量排序 | `NO-GO`：没有任何项目UPA装载实测且模型与批次未匹配。 |
| 细胞/动物PK/DSS/TNBS | `NO-GO`：材料、方法、真实装载及安全门未通过。 |

## 排序结论

不更改V8的条件性对照顺序，不宣布新的TOP1。γ-CD-K有真实CCDC来源，但恰处于非目标溶剂转化相且有未解客体；MOF-808 Model I打通了一个理论模型孔隙与UPA几何流程，但尚无实际材料匹配。两者的证据类型不同，不能用模型计算完成程度替代药效/制剂性能。下一步需要结构研究者签核Model I端基并与批次PXRD/活化记录匹配，同时由实验室先做UPA CoA、分析验证和无材料完整回收/空白相稳定性。
"""
    (ROOT / "09_候选材料筛选" / "V9_候选结构证据升级与GO_NO_GO.md").write_text(decision, encoding="utf-8")


def main() -> None:
    write_literature_audit()
    write_gamma_identity_report()
    write_upa_geometry_report()
    write_experiment_and_go_reports()
    print("WROTE V9 literature, identity, geometry, experiment, and decision reports")


if __name__ == "__main__":
    main()
