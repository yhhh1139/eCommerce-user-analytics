# CSV Import Guide for MySQL Workbench

## 你的文件位置
```
C:\Users\11391\Desktop\customers.csv      (100K rows)
C:\Users\11391\Desktop\events.csv         (2M rows — 最大)
C:\Users\11391\Desktop\transactions.csv   (103K rows)
C:\Users\11391\Desktop\products.csv       (small)
C:\Users\11391\Desktop\campaigns.csv      (50 rows)
```

## 方法一：MySQL Workbench 右键导入（推荐小白）

1. 先执行 `00_create_tables_kaggle.sql` 建库建表
2. 左侧 Navigator → 右键 `ecommerce_analysis` 数据库 → **Refresh All**
3. 右键每张表 → **Table Data Import Wizard**
4. 选择对应 CSV → 编码选 `utf-8` → 字段分隔符 `,` → **勾选第一行为列名**
5. Next → Next → Finish

**导入顺序建议：** campaigns → products → customers → transactions → events


## 方法二：LOAD DATA INFILE（2M 行 events 建议用这个）

```sql
USE ecommerce_analysis;

-- 如果报 secure_file_priv 错误，先检查允许的路径：
SHOW VARIABLES LIKE 'secure_file_priv';

-- 把 CSV 复制到 secure_file_priv 路径下，然后：

LOAD DATA INFILE 'C:/Users/11391/Desktop/campaigns.csv'
INTO TABLE campaigns
FIELDS TERMINATED BY ',' ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA INFILE 'C:/Users/11391/Desktop/products.csv'
INTO TABLE products
FIELDS TERMINATED BY ',' ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA INFILE 'C:/Users/11391/Desktop/customers.csv'
INTO TABLE customers
FIELDS TERMINATED BY ',' ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA INFILE 'C:/Users/11391/Desktop/transactions.csv'
INTO TABLE transactions
FIELDS TERMINATED BY ',' ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

LOAD DATA INFILE 'C:/Users/11391/Desktop/events.csv'
INTO TABLE events
FIELDS TERMINATED BY ',' ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;
```

## 方法三：如果上面的都不行

MySQL Workbench 对大数据文件导入有时会卡死。备选方案：
```bash
# 用 Python 导入（在终端中运行）
pip install pymysql pandas
python -c "
import pandas as pd
from sqlalchemy import create_engine
engine = create_engine('mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/ecommerce_analysis')
for f in ['campaigns','products','customers','transactions','events']:
    df = pd.read_csv(f'C:/Users/11391/Desktop/{f}.csv')
    df.to_sql(f, engine, if_exists='replace', index=False, chunksize=5000)
    print(f'{f}: {len(df)} rows imported')
"
```
