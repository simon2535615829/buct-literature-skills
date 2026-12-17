---
name: template-adapt
description: 将既有演示稿迁移至目标模板的真实母版和布局，保留内容、可编辑对象与渲染记录。
---

# 学术 PPT 模板与格式适配

## 先选母版和槽位，再迁移内容

先读 /input/case.json 和实际 task.md，按 output_contract 确认文件与必填字段。S=/skills/weekly-skill。先完成主文件，再核对结果。只使用本案需要的工具。

运行 python "$S/scripts/slides.py" layouts 模板.pptx /app/work/slots.json。按 master、layout 和占位符 idx 核对名称、类型和英寸坐标。先给封面、主要结果、结论各选实际版式，按画幅比例和可用空间分配对象。坐标缺失时查看父母版。检查模板预置页是否应删除，避免把页码、日期、页脚槽当正文。保留可编辑表格与图表，重新打开后查页级主题和版式绑定。

任务指定布局名称时，先从模板读取真实名称与索引，再逐页匹配名称、占位符和用途。使用 adapt.py 的 pages 时，每页同时给出 layout、master 和 expected_layout（该布局的完整名称），脚本会在迁移前核对。交付前重开成品，逐页打印 slide.slide_layout.name 和 slide.slide_layout.slide_master 的部件路径，与指定模板相核，并从此文件渲染。

任务要求保持原稿并另记数据冲突时，先直接读取 starting PPTX 的原生表格。存在结构化转录时运行 `python "$S/scripts/table_diff.py" 起始稿.pptx 转录.csv 组键列 均值列`（S 为本 Skill 目录，列名按实际填写）；可用 --group-col / --value-col 选择幻灯片表格的列号，从 1 起。回到原论文指定表格核实每个差异。将原稿页码、表格行列、组别、原稿值、发表值、单位和文献位置写入单独的差异文件。在“保留”任务中，两处原始数值（表格与备注）都保留。未匹配的组名须人工对齐，不能据此判断一致。

## 操作与核验重点

检查最终每页是否真正指向目标版式、对应主题和占位符几何。相同画幅也支持用 boxes 按 shape_id 指定自由对象位置 [x,y,w,h]，单位英寸。逐页对比内容、备注、图表及内嵌表，检查是否还有版外对象、原主题直接覆盖或渲染字体替换。

在工作目录建计划（路径相对计划文件），运行 python /skills/weekly-skill/scripts/audit_slides.py 计划.json 成品.pptx 成品.pdf review.json 。依赖 Poppler 的 pdfinfo、pdftotext 及随包演示所列 Python 依赖。可先跑 examples/demo.py，参考它输出的 verification.json。每页的 visible 用必须出现在 PDF 的短句，notes_include 校验备注，evidence 为来源数组。若提供 template 则各页还需 layout 索引，master 默认为 0。若提供 starting 则按 original_page 或当前页序比对内容。输出逐页记录，非零退出时阅读 issues，区分需要返工的差异与文本层不可检索的内容。坐标预警不代表必然裁切，图稿或设计允许出血时以渲染为准。

## 本次任务的硬约束

先读实际指令。把受众、语言、时长、页数、各页用途、禁改范围、必用布局与必须保留的限定写成核对表。对照全文和附件，区分作者实测、引述和自己的说明。每页交付主张、证据定位、讲述重点、秒数和不确定性。检查时间合计，引用范围按本案要求覆盖。只在需要时使用下列专项工具。

## 接手案例

读取 `/input/case.json`、实际的 `task.md` 和其中引用的全部相关附件。确认任务是新建、定点修改还是适配，列出指定成品、固定约束和 `output_contract` 的原字段。检查 `environment/resources.yaml` 中可用工具。文件名或领域标签只用于找文件。论文从原 PDF 的页、图表、图注或正文定位，有扫描页就实际渲染并识读。工作文件放 `/app/work`。先做出一版有来源的主成品，再在预算内修正。

## 本题的工作方法

同时读取起始稿和目标模板，盘点两个文件的尺寸、母版、布局、占位符类型和 idx、页脚、字体和主题色。逐页判断标题、正文、图表、表格和多栏布局如何对应；为目标缺少的占位符选择有依据的替代。相同名称或编号不能代替检查实际布局。保留原稿整册的顺序、数据、图号、备注、超链接和原生对象。

