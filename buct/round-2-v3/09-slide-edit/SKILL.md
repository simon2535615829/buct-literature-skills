---
name: slide-edit
description: 按指令生成或修改学术 PPT 的具体页面和对象，保留原稿、页级差异、数据与演讲备注。
---

# 学术 PPT 生成与编辑

## 先定位原文，只改指令允许的对象

先读 /input/case.json 和实际 task.md，按 output_contract 确认文件与必填字段。S=/skills/weekly-skill。先完成主文件，再核对结果。只使用本案需要的工具。

有原稿时先运行 python "$S/scripts/slides.py" objects 原稿.pptx /app/work/objects.json。按页查看组合内文本、表格行列、原生系列和备注。用 deck.py apply 计划.json 成品.pptx 定点编辑。例 {"base":"原稿.pptx","protected_pages":[1],"edits":[{"page":2,"from":"旧句","to":"修订句"}]}。页码从 1 起。旧句在该页正文或表格中唯一时自动找对象，重名时指定 shape_id 和从 0 起的 cell 数组。图表和备注按下文专用入口。最后核对指定修改和未授权变化，交付实际稿件和页级差异。

## 操作与核验重点

对不允许改动的页设置 protected_pages 数组。对比起始稿时，allow 是该页允许内容变化的 shape_id 列表，备注用 notes，空数组表示全部内容受保护。must_change 列出必须修改的对象。逐项复查 review.json 的 diff，另对渲染图检查版式。

在工作目录建计划（路径相对计划文件），运行 python /skills/weekly-skill/scripts/audit_slides.py 计划.json 成品.pptx 成品.pdf review.json 。依赖 Poppler 的 pdfinfo、pdftotext 及随包演示所列 Python 依赖。可先跑 examples/demo.py，参考它输出的 verification.json。每页的 visible 用必须出现在 PDF 的短句，notes_include 校验备注，evidence 为来源数组。若提供 template 则各页还需 layout 索引，master 默认为 0。若提供 starting 则按 original_page 或当前页序比对内容。输出逐页记录，非零退出时阅读 issues，区分需要返工的差异与文本层不可检索的内容。坐标预警不代表必然裁切，图稿或设计允许出血时以渲染为准。

## 本次任务的硬约束

先读实际指令。把受众、语言、时长、页数、各页用途、禁改范围、必用布局与必须保留的限定写成核对表。对照全文和附件，区分作者实测、引述和自己的说明。每页交付主张、证据定位、讲述重点、秒数和不确定性。检查时间合计，引用范围按本案要求覆盖。只在需要时使用下列专项工具。

## 接手案例

读取 `/input/case.json`、实际的 `task.md` 和其中引用的全部相关附件。确认任务是新建、定点修改还是适配，列出指定成品、固定约束和 `output_contract` 的原字段。检查 `environment/resources.yaml` 中可用工具。文件名或领域标签只用于找文件。论文从原 PDF 的页、图表、图注或正文定位，有扫描页就实际渲染并识读。工作文件放 `/app/work`。先做出一版有来源的主成品，再在预算内修正。

## 本题的工作方法

有起始稿时先盘点实际幻灯片、layout、shape_id、对象类型、图表数据和备注；把改稿指令映射到页和对象。把原始版本留在输入路径，在副本上实施。局部文字替换优先保留同一 run 格式。更换数据时改原生 chart 的 workbook 或表格 cell，随后核对图注、单位与正文。调整语言、篇幅或受众时保持科学限定，并使备注与页面同步。多轮指令从上一版继续，记录每一轮的动机与改动。

用 deck.py inspect 确认目标；apply 可做对象内唯一匹配的文本、单元格或备注替换，并可从真实布局添页。遇到页面拆分/排序、复杂图表，用 python-pptx 或 OOXML 按实际对象定点处理。比较前后每页文本、对象与关系，检查指定修改落实，保留受保护的图表、媒体、超链接和备注。记录每个变动页面和未解决的指令，再渲染最终版本。

## 成品和复核

交付可继续编辑的 PPTX，从这份最终文件实际渲染 PDF 或逐页 PNG，保存页级主张、原材料位置、讲稿/备注及版本记录。检查实际页数、顺序、投影下字号和图表可读性；目标模板、字体或未支持对象带来的差异逐页说明。对已有稿，对照来源检查修改范围。
以原案例的语言、路径及字段为准，在 `/app/output/result.json` 写出原 `case_id` 和全部 `output_contract` 字段，并链接真实输出文件、来源、状态、不确定性及修改记录。缺材料写出具体缺口；文件生成失败保留已完成的可编辑件，记录失败步骤。字段结构和状态枚举以实际输入为准，不把本地示例输出当作正式结果。

