---
name: pathway
description: 根据给定原始论文证据绘制或修订分区、节点与调控连线均可独立编辑的生物通路图。
---

# 生物机制图与通路图

## 两种成图入口

原题要求呈现多对相关系数时，直接调用这条单命令，无需先手绘网络或写计划。把表、轴名和研究解释换成原文：
```bash
python /skills/weekly-skill/scripts/matrix.py --table 'Table N' --rows 'Row A' 'Row B' --columns 'Column C' 'Column D' --title 'Study and trait pairs' --context 'Sampling scope and coefficient type' --interpretation 'One supported biological reading, with the observational limitation.' --locator 'Results or Discussion, exact table or paragraph'
```
这样每一格生成独立可编辑的数据对象，变量名与系数始终对应。自绘多对网络时，移动标签或线条后再次沿实际路径到达两端节点，与 source-map 核对；关系线上不单写系数。

相关矩阵按原格作图时也可用 `table_figure.py`，每对变量独占一行，保留行名 × 列名、带符号 r 和零线。多条关系共享端点时优先沿用这个布局。需要自绘网络时，每个有交叉风险的系数框直接写“两端变量名 + 带符号系数”，空间不足改成逐对分行。读者应能从图面确认系数的归属。source-map 的 relationships 每边记录 SVG 边 id、from、to、r 和出处。

自绘图写好 figure.svg 和 source-map.json 后，直接执行收尾命令，让脚本现场生成并打开 PDF、PNG，检查交叉线标签和遮挡，并写出完成状态：

```bash
python /skills/weekly-skill/scripts/finish.py
```

如果先前自行导出失败，保留已有 SVG 和来源，立即运行同一命令。它默认使用 rsvg-convert，也支持从指定的首选引擎失败后回退。错误报告中有图面问题时修改并重跑。以该命令成功退出和解码后的产物作为自绘图报告完成的依据。`table_figure.py` 内部也复读渲染好的 PDF 和 PNG。先读取原文与任务约束，再选择对应入口。

## 有论文原件时先定位证据

有表格的案例，先用一个独立工具回合执行下面的定位命令。看到返回的 TABLE SOURCE 后，用它给出的真实文件来画图。同一回合里提前编写的绘图代码还看不到定位结果。S1/S2 等附表常是独立 PDF 或等宽文本；正文中提到附表的段落、ANOVA 表和其他组的同名指标都不能代替附表单元格。

```bash
python /skills/weekly-skill/scripts/paper_evidence.py pathway
```

矩阵和有序测量直接使用下方 table_figure.py。三角相关表以原始行名与列名共同标识每个量；对角或半边留空时读对应的另一半。空白的首行没有分组含义。图面标题、数字、符号和图例均据原格生成。最大、最小、并列及正负由脚本从成品使用的值计算。notes 写统计检验和作者解读；同字母的比较写成独立句。图外的方向解释若有必要，给出逐字 quote 和准确原文定位，否则只保留有依据的非方向性解释。把数据的极值与作者所说的最适区间分开。

自绘时用 `python /skills/weekly-skill/scripts/check_layout.py /app/output/figure.svg` 检查实际渲染的标签被覆盖或互相叠压。读取报告，移开节点或标签，重新导出并在最终 PDF 对照原表、箭头端点、边界和图例。表格任务遇到自绘拥挤，优先用上述原格直接出图。

第二步读取 /app/work/source-table.json 的 file、原始行键及列头或版式行号。将它的 file 原样用于绘图计划（正文解读仍可引用 paper.xml）。若表号或列没有定位到，先检查附件及原页；命令失败时按错误提示换用正确原件。读取证据后还须生成并复核成品。

**从表格作图时，先圈定完整的取数范围。** 上一步会展开题目指定的原表，列出分组、每行和表头。按题目要求列全对象，尤其是被正文省略但出现在表中的对象。相同处理标签出现在不同组时，同时锁定组名；多层表头按“指标 / 子列 / 单位”定位。核读统计行、字母分组及脚注的适用范围。正文关键词和回归方程不能替代该行的系数。遇到“未报告”，先在完整表的行键、列键及附表中查证。

