"""启动时初始化：建表 + 灌入演示账号、邀请码、方向字典、演示企业与岗位。

全部逻辑幂等，可重复执行。
"""
from datetime import datetime, timedelta
from pathlib import Path
import csv
import shutil

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.alumni import AlumniEmployment
from app.models.application import Application
from app.models.category import Category
from app.models.enterprise import Enterprise
from app.models.favorite import Favorite
from app.models.invitation_code import InvitationCode
from app.models.job import Job
from app.models.message import Message
from app.models.notice import Notice
from app.models.resume import ResumeFile
from app.models.student_profile import StudentProfile
from app.models.user import User

DEMO_PASSWORD = "123456"
ALUMNI_CLEAN_CSV = Path(__file__).resolve().parents[1] / "data" / "alumni" / "clean_alumni_employment.csv"
DEMO_RESUME_SRC = Path(__file__).resolve().parents[1] / "data" / "resume_samples" / "demo_resume.pdf"

CATEGORIES = [
    ("前端开发", 1),
    ("后端开发", 2),
    ("测试开发", 3),
    ("运维与部署", 4),
    ("算法工程师", 5),
    ("数据分析", 6),
    ("产品经理", 7),
]

DEMO_USERS = [
    {
        "username": "stu001",
        "role": "student",
        "phone": "13800000001",
        "email": "stu001@example.edu.cn",
        "profile": {
            "student_no": "20240000001",
            "name": "张同学",
            "college": "计算机与大数据科学学院",
            "major": "数据科学与大数据技术",
            "grade": "2024",
            "intend_city": "九江",
            "intend_direction": "数据分析",
            "salary_expect_min": 3000,
            "salary_expect_max": 6000,
            "self_introduction": "示例自我评价：掌握 Python、SQL 与基础数据可视化技能，意向数据分析方向。",
        },
    },
    {
        "username": "ent001",
        "role": "enterprise",
        "phone": "13800000002",
        "email": "ent001@example.com",
        "enterprise": {
            "name": "九江某科技有限公司（脱敏示例）",
            "credit_code": "91360**** ******",
            "intro": "示例企业简介：从事软件开发与数据服务的小型科技公司（虚构）。",
            "scale": "100-500 人",
            "industry": "软件和信息技术服务业",
            "contact_person": "李老师",
            "contact_phone": "139****0000",
            "audit_status": "approved",
            "audit_remark": "审核通过，示例企业。",
        },
    },
    {
        "username": "ent002",
        "role": "enterprise",
        "phone": "13800000003",
        "email": "ent002@example.com",
        "enterprise": {
            "name": "九江云启数据科技有限公司（脱敏示例）",
            "credit_code": "91360**** ******",
            "intro": "示例企业简介：专注企业数据中台与可视化分析服务（虚构，仅用于教学演示）。",
            "scale": "50-100 人",
            "industry": "软件和信息技术服务业",
            "contact_person": "王老师",
            "contact_phone": "139****0001",
            "audit_status": "approved",
            "audit_remark": "演示企业，已通过。",
        },
    },
    {
        "username": "ent003",
        "role": "enterprise",
        "phone": "13800000004",
        "email": "ent003@example.com",
        "enterprise": {
            "name": "赣北智联软件有限公司（脱敏示例）",
            "credit_code": "91360**** ******",
            "intro": "示例企业简介：面向政企客户提供软件测试、运维与数字化产品服务（虚构）。",
            "scale": "500-1000 人",
            "industry": "软件和信息技术服务业",
            "contact_person": "陈老师",
            "contact_phone": "139****0002",
            "audit_status": "approved",
            "audit_remark": "演示企业，已通过。",
        },
    },
    {
        "username": "ent004",
        "role": "enterprise",
        "phone": "13800000005",
        "email": "ent004@example.com",
        "enterprise": {
            "name": "昌九智能科技有限公司（脱敏示例）",
            "credit_code": "91360**** ******",
            "intro": "示例企业简介：从事人工智能应用与行业算法研发（虚构，仅用于教学演示）。",
            "scale": "100-500 人",
            "industry": "人工智能",
            "contact_person": "周老师",
            "contact_phone": "139****0003",
            "audit_status": "approved",
            "audit_remark": "演示企业，已通过。",
        },
    },
    {
        "username": "admin",
        "role": "admin",
        "phone": "13800000000",
        "email": "admin@example.edu.cn",
    },
    {
        "username": "ent005",
        "role": "enterprise",
        "phone": "13800000006",
        "email": "ent005@example.com",
        "enterprise": {
            "name": "江西智联云计算有限公司（脱敏示例）",
            "credit_code": "91360**** ******",
            "intro": "示例企业简介：提供云计算与数据平台运维服务（虚构，仅用于教学演示）。",
            "scale": "100-500 人",
            "industry": "软件和信息技术服务业",
            "contact_person": "刘老师",
            "contact_phone": "139****0004",
            "audit_status": "pending",
        },
    },
    {
        "username": "ent006",
        "role": "enterprise",
        "phone": "13800000007",
        "email": "ent006@example.com",
        "enterprise": {
            "name": "赣鄱数字传媒有限公司（脱敏示例）",
            "credit_code": "91360**** ******",
            "intro": "示例企业简介：从事数字内容与新媒体运营（虚构，仅用于教学演示）。",
            "scale": "20-50 人",
            "industry": "文化传媒",
            "contact_person": "黄老师",
            "contact_phone": "139****0005",
            "audit_status": "rejected",
            "audit_remark": "企业简介与联系人信息不完整，请补充后重新提交。",
        },
    },
]

