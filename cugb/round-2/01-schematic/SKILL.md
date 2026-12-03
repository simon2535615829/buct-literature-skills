---
name: schematic
description: 将有出处的实体、层级、方向和图例画成可编辑科研示意图，并能定点修改原图。
---

# 科研示意图生成与编辑

**先取原文分组证据。** 有实验组表和正文转录时，在第一轮读完题面和列名后，先运行 `python /skills/weekly-skill/scripts/group_sources.py /input/实际表名.csv /input/实际正文.txt`（如需换列，加 `--key 列名`）。查看返回的原文行，优先选方法中给出的操作定义，再和目标表的表注交叉核对。缩写相似、同一行出现多组时逐个检查修饰语归属。不要从字母展开组名。用 PDF 作来源时直接查看相应页。

同语种图把每组**能区分处理的原文短语**直接填入下面计划的 groups，并加 `"paper": "实际正文.txt"`。design.py 会在含组名的原文行核对短语，逐组生成图，不允许自拟展开替代来源。长句可截取一个完整短语，例如剂量与施用方式；共享处理名时须保留互相区分的限定词。跨语种图将原文短语与译文逐项核对。自定义布局也执行相同的原文、组义与实际渲染复核。

有实验分组表、任务要求画处理→测量→比较时，先对照论文的处理定义逐行填写“表内原组名 → 实际处理条件”。从原文确认对照组，尤其注意组合处理和缩写；论文中的组数决定图上行数。让读者直接看图就能区分每一组。

这一类新图优先用随包的 `python /skills/weekly-skill/scripts/design.py 输入表.csv /app/work/plan.json /app/output/design.svg` 完成排版和实际导出。计划 JSON 填入 `title`、`groups`（原组名到原文处理含义的字典）、`reference`（真实组名）、`measurement`（样本和测量方法）、`comparison`（说明同一指标如何比较及证据支持的结果）、`source`（论文方法、表或图的具体位置）。默认读 group、metric、unit、published_mean 列；其他列名可用 key、metric_column、unit_column、value_column 指定。按题目语言写内容，各组用原文，不按 CSV 行号猜含义。

脚本逐组生成可编辑对象，按内容计算高度，再从导出的 PDF 中核对每个面板正文的位置，并检查 PNG 对应区域确有文字墨迹。最终仍要看整图，按 case.json 原字段交付 result.json。自定义图形也要在最终渲染上逐个面板确认正文，尤其是底部的测量与比较；只看到面板标题时先修正再交付。

## 接手案例

读取 `/input/case.json`、实际的 `task.md` 和其中引用的全部相关附件。确认任务是新建、定点修改还是适配，列出指定成品、固定约束和 `output_contract` 的原字段。检查 `environment/resources.yaml` 中可用工具。文件名或领域标签只用于找文件。论文从原 PDF 的页、图表、图注或正文定位，有扫描页就实际渲染并识读。工作文件放 `/app/work`。先做出一版有来源的主成品，再在预算内修正。

## 本题的工作方法

先分清图中元素是对象、过程、容器还是观测量。给有科学含义的对象和关系分配稳定 ID。把原材料中的关系动词连同方向和定位写入工作表，再布局。包含用边界，先后用有向线，并列用对齐；若作者只报告相关，不提升成因果。对来源中出现的量和单位逐项核对。图例的编码与面板中的实际符号共用定义。

新图可用 canvas.py 的 panel、node、edge 组合，必要时用原生 SVG 的 path、clipPath、text 增补结构。已有图先用 figure.py inspect 找真实元素，做最小范围编辑；移动节点时同步移动连线锚点，保留未涉及的层、文字、坐标及图例。验收时选一条长路径，从图面逆查两端与关系的出处，并检视缩小后的文字。

## 成品和复核

交付分层可编辑 SVG，以及实际导出的 PDF、PNG 或任务指定格式。用稳定 ID 关联图面元素和来源。按案例的尺寸、配色、字体、分辨率与文件名要求导出。打开最终文件检查文字、遮挡、图例和科学关系，处理中文字体替代或导出差异。若修改了源图，记录原版本、被改对象、内容与依据。
以原案例的语言、路径及字段为准，在 `/app/output/result.json` 写出原 `case_id` 和全部 `output_contract` 字段，并链接真实输出文件、来源、状态、不确定性及修改记录。缺材料写出具体缺口；文件生成失败保留已完成的可编辑件，记录失败步骤。字段结构和状态枚举以实际输入为准，不把本地示例输出当作正式结果。

## 随包工具和最小调用

工具相对于本 SKILL.md 定位，例如 `S=/skills/weekly-skill`。平台通常已有所需工具，以实际环境确认。自编 Python 脚本随本包提供，可离线运行；依赖版本与安装方式见下。案例需要超出脚本支持范围时，应直接处理实际源文件，交付相同成品和证据。

- `python "$S/scripts/figure.py" inspect figure.svg` 列出真实元素。用 `edit 原稿.svg 修改.json 新稿.svg` 做有前值校验的定点编辑；修改清单示例为 `[{"id":"label","field":"#text","from":"旧字","to":"新字"}]`，文字在 tspan 时将 ID 放在实际 tspan。属性也可按名称修改。用 `export 新稿.svg /app/output` 生成 PDF、PNG。优先使用 rsvg-convert 或 Inkscape，回退可用 CairoSVG 2.x。Linux 可安装 librsvg2-bin。导出前把 SVG 本身保存到输出目录。
- `scripts/canvas.py` 使用标准库；示例展示可编辑面板、组件和边。可直接构造原生 SVG，或在原 SVG 上修改。
- `python "$S/scripts/evidence.py" 映射.json /input 成品.svg` 验证对象及来源文件。文本可核对 line、quote，CSV 可核对 record、column、raw；其他材料需按 locator 实际回看。这个脚本只核对记录中的项目，覆盖度和结论仍须逐项判断。
- **教学示例**：`python "$S/examples/demo.py" /app/work/example-1`。输入为随包的 source.txt，输出 figure.svg、figure.pdf、figure.png 和 source-map.json。这是接口演示。正式运行请读取当次任务并重新制作。
