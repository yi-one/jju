-- =====================================================================
-- 就业服务平台 · 往届就业明细表（V5 分析专区）
-- 数据库：MySQL 8.x ｜ 字符集：utf8mb4
-- 说明：数据为模拟构造，仅用于课程演示；不含真实学生身份信息。
-- =====================================================================

USE `jju_employment`;

CREATE TABLE IF NOT EXISTS `alumni_employment` (
    `id`                BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    `student_code`      VARCHAR(20)  NOT NULL COMMENT '脱敏编号（如 A20210001）',
    `grade`             INT          NOT NULL COMMENT '届别（2021-2025）',
    `college`           VARCHAR(50)  NOT NULL DEFAULT '计算机与大数据科学学院' COMMENT '学院',
    `major`             VARCHAR(50)  NOT NULL COMMENT '专业',
    `employment_status` VARCHAR(20)  NOT NULL COMMENT '去向：employed/further_study/flexible/unemployed',
    `job_title`         VARCHAR(100) DEFAULT NULL COMMENT '岗位名称',
    `industry`          VARCHAR(50)  DEFAULT NULL COMMENT '行业',
    `region`            VARCHAR(20)  DEFAULT NULL COMMENT '地区流向',
    `city`              VARCHAR(50)  DEFAULT NULL COMMENT '城市',
    `salary_month`      INT          DEFAULT NULL COMMENT '月薪（元）',
    `major_relevant`    VARCHAR(10)  DEFAULT NULL COMMENT '专业对口：high/partial/low',
    `study_target`      VARCHAR(20)  DEFAULT NULL COMMENT '升学去向层次',
    `data_note`         VARCHAR(100) NOT NULL DEFAULT '模拟构造，仅用于课程演示' COMMENT '数据说明',
    `source_batch`      VARCHAR(50)  NOT NULL DEFAULT '' COMMENT '生成批次号',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_alumni_student_code` (`student_code`),
    KEY `idx_alumni_grade` (`grade`),
    KEY `idx_alumni_major` (`major`),
    KEY `idx_alumni_status` (`employment_status`),
    KEY `idx_alumni_region` (`region`),
    KEY `idx_alumni_industry` (`industry`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='往届就业明细（模拟数据，仅课程演示）';
