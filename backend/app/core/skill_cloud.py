"""JD 技能词抽取：中文分词 + 停用词过滤 + 技能词归一化统计（V4）。

设计要点：
1. 技能词先按别名字典归一化（如 vue3 / vue.js -> Vue），避免同一技能被拆成多个词；
2. 分词优先使用 jieba，未安装时退化为正则切分，保证离线环境也能跑；
3. 词云权重使用「覆盖岗位数」（doc frequency），同时保留「出现次数」用于排序与提示，
   避免个别 JD 反复堆砌同一关键词导致词云失真。
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Iterable

try:  # jieba 为可选依赖，缺失时走正则兜底
    import jieba

    jieba.setLogLevel(60)
except Exception:  # pragma: no cover - 仅在依赖缺失时触发
    jieba = None


# 技能定义：标准名 -> (分类, 别名)
SKILL_DEFS: dict[str, tuple[str, list[str]]] = {
    # 前端
    "HTML/CSS": ("前端", ["html", "css", "html5", "css3", "html/css"]),
    "JavaScript": ("前端", ["javascript", "js", "es6", "ecmascript"]),
    "TypeScript": ("前端", ["typescript", "ts"]),
    "Vue": ("前端", ["vue", "vue2", "vue3", "vue.js", "vuejs"]),
    "React": ("前端", ["react", "react.js", "reactjs", "react native"]),
    "Element Plus": ("前端", ["element plus", "element-plus", "elementplus", "element ui", "element-ui"]),
    "ECharts": ("前端", ["echarts", "echart"]),
    "Node.js": ("前端", ["node.js", "nodejs", "node"]),
    "Vite": ("前端", ["vite"]),
    "Webpack": ("前端", ["webpack"]),
    "小程序": ("前端", ["小程序", "微信小程序", "uniapp"]),
    # 后端
    "Java": ("后端", ["java"]),
    "Spring Boot": ("后端", ["spring boot", "springboot", "spring-boot"]),
    "Spring Cloud": ("后端", ["spring cloud", "springcloud", "spring-cloud"]),
    "Python": ("后端", ["python", "python3"]),
    "FastAPI": ("后端", ["fastapi", "fast api"]),
    "Django": ("后端", ["django"]),
    "Flask": ("后端", ["flask"]),
    "Go": ("后端", ["golang", "go语言"]),
    "C++": ("后端", ["c++"]),
    "C#": ("后端", ["c#"]),
    "微服务": ("后端", ["微服务", "microservice", "microservices"]),
    "高并发": ("后端", ["高并发"]),
    "分布式": ("后端", ["分布式"]),
    "消息队列": ("后端", ["消息队列", "mq"]),
    "Kafka": ("后端", ["kafka"]),
    "RabbitMQ": ("后端", ["rabbitmq"]),
    "RESTful API": ("后端", ["restful", "restful api", "rest api"]),
    # 数据库
    "MySQL": ("数据库", ["mysql"]),
    "Redis": ("数据库", ["redis"]),
    "SQL": ("数据库", ["sql"]),
    "MongoDB": ("数据库", ["mongodb", "mongo"]),
    "Oracle": ("数据库", ["oracle"]),
    "Hive": ("数据库", ["hive"]),
    "HBase": ("数据库", ["hbase"]),
    # 数据与算法
    "Pandas": ("数据与算法", ["pandas"]),
    "NumPy": ("数据与算法", ["numpy"]),
    "Spark": ("数据与算法", ["spark"]),
    "Hadoop": ("数据与算法", ["hadoop"]),
    "数据仓库": ("数据与算法", ["数据仓库", "数仓"]),
    "ETL": ("数据与算法", ["etl"]),
    "数据处理": ("数据与算法", ["数据处理", "数据清洗", "数据采集"]),
    "数据分析": ("数据与算法", ["数据分析", "业务分析"]),
    "数据运营": ("产品", ["数据运营"]),
    "数据可视化": ("数据与算法", ["数据可视化", "可视化", "数据大屏"]),
    "Tableau": ("数据与算法", ["tableau"]),
    "Power BI": ("数据与算法", ["power bi", "powerbi"]),
    "Excel": ("数据与算法", ["excel"]),
    "机器学习": ("数据与算法", ["机器学习", "machine learning"]),
    "深度学习": ("数据与算法", ["深度学习", "deep learning"]),
    "PyTorch": ("数据与算法", ["pytorch"]),
    "TensorFlow": ("数据与算法", ["tensorflow"]),
    "NLP": ("数据与算法", ["nlp", "自然语言处理"]),
    "推荐系统": ("数据与算法", ["推荐系统", "推荐算法"]),
    "大模型": ("数据与算法", ["大模型", "llm"]),
    "计算机视觉": ("数据与算法", ["计算机视觉", "cv"]),
    # 测试
    "自动化测试": ("测试", ["自动化测试", "自动化用例"]),
    "Pytest": ("测试", ["pytest"]),
    "JUnit": ("测试", ["junit"]),
    "Selenium": ("测试", ["selenium"]),
    "Postman": ("测试", ["postman"]),
    "Jenkins": ("测试", ["jenkins"]),
    "性能测试": ("测试", ["性能测试"]),
    "测试用例": ("测试", ["测试用例", "用例设计"]),
    "接口测试": ("测试", ["接口测试", "接口自动化"]),
    "CI/CD": ("测试", ["ci/cd", "cicd", "持续集成"]),
    # 运维与安全
    "Linux": ("运维与安全", ["linux"]),
    "Docker": ("运维与安全", ["docker"]),
    "Kubernetes": ("运维与安全", ["kubernetes", "k8s"]),
    "Nginx": ("运维与安全", ["nginx"]),
    "Shell": ("运维与安全", ["shell", "shell脚本"]),
    "云计算": ("运维与安全", ["云计算", "云平台"]),
    "网络安全": ("运维与安全", ["网络安全", "安全加固"]),
    "防火墙": ("运维与安全", ["防火墙"]),
    "等保": ("运维与安全", ["等保", "等级保护"]),
    "监控告警": ("运维与安全", ["监控告警", "监控"]),
    "Git": ("运维与安全", ["git", "gitlab"]),
    # 产品
    "需求分析": ("产品", ["需求分析", "需求调研", "需求梳理"]),
    "产品原型": ("产品", ["产品原型", "原型设计", "原型"]),
    "Axure": ("产品", ["axure"]),
    "Figma": ("产品", ["figma"]),
    "项目管理": ("产品", ["项目管理"]),
    "用户研究": ("产品", ["用户研究", "用户反馈"]),
    "交互设计": ("产品", ["交互设计", "交互体验"]),
}

# 停用词：JD 中的通用表述，不构成技能
STOPWORDS = {
    "负责", "参与", "协助", "完成", "配合", "相关", "优先", "熟悉", "掌握", "了解",
    "具备", "具有", "能够", "可以", "使用", "进行", "以及", "或者", "其中", "以上",
    "经验", "能力", "工作", "项目", "团队", "业务", "基础", "良好", "常见", "常用",
    "方法", "流程", "工具", "技术", "系统", "平台", "开发", "设计", "维护", "编写",
    "整理", "支持", "跟进", "输出", "优化", "实现", "要求", "职责", "岗位", "优先者",
    "学历", "本科", "硕士", "大专", "专业", "每周", "到岗", "实习", "应届", "毕业生",
    "公司", "企业", "部门", "同学", "具有良好", "具备良好", "熟练", "精通", "扎实",
    "一定", "较强", "团队协作", "沟通", "表达", "逻辑", "细致", "责任心", "学习能力",
    "文档", "规范", "质量", "效率", "产品", "需求", "方案", "版本", "功能", "模块",
    "代码", "编码", "调试", "部署", "测试", "运维", "数据", "算法", "研发", "工程师",
    "实习生", "校招", "社招", "薪资", "城市", "方向", "任职", "描述", "内容", "简单",
    "认识", "理解", "思路", "习惯", "经历", "作品", "竞赛", "论文", "复现", "跟踪",
    "业界", "前沿", "落地", "调研", "设计", "参与", "支撑", "日常", "核心", "主要",
}

# 归一化：别名 -> 占位 token（去掉空格与符号，便于分词保持完整）
def _token_of(name: str) -> str:
    return re.sub(r"[^0-9a-zA-Z\u4e00-\u9fa5+#]", "", name.lower())


TOKEN_TO_NAME: dict[str, str] = {}
NAME_TO_CATEGORY: dict[str, str] = {}
_ALIAS_TO_TOKEN: list[tuple[str, str]] = []

for _name, (_category, _aliases) in SKILL_DEFS.items():
    _token = _token_of(_name)
    TOKEN_TO_NAME[_token] = _name
    NAME_TO_CATEGORY[_name] = _category
    for _alias in {_name.lower(), *_aliases}:
        _ALIAS_TO_TOKEN.append((_alias.lower(), _token))

# 长别名优先，避免 java 抢先匹配 javascript
_ALIAS_TO_TOKEN.sort(key=lambda item: len(item[0]), reverse=True)

if jieba is not None:  # 把技能词加入词典，保证多词组合不被切碎
    for _token, _name in TOKEN_TO_NAME.items():
        jieba.add_word(_token, freq=20000)
        if _name.lower() != _token:
            jieba.add_word(_name.lower(), freq=20000)


def _normalize(text: str) -> str:
    """把各种别名统一替换成技能 token。"""
    text = (text or "").lower()
    for alias, token in _ALIAS_TO_TOKEN:
        if not alias:
            continue
        if alias.isascii():
            pattern = r"(?<![a-z0-9+#])" + re.escape(alias) + r"(?![a-z0-9+#])"
            text = re.sub(pattern, f" {token} ", text)
        else:
            text = text.replace(alias, token)
    return text


def _cut(text: str) -> list[str]:
    if jieba is not None:
        return list(jieba.cut(text))
    # 兜底：按空白与中英文边界切分
    return re.findall(r"[0-9a-zA-Z+#]+|[\u4e00-\u9fa5]{2,}", text)


def extract_skill_cloud(jobs: Iterable, top: int = 60) -> tuple[list[dict], int]:
    """返回 (技能词列表, 参与统计的岗位数)。

    每个技能词包含：name 标准名、value 覆盖岗位数、mentions 出现次数、category 分类。
    """
    mention_counter: Counter[str] = Counter()
    doc_counter: Counter[str] = Counter()
    total_jobs = 0

    for job in jobs:
        total_jobs += 1
        text = " ".join(
            filter(None, [getattr(job, "title", ""), getattr(job, "responsibility", ""), getattr(job, "requirement", "")])
        )
        normalized = _normalize(text)
        found: set[str] = set()
        for raw in _cut(normalized):
            token = raw.strip().lower()
            if not token or token in STOPWORDS or len(token) < 2:
                continue
            name = TOKEN_TO_NAME.get(token)
            if name is None:
                continue
            mention_counter[name] += 1
            found.add(name)
        for name in found:
            doc_counter[name] += 1

    items = [
        {
            "name": name,
            "value": doc_counter[name],
            "mentions": mention_counter[name],
            "category": NAME_TO_CATEGORY.get(name, "其他"),
        }
        for name in doc_counter
    ]
    items.sort(key=lambda item: (-item["value"], -item["mentions"], item["name"]))
    return items[: max(1, top)], total_jobs