用原始文件取数，绘图直接读取生成的 JSON，不要手抄另一份数列。下面命令的行列名换成当前原表里的实际值：

```bash
T=/skills/weekly-skill/scripts/table_rows.py
python "$T" show /input/paper.xml --table 'Table 2'
python "$T" pick /input/paper.xml --table 'Table 2' --rows '行一' '行二' --columns '指标甲' '指标乙' --out /app/work/cells.json
```

分块表在 pick 里加 --section '组名'。补充 PDF/等宽文本先用 show 查看带原行号的完整布局，再用 --header-line 表头行号，重复列名用引号包住的 '#列序号'（从 1 开始），同时看上层表头和单位。返回每一格的文件、表、组、行、列和原值，保留正负号、误差及显著性标记。在 source-map 中将实际画出的数据对象对到这些位置。对照题目点名的各行和各列检查整张成品；可在同一 pick 命令加 --check 实际绘图单元格列表.json 复查漏项及错值。PDF 抽取错位或单元格有歧义时回看原页，再作科学解释。

多行实测趋势或有符号相关是图的主体时，优先让 table_figure.py 从这些原始单元格直接出图。读表只是取数。下一步写 /app/work/plan.json 并运行 `python /skills/weekly-skill/scripts/table_figure.py /app/work/plan.json`，它从原件复取数据，复制实际绘制的图条或折线与标记生成可见图例，并交付 SVG、PDF、PNG、source-map.json、result.json。最小计划如下，按原题换用真实名称及原文定位：

```json
{"mode":"correlations","title":"图题","context":"取样条件、设计与单位","sets":[{"file":"paper.xml","table":"Table 2","rows":["行一","行二"],"columns":["系数列"],"names":["两变量的关联"]}],"notes":[{"text":"图面上的条件、统计结论或有保留的生物解释","file":"paper.xml","locator":"原文段落或图表位置"}]}
```

图例由实际 SVG 图元生成。计划中 names 写系列或指标名，notes、context 写数据条件与科学解释。旧计划的 legend 自由文本会被忽略。自绘时同样从已绘制的 series handles 或 SVG 对象生成图例。若任务需要误差棒、特殊峰值标记或线型区分，先实际画出该对象，再从它生成图例项；逐项对照最终导出的图、零线和峰位。

有序处理水平用 mode=profile，按处理顺序提供 rows，每个分组单独一个 set。等宽表的 set 支持 section、header_line 和以 # 开头的列序号；names 为各列标明指标及单位。需要通路节点、区室或复杂机理时，保留这些取数坐标，自行绘制所需可编辑对象和证据。最后读实际 PDF 核对整幅图。

遇到任务指定的关联或剂量响应，把原文证据转换为图面可核的短句。负相关写「两个量 + 负相关」或有符号的 r 值，用无向关联线或下降趋势示意；不要读成直接抑制。中间峰值写清低→中上升、高水平回落，有数据则写出峰值位置、条件和单位。均值中段最高但统计检验未显著时注明描述性趋势。不要只标“相关”“二次”或把出处清单当作图面标注。

先完成处理、结果与作者解释的可编辑底图和来源清单。需要清晰趋势时，可在成品底部追加独立矢量趋势图并立即导出。例如在本次材料里确定两个变量、数值和定位后运行：

```bash
python /skills/weekly-skill/scripts/trend.py /app/work/base.svg /app/output/figure.svg --kind negative --x '第一个变量' --y '第二个变量' --detail '原文支持的方向、条件或带符号数值' --source 'Table 或 Fig 的准确位置'
```

中间峰值用 --kind peak，--detail 写实际峰位及前后变化；中文成品加 --zh。该工具输出 SVG、PDF、PNG，曲线是定性示意，图面标出两个量、结论与出处。在最终 PDF 上沿实际箭头读处理与结果，再看负号、峰形、两端、文本对比度及作者解释；检查旧图已有线条有无与新标注冲突。把每条关系的原文定位写入 source-map 并补齐 result.json。若图中已有清楚且正确的趋势，直接核读最终导出即可。

