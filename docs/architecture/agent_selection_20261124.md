# 按 workflow 职责选型：不限定 DIALECTIC

2026-11-24。用户要求按每个角色的需求自行寻找现成 agent。本文是源码/文档核查后的选型，不是已安装、接入或效果复现声明。人工 gold 不作为工程推进前置条件。

## 必须满足的共同接口

输入只有身份种子、mandate、as_of、已准入事实及缺口；研究角色输出来源、证据、可靠性、未知项，不投票。所有候选必须使用既有 budget/backend/source gateway；不可另开模型客户端、绕过截止日、默认重试、读取 Y 或把未知转成负例。框架能力不能替代历史资料可用性。

## 职责与选择

|角色|职责/当前缺口|选择及理由|接入方式与状态|
|---|---|---|---|
|Lead / 调度|从 mandate 和证据缺口选择专项问题，而非固定跑所有专家|Open Deep Research 的 supervisor/researcher 分工最贴近；The Virtual Biotech 的协调/独立 reviewer 是另一来源|优先做 ODR supervisor 小范围适配验证；保留现有 ModelLead 接口，不安装整套应用。ODR 已归档，必须固定版本；当前是选择，未接入|
|Research specialists|围绕一个问题检索、读取正文、保留来源和未知；失败不伪装成功|ODR 的 researcher/compress_research 作为优先源码适配候选；GPT Researcher 作为完整研究工具的备选|现有 MeteredResearchProvider/TemporalGateway 是强制入口；ODR 当前日期、内部重试、并行预算和压缩丢失来源都需修改。GPT Researcher 全栈/抓取依赖尚未审到可接入程度，不声称已选定|
|Pro / Contra|基于共同事实提出投资论点|保留已复用的 DIALECTIC 节点|已接入；不因引入其他来源重写有效部分|
|Argument critic / evaluator|评价论点相关性、充分性、说服力|保留 DIALECTIC critique/scoring/refinement|已接入；投资论点评分与来源支持度分开记录|
|Evidence support checker|逐条判断陈述能否由指定证据直接推出；当前缺少自动语义核验|优先 Ragas faithfulness：有独立陈述拆分和 NLI 判断实现、结构化理由及论文；比仅判断是否矛盾更贴近“没有证据也不能通过”|下一项优先实现：锁定源码/许可证，适配到已有 Claude backend 和预算；只输出自动审核建议，不冒充人工 review，不自动解锁最终验收|
|Evidence gap reviewer|哪些关键未知值得补查，如何回到 research|The Virtual Biotech 的 scientific-reviewer 角色作为候选模板；ODR 的完成/继续研究控制作为候选|保留现有 evidence review 接口；生物医药专用工具及 40GB 数据不引入。尚未逐文件完成 reviewer 复用审查，不声称已接入|
|Thesis / synthesis|区分事实、推断、反论点、未知并给出下一步|保留现有 ThesisSynthesizer；ODR report writer 只作组织输出参考|必须保留 fact ID 和日期，不能把研究报告文风替代证据；没有理由单独引入一个重型框架|
|日期/身份/预算|硬性限制与可审计记录|保留现有确定性 gateway / CallBudget|不是 LLM agent，不外包给模型判断|

## 候选的真实核查范围

- Ragas：读取 `_faithfulness.py`，有 StatementGeneratorPrompt、NLIStatementPrompt、逐条 statement/reason/verdict。NLI 标准是能否直接从 context 推出；论文介绍 reference-free 自动评价。该论文不是本项目修改版已验证准确率的证明。官方许可证 Apache-2.0 已读。
- DeepEval：读取 faithfulness 文档与实现页面；文档对 contradiction 的描述与本项目“缺少支持也应拦截”的要求不完全等同，因此作为备选，不直接采用默认通过阈值。
- ODR：读取 deep_researcher.py；可见 supervisor/researcher/压缩节点，但同时存在 get_today_str、内部 with_retry 和自身模型初始化。2026-08-21 已归档。它的现成图不能直接原样运行；先复用可隔离节点而不是替换全部运行时。
- The Virtual Biotech：README 确认 CSO 协调科研角色以及生物医药环境/数据负担；本轮 registry 路径读取失败，未把它记为源码审核通过。既有 R001 调研另有历史记录。
- GPT Researcher：本轮只确认官方项目研究用途与 Apache-2.0 标示；源码接缝、成本、历史 cutoff 和测试尚未核完，因此不作为已经就绪的 research backend。
- ARES：需要合成数据/训练 judges 的路线不符合当前“不先训练模型”的优先级，暂不采用。

## 执行顺序

1. 先接 Ragas 的来源支持检查：版本固定、适配预算/现有 backend、用保存的真实过度推断及合成边界案例做回归；明确代码测试不代表准确率。
2. 再对 ODR supervisor/researcher 的可隔离代码做兼容性验证，避免引入第二套成本/日期/重试控制。
3. 保留 DIALECTIC 论证层与现有最终输出，按角色逐个替换，不整套推倒。
4. 独立人工抽查是后续效果研究选项，不作为此接入工程的阻塞。

## 读取的一手来源

- https://github.com/langchain-ai/open_deep_research
- https://raw.githubusercontent.com/langchain-ai/open_deep_research/main/src/open_deep_research/deep_researcher.py
- https://raw.githubusercontent.com/vibrantlabsai/ragas/main/src/ragas/metrics/_faithfulness.py
- https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/faithfulness/
- https://aclanthology.org/2024.eacl-demo.16/
- https://raw.githubusercontent.com/vibrantlabsai/ragas/main/LICENSE
- https://github.com/confident-ai/deepeval/blob/main/docs/content/docs/%28rag%29/metrics-faithfulness.mdx
- https://github.com/harrisongzhang/TheVirtualBiotech
- https://raw.githubusercontent.com/harrisongzhang/TheVirtualBiotech/main/README.md
- https://github.com/assafelovic/gpt-researcher

本次无安装、无公司模型调用、无训练、无 Y 修改。公开项目调研不受公司历史输入截止限制；这些页面不会作为公司投资事实输入。
