# 往届就业模拟数据说明

> 本目录数据为按学校公开就业质量报告统计特征构造的**模拟数据集**，仅用于课程项目演示，不是任何真实毕业生记录，也不含真实姓名、学号、手机号、单位全称等身份信息。

## 1. 文件清单

| 文件 | 说明 |
|---|---|
| `raw_alumni_employment.csv` | 生成脚本产出的原始数据，1836 行，含约 6% 脏数据与 2% 重复记录 |
| `clean_alumni_employment.csv` | 清洗后的数据，1800 行，供 `backend/app/seed.py` 灌入 `alumni_employment` 表 |
| `generation_report.json` | 生成参数、批次号、去向分布与脏数据计数 |
| `cleaning_report.md` | 清洗规则与处理结果（重复、缺失、异常、格式归一化） |
| `cleaning_report.json` | 清洗结果的机器可读版本 |

## 2. 样本结构

- 届别：2021、2022、2023、2024、2025 共 5 届；
- 专业：数据科学与大数据技术、计算机科学与技术、软件工程、网络工程、人工智能、信息管理与信息系统；
- 每届每专业 60 人，共 1,800 条明细；
- 去向：`employed` 签约就业、`further_study` 升学、`flexible` 灵活就业、`unemployed` 未落实。

## 3. 字段说明

| 字段 | 说明 |
|---|---|
| `student_code` | 脱敏编号，如 `A20210001`，不含真实学号 |
| `grade` | 届别 |
| `college` | 学院 |
| `major` | 标准专业名 |
| `employment_status` | 毕业去向 |
| `job_title` | 岗位名称（就业者） |
| `industry` | 行业（就业者/灵活就业） |
| `region` | 地区流向（江西省内 / 长三角 / 珠三角 / 其他地区） |
| `city` | 城市 |
| `salary_month` | 月薪（元，仅签约就业者） |
| `major_relevant` | 专业对口度：high / partial / low |
| `study_target` | 升学去向层次（双一流 / 普通本科 / 境外 / 无） |
| `data_note` | 固定数据说明 |
| `source_batch` | 生成批次号 |

## 4. 生成与清洗

```powershell
cd D:\jju就业平台\backend
.\.venv\Scripts\python.exe scripts\generate_alumni_data.py
.\.venv\Scripts\python.exe scripts\clean_alumni_data.py
```

生成脚本使用固定随机种子 `20261201`，结果可复现。清洗脚本使用 pandas 完成缺失值处理、异常薪资修正、城市/专业标准化与去重，处理明细见 `cleaning_report.md`。

> `seed.py` 仅在 `alumni_employment` 表为空时灌入 `clean_alumni_employment.csv`。若重新生成数据后需要更新库内数据，请先清空该表或在全新数据库中启动后端；不要直接覆盖运行中的旧表。
