---
name: analysis-chain
description: 串联科研表导入、清洗、统计、可视化与报告，定位失败步骤
---

# 多步骤数据分析 Agent

## 把五步流程交成可复用的目录

S=/skills/weekly-skill。先确认案例要求，再用下述方法。

workflow.json 将导入、筛选、估计、绘图和报告对应到各自文件，附版本和命令。在授权允许交付原数据且不含多余字段时设置 bundle_input=true，随结果保存 CSV 或 SQLite 快照、对照表及相对路径的 replay-plan.json。在交付目录执行 workflow.json 中 rerun 命令，换用新目录名。数据库可能含其他表，未获许可时保持默认关闭，另列输入要求。

先打开 /input/case.json、task.md、实际数据和附件，找出 output_contract、原始 case_id、版本、路径、格式、输入限制及每个必交字段的类型。核查 environment/resources.yaml。以本案为准，示例只示范接口。S=/skills/weekly-skill，工作目录 /app/work。预算内尽早落盘，优先完成主成品。下列脚本由本包提供，按需复制到工作目录适配，保留实际执行版本。

把请求拆成导入、清洗、分析、绘图、报告，先列每步输入、必要输出和验收条件。一次运行共用同一份 analysis.csv。分支需求另存带版本的计划，标明变更和依赖。01 记录源摘要与库结构，02 对账分母，03 保存分组和检验，04 读回图元，05 标记完成。若异常查看 failure.json，保留上次成功目录，核对源哈希和计划，修正出错步骤，在新目录重跑并比较前序结果，禁止拼接旧图和新表。

为 单因素异方差多组可以选择 welch_anova，其他 method 可选 describe、welch、anova 或 pearson，依设计检查独立性、分布、方差和单位；其他模型或指定 SQL、敏感性分析按真实任务增补。核对一个独立 SQL 或手算结果，再从统计 JSON 自动回填正文、表格、图例和图注。对照案例要求补充结论、局限、运行命令、版本、检查点、异常与人工决策。验收时同时读取图表、报告和结果 JSON，逐个核实 n、方向、区间、单位和取整。

1. 确认研究问题、分析单位、分组顺序、变量含义、单位和筛选边界。检查全表行数、列名与类型、主键、缺失码、异常范围、重复模式。只有确认为误录且有依据时才删除，数值相同可能是不同样本。按任务保留或另做敏感性分析，报告每一步分母。不得用库内置副本替换指定数据。
2. 有 SQLite 时先只读检查 sqlite_master 和 PRAGMA table_info，按原要求执行 SQL，写明表、列、连接键、过滤、稳定排序、聚合单位及 NULL 处理。核对连接前后基数和不匹配行。CSV 与库分别核对计数、键和同口径聚合，有冲突回到指定版本。记录失败的查询和原因。不要把行号充当受试者标识。
3. 对照 examples/plan.json 创建实际配置。执行 python "$S/analysis.py" 输入文件 计划.json 新输出目录。CSV 支持 encoding、sep；数据库另加 sql 与 params，使用只读 SELECT，显式 ORDER BY。x、y 指数值列，group 是可选组别，order 用实际组名。missing 是明确的缺失码数组。工具逐行标记需要字段缺测或无法转为有限数的记录，采用这些字段的完整案例；默认保留重复。drop_duplicates 仅在授权时启用，可配 dedup_keys。若各分析分母不同，拆分运行。复杂清洗及统计需在工作副本补做。
4. 输出 snapshot.csv、decisions.csv、analysis.csv、分段 JSON、report.md 和复跑代码。核实日志中的分母及剔除明细。图表可选 scatter、distribution、mean_sd 或 mean_ci，指定 xlabel、ylabel、font、inches、dpi、formats。脚本给出计算依据，最终解释、图注、任务要求的额外分析和 result.json 由你根据真实结果写。

## 操作与核验重点

需 CSV 和 SQLite 交叉验证时，在 SQL 计划中指定 mirror_csv（相对于计划）、compare_columns、numeric_columns 和 mirror_null。逐列匹配单位后再比较，保留重复次数，显式检查 NULL。不同则查看 mirror.json 和 failure.json，在未对齐前停止下游工作。示例先运行 python examples/database.py demo.sqlite，再运行 python analysis.py demo.sqlite examples/sql.json 新目录。检查 05-complete.json 的文件 SHA256。复跑时带上镜像表和 inference.py。

配置中的 bounds 可按列给出物理界限 [下限,上限]，默认只标记，工单允许排除时再启用 exclude_bounds。inference.py 与 analysis.py 放同目录。根据结果检查 decisions.csv、03-results.json 和报告中的 n、单位、解释。

## 交付核对

将真实成品和复现所需的代码、配置、来源与检查结果交到 /app/output，路径按案例要求。用 Python 读取原始案例与实际输出，写 /app/output/result.json，逐一填入原 case_id、全部 output_contract 字段，使用规定类型、状态、相对路径。写明主结果、来源定位、变更、未决项与限制。再用 json.load 读回，逐项核验字段和文件存在、可打开、与描述相符。材料不足、无法判断、运行失败分开记录，无法完成的检查不得报通过。

## 最小调用示例

Python 3.10+，pip install pandas numpy scipy matplotlib。安装说明供复用，平台优先用已有环境。进入包根目录后运行 python analysis.py examples/source.csv examples/plan.json 新目录 。输入为 examples 下的合成材料。示意结果如下。
7 条输入有 6 条进入估计。示例目录保留本地 CSV、重放配置、五个阶段的文件指引和结果摘要。
