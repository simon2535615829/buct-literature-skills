---
name: study-contrast
description: 按研究设计计算分组统计、效应和区间，说明推断边界
---

# 统计分析与结果解读

## 先确定估计对象和差值方向

S=/skills/weekly-skill。先确认案例要求，再用下述方法。

先写明实验单位、独立或配对、组别顺序、主要结局和区间水平。独立两组可用 method=welch，order 明确被减组在前。report.md 给出原单位均差、区间是否跨零、自由度、双侧 p 和以合并标准差计算的小样本校正 Hedges g。若方差差异大，以原单位差值为主。配对资料按主体键对齐后计算差值和配对区间，不得套用独立组公式。把统计方向、实际量级与研究限制译成要求的语言。

先打开 /input/case.json、task.md、实际数据和附件，找出 output_contract、原始 case_id、版本、路径、格式、输入限制及每个必交字段的类型。核查 environment/resources.yaml。以本案为准，示例只示范接口。S=/skills/weekly-skill，工作目录 /app/work。预算内尽早落盘，优先完成主成品。下列脚本由本包提供，按需复制到工作目录适配，保留实际执行版本。

把目标参数、零假设、备择方向、置信水平和比较族写清楚。先按组算有效 n、均值、样本 SD、中位数、四分位数和范围。独立、配对、重复测量由设计决定。查分布、极端点、残差、方差及相关结构。报告假设依据和不满足时的处理。

单因素异方差多组可以选择 welch_anova，其他 method 可选 describe、welch（两独立组按 order 第一减第二，Satterthwaite 自由度和差值区间）、anova（独立同方差单因素，给 η²）或 pearson（成对连续量，Fisher 区间），level 默认 0.95，内置检验采用双侧或 F 上尾。按题意补齐其他方法。例如配对先按 ID 对齐再对差值计算区间，偏态关系查 Spearman，异方差多组用 Welch ANOVA，回归核对截距、参考组、共线性与残差。多重比较列出原始与校正 p 及方法。重采样固定种子并以独立单位抽样。样本不足、常量和奇异拟合分别报告。精确保存未舍入统计量、df、p、带单位效应量及区间。再独立复算关键值。解释方向、量级、不确定性、实际意义和因果边界。

1. 确认研究问题、分析单位、分组顺序、变量含义、单位和筛选边界。检查全表行数、列名与类型、主键、缺失码、异常范围、重复模式。只有确认为误录且有依据时才删除，数值相同可能是不同样本。按任务保留或另做敏感性分析，报告每一步分母。不得用库内置副本替换指定数据。
2. 有 SQLite 时先只读检查 sqlite_master 和 PRAGMA table_info，按原要求执行 SQL，写明表、列、连接键、过滤、稳定排序、聚合单位及 NULL 处理。核对连接前后基数和不匹配行。CSV 与库分别核对计数、键和同口径聚合，有冲突回到指定版本。记录失败的查询和原因。不要把行号充当受试者标识。
3. 对照 examples/plan.json 创建实际配置。执行 python "$S/analysis.py" 输入文件 计划.json 新输出目录。CSV 支持 encoding、sep；数据库另加 sql 与 params，使用只读 SELECT，显式 ORDER BY。x、y 指数值列，group 是可选组别，order 用实际组名。missing 是明确的缺失码数组。工具逐行标记需要字段缺测或无法转为有限数的记录，采用这些字段的完整案例；默认保留重复。drop_duplicates 仅在授权时启用，可配 dedup_keys。若各分析分母不同，拆分运行。复杂清洗及统计需在工作副本补做。
4. 输出 snapshot.csv、decisions.csv、analysis.csv、分段 JSON、report.md 和复跑代码。核实日志中的分母及剔除明细。图表可选 scatter、distribution、mean_sd 或 mean_ci，指定 xlabel、ylabel、font、inches、dpi、formats。脚本给出计算依据，最终解释、图注、任务要求的额外分析和 result.json 由你根据真实结果写。

## 操作与核验重点

按方案显式选 method。对方差不等的多组独立样本可用 welch_anova，设 diagnostics=true 生成按组 t 区间、Shapiro 和以中位数为中心的方差齐性诊断。仅在设计允许且需要全对比较时启用 posthoc=true，inference.py 输出每对 Welch 差值、未校正区间、原始 p 及 Holm 校正 p。Pearson 可附带斜率及 t 区间。把诊断和异常值复查写进结论，独立性须据设计判断。

配置中的 bounds 可按列给出物理界限 [下限,上限]，默认只标记，工单允许排除时再启用 exclude_bounds。inference.py 与 analysis.py 放同目录。根据结果检查 decisions.csv、03-results.json 和报告中的 n、单位、解释。

## 交付核对

将真实成品和复现所需的代码、配置、来源与检查结果交到 /app/output，路径按案例要求。用 Python 读取原始案例与实际输出，写 /app/output/result.json，逐一填入原 case_id、全部 output_contract 字段，使用规定类型、状态、相对路径。写明主结果、来源定位、变更、未决项与限制。再用 json.load 读回，逐项核验字段和文件存在、可打开、与描述相符。材料不足、无法判断、运行失败分开记录，无法完成的检查不得报通过。

## 最小调用示例

Python 3.10+，pip install pandas numpy scipy matplotlib。安装说明供复用，平台优先用已有环境。进入包根目录后运行 python analysis.py examples/source.csv examples/plan.json 新目录 。输入为 examples 下的合成材料。示意结果如下。
独立两组均值为 2、6 N。按 A 减 B 报告 −4 N，列出双侧区间、检验及标准化效应量。
