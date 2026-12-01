-- =====================================================================
-- 就业服务平台 · 数据库建表脚本（V0 初稿）
-- 数据库：MySQL 8.x ｜ 字符集：utf8mb4
-- 说明：本脚本仅为 V0 设计定稿产物，V1 建工程时按此执行；
--       字段、索引、约束口径见 docs/05-数据库设计与ER图.md
-- =====================================================================

-- 1. 建库（如已存在可跳过）
CREATE DATABASE IF NOT EXISTS `jju_employment`
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_general_ci;

USE `jju_employment`;

-- ---------------------------------------------------------------------
-- 2. user 统一账号表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `user` (
    `id`            BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    `username`      VARCHAR(50)  NOT NULL COMMENT '登录账号',
    `password_hash` VARCHAR(255) NOT NULL COMMENT '密码哈希（加盐，不存明文）',
    `role`          ENUM('student','enterprise','admin') NOT NULL COMMENT '角色：学生/企业/管理员',
    `phone`         VARCHAR(20)  DEFAULT NULL COMMENT '手机号',
    `email`         VARCHAR(100) DEFAULT NULL COMMENT '邮箱',
    `status`        ENUM('active','disabled') NOT NULL DEFAULT 'active' COMMENT '账号状态：正常/禁用',
    `created_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_username` (`username`),
    KEY `idx_role` (`role`),
    KEY `idx_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='统一账号表';

-- ---------------------------------------------------------------------
-- 3. invitation_code 邀请码表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `invitation_code` (
    `id`          BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
    `code`        VARCHAR(32) NOT NULL COMMENT '邀请码编码',
    `batch_no`    VARCHAR(32) NOT NULL COMMENT '批次号',
    `expire_at`   DATETIME    NOT NULL COMMENT '有效期截止时间',
    `max_uses`    INT         NOT NULL DEFAULT 1 COMMENT '可使用次数',
    `used_count`  INT         NOT NULL DEFAULT 0 COMMENT '已使用次数',
    `status`      ENUM('active','disabled') NOT NULL DEFAULT 'active' COMMENT '状态：启用/停用',
    `created_by`  BIGINT      DEFAULT NULL COMMENT '生成人（管理员 user.id）',
    `created_at`  DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_code` (`code`),
    KEY `idx_batch` (`batch_no`),
    KEY `idx_status` (`status`),
    KEY `idx_expire_at` (`expire_at`),
    CONSTRAINT `fk_invitation_created_by` FOREIGN KEY (`created_by`) REFERENCES `user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='邀请码表';

-- ---------------------------------------------------------------------
-- 4. category 分类字典表（岗位方向）
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `category` (
    `id`         BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
    `name`       VARCHAR(50) NOT NULL COMMENT '分类名称',
    `type`       ENUM('direction') NOT NULL DEFAULT 'direction' COMMENT '字典类型：岗位方向',
    `sort`       INT         NOT NULL DEFAULT 0 COMMENT '排序值',
    `status`     ENUM('active','disabled') NOT NULL DEFAULT 'active' COMMENT '状态：启用/停用',
    `created_at` DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_name` (`name`),
    KEY `idx_type_sort` (`type`, `sort`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='岗位方向分类字典表';

-- ---------------------------------------------------------------------
-- 5. student_profile 学生档案表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `student_profile` (
    `id`                  BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    `user_id`             BIGINT       NOT NULL COMMENT '关联账号 user.id',
    `student_no`         VARCHAR(20)  NOT NULL COMMENT '学号（11 位数字：前 4 位入学年份 + 后 7 位序列，规则可配置）',
    `name`                VARCHAR(50)  NOT NULL COMMENT '姓名',
    `college`             VARCHAR(100) DEFAULT NULL COMMENT '学院',
    `major`               VARCHAR(100) DEFAULT NULL COMMENT '专业',
    `grade`               VARCHAR(10)  DEFAULT NULL COMMENT '年级/入学年份',
    `intend_city`         VARCHAR(50)  DEFAULT NULL COMMENT '意向城市',
    `intend_direction`    VARCHAR(50)  DEFAULT NULL COMMENT '意向方向',
    `salary_expect_min`   INT          DEFAULT NULL COMMENT '薪资期望下限（元/月）',
    `salary_expect_max`   INT          DEFAULT NULL COMMENT '薪资期望上限（元/月）',
    `resume_file_path`    VARCHAR(255) DEFAULT NULL COMMENT '简历附件路径（P1）',
    `self_introduction`   TEXT         COMMENT '自我评价',
    `created_at`          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at`          DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_user_id` (`user_id`),
    UNIQUE KEY `uk_student_no` (`student_no`),
    KEY `idx_major` (`major`),
    KEY `idx_intend_city` (`intend_city`),
    CONSTRAINT `fk_student_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学生档案表';

-- ---------------------------------------------------------------------
-- 6. enterprise 企业档案表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `enterprise` (
    `id`             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    `user_id`       BIGINT       NOT NULL COMMENT '关联账号 user.id',
    `name`           VARCHAR(100) NOT NULL COMMENT '企业名称（脱敏）',
    `credit_code`    VARCHAR(32)  DEFAULT NULL COMMENT '统一社会信用代码（脱敏）',
    `intro`          TEXT         COMMENT '企业简介',
    `scale`          VARCHAR(50)  DEFAULT NULL COMMENT '人员规模',
    `industry`       VARCHAR(50)  DEFAULT NULL COMMENT '所属行业',
    `logo_url`       VARCHAR(255) DEFAULT NULL COMMENT 'Logo 地址',
    `contact_person` VARCHAR(50)  DEFAULT NULL COMMENT '联系人',
    `contact_phone`  VARCHAR(20)  DEFAULT NULL COMMENT '联系电话（脱敏）',
    `audit_status`   ENUM('pending','approved','rejected') NOT NULL DEFAULT 'pending' COMMENT '审核状态：待审核/通过/驳回',
    `audit_remark`   VARCHAR(255) DEFAULT NULL COMMENT '审核备注/驳回原因',
    `audited_by`     BIGINT       DEFAULT NULL COMMENT '审核人（管理员 user.id）',
    `audited_at`     DATETIME     DEFAULT NULL COMMENT '审核时间',
    `created_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_user_id` (`user_id`),
    KEY `idx_audit_status` (`audit_status`),
    KEY `idx_name` (`name`),
    CONSTRAINT `fk_enterprise_user` FOREIGN KEY (`user_id`) REFERENCES `user` (`id`),
    CONSTRAINT `fk_enterprise_audited_by` FOREIGN KEY (`audited_by`) REFERENCES `user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='企业档案表';

-- ---------------------------------------------------------------------
-- 7. job 岗位表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `job` (
    `id`             BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    `enterprise_id`  BIGINT       NOT NULL COMMENT '所属企业 enterprise.id',
    `title`          VARCHAR(100) NOT NULL COMMENT '岗位名称',
    `job_type`       ENUM('internship','campus','social') NOT NULL COMMENT '类型：实习/校招/社招',
    `direction`      VARCHAR(50)  DEFAULT NULL COMMENT '岗位方向',
    `city`           VARCHAR(50)  DEFAULT NULL COMMENT '工作城市',
    `salary_min`     INT          DEFAULT NULL COMMENT '薪资下限（元/月）',
    `salary_max`     INT          DEFAULT NULL COMMENT '薪资上限（元/月）',
    `education`      VARCHAR(50)  DEFAULT NULL COMMENT '学历要求',
    `responsibility` TEXT         COMMENT '岗位职责',
    `requirement`    TEXT         COMMENT '任职要求',
    `audit_status`   ENUM('pending','approved','rejected') NOT NULL DEFAULT 'pending' COMMENT '审核状态：待审核/通过/驳回',
    `audit_remark`   VARCHAR(255) DEFAULT NULL COMMENT '审核备注/驳回原因',
    `audited_by`     BIGINT       DEFAULT NULL COMMENT '审核人（管理员 user.id）',
    `audited_at`     DATETIME     DEFAULT NULL COMMENT '审核时间',
    `status`         ENUM('on','off') NOT NULL DEFAULT 'on' COMMENT '上下架状态：上架/下架',
    `view_count`     INT          NOT NULL DEFAULT 0 COMMENT '浏览量',
    `published_at`   DATETIME     DEFAULT NULL COMMENT '发布时间',
    `created_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at`    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_enterprise` (`enterprise_id`),
    KEY `idx_job_type` (`job_type`),
    KEY `idx_direction` (`direction`),
    KEY `idx_city` (`city`),
    KEY `idx_audit_status` (`audit_status`),
    KEY `idx_status` (`status`),
    KEY `idx_salary_min` (`salary_min`),
    CONSTRAINT `fk_job_enterprise` FOREIGN KEY (`enterprise_id`) REFERENCES `enterprise` (`id`),
    CONSTRAINT `fk_job_audited_by` FOREIGN KEY (`audited_by`) REFERENCES `user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='岗位表';

-- ---------------------------------------------------------------------
-- 8. application 投递记录表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `application` (
    `id`                BIGINT      NOT NULL AUTO_INCREMENT COMMENT '主键',
    `student_id`        BIGINT      NOT NULL COMMENT '投递学生 student_profile.id',
    `job_id`            BIGINT      NOT NULL COMMENT '投递岗位 job.id',
    `resume_file_path`  VARCHAR(255) DEFAULT NULL COMMENT '投递时简历附件路径',
    `status`            ENUM('screening','interviewing','hired','rejected') NOT NULL DEFAULT 'screening' COMMENT '投递状态：待筛选/面试中/已录用/未通过',
    `created_at`        DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '投递时间',
    `updated_at`        DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_student_job` (`student_id`, `job_id`),
    KEY `idx_student` (`student_id`),
    KEY `idx_job` (`job_id`),
    KEY `idx_status` (`status`),
    CONSTRAINT `fk_application_student` FOREIGN KEY (`student_id`) REFERENCES `student_profile` (`id`),
    CONSTRAINT `fk_application_job` FOREIGN KEY (`job_id`) REFERENCES `job` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='投递记录表';

-- ---------------------------------------------------------------------
-- 9. favorite 收藏记录表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `favorite` (
    `id`         BIGINT   NOT NULL AUTO_INCREMENT COMMENT '主键',
    `student_id` BIGINT   NOT NULL COMMENT '收藏学生 student_profile.id',
    `job_id`     BIGINT   NOT NULL COMMENT '收藏岗位 job.id',
    `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '收藏时间',
    PRIMARY KEY (`id`),
    UNIQUE KEY `uk_student_job` (`student_id`, `job_id`),
    KEY `idx_student` (`student_id`),
    KEY `idx_job` (`job_id`),
    CONSTRAINT `fk_favorite_student` FOREIGN KEY (`student_id`) REFERENCES `student_profile` (`id`),
    CONSTRAINT `fk_favorite_job` FOREIGN KEY (`job_id`) REFERENCES `job` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='收藏记录表';

-- ---------------------------------------------------------------------
-- 10. notice 公告表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `notice` (
    `id`           BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    `title`        VARCHAR(150) NOT NULL COMMENT '公告标题',
    `content`      TEXT         COMMENT '公告内容',
    `publisher_id` BIGINT       DEFAULT NULL COMMENT '发布人（管理员 user.id）',
    `status`       ENUM('on','off') NOT NULL DEFAULT 'on' COMMENT '上下架状态：上架/下架',
    `published_at` DATETIME     DEFAULT NULL COMMENT '发布时间',
    `created_at`   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    `updated_at`   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    PRIMARY KEY (`id`),
    KEY `idx_status` (`status`),
    KEY `idx_published_at` (`published_at`),
    CONSTRAINT `fk_notice_publisher` FOREIGN KEY (`publisher_id`) REFERENCES `user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='公告表';

-- ---------------------------------------------------------------------
-- 11. message 站内消息表
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `message` (
    `id`          BIGINT       NOT NULL AUTO_INCREMENT COMMENT '主键',
    `receiver_id` BIGINT       NOT NULL COMMENT '接收人 user.id',
    `type`        ENUM('enterprise_audit','job_audit','application_status') NOT NULL COMMENT '消息类型：企业审核/岗位审核/投递状态',
    `title`       VARCHAR(150) DEFAULT NULL COMMENT '消息标题',
    `content`     TEXT         COMMENT '消息内容',
    `is_read`      TINYINT(1)   NOT NULL DEFAULT 0 COMMENT '是否已读：0 未读 / 1 已读',
    `created_at`   DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    PRIMARY KEY (`id`),
    KEY `idx_receiver` (`receiver_id`),
    KEY `idx_is_read` (`is_read`),
    KEY `idx_type` (`type`),
    CONSTRAINT `fk_message_receiver` FOREIGN KEY (`receiver_id`) REFERENCES `user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='站内消息表';

-- =====================================================================
-- 脚本结束
-- =====================================================================
