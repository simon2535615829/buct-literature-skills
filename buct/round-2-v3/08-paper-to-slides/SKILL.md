---
name: paper-to-slides
description: 将给定论文重组为适合指定听众和时长的可编辑学术演示稿，每页关联原论文证据。
---

# 论文转学术 PPT

## 先提取论文证据，再拟定每页主张

先读 /input/case.json 和实际 task.md，按 output_contract 确认文件与必填字段。S=/skills/weekly-skill。先完成主文件，再核对结果。只使用本案需要的工具。

运行 python "$S/scripts/slides.py" source 论文.pdf /app/work/source-index.json。脚本通过 Poppler 按 PDF 物理页与行提取原文、数字和图表候选。每页只选一个主张，注明页码、原文、图表号和必要条件。把题目、方法、结果、限制串成能口述的主线，不把检索到的相邻数字直接认作证据。表格跨行、扫描页或公式要回看渲染图。把引用转入每页备注和可核验的 evidence。

## 操作与核验重点

每条关键主张分开给 evidence，PDF 来源用实际页序 page 和原文短句 quote，图表列另附图号、组别与单位。append 可显式给 expected_layout 拦截模板错位。以结论、数字和限制反向核验论文和导出层，扫描页或公式提取失败须人工回图。

在工作目录建计划（路径相对计划文件），运行 python /skills/weekly-skill/scripts/audit_slides.py 计划.json 成品.pptx 成品.pdf review.json 。依赖 Poppler 的 pdfinfo、pdftotext 及随包演示所列 Python 依赖。可先跑 examples/demo.py，参考它输出的 verification.json。每页的 visible 用必须出现在 PDF 的短句，notes_include 校验备注，evidence 为来源数组。若提供 template 则各页还需 layout 索引，master 默认为 0。若提供 starting 则按 original_page 或当前页序比对内容。输出逐页记录，非零退出时阅读 issues，区分需要返工的差异与文本层不可检索的内容。坐标预警不代表必然裁切，图稿或设计允许出血时以渲染为准。

## 本次任务的硬约束

先读实际指令。把受众、语言、时长、页数、各页用途、禁改范围、必用布局与必须保留的限定写成核对表。对照全文和附件，区分作者实测、引述和自己的说明。每页交付主张、证据定位、讲述重点、秒数和不确定性。检查时间合计，引用范围按本案要求覆盖。只在需要时使用下列专项工具。

## 接手案例

读取 `/input/case.json`、实际的 `task.md` 和其中引用的全部相关附件。确认任务是新建、定点修改还是适配，列出指定成品、固定约束和 `output_contract` 的原字段。检查 `environment/resources.yaml` 中可用工具。文件名或领域标签只用于找文件。论文从原 PDF 的页、图表、图注或正文定位，有扫描页就实际渲染并识读。工作文件放 `/app/work`。先做出一版有来源的主成品，再在预算内修正。

## 本题的工作方法

完整浏览论文，分清作者结果、背景引用和示意性说明。先用一句话写出贡献，反向挑选足以支撑它的主结果、必要的方法和限制。按听众背景、指定时长与总页数选择主线；正文未讲完的证据可放备注，只有案例允许才增加备用页。每页写出主张、图表或数据定位、条件、讲解过渡，把作者的限定词留在结论旁边。

读取真实模板布局；图表优先使用提供的原始素材或有依据的可编辑重绘，图号、组别与单位保持对应。给需要讲解的页写演讲者备注，包含讲述顺序或必要补证。核对一条跨页论证：研究问题、比较条件、结果、结论能逐页衔接。回读实际备注、页序、图号并查看导出预览。

## 成品和复核

若图只在论文 PDF 中，先实际渲染目标页定位图注和面板，再用随包 `python "$S/scripts/crop_paper.py" paper.pdf 页码 left top right bottom fig.png` 提取原图。页码从 1 开始，四个坐标为当前可见页面上的 0–1 比例，均自左上角量起。保存返回的裁剪框和哈希，核对图号、比例尺和图例，用 deck.py 的 picture 对象按比例插入。依赖 Poppler 的 pdftoppm 和 Pillow。

交付可继续编辑的 PPTX，从这份最终文件实际渲染 PDF 或逐页 PNG，保存页级主张、原材料位置、讲稿/备注及版本记录。检查实际页数、顺序、投影下字号和图表可读性；目标模板、字体或未支持对象带来的差异逐页说明。对已有稿，对照来源检查修改范围。
以原案例的语言、路径及字段为准，在 `/app/output/result.json` 写出原 `case_id` 和全部 `output_contract` 字段，并链接真实输出文件、来源、状态、不确定性及修改记录。缺材料写出具体缺口；文件生成失败保留已完成的可编辑件，记录失败步骤。字段结构和状态枚举以实际输入为准，不把本地示例输出当作正式结果。

## 随包工具和最小调用

工具相对于本 SKILL.md 定位，例如 `S=/skills/weekly-skill`。平台通常已有所需工具，以实际环境确认。自编 Python 脚本随本包提供，可离线运行；依赖版本与安装方式见下。案例需要超出脚本支持范围时，应直接处理实际源文件，交付相同成品和证据。

- Python 3.10+，python-pptx 1.0.x、lxml、Pillow（`pip install python-pptx lxml Pillow`），导出使用 LibreOffice Impress；可用 Poppler 的 pdftoppm 将 PDF 逐页渲染。
- `python "$S/scripts/deck.py" inspect 文件.pptx` 给出所有母版、布局、占位符和页内对象。以源稿或模板为 base，在工作目录创建 JSON 计划，使用 `apply 计划.json 成品.pptx`；相对路径以计划所在目录为基准。append 选择 master/layout 并按 idx 写 slots、notes。可用 objects 添加原生 table、chart 或按比例放置 picture。edits 按 page、shape_id、精确前后文字替换；同一段落中可跨连续 run，替换继承首字格式，保留两侧文字格式。替换备注时设 surface 为 notes，无需 shape_id。详见示例或脚本。使用 `render 成品.pptx /app/output` 导出。

- `python "$S/scripts/evidence.py" 映射.json /input 成品.pptx` 验证对象及来源文件。文本可核对 line、quote，CSV 可核对 record、column、raw；其他材料需按 locator 实际回看。这个脚本只核对记录中的项目，覆盖度和结论仍须逐项判断。
- **教学示例**：`python "$S/examples/demo.py" /app/work/example-6`。输入为随包的 source.txt；示例在工作目录生成练习模板或起始稿，输出 talk.pptx、talk.pdf 和 source-map.json。这是接口演示。正式运行请读取当次任务并重新制作。

## 成品检查

运行 python /skills/weekly-skill/scripts/check.py 成品.pptx 页数 总秒数 逐页计划.json 成品.pdf 。计划为数组，每项有 title、seconds、source，可加 layout（精确名称）和 must（必现文字数组）。例 [{"title":"仪器偏差","seconds":30,"source":"source.txt L1","must":["mm"]}]。标题无占位符时用页面上唯一的标题原文。缺备注或标题时根据任务确认是否允许。有差异就查真实页并重新导出。此检查只读文字与结构，图表数值需查原生数据及来源。用 pdftoppm -scale-to 1200 -png 成品.pdf /app/work/page 查看所有页面，再修裁切、字号、公式和图表遮挡。交付前重读 result.json 和 output_contract。
