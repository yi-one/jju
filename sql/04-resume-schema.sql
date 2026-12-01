-- V5 附件简历表（MySQL 8.x）
-- 与 backend/app/models/resume.py 对应；SQLAlchemy 启动时也会自动建表。
CREATE TABLE IF NOT EXISTS `resume_file` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `student_id` INT NOT NULL COMMENT '学生档案 id（student_profile.id）',
  `original_name` VARCHAR(200) NOT NULL COMMENT '上传时的原始文件名',
  `stored_path` VARCHAR(300) NOT NULL COMMENT '相对 backend/ 的存储路径',
  `content_type` VARCHAR(120) DEFAULT NULL,
  `file_size` INT NOT NULL DEFAULT 0 COMMENT '字节数',
  `is_current` TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否当前简历',
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_resume_student` (`student_id`),
  KEY `idx_resume_current` (`student_id`, `is_current`),
  CONSTRAINT `fk_resume_student` FOREIGN KEY (`student_id`) REFERENCES `student_profile` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='学生附件简历（V5）';