# 岗位种子：覆盖实习 / 校招 / 社招，7 个方向，九江及省内主要城市，多档薪资
DEMO_JOBS = [
    {
        "enterprise": "ent002",
        "title": "前端开发实习生",
        "job_type": "internship",
        "direction": "前端开发",
        "city": "九江",
        "salary_min": 2500,
        "salary_max": 4000,
        "education": "本科",
        "days_ago": 2,
        "view_count": 326,
        "responsibility": "协助完成企业数据平台的前端页面开发与联调；参与组件库维护、页面性能优化；配合产品与后端完成需求迭代。",
        "requirement": "熟悉 HTML、CSS、JavaScript 基础；了解 Vue3 或 React 任一框架；会使用 Git，有课程项目或作品者优先。",
    },
    {
        "enterprise": "ent001",
        "title": "Java 后端开发工程师（校招）",
        "job_type": "campus",
        "direction": "后端开发",
        "city": "南昌",
        "salary_min": 6000,
        "salary_max": 9000,
        "education": "本科",
        "days_ago": 3,
        "view_count": 512,
        "responsibility": "参与业务系统后端模块设计与开发；编写接口文档与单元测试；配合运维完成服务部署与问题排查。",
        "requirement": "掌握 Java 基础与面向对象设计；了解 Spring Boot、MySQL、Redis；熟悉 Git 与 Linux 常用命令。",
    },
    {
        "enterprise": "ent002",
        "title": "数据分析实习生",
        "job_type": "internship",
        "direction": "数据分析",
        "city": "九江",
        "salary_min": 3000,
        "salary_max": 4500,
        "education": "本科",
        "days_ago": 1,
        "view_count": 478,
        "responsibility": "协助整理业务数据、制作日报周报；使用 SQL 提取数据并完成基础分析；参与可视化看板的需求梳理与验收。",
        "requirement": "掌握 SQL 与 Excel；了解 Python（Pandas）与数据可视化工具；对数据敏感，具备良好的文档习惯。",
    },
    {
        "enterprise": "ent004",
        "title": "Python 后端开发工程师",
        "job_type": "campus",
        "direction": "后端开发",
        "city": "九江",
        "salary_min": 7000,
        "salary_max": 10000,
        "education": "本科",
        "days_ago": 5,
        "view_count": 389,
        "responsibility": "负责算法服务 API 的开发与维护；参与数据采集、清洗与任务调度；编写接口文档并配合前端联调。",
        "requirement": "熟悉 Python 与 FastAPI / Flask 任一框架；了解 MySQL、Redis 与 Docker；具备良好的编码规范与调试能力。",
    },
    {
        "enterprise": "ent003",
        "title": "软件测试实习生",
        "job_type": "internship",
        "direction": "测试开发",
        "city": "南昌",
        "salary_min": 2500,
        "salary_max": 4000,
        "education": "大专",
        "days_ago": 4,
        "view_count": 233,
        "responsibility": "参与 Web 系统功能测试与回归测试；编写测试用例、提交并跟踪缺陷；协助维护自动化测试脚本。",
        "requirement": "了解软件测试流程与常用方法；会使用 Postman 或 Selenium 者优先；工作细致，沟通顺畅。",
    },
    {
        "enterprise": "ent003",
        "title": "运维开发工程师（校招）",
        "job_type": "campus",
        "direction": "运维与部署",
        "city": "九江",
        "salary_min": 6000,
        "salary_max": 8500,
        "education": "本科",
        "days_ago": 6,
        "view_count": 198,
        "responsibility": "负责应用服务器日常巡检与部署；编写 Shell / Python 运维脚本；参与监控告警与故障处理。",
        "requirement": "熟悉 Linux 常用命令；了解 Nginx、Docker、MySQL 基础运维；有云服务器使用经验者优先。",
    },
    {
        "enterprise": "ent004",
        "title": "算法工程师（NLP 方向）",
        "job_type": "campus",
        "direction": "算法工程师",
        "city": "南昌",
        "salary_min": 9000,
        "salary_max": 14000,
        "education": "硕士",
        "days_ago": 7,
        "view_count": 641,
        "responsibility": "负责文本分类、信息抽取等 NLP 算法研发；参与模型训练、评估与上线；跟踪业界前沿方案并落地。",
        "requirement": "熟悉 Python 与 PyTorch / TensorFlow；掌握常见 NLP 模型与评估方法；有论文复现或竞赛经历者优先。",
    },
    {
        "enterprise": "ent001",
        "title": "数据开发工程师",
        "job_type": "social",
        "direction": "数据分析",
        "city": "南昌",
        "salary_min": 8000,
        "salary_max": 13000,
        "education": "本科",
        "days_ago": 9,
        "view_count": 287,
        "responsibility": "负责数据仓库分层建模与 ETL 任务开发；维护数据质量与任务调度；支撑业务报表与专题分析。",
        "requirement": "熟悉 SQL 与数据仓库基础；掌握 Python 或 Java 任一语言；了解 Hive、Spark 等大数据组件者优先。",
    },
    {
        "enterprise": "ent003",
        "title": "产品经理（校招）",
        "job_type": "campus",
        "direction": "产品经理",
        "city": "九江",
        "salary_min": 6000,
        "salary_max": 9000,
        "education": "本科",
        "days_ago": 8,
        "view_count": 356,
        "responsibility": "负责校园服务类产品的需求调研与方案设计；输出原型与需求文档；跟进研发、测试与上线验收。",
        "requirement": "逻辑清晰、表达顺畅；会使用 Axure / Figma 等原型工具；有学生项目或社团活动组织经历者优先。",
    },
    {
        "enterprise": "ent002",
        "title": "Web 前端开发工程师",
        "job_type": "social",
        "direction": "前端开发",
        "city": "南昌",
        "salary_min": 8000,
        "salary_max": 12000,
        "education": "本科",
        "days_ago": 11,
        "view_count": 302,
        "responsibility": "负责数据可视化平台前端开发；封装通用组件与图表配置；优化页面加载性能与交互体验。",
        "requirement": "熟练掌握 Vue3、TypeScript 与 ECharts；理解前端工程化与接口联调；有可视化项目经验者优先。",
    },
    {
        "enterprise": "ent002",
        "title": "大数据开发实习生",
        "job_type": "internship",
        "direction": "数据分析",
        "city": "南昌",
        "salary_min": 3000,
        "salary_max": 5000,
        "education": "本科",
        "days_ago": 2,
        "view_count": 415,
        "responsibility": "协助完成数据采集与清洗任务；参与离线报表开发；整理数据口径文档并配合测试。",
        "requirement": "掌握 SQL；了解 Python 数据处理；对 Hadoop、Spark 有基础认识；每周可到岗 4 天以上。",
    },
    {
        "enterprise": "ent003",
        "title": "网络安全运维工程师（校招）",
        "job_type": "campus",
        "direction": "运维与部署",
        "city": "赣州",
        "salary_min": 5500,
        "salary_max": 8000,
        "education": "本科",
        "days_ago": 12,
        "view_count": 174,
        "responsibility": "负责服务器与网络设备安全巡检；处理安全告警与漏洞整改；参与等保测评材料整理。",
        "requirement": "了解常见网络协议与安全加固方法；熟悉 Linux 与防火墙配置；持有安全相关证书者优先。",
    },
    {
        "enterprise": "ent003",
        "title": "测试开发工程师",
        "job_type": "social",
        "direction": "测试开发",
        "city": "九江",
        "salary_min": 7000,
        "salary_max": 10000,
        "education": "本科",
        "days_ago": 14,
        "view_count": 221,
        "responsibility": "负责接口自动化测试框架建设；编写与维护自动化用例；参与性能测试与质量度量。",
        "requirement": "熟悉 Python 或 Java；掌握 Pytest / JUnit 等测试框架；了解 Jenkins 持续集成流程。",
    },
    {
        "enterprise": "ent004",
        "title": "机器学习算法实习生",
        "job_type": "internship",
        "direction": "算法工程师",
        "city": "南昌",
        "salary_min": 3500,
        "salary_max": 6000,
        "education": "硕士",
        "days_ago": 3,
        "view_count": 528,
        "responsibility": "协助完成特征工程与模型实验；整理实验记录与评估报告；参与模型部署前的测试。",
        "requirement": "熟悉 Python、NumPy、Pandas 与 PyTorch；掌握常见机器学习算法；每周可实习 4 天以上。",
    },
    {
        "enterprise": "ent001",
        "title": "Java 开发工程师（社招）",
        "job_type": "social",
        "direction": "后端开发",
        "city": "上饶",
        "salary_min": 9000,
        "salary_max": 13000,
        "education": "本科",
        "days_ago": 16,
        "view_count": 163,
        "responsibility": "负责核心业务系统微服务开发；参与系统重构与性能优化；指导初级开发完成模块交付。",
        "requirement": "3 年以上 Java 开发经验；熟悉 Spring Cloud、MySQL、Redis、消息队列；有高并发项目经验者优先。",
    },
    {
        "enterprise": "ent002",
        "title": "数据可视化工程师（校招）",
        "job_type": "campus",
        "direction": "数据分析",
        "city": "九江",
        "salary_min": 6500,
        "salary_max": 9000,
        "education": "本科",
        "days_ago": 18,
        "view_count": 267,
        "responsibility": "负责数据大屏与报表页面的开发；设计图表交互与视觉规范；配合数据分析师完成指标落地。",
        "requirement": "掌握 JavaScript 与 ECharts；了解 Vue3 与 CSS 布局；具备基本的数据结构与可视化常识。",
    },
    {
        "enterprise": "ent002",
        "title": "前端开发实习生（宜春）",
        "job_type": "internship",
        "direction": "前端开发",
        "city": "宜春",
        "salary_min": 2000,
        "salary_max": 3500,
        "education": "大专",
        "days_ago": 21,
        "view_count": 142,
        "responsibility": "协助完成企业官网与后台页面开发；参与页面切图与响应式适配；配合完成简单接口联调。",
        "requirement": "了解 HTML、CSS、JavaScript；会使用 Vue 或 jQuery；学习能力强，可接受应届实习生。",
    },
    {
        "enterprise": "ent003",
        "title": "产品运营（校招）",
        "job_type": "campus",
        "direction": "产品经理",
        "city": "赣州",
        "salary_min": 5000,
        "salary_max": 7000,
        "education": "本科",
        "days_ago": 25,
        "view_count": 189,
        "responsibility": "负责产品日常运营与用户反馈收集；策划校园推广活动；输出运营数据周报与优化建议。",
        "requirement": "文字表达与沟通能力良好；熟悉 Excel 与基础数据分析；有新媒体运营或活动策划经验者优先。",
    },
    {
        "enterprise": "ent001",
        "title": "前端开发工程师（校招）",
        "job_type": "campus",
        "direction": "前端开发",
        "city": "九江",
        "salary_min": 6000,
        "salary_max": 9000,
        "education": "本科",
        "days_ago": 0,
        "view_count": 0,
        "audit_status": "pending",
        "responsibility": "负责校园服务产品的前端页面开发与组件封装；配合后端完成接口联调；参与页面性能与交互优化。",
        "requirement": "掌握 HTML、CSS、JavaScript；熟悉 Vue3 与 Element Plus；有完整课程项目经历者优先。",
    },
    {
        "enterprise": "ent002",
        "title": "数据运营专员（实习）",
        "job_type": "internship",
        "direction": "数据分析",
        "city": "九江",
        "salary_min": 3000,
        "salary_max": 4500,
        "education": "本科",
        "days_ago": 1,
        "view_count": 0,
        "audit_status": "pending",
        "responsibility": "负责业务数据的日常整理与看板维护；输出运营周报；协助数据口径梳理与需求跟进。",
        "requirement": "熟练使用 Excel，掌握基础 SQL；做事细致，有良好的文档与沟通习惯。",
    },
    {
        "enterprise": "ent003",
        "title": "Java 开发实习生",
        "job_type": "internship",
        "direction": "后端开发",
        "city": "南昌",
        "salary_min": 3000,
        "salary_max": 4500,
        "education": "本科",
        "days_ago": 2,
        "view_count": 0,
        "audit_status": "rejected",
        "audit_remark": "岗位职责描述过于笼统，请补充具体工作内容与技术栈后重新提交。",
        "responsibility": "参与后端功能开发。",
        "requirement": "了解 Java 基础。",
    },
]