## 随包工具和最小调用

工具相对于本 SKILL.md 定位，例如 `S=/skills/weekly-skill`。平台通常已有所需工具，以实际环境确认。自编 Python 脚本随本包提供，可离线运行；依赖版本与安装方式见下。案例需要超出脚本支持范围时，应直接处理实际源文件，交付相同成品和证据。

- Python 3.10+，python-pptx 1.0.x、lxml、Pillow（`pip install python-pptx lxml Pillow`），导出使用 LibreOffice Impress；可用 Poppler 的 pdftoppm 将 PDF 逐页渲染。
- `python "$S/scripts/deck.py" inspect 文件.pptx` 给出所有母版、布局、占位符和页内对象。以源稿或模板为 base，在工作目录创建 JSON 计划，使用 `apply 计划.json 成品.pptx`；相对路径以计划所在目录为基准。append 选择 master/layout 并按 idx 写 slots、notes。可用 objects 添加原生 table、chart 或按比例放置 picture。edits 按 page、shape_id、精确前后文字替换；同一段落中可跨连续 run，替换继承首字格式，保留两侧文字格式。替换备注时设 surface 为 notes，无需 shape_id。详见示例或脚本。使用 `render 成品.pptx /app/output` 导出。

- `python "$S/scripts/evidence.py" 映射.json /input 成品.pptx` 验证对象及来源文件。文本可核对 line、quote，CSV 可核对 record、column、raw；其他材料需按 locator 实际回看。这个脚本只核对记录中的项目，覆盖度和结论仍须逐项判断。
- **教学示例**：`python "$S/examples/demo.py" /app/work/example-7`。输入为随包的 source.txt；示例在工作目录生成练习模板或起始稿，输出 talk.pptx、talk.pdf 和 source-map.json。这是接口演示。正式运行请读取当次任务并重新制作。

## 成品检查

运行 python /skills/weekly-skill/scripts/check.py 成品.pptx 页数 总秒数 逐页计划.json 成品.pdf 。计划为数组，每项有 title、seconds、source，可加 layout（精确名称）和 must（必现文字数组）。例 [{"title":"仪器偏差","seconds":30,"source":"source.txt L1","must":["mm"]}]。标题无占位符时用页面上唯一的标题原文。缺备注或标题时根据任务确认是否允许。有差异就查真实页并重新导出。此检查只读文字与结构，图表数值需查原生数据及来源。用 pdftoppm -scale-to 1200 -png 成品.pdf /app/work/page 查看所有页面，再修裁切、字号、公式和图表遮挡。交付前重读 result.json 和 output_contract。

## 已有原生图表定点改数

读 case.json、原表和修改指令，按实际系列、类别、页号和旧值运行下例。这个入口一次完成图表缓存与内嵌工作表的定点修改、重新开档核验和 PDF 导出，还可同步备注、写出处与交付清单。直接使用本机已有的 python-pptx/lxml；不需要 openpyxl。以下路径和名称用本题材料替换：

```bash
python /skills/weekly-skill/scripts/chart_edit.py /input/starting.pptx /input/data.csv /app/output/talk.pptx --page 2 --series '实际系列' --category '实际类别' --old '旧数' --locator '原论文表号及行列' --notes-old '备注中的原数字' --pdf /app/output/talk.pdf --evidence /app/output/source-map.json --case /input/case.json --result /app/output/result.json
```

源表首列默认为分类，系列对应同名列；异名可指定 --csv-category、--csv-series。不要求修改备注时省略 --notes-old。若无 CSV，按纸面核到的值给 deck.py apply 的 edits 指定 page、shape_id、series、category、from、to，然后使用 deck.py render 导出。根据实际案例补齐 result.json 的其他必交字段。

柱图有负值时要在最终 PDF 找零刻度和目标柱，检查端点落在哪一侧。部分 LibreOffice 版本会把 invertIfNegative 打开的负值当作绝对值绘制；系列省略该标志也可能触发。deck.py render 仅在导出临时副本中关闭相关标志，保留交付 PPTX 及其原始样式。存在显式负值专色时还要核对配色。重新读取 PPTX 的系列、工作簿、其他数、备注与锁定页。若页面仍有符号或成品路径错误，修正后再交。
