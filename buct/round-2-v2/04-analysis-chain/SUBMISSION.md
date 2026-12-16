# 多步骤数据分析 Agent

## 好任务

串联科研表导入、清洗、统计、可视化与报告，定位失败步骤。不自动决定缺失机制和因果模型。手工从表格向图和报告抄数，筛选改变后容易留下旧数字。

## 好作品

从 SKILL.md 进入，按照实际输入替换示例中的材料与约束。analysis.py 用分段文件记录每个检查点，按相同的分析集绘图和生成报告，对失败运行保留已完成阶段。 在包根目录用 python analysis.py examples/source.csv examples/plan.json 新目录 试跑。执行条件、产物和异常处理见入口文档。

需 CSV 和 SQLite 交叉验证时，在 SQL 计划中指定 mirror_csv（相对于计划）、compare_columns、numeric_columns 和 mirror_null。逐列匹配单位后再比较，保留重复次数，显式检查 NULL。不同则查看 mirror.json 和 failure.json，在未对齐前停止下游工作。示例先运行 python examples/database.py demo.sqlite，再运行 python analysis.py demo.sqlite examples/sql.json 新目录。检查 05-complete.json 的文件 SHA256。复跑时带上镜像表和 inference.py。

## 好效果

两个入口对同一材料产出相同的统计结果。故意多插入一条记录时，核对步骤拦截差异，未生成成功标记。 以上使用自制材料验证，未测官方隐藏案例及相对基础 Agent 的得分增益。
