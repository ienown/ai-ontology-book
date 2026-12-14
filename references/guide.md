# 扩展阅读与速查手册

建议首次阅读只查陌生词。第二遍带着问题选读下列原始资料。教材正文和练习可离线使用，外部论文、标准及产品文档需联网。研究动态核对至 2026 年 12 月 13 日，技术预览与论文结果均不能当成客户验收承诺。

## 先认清十二组常用词

| 中英文术语 | 用青岚段理解 |
|---|---|
| 本体 Ontology | 规定路段、站点等概念表示什么，可以有什么关系和约束 |
| 类 Class 与实例 Instance | 交调站是一类对象，D01 是其中一个 |
| 三元组 Triple | 主语 D01、谓语“所在路段”、宾语 S01 |
| 知识图谱 Knowledge graph | 把具体对象和事实按关系组织起来，例如站点、路段、设施之间的连接 |
| 映射 Mapping | 将“所在路段”落实到断面编号与路段主数据的对应关系 |
| 粒度 Grain | 一行代表一个方向的 15 分钟，还是还要再区分车型 |
| 维度 Dimension 与指标 Metric | 方向、日期、车型用于分组，出口车次是要计算的量 |
| 指标语义层 Semantic layer | 集中保管指标、计算式、数据来源、允许的维度和关联规则 |
| 自然语言转 SQL / Text-to-SQL | 把文字问题变为数据库查询。本项目先填条件，再选审核过的 SQL 模板 |
| 检索增强生成 RAG | 先找允许引用的资料，再让生成模型依据资料整理答案 |
| 结构化输出 Structured output | 要求模型把指标、时间等填入固定字段，另由程序检验含义 |
| 回归测试 Regression test | 改掉一个别名后，重新验证既有的问句与拒答是否仍然正确 |

## 公路行业短词典

- **路线、桩号、路段。** G6 这样的编号标识路线。教学桩号 K43+200 表示该里程体系中 43 公里又 200 米处。路段还要标明范围和方向。项目里需要核实断链、改线及编码版本。
- **交调、断面、车次。** 交调是交通情况调查。一辆车沿路经过三个计数位置，可能留下三次断面观测。收费站出口记录另外判断。
- **ETC、实收、清分。** ETC 是电子不停车收费。通行时扣款、后来在各主体间分配及可能发生的退款，对应不同记录与时点。
- **病害、巡查、工单。** 一处设施的破损可生成多条检查记录，同一工单也可能跨日完成。先决定要数哪一种对象。
- **预警、气象观测、通行状态。** 可能受影响的时间、站点测到的天气、运营方登记的状态是三个不同问题。单一气温值不足以确认其他两项。

## Python 与 SQL 随手查

| 想做什么 | 常用写法 | 检查方法 |
|---|---|---|
| 给对象取名字 | `sid = "S01"` | `print(sid)` |
| 从字典中读一项 | `metrics["flow"]["title"]` | 应读到断面流量 |
| 遍历 | `for row in rows:` | 接下来的循环体要缩进 |
| 分支 | `if count != 16:` | 预期 16 行，少一条会怎样 |
| 文件定位 | `Path("database") / "qinghai.db"` | 确认当前目录，使用只读连接 |
| SQL 过滤 | `WHERE section_id = ?` | 把参数值与 SQL 分开传给 execute |
| 限制时间 | `ts >= ? AND ts < ?` | 下一窗口起点不在本窗 |
| 求和和计数 | `SUM(exits), COUNT(*)` | 第一项为车次，第二项为表行数 |
| 分组 | `GROUP BY vehicle_type` | 先算车型小计，再核对总量 |
| 连接 | `JOIN section USING(section_id)` | 两边的键是否唯一，是否会丢行或重复 |
| 查缺失 | `closed_at IS NULL` | 空值、未知和零含义不同 |
| 处理分母 | `100.0 * a / NULLIF(b, 0)` | 分母为零时保留空值，显示解释 |