选择一条能写清「哪个处理相对哪个对照，何种实测响应发生什么变化」的结果，再读作者解释。把原句中的实体、处理顺序和方向标入图，图例区分实测与推测。 候选段落不足时可用 --query 指定材料中的指标名；若无可解析 XML，直接核读原文 PDF 或正文。仅编辑已有图而材料没有论文时，依据任务给出的对象和修改范围工作。

## 接手案例

读取 `/input/case.json`、实际的 `task.md` 和其中引用的全部相关附件。确认任务是新建、定点修改还是适配，列出指定成品、固定约束和 `output_contract` 的原字段。检查 `environment/resources.yaml` 中可用工具。文件名或领域标签只用于找文件。论文从原 PDF 的页、图表、图注或正文定位，有扫描页就实际渲染并识读。工作文件放 `/app/work`。先做出一版有来源的主成品，再在预算内修正。

## 本题的工作方法

读原始材料的结果、图注及条件。节点表区分物种、基因/蛋白、复合物与成员、不同区室和状态；同名实体先根据原文判别。边表保留起点、终点、作用类型、证据位置和证据强度。将直接观测、引用他人工作和作者假设分开表达。没有机制方向的观测按关联表达。布局先定区室边界，再放实体，转运跨界、分支与反馈各有路由。受调节的是某一步过程时，让连线指向过程，避免画成实体间的直接作用。

可用 canvas.py 画分区、箭头、平头和虚线；自定义结合或修饰符号时补充可见图例。已有图重新核对实际端点与图例。若把测量值附到节点，以实体标识和条件关联源表，缺测独立标示。逐边检查方向、符号和出处；图中把假说画成弱证据时，图例需说明线型。

## 成品和复核

交付分层可编辑 SVG，以及实际导出的 PDF、PNG 或任务指定格式。用稳定 ID 关联图面元素和来源。按案例的尺寸、配色、字体、分辨率与文件名要求导出。打开最终文件检查文字、遮挡、图例和科学关系，处理中文字体替代或导出差异。若修改了源图，记录原版本、被改对象、内容与依据。
以原案例的语言、路径及字段为准，在 `/app/output/result.json` 写出原 `case_id` 和全部 `output_contract` 字段，并链接真实输出文件、来源、状态、不确定性及修改记录。缺材料写出具体缺口；文件生成失败保留已完成的可编辑件，记录失败步骤。字段结构和状态枚举以实际输入为准，不把本地示例输出当作正式结果。

## 随包工具和最小调用

工具相对于本 SKILL.md 定位，例如 `S=/skills/weekly-skill`。平台通常已有所需工具，以实际环境确认。自编 Python 脚本随本包提供，可离线运行；依赖版本与安装方式见下。案例需要超出脚本支持范围时，应直接处理实际源文件，交付相同成品和证据。

- `python "$S/scripts/figure.py" inspect figure.svg` 列出真实元素。用 `edit 原稿.svg 修改.json 新稿.svg` 做有前值校验的定点编辑；修改清单示例为 `[{"id":"label","field":"#text","from":"旧字","to":"新字"}]`，文字在 tspan 时将 ID 放在实际 tspan。属性也可按名称修改。用 `export 新稿.svg /app/output` 生成 PDF、PNG。优先使用 rsvg-convert 或 Inkscape，回退可用 CairoSVG 2.x。Linux 可安装 librsvg2-bin。导出前把 SVG 本身保存到输出目录。
- `scripts/canvas.py` 使用标准库；示例展示可编辑面板、组件和边。可直接构造原生 SVG，或在原 SVG 上修改。
- `python "$S/scripts/evidence.py" 映射.json /input 成品.svg` 验证对象及来源文件。文本可核对 line、quote，CSV 可核对 record、column、raw；其他材料需按 locator 实际回看。这个脚本只核对记录中的项目，覆盖度和结论仍须逐项判断。
- **教学示例**：`python "$S/examples/demo.py" /app/work/example-3`。输入为随包的 source.txt，输出 figure.svg、figure.pdf、figure.png 和 source-map.json。这是接口演示。正式运行请读取当次任务并重新制作。