DEMO_NOTICES = [
    {
        "title": "2026 届毕业生秋季校园招聘会通知",
        "content": (
            "为促进 2026 届毕业生充分就业，学校就业办定于 12 月中旬在大学生活动中心举办秋季校园招聘会。\n"
            "本次招聘会预计邀请 60 余家省内外企业参会，覆盖软件开发、数据分析、测试运维、产品运营等方向。\n"
            "请同学们提前在平台完善简历与求职意向，携带纸质简历有序入场，服从现场工作人员安排。"
        ),
        "days_ago": 1,
        "status": "published",
    },
    {
        "title": "简历门诊：一对一修改预约开放",
        "content": (
            "就业办每周三下午开放「简历门诊」，由就业指导教师提供一对一简历修改与面试辅导。\n"
            "预约方式：携带学生证到大学生活动中心 302 室登记，或在辅导员处报名。\n"
            "建议先在本平台完善在线简历，便于老师针对性提出修改建议。"
        ),
        "days_ago": 3,
        "status": "published",
    },
    {
        "title": "平台使用说明（学生端）",
        "content": (
            "学生端已开放岗位浏览、筛选、收藏、投递与投递记录查询。投递前请先在「简历与意向」中完善意向城市、方向、薪资期望与自我评价。\n"
            "企业处理投递后，状态变化会通过站内消息通知，请及时在「消息中心」查看。\n"
            "如遇账号或岗位信息问题，请联系学院就业工作联络员。"
        ),
        "days_ago": 8,
        "status": "published",
    },
    {
        "title": "平台内测公告（已下架）",
        "content": "本公告用于演示公告上下架功能，当前已下架，学生端不可见。",
        "days_ago": 15,
        "status": "offline",
    },
]


