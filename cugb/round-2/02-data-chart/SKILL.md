---
name: data-chart
description: 从真实源表绘制可编辑科研图表，保留逐观测映射、误差定义和数据驱动的重绘途径。
---

# 科研数据图表生成与编辑

## 接手案例

读取 `/input/case.json`、实际的 `task.md` 和其中引用的全部相关附件。确认任务是新建、定点修改还是适配，列出指定成品、固定约束和 `output_contract` 的原字段。检查 `environment/resources.yaml` 中可用工具。文件名或领域标签只用于找文件。论文从原 PDF 的页、图表、图注或正文定位，有扫描页就实际渲染并识读。工作文件放 `/app/work`。先做出一版有来源的主成品，再在预算内修正。

## 本题的工作方法

先读表头、数据字典和图注，确定每行的观测单位、筛选条件、系列、横纵轴、单位及误差列。明确缺失值、零值、重复行、负数和排序；保留排除理由。对于派生量写出分母和换算关系，保留源值。需要统计检验而材料未提供依据时，标未报告。旧图只改委托指定的字段，保留其余数据与标记。

chart.py 接受 UTF-8 CSV 和绘图计划，可画分组柱状、散点、按输入行序连接的折线；输入记录编号从 1 开始、不含表头。保留每个图元的 id 和原行。复杂图按实际表结构另写脚本，如箱线图注明统计口径，热图记录行列顺序与色标，森林图核对区间两端和参考线。保留可运行的源码、计划及允许交付的源表或其引用，确保更新数据后可以重画。抽查最大、最小、异常值对应的图面位置，检查误差与轴范围，回读 SVG 并实际打开导出件。

## 成品和复核

交付分层可编辑 SVG，以及实际导出的 PDF、PNG 或任务指定格式。用稳定 ID 关联图面元素和来源。按案例的尺寸、配色、字体、分辨率与文件名要求导出。打开最终文件检查文字、遮挡、图例和科学关系，处理中文字体替代或导出差异。若修改了源图，记录原版本、被改对象、内容与依据。
以原案例的语言、路径及字段为准，在 `/app/output/result.json` 写出原 `case_id` 和全部 `output_contract` 字段，并链接真实输出文件、来源、状态、不确定性及修改记录。缺材料写出具体缺口；文件生成失败保留已完成的可编辑件，记录失败步骤。字段结构和状态枚举以实际输入为准，不把本地示例输出当作正式结果。

## 随包工具和最小调用

工具相对于本 SKILL.md 定位，例如 `S=/skills/weekly-skill`。平台通常已有所需工具，以实际环境确认。自编 Python 脚本随本包提供，可离线运行；依赖版本与安装方式见下。案例需要超出脚本支持范围时，应直接处理实际源文件，交付相同成品和证据。

- `python "$S/scripts/figure.py" inspect figure.svg` 列出真实元素。用 `edit 原稿.svg 修改.json 新稿.svg` 做有前值校验的定点编辑；修改清单示例为 `[{"id":"label","field":"#text","from":"旧字","to":"新字"}]`，文字在 tspan 时将 ID 放在实际 tspan。属性也可按名称修改。用 `export 新稿.svg /app/output` 生成 PDF、PNG。优先使用 rsvg-convert 或 Inkscape，回退可用 CairoSVG 2.x。Linux 可安装 librsvg2-bin。导出前把 SVG 本身保存到输出目录。
- `python "$S/scripts/chart.py" plan.json /app/output` 使用 Matplotlib 3.8+（pip install matplotlib）和真实 CSV 生成三个格式及图元映射；计划字段和最小源表见 examples。缺测或复杂图型应明确处理后再绘制。
- `python "$S/scripts/evidence.py" 映射.json /input 成品.svg` 验证对象及来源文件。文本可核对 line、quote，CSV 可核对 record、column、raw；其他材料需按 locator 实际回看。这个脚本只核对记录中的项目，覆盖度和结论仍须逐项判断。
- **教学示例**：`python "$S/examples/demo.py" /app/work/example-2`。输入为随包的 measure.csv 和 plan.json，输出 chart.svg、chart.pdf、chart.png 和 chart-map.json。这是接口演示。正式运行请读取当次任务并重新制作。
