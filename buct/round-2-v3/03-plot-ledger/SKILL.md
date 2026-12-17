---
name: plot-ledger
description: 从科研表或 SQL 结果制作可核对的图件和图注
---

# 科研数据可视化

## 按图层追溯数值

S=/skills/weekly-skill。先确认案例要求，再用下述方法。

axes.json 记录绘制后的刻度文字、轴范围、色值和各系列原始行号，可与 04-marks.json 逐项联查。按要求用 panel 给出面板编号。仅在响应值与误差下界均为正且任务要求时用 yscale=log。明确刻度变换与原始数值的区别，散点的抖动限于显示坐标。显著性只引用匹配分组与校正方法的统计结果。

先打开 /input/case.json、task.md、实际数据和附件，找出 output_contract、原始 case_id、版本、路径、格式、输入限制及每个必交字段的类型。核查 environment/resources.yaml。以本案为准，示例只示范接口。S=/skills/weekly-skill，工作目录 /app/work。预算内尽早落盘，优先完成主成品。下列脚本由本包提供，按需复制到工作目录适配，保留实际执行版本。

先列每张图要回答的问题和对应数据粒度。连续关系用散点，分布用箱线或小提琴叠加原点，按时间排序后才能连线，分组估计给明确区间。若题面指定图型和面板，以题面为准。在脚本中扩展必要图型，禁止用教学图替代。对密集点报告遮挡或采用透明度/分箱；色和形状双重编码。柱长从零起，对数刻度注明底数及非正值处理，热图注明色标界限、单位及缺测色。

用 04-marks.json 回查绘图对象中的坐标和行号，另从原表抽查极值、每个系列、缺测后样本量与汇总值。均值±SD 不等于置信区间。显著性须有真实检验及校正依据。检查实际导出的像素、物理尺寸、字体、刻度、图例、面板号和灰度辨认度。交付可运行绘图代码、原始到绘图数据映射、图件与独立可读图注，写清样本、单位、误差、统计口径及可解释范围。

1. 确认研究问题、分析单位、分组顺序、变量含义、单位和筛选边界。检查全表行数、列名与类型、主键、缺失码、异常范围、重复模式。只有确认为误录且有依据时才删除，数值相同可能是不同样本。按任务保留或另做敏感性分析，报告每一步分母。不得用库内置副本替换指定数据。
2. 有 SQLite 时先只读检查 sqlite_master 和 PRAGMA table_info，按原要求执行 SQL，写明表、列、连接键、过滤、稳定排序、聚合单位及 NULL 处理。核对连接前后基数和不匹配行。CSV 与库分别核对计数、键和同口径聚合，有冲突回到指定版本。记录失败的查询和原因。不要把行号充当受试者标识。
3. 对照 examples/plan.json 创建实际配置。执行 python "$S/analysis.py" 输入文件 计划.json 新输出目录。CSV 支持 encoding、sep；数据库另加 sql 与 params，使用只读 SELECT，显式 ORDER BY。x、y 指数值列，group 是可选组别，order 用实际组名。missing 是明确的缺失码数组。工具逐行标记需要字段缺测或无法转为有限数的记录，采用这些字段的完整案例；默认保留重复。drop_duplicates 仅在授权时启用，可配 dedup_keys。若各分析分母不同，拆分运行。复杂清洗及统计需在工作副本补做。
4. 输出 snapshot.csv、decisions.csv、analysis.csv、分段 JSON、report.md 和复跑代码。核实日志中的分母及剔除明细。图表可选 scatter、distribution、mean_sd 或 mean_ci，指定 xlabel、ylabel、font、inches、dpi、formats。脚本给出计算依据，最终解释、图注、任务要求的额外分析和 result.json 由你根据真实结果写。

## 操作与核验重点

按问题选择 plot。要看组内分布可用 distribution，箱须延至 1.5 IQR 范围内最远的实际观测，散点完整显示，seed 只控制横向抖动。mean_ci 画组均值与双侧 t 区间，level 默认 0.95。分组图若不使用 x 应从计划删除，避免额外排除缺测。检查 04-marks.json 的行号及点位、caption.txt 的统计定义和 export.json 的实测像素、DPI、摘要。用实际语言补图注。

配置中的 bounds 可按列给出物理界限 [下限,上限]，默认只标记，工单允许排除时再启用 exclude_bounds。inference.py 与 analysis.py 放同目录。根据结果检查 decisions.csv、03-results.json 和报告中的 n、单位、解释。

## 交付核对

将真实成品和复现所需的代码、配置、来源与检查结果交到 /app/output，路径按案例要求。用 Python 读取原始案例与实际输出，写 /app/output/result.json，逐一填入原 case_id、全部 output_contract 字段，使用规定类型、状态、相对路径。写明主结果、来源定位、变更、未决项与限制。再用 json.load 读回，逐项核验字段和文件存在、可打开、与描述相符。材料不足、无法判断、运行失败分开记录，无法完成的检查不得报通过。

## 最小调用示例

Python 3.10+，pip install pandas numpy scipy matplotlib。安装说明供复用，平台优先用已有环境。进入包根目录后运行 python analysis.py examples/source.csv examples/plan.json 新目录 。输入为 examples 下的合成材料。示意结果如下。
两组共 6 个点，图注注明样本量与箱须含义，记录物理输出尺寸及坐标轴和来源。