实际运行顺序见[项目指南](#help)，更多可复算的查询在[四个 SQL 实验](#sql)。

## 知识表示为什么这样发展

**从框架到本体。** 先读 [Minsky 的框架备忘录](https://www.mit.edu/~dxh/marvin/web.media.mit.edu/~minsky/papers/Frames/frames.html)，想想默认填好的表格遇到例外会怎样。再读[斯坦福《Ontology Development 101》](https://protege.stanford.edu/publications/ontology_development/ontology101-noy-mcguinness.html)，试着只为三个客户问题建模，避免无限扩充概念。

**分清表达、推理、查询和校验。** [RDF 1.1](https://www.w3.org/TR/rdf11-concepts/)讲怎样表示事实，[OWL 2 Primer](https://www.w3.org/TR/owl2-primer/)讲可推出什么，[SPARQL 1.1](https://www.w3.org/TR/sparql11-query/)讲如何查询，[SHACL](https://www.w3.org/TR/shacl/)讲如何验证当前数据。[SOSA/SSN 正式推荐版本](https://www.w3.org/TR/2017/REC-vocab-ssn-20171019/)特别适合思考监测站、被观测对象、观测属性和结果之间的区别。随书图谱采用小型教学词表，不主张与行业词表完全一致。

**继续跟踪。** [RDF 1.2 候选推荐草案](https://www.w3.org/TR/2026/CRD-rdf12-concepts-20261116/)、[SPARQL 1.2 工作草案](https://www.w3.org/TR/2026/WD-sparql12-query-20261211/)与 [SHACL 1.2 Core 工作草案](https://www.w3.org/TR/2026/WD-shacl12-core-20261204/)展示正在推进的工作。复现基础实验时以正式推荐的相关规范为准。

## 企业项目的技术选择

| 问题 | 先试什么 | 何时值得增加工具 |
|---|---|---|
| 两个部门算出不同数字 | 对齐粒度、统一指标定义和对账题 | 多系统复用同一套指标时，参考 [Snowflake 语义视图](https://docs.snowflake.com/en/user-guide/views-semantic/overview) |
| 业务同义词太多 | 让客户核准术语和默认范围 | 从历史文档提取候选定义时，参考 [Quick BI 智能语义](https://help.aliyun.com/zh/quick-bi/user-guide/smart-semantic) |
| 关系查询越来越复杂 | 主数据加有效期映射，SQL 先跑出对照答案 | 需要统一图查询且保留既有数据库时，阅读 [R2RML](https://www.w3.org/TR/r2rml/) 和 [Ontop](https://ontop-vkg.org/guide/) |
| 不同工区有几百份复盘 | 给材料编版本、切段、标出处，再做关键词检索 | 需要同义检索或跨文档主题时，对照 [RAG](https://arxiv.org/abs/2005.11401) 与 [GraphRAG](https://arxiv.org/abs/2404.16130) |
| 新问法难以覆盖 | 维护能力问题、查询计划和负面样本 | 试用[千问结构化输出](https://help.aliyun.com/zh/model-studio/qwen-structured-output)，单独统计计划正确率、澄清率与成本 |

[2026 年 CQ4OE 预印本](https://arxiv.org/abs/2609.26029)把从问题找术语和生成更完整的本体分开评估。读后可用三个检查题对照自己的模型。有没有找出对象？关系方向对不对？推理得到的结论能否经得起反例？模型拾取了所有名词，仍可能连错关系。

## 青海场景怎样查证

- [青海省交通运输厅 2026 年端午节路网研判](https://jtyst.qinghai.gov.cn/jtyst/2026-06/18/article_2026061817111220342.html)适合练习分辨区域、收费站和省际通道。阅读时给预测和实测分别做标记。
- [联网收费运营与清分结算调研](https://jtyst.qinghai.gov.cn/jtyst/2025-07/17/article_2025071717050679412.html)展示收费、交通量与减免等问题为何会一起出现。配套资料中的金额、比例和周期来自教学生成器。
- [高原公路监测与气象信息](https://jtyst.qinghai.gov.cn/jtyst/2026-05/29/article_2026052911504215768.html)及[养护信息化与运维实践](https://jtyst.qinghai.gov.cn/jtyst/2026-10/22/article_2026102209375478918.html)提供交通量、车速、设施、天气、事件等数据的业务背景。不同机构的信息不能假设为同一公司的自有数据。
- [中国气象局 QX/T 729—2024](https://www.cma.gov.cn/zfxxgk/gknr/flfgbz/bz/202412/P020241225109601479395.pdf#page=5)可用于辨认天气因素与路段因素。教材只读取模拟预警记录，不进行现实道路风险评定。
- [交通运输部 2026 年综合交通运输大模型智能体应用案例](https://xxgk.mot.gov.cn/jigou/kjs/202611/P020261119536850405478.pdf)提供行业扩展阅读。请挑一个案例，列出其输入、专业计算、人工复核点和没有公开的实现细节。
