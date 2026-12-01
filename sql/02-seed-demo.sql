-- =====================================================================
-- 就业服务平台 · 种子数据初稿（V0）
-- 数据库：MySQL 8.x ｜ 依赖：01-schema-init.sql 已执行
-- 说明：
--   1. 本脚本为 V0 设计定稿产物；演示账号在 V1 正式灌入，岗位 / 投递等
--      业务数据在 V2 / V3 按计划补齐，本文件先提供骨架与示例口径。
--   2. 密码不存明文：下方 password_hash 为占位串，V1 启动时由后端按
--      初始密码 123456 加密生成后替换；禁止把明文密码写入本脚本。
--   3. 企业名称、联系方式均为脱敏示例，不对应真实单位。
-- =====================================================================

USE `jju_employment`;

-- ---------------------------------------------------------------------
-- 1. 岗位方向字典（category）
-- ---------------------------------------------------------------------
INSERT INTO `category` (`name`, `type`, `sort`, `status`) VALUES
('前端开发',   'direction', 1,  'active'),
('后端开发',   'direction', 2,  'active'),
('测试开发',   'direction', 3,  'active'),
('运维与部署', 'direction', 4,  'active'),
('算法工程师', 'direction', 5,  'active'),
('数据分析',   'direction', 6,  'active'),
('产品经理',   'direction', 7,  'active');

-- ---------------------------------------------------------------------
-- 2. 演示账号（初始密码 123456，哈希由 V1 后端生成替换）
--    占位哈希仅满足字段非空约束，不可用于真实登录
-- ---------------------------------------------------------------------
INSERT INTO `user` (`username`, `password_hash`, `role`, `phone`, `email`, `status`) VALUES
('stu001',  '$2a$10$PLACEHOLDER_REPLACE_BY_BACKEND_V1', 'student',  '13800000001', 'stu001@example.edu.cn', 'active'),
('ent001',  '$2a$10$PLACEHOLDER_REPLACE_BY_BACKEND_V1', 'enterprise','13800000002', 'ent001@example.com',    'active'),
('admin',   '$2a$10$PLACEHOLDER_REPLACE_BY_BACKEND_V1', 'admin',     '13800000000', 'admin@example.edu.cn',  'active');

-- ---------------------------------------------------------------------
-- 3. 邀请码示例（批次 2026001，有效期至 2027-12-31，可使用 100 次）
--    created_by 关联管理员账号 id（管理员为上面第 3 条插入）
-- ---------------------------------------------------------------------
INSERT INTO `invitation_code` (`code`, `batch_no`, `expire_at`, `max_uses`, `used_count`, `status`, `created_by`)
SELECT 'JJU2026001', 'BATCH2026001', '2027-12-31 23:59:59', 100, 0, 'active', `id`
FROM `user` WHERE `username` = 'admin' LIMIT 1;

-- ---------------------------------------------------------------------
-- 4. 学生档案示例：stu001（数据科学与大数据技术专业）
-- ---------------------------------------------------------------------
INSERT INTO `student_profile`
    (`user_id`, `student_no`, `name`, `college`, `major`, `grade`, `intend_city`, `intend_direction`,
     `salary_expect_min`, `salary_expect_max`, `self_introduction`)
SELECT `u`.`id`, '20240000001', '张同学', '计算机与大数据科学学院', '数据科学与大数据技术', '2024',
       '九江', '数据分析', 3000, 6000, '示例自我评价：掌握 Python、SQL 与基础数据可视化技能，意向数据分析方向。'
FROM `user` `u` WHERE `u`.`username` = 'stu001' LIMIT 1;

-- ---------------------------------------------------------------------
-- 5. 企业档案示例：ent001（脱敏，已审核通过）
-- ---------------------------------------------------------------------
INSERT INTO `enterprise`
    (`user_id`, `name`, `credit_code`, `intro`, `scale`, `industry`, `contact_person`, `contact_phone`,
     `audit_status`, `audit_remark`, `audited_by`, `audited_at`)
SELECT `u`.`id`, '九江某科技有限公司（脱敏示例）', '91360**** ******',
       '示例企业简介：从事软件开发与数据服务的小型科技公司（虚构）。', '100-500 人', '软件和信息技术服务业',
       '李老师', '139****0000', 'approved', '审核通过，示例企业。', `a`.`id`, NOW()
FROM `user` `u`
LEFT JOIN `user` `a` ON `a`.`username` = 'admin'
WHERE `u`.`username` = 'ent001' LIMIT 1;

-- ---------------------------------------------------------------------
-- 6. 岗位示例（V2 扩充至覆盖实习/校招/社招、多方向、多城市、多档薪资）
-- ---------------------------------------------------------------------
INSERT INTO `job`
    (`enterprise_id`, `title`, `job_type`, `direction`, `city`, `salary_min`, `salary_max`, `education`,
     `responsibility`, `requirement`, `audit_status`, `status`, `view_count`, `published_at`)
SELECT `e`.`id`, '数据分析实习生', 'internship', '数据分析', '九江', 2000, 4000, '本科在读',
       '示例职责：协助业务数据整理、报表制作与基础分析。',
       '示例要求：掌握 SQL、Python 基础；了解 Excel 与数据可视化工具。',
       'approved', 'on', 0, NOW()
FROM `enterprise` `e` WHERE `e`.`name` LIKE '九江某科技%' LIMIT 1;

-- ---------------------------------------------------------------------
-- 7. 公告示例
-- ---------------------------------------------------------------------
INSERT INTO `notice` (`title`, `content`, `publisher_id`, `status`, `published_at`)
SELECT '平台演示公告', '本平台为教学演示环境，岗位与企业信息均为脱敏示例，不构成真实招聘承诺。',
       `id`, 'on', NOW() FROM `user` WHERE `username` = 'admin' LIMIT 1;

-- =====================================================================
-- 脚本结束
-- =====================================================================