def seed_categories(db: Session) -> None:
    for name, sort in CATEGORIES:
        exists = db.scalar(select(Category).where(Category.name == name))
        if exists is None:
            db.add(Category(name=name, type="direction", sort=sort, status="active"))
    db.commit()


def seed_users(db: Session) -> None:
    for item in DEMO_USERS:
        user = db.scalar(select(User).where(User.username == item["username"]))
        if user is None:
            user = User(
                username=item["username"],
                password_hash=hash_password(DEMO_PASSWORD),
                role=item["role"],
                phone=item.get("phone"),
                email=item.get("email"),
                status="active",
            )
            db.add(user)
            db.flush()

        profile = item.get("profile")
        if profile and db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id)) is None:
            db.add(StudentProfile(user_id=user.id, **profile))

        ent = item.get("enterprise")
        if ent and db.scalar(select(Enterprise).where(Enterprise.user_id == user.id)) is None:
            ent_data = dict(ent)
            audit_status = ent_data.get("audit_status", "pending")
            db.add(
                Enterprise(
                    user_id=user.id,
                    audited_at=datetime.now() if audit_status in ("approved", "rejected") else None,
                    **ent_data,
                )
            )
    db.commit()


def seed_invitation(db: Session) -> None:
    admin = db.scalar(select(User).where(User.username == "admin"))
    if db.scalar(select(InvitationCode).where(InvitationCode.code == "JJU2026001")) is None:
        db.add(
            InvitationCode(
                code="JJU2026001",
                batch_no="BATCH2026001",
                expire_at=datetime(2027, 12, 31, 23, 59, 59),
                max_uses=100,
                used_count=0,
                status="active",
                created_by=admin.id if admin else None,
            )
        )
        db.commit()


def seed_jobs(db: Session) -> None:
    """按岗位名称幂等灌入演示岗位（归属各演示企业）。"""
    now = datetime.now()
    for item in DEMO_JOBS:
        user = db.scalar(select(User).where(User.username == item["enterprise"]))
        if user is None:
            continue
        ent = db.scalar(select(Enterprise).where(Enterprise.user_id == user.id))
        if ent is None:
            continue

        exists = db.scalar(
            select(Job).where(Job.enterprise_id == ent.id, Job.title == item["title"])
        )
        if exists is not None:
            continue

        audit_status = item.get("audit_status", "approved")
        db.add(
            Job(
                enterprise_id=ent.id,
                title=item["title"],
                job_type=item["job_type"],
                direction=item["direction"],
                city=item["city"],
                salary_min=item["salary_min"],
                salary_max=item["salary_max"],
                education=item["education"],
                responsibility=item["responsibility"],
                requirement=item["requirement"],
                audit_status=audit_status,
                audit_remark=item.get(
                    "audit_remark",
                    "演示岗位，已通过。" if audit_status == "approved" else None,
                ),
                audited_at=now if audit_status in ("approved", "rejected") else None,
                status=item.get("status", "on"),
                view_count=item["view_count"],
                published_at=(
                    now - timedelta(days=item["days_ago"]) if audit_status == "approved" else None
                ),
            )
        )
    db.commit()


