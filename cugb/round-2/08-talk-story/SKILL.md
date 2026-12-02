---
name: talk-story
description: 按听众、决策目标和时长组织学术汇报并生成可编辑演示稿、页级证据、讲稿及问答准备。
---

# 学术汇报内容组织

## 接手案例

读取 `/input/case.json`、实际的 `task.md` 和其中引用的全部相关附件。确认任务是新建、定点修改还是适配，列出指定成品、固定约束和 `output_contract` 的原字段。检查 `environment/resources.yaml` 中可用工具。文件名或领域标签只用于找文件。论文从原 PDF 的页、图表、图注或正文定位，有扫描页就实际渲染并识读。工作文件放 `/app/work`。先做出一版有来源的主成品，再在预算内修正。

## 本题的工作方法

从任务中提取听众已有知识、希望听众理解或决定什么、时间及页数。选一条论文证据可以支持的主张，设计引入该主张所需的背景、比较和限制。为每页写唯一要点、依据和向下一页过渡的句子，逐页分配时间，算出总长。给评委多讲区分贡献的证据，给合作者可侧重当前缺口，选择仍以实际委托为准。

用真实论文章节、图表和条件支撑回答。为最可能被问到的比较公平性、数据边界或局限分别写问题、回答与出处；依据不足应直接说出。时限或页数固定时优先放备注/问答文档，避免无故多出幻灯片。成品同时包含实际 PPTX 和逐页可讲的备注。回读每页结论、讲解及引用，看三者是否一致。

## 成品和复核

用 `python "$S/scripts/rehearse.py" 成品.pptx rehearsal.json` 回读真实页标题、备注和顺序，核对演讲预算和问答页号。计划含 audience、goal、budget_seconds，pages 按最终顺序逐页写 visible_title、seconds、source，可选 backup。questions 内每条用 page、question、answer、source。检查 over_by_seconds 后调整超时页。数字为分配的讲述时间，真实试讲耗时另行记录。

交付可继续编辑的 PPTX，从这份最终文件实际渲染 PDF 或逐页 PNG，保存页级主张、原材料位置、讲稿/备注及版本记录。检查实际页数、顺序、投影下字号和图表可读性；目标模板、字体或未支持对象带来的差异逐页说明。对已有稿，对照来源检查修改范围。
以原案例的语言、路径及字段为准，在 `/app/output/result.json` 写出原 `case_id` 和全部 `output_contract` 字段，并链接真实输出文件、来源、状态、不确定性及修改记录。缺材料写出具体缺口；文件生成失败保留已完成的可编辑件，记录失败步骤。字段结构和状态枚举以实际输入为准，不把本地示例输出当作正式结果。

## 随包工具和最小调用

工具相对于本 SKILL.md 定位，例如 `S=/skills/weekly-skill`。平台通常已有所需工具，以实际环境确认。自编 Python 脚本随本包提供，可离线运行；依赖版本与安装方式见下。案例需要超出脚本支持范围时，应直接处理实际源文件，交付相同成品和证据。

- Python 3.10+，python-pptx 1.0.x、lxml、Pillow（`pip install python-pptx lxml Pillow`），导出使用 LibreOffice Impress；可用 Poppler 的 pdftoppm 将 PDF 逐页渲染。
- `python "$S/scripts/deck.py" inspect 文件.pptx` 给出所有母版、布局、占位符和页内对象。以源稿或模板为 base，在工作目录创建 JSON 计划，使用 `apply 计划.json 成品.pptx`；相对路径以计划所在目录为基准。append 选择 master/layout 并按 idx 写 slots、notes。可用 objects 添加原生 table、chart 或按比例放置 picture。edits 按 page、shape_id、精确前后文字替换；同一段落中可跨连续 run，替换继承首字格式，保留两侧文字格式。替换备注时设 surface 为 notes，无需 shape_id。详见示例或脚本。使用 `render 成品.pptx /app/output` 导出。

- `python "$S/scripts/evidence.py" 映射.json /input 成品.pptx` 验证对象及来源文件。文本可核对 line、quote，CSV 可核对 record、column、raw；其他材料需按 locator 实际回看。这个脚本只核对记录中的项目，覆盖度和结论仍须逐项判断。
- **教学示例**：`python "$S/examples/demo.py" /app/work/example-8`。输入为随包的 source.txt；示例在工作目录生成练习模板或起始稿，输出 talk.pptx、talk.pdf 和 source-map.json。这是接口演示。正式运行请读取当次任务并重新制作。