adapt.py 可将目标母版、布局、主题及其依赖导入原稿副本，并使每个旧页的 slideLayout 关系真正指向选定目标。读取两套 inventory 再填写逐页映射。脚本保留本地样式覆盖、背景、页脚及自由对象，需要根据案例处理旧背景、直接指定的字体和填色、长标题、图表比例和字体替代。画幅改变时可指定自由对象新位置，或经核对再调整。布局占位符类型显著不同时检查富内容对象是否仍适配，逐页对照原稿和渲染，记录例外。

## 成品和复核

交付可继续编辑的 PPTX，从这份最终文件实际渲染 PDF 或逐页 PNG，保存页级主张、原材料位置、讲稿/备注及版本记录。检查实际页数、顺序、投影下字号和图表可读性；目标模板、字体或未支持对象带来的差异逐页说明。对已有稿，对照来源检查修改范围。
以原案例的语言、路径及字段为准，在 `/app/output/result.json` 写出原 `case_id` 和全部 `output_contract` 字段，并链接真实输出文件、来源、状态、不确定性及修改记录。缺材料写出具体缺口；文件生成失败保留已完成的可编辑件，记录失败步骤。字段结构和状态枚举以实际输入为准，不把本地示例输出当作正式结果。

## 随包工具和最小调用

工具相对于本 SKILL.md 定位，例如 `S=/skills/weekly-skill`。平台通常已有所需工具，以实际环境确认。自编 Python 脚本随本包提供，可离线运行；依赖版本与安装方式见下。案例需要超出脚本支持范围时，应直接处理实际源文件，交付相同成品和证据。

- Python 3.10+，python-pptx 1.0.x、lxml、Pillow（`pip install python-pptx lxml Pillow`），导出使用 LibreOffice Impress；可用 Poppler 的 pdftoppm 将 PDF 逐页渲染。
- `python "$S/scripts/deck.py" inspect 文件.pptx` 给出所有母版、布局、占位符和页内对象。以源稿或模板为 base，在工作目录创建 JSON 计划，使用 `apply 计划.json 成品.pptx`；相对路径以计划所在目录为基准。append 选择 master/layout 并按 idx 写 slots、notes。可用 objects 添加原生 table、chart 或按比例放置 picture。edits 按 page、shape_id、精确前后文字替换；同一段落中可跨连续 run，替换继承首字格式，保留两侧文字格式。替换备注时设 surface 为 notes，无需 shape_id。详见示例或脚本。使用 `render 成品.pptx /app/output` 导出。
- `python "$S/scripts/adapt.py" 起始稿.pptx 模板.pptx 映射.json 成品.pptx`；pages 每页含 master、layout 和可选 slots（原 idx → 目标 idx）；画幅变化可用 boxes 按 shape_id 指定英寸坐标 [x,y,w,h]。
- `python "$S/scripts/evidence.py" 映射.json /input 成品.pptx` 验证对象及来源文件。文本可核对 line、quote，CSV 可核对 record、column、raw；其他材料需按 locator 实际回看。这个脚本只核对记录中的项目，覆盖度和结论仍须逐项判断。
- **教学示例**：`python "$S/examples/demo.py" /app/work/example-9`。输入为随包的 source.txt；示例在工作目录生成练习模板或起始稿，输出 talk.pptx、talk.pdf 和 source-map.json。这是接口演示。正式运行请读取当次任务并重新制作。

## 成品检查

运行 python /skills/weekly-skill/scripts/check.py 成品.pptx 页数 总秒数 逐页计划.json 成品.pdf 。计划为数组，每项有 title、seconds、source，可加 layout（精确名称）和 must（必现文字数组）。例 [{"title":"仪器偏差","seconds":30,"source":"source.txt L1","must":["mm"]}]。标题无占位符时用页面上唯一的标题原文。缺备注或标题时根据任务确认是否允许。有差异就查真实页并重新导出。此检查只读文字与结构，图表数值需查原生数据及来源。用 pdftoppm -scale-to 1200 -png 成品.pdf /app/work/page 查看所有页面，再修裁切、字号、公式和图表遮挡。交付前重读 result.json 和 output_contract。
