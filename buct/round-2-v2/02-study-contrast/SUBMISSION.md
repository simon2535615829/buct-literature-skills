# 统计分析与结果解读

## 好任务

按研究设计计算分组统计、效应和区间，说明推断边界。配对和复杂设计需按案扩展。组别次序和分母一变，同一统计量就可能得到相反解释。

## 好作品

从 SKILL.md 进入，按照实际输入替换示例中的材料与约束。analysis.py 按分组顺序计算对比。将效应方向、区间、纳入记录与对应检验共同复核。 在包根目录用 python analysis.py examples/source.csv examples/plan.json 新目录 试跑。执行条件、产物和异常处理见入口文档。

按方案显式选 method。对方差不等的多组独立样本可用 welch_anova，设 diagnostics=true 生成按组 t 区间、Shapiro 和以中位数为中心的方差齐性诊断。仅在设计允许且需要全对比较时启用 posthoc=true，inference.py 输出每对 Welch 差值、未校正区间、原始 p 及 Holm 校正 p。Pearson 可附带斜率及 t 区间。把诊断和异常值复查写进结论，独立性须据设计判断。

## 好效果

两组样例差为 −4 N。另用不平衡三组数据核对 Welch 总体检验与三对比较，并同独立实现核对 Holm 校正。 以上使用自制材料验证，未测官方隐藏案例及相对基础 Agent 的得分增益。