def seed_student_activity(db: Session) -> None:
    """给 stu001 预置收藏与投递记录，保证首次打开即可看到完整页面。"""
    user = db.scalar(select(User).where(User.username == "stu001"))
    if user is None:
        return
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if profile is None:
        return

    favorite_titles = ["数据分析实习生", "Java 后端开发工程师（校招）"]
    for title in favorite_titles:
        job = db.scalar(select(Job).where(Job.title == title))
        if job is None:
            continue
        exists = db.scalar(
            select(Favorite).where(
                Favorite.student_id == profile.id, Favorite.job_id == job.id
            )
        )
        if exists is None:
            db.add(Favorite(student_id=profile.id, job_id=job.id))

    demo_applications = [
        ("数据分析实习生", "interviewing", 3),
        ("大数据开发实习生", "screening", 1),
    ]
    now = datetime.now()
    for title, status, days_ago in demo_applications:
        job = db.scalar(select(Job).where(Job.title == title))
        if job is None:
            continue
        exists = db.scalar(
            select(Application).where(
                Application.student_id == profile.id, Application.job_id == job.id
            )
        )
        if exists is None:
            db.add(
                Application(
                    student_id=profile.id,
                    job_id=job.id,
                    status=status,
                    created_at=now - timedelta(days=days_ago),
                    updated_at=now - timedelta(days=days_ago),
                )
            )
    db.commit()


def seed_notices(db: Session) -> None:
    admin = db.scalar(select(User).where(User.username == "admin"))
    now = datetime.now()
    for item in DEMO_NOTICES:
        if db.scalar(select(Notice).where(Notice.title == item["title"])) is not None:
            continue
        created = now - timedelta(days=item["days_ago"])
        db.add(
            Notice(
                title=item["title"],
                content=item["content"],
                publisher_id=admin.id if admin else None,
                status=item["status"],
                published_at=created if item["status"] == "published" else None,
                created_at=created,
                updated_at=created,
            )
        )
    db.commit()


def seed_messages(db: Session) -> None:
    """首次启动灌入演示消息，保证三个角色登录后消息中心都有内容。"""
    if (db.scalar(select(func.count(Message.id))) or 0) > 0:
        return

    now = datetime.now()

    def add(
        username: str,
        *,
        title: str,
        content: str,
        msg_type: str,
        minutes_ago: int,
        related_type: str | None = None,
        related_id: int | None = None,
        is_read: bool = False,
    ) -> None:
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            return
        created = now - timedelta(minutes=minutes_ago)
        db.add(
            Message(
                user_id=user.id,
                type=msg_type,
                title=title,
                content=content,
                related_type=related_type,
                related_id=related_id,
                is_read=is_read,
                read_at=created if is_read else None,
                created_at=created,
            )
        )

    student = db.scalar(select(User).where(User.username == "stu001"))
    application = None
    if student is not None:
        profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == student.id))
        if profile is not None:
            application = db.scalar(
                select(Application).where(Application.student_id == profile.id).order_by(Application.id)
            )

    add(
        "stu001",
        title="投递状态更新：数据分析实习生",
        content=(
            "您投递的「数据分析实习生」（九江云启数据科技有限公司（脱敏示例））状态已更新为「面试中」。\n"
            "企业备注：请准备一份数据分析项目介绍，面试时间将通过电话沟通。"
        ),
        msg_type="application",
        minutes_ago=60 * 26,
        related_type="application",
        related_id=application.id if application else None,
    )
    add(
        "stu001",
        title="欢迎使用九江学院学生就业服务平台",
        content=(
            "V3 已开放企业端与管理后台：企业可发布岗位、处理投递，管理员可审核企业与岗位。\n"
            "投递状态变化会通过站内消息通知你，请及时查看。"
        ),
        msg_type="system",
        minutes_ago=60 * 24 * 7,
        is_read=True,
    )

    add(
        "ent001",
        title="企业资质审核通过",
        content="您提交的企业资料「九江某科技有限公司（脱敏示例）」已通过就业办审核，现在可以发布岗位。",
        msg_type="audit",
        minutes_ago=60 * 24 * 6,
        related_type="enterprise",
        is_read=True,
    )
    add(
        "ent001",
        title="岗位审核通过",
        content="您发布的岗位「Java 后端开发工程师（校招）」已通过审核，学生端现在可以浏览到该岗位。",
        msg_type="audit",
        minutes_ago=60 * 24 * 5,
        related_type="job",
    )
    add(
        "ent005",
        title="企业资料已提交",
        content="您的企业资料已提交，等待就业办审核。审核结果将通过站内消息通知。",
        msg_type="system",
        minutes_ago=60 * 20,
    )
    add(
        "admin",
        title="有新的企业待审核",
        content="企业「江西智联云计算有限公司（脱敏示例）」提交了资质审核，请前往「企业审核」页处理。",
        msg_type="audit",
        minutes_ago=60 * 19,
        related_type="enterprise",
    )
    add(
        "admin",
        title="有新的岗位待审核",
        content="企业「九江某科技有限公司（脱敏示例）」提交岗位「前端开发工程师（校招）」，请前往「岗位审核」页处理。",
        msg_type="audit",
        minutes_ago=60 * 18,
        related_type="job",
    )

    db.commit()


# ---------------------------------------------------------------------------
# V4 演示数据：历史岗位 + 演示学生 + 历史投递
# ---------------------------------------------------------------------------
HISTORY_CITIES = ["九江", "南昌", "赣州", "宜春", "上饶", "抚州"]
HISTORY_ENTERPRISES = ["ent001", "ent002", "ent003", "ent004"]

# (几个月前, 该月新增岗位数)：覆盖 2026-01 ~ 2026-10，形成逐月增长 + 秋招高峰的趋势
HISTORY_MONTH_PLAN = [
    (11, 4), (10, 4), (9, 5), (8, 5), (7, 6), (6, 6), (5, 7), (4, 7), (3, 8), (2, 10),
]

