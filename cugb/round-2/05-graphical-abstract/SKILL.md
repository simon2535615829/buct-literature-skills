---
name: graphical-abstract
description: 从研究问题、方法、核心结果及其边界制作一页可编辑图形摘要。
---

# Graphical Abstract（图形摘要）

## 接手案例

读取 `/input/case.json`、实际的 `task.md` 和其中引用的全部相关附件。确认任务是新建、定点修改还是适配，列出指定成品、固定约束和 `output_contract` 的原字段。检查 `environment/resources.yaml` 中可用工具。文件名或领域标签只用于找文件。论文从原 PDF 的页、图表、图注或正文定位，有扫描页就实际渲染并识读。工作文件放 `/app/work`。先做出一版有来源的主成品，再在预算内修正。

## 本题的工作方法

先写一条由原论文支持的主结论，标明适用样本、条件和局限。挑出支持这条结论的最小证据，再安排读者理解它所需的研究问题和方法。把四项分配到单页面板或连续画面；各面板可不等宽，让核心结果占足够空间。设计草图时先画可理解的对象或测量关系，再配短标注；需要数值比较时用有标尺的图元、真实单位、组别和数据来源，避免用装饰面积暗示数量。

保留面板和重要对象的可编辑文字、路径与出处 ID。原则上一个视觉编码保持同一含义，核对图例、对照条件、比例尺适用性及缩小后的阅读顺序。修订原稿仅调整要求的面板，记录相邻连线和图注是否随改。结论不可覆盖证据不支持的人群、条件或因果方向。

## 成品和复核

交付分层可编辑 SVG，以及实际导出的 PDF、PNG 或任务指定格式。用稳定 ID 关联图面元素和来源。按案例的尺寸、配色、字体、分辨率与文件名要求导出。打开最终文件检查文字、遮挡、图例和科学关系，处理中文字体替代或导出差异。若修改了源图，记录原版本、被改对象、内容与依据。
以原案例的语言、路径及字段为准，在 `/app/output/result.json` 写出原 `case_id` 和全部 `output_contract` 字段，并链接真实输出文件、来源、状态、不确定性及修改记录。缺材料写出具体缺口；文件生成失败保留已完成的可编辑件，记录失败步骤。字段结构和状态枚举以实际输入为准，不把本地示例输出当作正式结果。

## 随包工具和最小调用

工具相对于本 SKILL.md 定位，例如 `S=/skills/weekly-skill`。平台通常已有所需工具，以实际环境确认。自编 Python 脚本随本包提供，可离线运行；依赖版本与安装方式见下。案例需要超出脚本支持范围时，应直接处理实际源文件，交付相同成品和证据。

- `python "$S/scripts/figure.py" inspect figure.svg` 列出真实元素。用 `edit 原稿.svg 修改.json 新稿.svg` 做有前值校验的定点编辑；修改清单示例为 `[{"id":"label","field":"#text","from":"旧字","to":"新字"}]`，文字在 tspan 时将 ID 放在实际 tspan。属性也可按名称修改。用 `export 新稿.svg /app/output` 生成 PDF、PNG。优先使用 rsvg-convert 或 Inkscape，回退可用 CairoSVG 2.x。Linux 可安装 librsvg2-bin。导出前把 SVG 本身保存到输出目录。
- `scripts/canvas.py` 使用标准库；示例展示可编辑面板、组件和边。可直接构造原生 SVG，或在原 SVG 上修改。
- `python "$S/scripts/evidence.py" 映射.json /input 成品.svg` 验证对象及来源文件。文本可核对 line、quote，CSV 可核对 record、column、raw；其他材料需按 locator 实际回看。这个脚本只核对记录中的项目，覆盖度和结论仍须逐项判断。
- **教学示例**：`python "$S/examples/demo.py" /app/work/example-5`。输入为随包的 source.txt，输出 figure.svg、figure.pdf、figure.png 和 source-map.json。这是接口演示。正式运行请读取当次任务并重新制作。
