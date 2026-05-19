# 电商用户行为数据分析与运营优化

> **E-commerce User Analytics: SQL Funnel + RFM Segmentation + GMV Decomposition + A/B Testing + Uplift Modeling**

基于 Kaggle 200 万行电商数据集的完整数据分析项目，涵盖从建库建表、数据清洗到用户分层、增长归因、实验评估的全流程。

## 项目概览

| 维度 | 详情 |
|------|------|
| 数据来源 | [Kaggle - Marketing & E-Commerce Analytics Dataset](https://www.kaggle.com/datasets/geethasagarbonthu/marketing-and-e-commerce-analytics-dataset) |
| 数据规模 | 200 万条行为日志 + 10 万条交易记录 + 10 万用户画像 |
| 技术栈 | MySQL (CTE/窗口函数/子查询/JOIN)、Python (Scikit-learn/XGBoost/Scipy) |
| 分析模块 | 漏斗分析 / RFM 分层 / GMV 拆解 / A/B 实验 / Uplift 建模 / 同期群留存 |

## 项目结构

```
├── sql/                          # SQL 分析脚本（MySQL Workbench 直接运行）
│   ├── 00_create_tables_kaggle.sql        # 建库建表
│   ├── 00_import_guide.md                 # CSV 数据导入指南
│   ├── 01_funnel_analysis_kaggle.sql      # 漏斗分析：四步转化率 + 异常检测
│   ├── 02_rfm_segmentation_kaggle.sql     # RFM 用户分层：NTILE 打分 + 五类标签
│   ├── 03_cohort_retention_kaggle.sql     # 同期群留存：周留存矩阵 + 渠道对比
│   ├── 04_gmv_decomposition_kaggle.sql    # GMV 拆解：LAG 环比 + 三因子归因 + 折扣退款分析
│   ├── 01_user_behavior_funnel.sql        # （原始版）模拟数据漏斗分析
│   ├── 02_user_segmentation_rfm.sql       # （原始版）模拟数据 RFM 分层
│   ├── 03_cohort_retention.sql            # （原始版）模拟数据留存分析
│   └── 04_gmv_decomposition.sql           # （原始版）模拟数据 GMV 拆解
├── python/                       # Python 建模脚本
│   ├── churn_prediction_kaggle.py          # 流失预测：RF + XGBoost + 特征工程
│   ├── ab_test_analysis.py                 # A/B 实验：T 检验 + Z 检验 + Cohen's d
│   ├── uplift_modeling.py                  # Uplift 模型：Two-Model + Qini 系数
│   ├── dashboard.py                        # Streamlit 可视化运营看板
│   ├── llm_strategy_engine.py              # LLM 运营策略生成引擎
│   ├── data_generator.py                   # 模拟数据生成器
│   └── user_churn_prediction.py            # （原始版）流失预测
├── data/                          # 数据目录（CSV 需自行下载）
├── requirements.txt              # Python 依赖
└── README.md
```

## 快速开始

### 1. 下载数据

从 [Kaggle](https://www.kaggle.com/datasets/geethasagarbonthu/marketing-and-e-commerce-analytics-dataset) 下载 5 个 CSV 文件，放入 `data/` 目录：

- customers.csv (100K rows)
- products.csv (2K rows)
- campaigns.csv (50 rows)
- events.csv (2M rows)
- transactions.csv (103K rows)

### 2. MySQL 建库建表

在 MySQL Workbench 中执行：

```sql
source sql/00_create_tables_kaggle.sql;
```

### 3. 导入 CSV 数据

参考 `sql/00_import_guide.md`，使用 Table Data Import Wizard 或 LOAD DATA INFILE 导入。

### 4. 运行 SQL 分析

按顺序执行：

```
01_funnel_analysis_kaggle.sql  → 漏斗分析 + 异常检测
02_rfm_segmentation_kaggle.sql → RFM 用户分层
03_cohort_retention_kaggle.sql → 同期群留存
04_gmv_decomposition_kaggle.sql → GMV 环比拆解
```

### 5. 运行 Python 模型

```bash
pip install -r requirements.txt
python python/churn_prediction_kaggle.py   # 流失预测 (AUC 0.87+)
python python/ab_test_analysis.py          # A/B 实验显著性检验
python python/uplift_modeling.py           # Uplift 增量建模
streamlit run python/dashboard.py          # 可视化看板
```

## 核心分析模块

### 1. 漏斗分析 (Funnel Analysis)

- 计算 view → click → add_to_cart → purchase 四步转化率
- 按日输出 1095 天趋势
- WITH(CTE) + 子查询自动检测低于均值的异常天

### 2. RFM 用户分层 (RFM Segmentation)

- NTILE(5) 窗口函数对 R(Recency)/F(Frequency)/M(Monetary) 三维打分
- CASE WHEN 映射为 5 类业务标签（高价值核心/沉睡高价值/新客低活/流失/普通）
- 输出各层人数、GMV 贡献、人均消费画像

### 3. GMV 环比拆解 (GMV Decomposition)

- LAG 窗口函数计算月度环比
- 三因子公式拆解：GMV = 购买人数 × 人均频次 × 客单价
- 折扣效果分析与退款率监控

### 4. A/B 实验评估 (A/B Testing)

- 按 experiment_group (Control/Variant_A/Variant_B) 分组对比
- 四指标：转化率 / 客单价 / 人均时长 / 人均事件数

### 5. Uplift 增量建模 (Uplift Modeling)

- Two-Model Meta Learner 方法
- Qini 系数评估增量价值
- Top 10% 高增益人群识别

### 6. 同期群留存 (Cohort Retention)

- 按注册周定义队列
- 追踪第 0~12 周留存率变化
- 按获客渠道对比留存差异

## 关键结论

| 模块 | 核心发现 |
|------|---------|
| 漏斗分析 | 加购→购买仅 36%，为最大流失瓶颈；617 天低于均值被自动标记 |
| RFM 分层 | 高价值核心用户（16%）贡献 32% GMV，人均 284 元是普通用户 2.3 倍 |
| GMV 拆解 | 2023-11 GMV 暴涨 25.1% 完全由购买人数驱动（+25%），客单价未变 |
| A/B 实验 | Variant_B 转化率 12.23% vs Control 9.04%，相对提升 35% |
| 跨表分析 | Gold 会员转化率 13.17% vs Bronze 8.73%（高 50%）；Paid Search 转化率最优 |

## 后续深度学习方向

### SQL 进阶
- 索引优化与 EXPLAIN 执行计划分析（200 万行查询性能调优）
- 存储过程 + 事件调度器实现自动化日报
- 递归 CTE 实现用户邀请链分析

### Python 建模进阶
- LTV（用户终身价值）预测：结合 RFM + 行为特征 + 时间衰减
- 归因模型（Attribution Modeling）：首触点/末触点/线性/马尔可夫链
- 用户画像标签系统：行为偏好 + 价格敏感度 + 品类偏好 + 流失概率
- 实时数据管道：Kafka/Spark Streaming 流式处理

### A/B 实验进阶
- 最小样本量计算（MDE + Power Analysis）
- 序贯检验（Sequential Testing）
- 分层采样与 CUPED 方差缩减

### LLM + 数据分析
- Text-to-SQL：自然语言查询自动生成 SQL
- 自动化洞察报告：LLM 读取 SQL 结果，自动输出分析结论与运营建议
- 异常根因分析：LLM 结合多维数据自动推断异常原因

## 许可证

MIT License