HISTORY_JOB_TEMPLATES = [
    {
        "direction": "前端开发",
        "titles": ["前端开发工程师", "Web 前端开发工程师", "Vue3 前端开发", "前端开发实习生"],
        "job_types": ["campus", "social", "campus", "internship"],
        "educations": ["本科", "本科", "本科", "大专"],
        "salaries": [(6000, 9000), (9000, 13000), (7000, 10000), (2500, 4000)],
        "responsibilities": [
            "负责企业级中后台系统的前端页面开发与组件封装；参与前端工程化建设与页面性能优化；配合产品与后端完成需求迭代。",
            "负责数据可视化平台的前端开发；封装通用图表组件并维护组件库；参与接口联调与交互体验优化。",
            "参与校园服务类产品的前端页面开发；完成响应式布局与兼容性适配；协助完成版本自测与上线。",
        ],
        "requirements": [
            "熟悉 HTML、CSS、JavaScript；掌握 Vue3 与 Element Plus；了解 TypeScript、Vite 与 Git 协作流程。",
            "熟练掌握 React 与 TypeScript；了解 ECharts、Webpack 与前端工程化；有可视化项目经验者优先。",
            "掌握 HTML/CSS 与 JavaScript 基础；了解 Vue 或 React 任一框架；有课程项目作品者优先。",
        ],
    },
    {
        "direction": "后端开发",
        "titles": ["Java 后端开发工程师", "Python 后端开发工程师", "后端开发工程师", "后端开发实习生"],
        "job_types": ["campus", "social", "campus", "internship"],
        "educations": ["本科", "本科", "本科", "大专"],
        "salaries": [(7000, 10000), (8000, 12000), (9000, 14000), (3000, 4500)],
        "responsibilities": [
            "负责业务系统后端模块设计与开发；编写接口文档与单元测试；配合运维完成服务部署与问题排查。",
            "负责高并发交易系统的服务端开发；参与微服务拆分与性能优化；保障接口稳定性与数据一致性。",
            "参与数据服务 API 的开发与维护；完成数据采集、清洗与任务调度；配合前端完成接口联调。",
        ],
        "requirements": [
            "掌握 Java 基础与面向对象设计；熟悉 Spring Boot、MySQL、Redis；了解 Linux 与 Git。",
            "熟悉 Python 与 FastAPI / Flask 任一框架；了解 Docker、MySQL 与 Redis；具备良好的编码规范。",
            "熟悉 Java 与 Spring Cloud；了解消息队列 Kafka、分布式缓存与高并发场景优化。",
        ],
    },
    {
        "direction": "测试开发",
        "titles": ["测试开发工程师", "软件测试实习生", "自动化测试工程师", "接口测试工程师"],
        "job_types": ["social", "internship", "campus", "campus"],
        "educations": ["本科", "大专", "本科", "本科"],
        "salaries": [(8000, 11000), (2500, 4000), (7000, 10000), (7000, 9500)],
        "responsibilities": [
            "负责 Web 系统功能测试与回归测试；编写测试用例并跟踪缺陷；维护自动化测试脚本。",
            "负责接口自动化测试框架建设；编写与维护自动化用例；参与性能测试与质量度量。",
            "参与产品版本验收与兼容性测试；输出测试报告；协助开发定位线上问题。",
        ],
        "requirements": [
            "了解软件测试流程与常用方法；会使用 Postman 或 Selenium；工作细致，沟通顺畅。",
            "熟悉 Python 或 Java；掌握 Pytest / JUnit 等测试框架；了解 Jenkins 持续集成流程。",
            "掌握接口测试与性能测试基础；了解 CI/CD 流程；有自动化测试项目经验者优先。",
        ],
    },
    {
        "direction": "运维与部署",
        "titles": ["运维开发工程师", "网络安全运维工程师", "云平台运维工程师", "运维实习生"],
        "job_types": ["campus", "social", "campus", "internship"],
        "educations": ["本科", "本科", "本科", "大专"],
        "salaries": [(6000, 8500), (8000, 11000), (9000, 12000), (2500, 4000)],
        "responsibilities": [
            "负责应用服务器日常巡检与部署；编写 Shell / Python 运维脚本；参与监控告警与故障处理。",
            "负责服务器与网络设备安全巡检；处理安全告警与漏洞整改；参与等保测评材料整理。",
            "负责云平台资源规划与容器化部署；维护 Kubernetes 集群；优化发布流程与备份策略。",
        ],
        "requirements": [
            "熟悉 Linux 常用命令；了解 Nginx、Docker、MySQL 基础运维；有云服务器使用经验者优先。",
            "了解常见网络协议与安全加固方法；熟悉防火墙配置；持有安全相关证书者优先。",
            "熟悉 Docker 与 Kubernetes；了解 Shell 脚本、监控告警与 CI/CD；具备云计算平台实践经验。",
        ],
    },
    {
        "direction": "算法工程师",
        "titles": ["算法工程师（NLP 方向）", "机器学习工程师", "算法实习生", "推荐算法工程师"],
        "job_types": ["campus", "social", "internship", "campus"],
        "educations": ["硕士", "硕士", "本科", "硕士"],
        "salaries": [(9000, 14000), (12000, 18000), (3500, 6000), (10000, 15000)],
        "responsibilities": [
            "负责文本分类、信息抽取等 NLP 算法研发；参与模型训练、评估与上线；跟踪业界前沿方案并落地。",
            "负责推荐系统召回与排序模型迭代；完成特征工程与离线评估；配合工程团队完成模型部署。",
            "协助完成特征工程与模型实验；整理实验记录与评估报告；参与模型部署前的测试。",
        ],
        "requirements": [
            "熟悉 Python 与 PyTorch / TensorFlow；掌握常见 NLP 模型与评估方法；有论文复现或竞赛经历者优先。",
            "掌握机器学习与深度学习基础；熟悉推荐系统常用算法；了解 Spark 与特征工程流程。",
            "熟悉 Python、NumPy、Pandas 与 PyTorch；掌握常见机器学习算法；每周可实习 4 天以上。",
        ],
    },
    {
        "direction": "数据分析",
        "titles": ["数据分析师", "数据开发工程师", "数据可视化工程师", "大数据开发实习生"],
        "job_types": ["campus", "social", "campus", "internship"],
        "educations": ["本科", "本科", "本科", "本科"],
        "salaries": [(6000, 9000), (8000, 12000), (6500, 9000), (3000, 5000)],
        "responsibilities": [
            "负责业务数据的提取、清洗与分析；输出专题分析报告；参与指标口径与数据看板建设。",
            "负责数据仓库分层建模与 ETL 任务开发；维护数据质量与任务调度；支撑业务报表与专题分析。",
            "负责数据大屏与报表页面的开发；设计图表交互与视觉规范；配合数据分析师完成指标落地。",
        ],
        "requirements": [
            "掌握 SQL 与 Excel；了解 Python（Pandas）与数据可视化工具；对数据敏感，具备良好的文档习惯。",
            "熟悉 SQL 与数据仓库基础；掌握 Python 或 Java 任一语言；了解 Hive、Spark 等大数据组件者优先。",
            "掌握 JavaScript 与 ECharts；了解 Vue3 与 CSS 布局；具备基本的数据结构与可视化常识。",
        ],
    },
    {
        "direction": "产品经理",
        "titles": ["产品经理", "产品运营", "产品助理", "用户研究实习生"],
        "job_types": ["campus", "campus", "social", "internship"],
        "educations": ["本科", "本科", "本科", "本科"],
        "salaries": [(6000, 9000), (5000, 7000), (7000, 10000), (2500, 4000)],
        "responsibilities": [
            "负责校园服务类产品的需求调研与方案设计；输出原型与需求文档；跟进研发、测试与上线验收。",
            "负责产品日常运营与用户反馈收集；策划校园推广活动；输出运营数据周报与优化建议。",
            "参与用户访谈与竞品分析；整理需求池并跟进排期；协助完成版本验收与数据复盘。",
        ],
        "requirements": [
            "逻辑清晰、表达顺畅；会使用 Axure / Figma 等原型工具；有学生项目或社团活动组织经历者优先。",
            "文字表达与沟通能力良好；熟悉 Excel 与基础数据分析；有新媒体运营或活动策划经验者优先。",
            "具备需求分析与用户研究基础；了解产品原型设计流程；有数据分析或项目管理实践者优先。",
        ],
    },
]

HISTORY_STUDENTS = [
    {
        "username": "stu002", "student_no": "20240000002", "name": "李同学", "grade": "2024",
        "major": "软件工程", "intend_city": "南昌", "intend_direction": "后端开发",
        "salary_expect_min": 5000, "salary_expect_max": 8000,
    },
    {
        "username": "stu003", "student_no": "20230000003", "name": "王同学", "grade": "2023",
        "major": "计算机科学与技术", "intend_city": "九江", "intend_direction": "前端开发",
        "salary_expect_min": 6000, "salary_expect_max": 9000,
    },
    {
        "username": "stu004", "student_no": "20230000004", "name": "陈同学", "grade": "2023",
        "major": "数据科学与大数据技术", "intend_city": "南昌", "intend_direction": "数据分析",
        "salary_expect_min": 5500, "salary_expect_max": 8500,
    },
    {
        "username": "stu005", "student_no": "20220000005", "name": "刘同学", "grade": "2022",
        "major": "网络工程", "intend_city": "赣州", "intend_direction": "运维与部署",
        "salary_expect_min": 6000, "salary_expect_max": 9000,
    },
    {
        "username": "stu006", "student_no": "20220000006", "name": "黄同学", "grade": "2022",
        "major": "人工智能", "intend_city": "九江", "intend_direction": "算法工程师",
        "salary_expect_min": 8000, "salary_expect_max": 13000,
    },
]


def _shift_month(base: datetime, months_ago: int) -> tuple[int, int]:
    index = base.year * 12 + (base.month - 1) - months_ago
    year, month_index = divmod(index, 12)
    return year, month_index + 1


def seed_history_jobs(db: Session) -> None:
    """灌入 10 个月的历史岗位（审核通过、已下架），用于趋势与分布演示。

    只在该库还没有历史岗位（发布时间早于 35 天前）时执行一次，避免重复插入。
    """
    now = datetime.now()
    existing = db.scalar(
        select(func.count(Job.id)).where(Job.published_at < now - timedelta(days=35))
    )
    if existing:
        return

    seq = 0
    for months_ago, count in HISTORY_MONTH_PLAN:
        year, month = _shift_month(now, months_ago)
        for i in range(count):
            template = HISTORY_JOB_TEMPLATES[seq % len(HISTORY_JOB_TEMPLATES)]
            variant = (seq // len(HISTORY_JOB_TEMPLATES)) % 4
            username = HISTORY_ENTERPRISES[seq % len(HISTORY_ENTERPRISES)]
            user = db.scalar(select(User).where(User.username == username))
            if user is None:
                continue
            ent = db.scalar(select(Enterprise).where(Enterprise.user_id == user.id))
            if ent is None:
                continue
            day = 5 + (i * 3 + seq) % 20
            published = datetime(year, month, day, 9 + seq % 8, 30)
            salary_low, salary_high = template["salaries"][variant]
            db.add(
                Job(
                    enterprise_id=ent.id,
                    title=template["titles"][variant],
                    job_type=template["job_types"][variant],
                    direction=template["direction"],
                    city=HISTORY_CITIES[seq % len(HISTORY_CITIES)],
                    salary_min=salary_low,
                    salary_max=salary_high,
                    education=template["educations"][variant],
                    responsibility=template["responsibilities"][variant % len(template["responsibilities"])],
                    requirement=template["requirements"][variant % len(template["requirements"])],
                    audit_status="approved",
                    audit_remark="历史演示岗位（已下架），用于统计大屏演示。",
                    audited_at=published,
                    status="off",
                    view_count=40 + (seq * 37) % 520,
                    published_at=published,
                    created_at=published,
                    updated_at=published,
                )
            )
            seq += 1
    db.commit()


def seed_history_students(db: Session) -> None:
    """补充演示学生账号（密码同为 123456），用于让统计大屏有真实的多学生投递数据。"""
    for index, item in enumerate(HISTORY_STUDENTS, start=1):
        user = db.scalar(select(User).where(User.username == item["username"]))
        if user is None:
            user = User(
                username=item["username"],
                password_hash=hash_password(DEMO_PASSWORD),
                role="student",
                phone=f"138000001{index:02d}",
                email=f"{item['username']}@example.edu.cn",
                status="active",
            )
            db.add(user)
            db.flush()
        if db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id)) is None:
            db.add(
                StudentProfile(
                    user_id=user.id,
                    college="计算机与大数据科学学院",
                    self_introduction="演示学生数据，用于统计大屏展示。",
                    **{key: value for key, value in item.items() if key != "username"},
                )
            )
    db.commit()


def seed_history_applications(db: Session) -> None:
    """给演示学生补充历史投递记录，覆盖不同月份与投递状态。"""
    now = datetime.now()
    existing = db.scalar(
        select(func.count(Application.id)).where(Application.created_at < now - timedelta(days=35))
    )
    if existing:
        return

    jobs = list(db.scalars(select(Job).where(Job.audit_status == "approved")).all())
    if not jobs:
        return
    jobs.sort(key=lambda job: job.id)

    students = ["stu001"] + [item["username"] for item in HISTORY_STUDENTS]
    statuses = ["screening", "interviewing", "rejected", "hired", "screening", "rejected", "interviewing"]

    for s_index, username in enumerate(students):
        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            continue
        profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
        if profile is None:
            continue

        picked: set[int] = set()
        for k in range(7):
            job = jobs[(s_index * 11 + k * 17) % len(jobs)]
            if job.id in picked:
                continue
            picked.add(job.id)
            exists = db.scalar(
                select(Application.id).where(
                    Application.student_id == profile.id,
                    Application.job_id == job.id,
                )
            )
            if exists:
                continue

            base = job.published_at or job.created_at or now
            created = base + timedelta(days=2 + (s_index * 3 + k) % 12, hours=(k * 5) % 8)
            if created >= now:
                created = now - timedelta(hours=2 + (s_index + k) % 20)
            if created < base:
                created = base
            db.add(
                Application(
                    student_id=profile.id,
                    job_id=job.id,
                    status=statuses[(s_index + k) % len(statuses)],
                    created_at=created,
                    updated_at=created,
                )
            )
    db.commit()


def seed_alumni_employment(db: Session) -> None:
    """从清洗后的 CSV 幂等灌入往届就业明细（表空才灌）。"""
    if (db.scalar(select(func.count()).select_from(AlumniEmployment)) or 0) > 0:
        return
    if not ALUMNI_CLEAN_CSV.exists():
        return

    def optional_int(value: str | None) -> int | None:
        text = (value or "").strip()
        return int(float(text)) if text else None

    records: list[AlumniEmployment] = []
    with ALUMNI_CLEAN_CSV.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            student_code = (row.get("student_code") or "").strip()
            if not student_code:
                continue
            records.append(
                AlumniEmployment(
                    student_code=student_code,
                    grade=optional_int(row.get("grade")) or 0,
                    college=(row.get("college") or "计算机与大数据科学学院").strip(),
                    major=(row.get("major") or "未填写").strip(),
                    employment_status=(row.get("employment_status") or "unemployed").strip(),
                    job_title=(row.get("job_title") or "").strip() or None,
                    industry=(row.get("industry") or "").strip() or None,
                    region=(row.get("region") or "").strip() or None,
                    city=(row.get("city") or "").strip() or None,
                    salary_month=optional_int(row.get("salary_month")),
                    major_relevant=(row.get("major_relevant") or "").strip() or None,
                    study_target=(row.get("study_target") or "").strip() or None,
                    data_note=(row.get("data_note") or "模拟构造，仅用于课程演示").strip(),
                    source_batch=(row.get("source_batch") or "ALUMNI-2026-12-01").strip(),
                )
            )
    if records:
        db.add_all(records)
        db.commit()


def seed_demo_resume(db: Session) -> None:
    """给 stu001 准备一份演示附件简历（幂等：已有简历记录时跳过）。"""
    profile = db.scalar(
        select(StudentProfile)
        .join(User, StudentProfile.user_id == User.id)
        .where(User.username == "stu001")
    )
    if profile is None or not DEMO_RESUME_SRC.exists():
        return
    existing = db.scalar(
        select(func.count()).select_from(ResumeFile).where(ResumeFile.student_id == profile.id)
    )
    if (existing or 0) > 0:
        return

    dest_dir = settings.resume_dir / str(profile.id)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / "demo_stu001.pdf"
    shutil.copyfile(DEMO_RESUME_SRC, dest)
    stored_path = dest.relative_to(settings.backend_root.resolve()).as_posix()
    resume = ResumeFile(
        student_id=profile.id,
        original_name="stu001_简历示例.pdf",
        stored_path=stored_path,
        content_type="application/pdf",
        file_size=dest.stat().st_size,
        is_current=True,
    )
    db.add(resume)
    profile.resume_file_path = stored_path
    db.commit()


def seed_all(db: Session) -> None:
    seed_categories(db)
    seed_users(db)
    seed_history_students(db)
    seed_invitation(db)
    seed_jobs(db)
    seed_history_jobs(db)
    seed_student_activity(db)
    seed_history_applications(db)
    seed_notices(db)
    seed_messages(db)
    seed_alumni_employment(db)
    seed_demo_resume(db)
