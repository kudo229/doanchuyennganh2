-- 1. Tạo Database hỗ trợ tiếng Việt có dấu
CREATE DATABASE IF NOT EXISTS `meeting_ai` 
CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE `meeting_ai`;

-- 2. Bảng quản lý người dùng (Users)
CREATE TABLE IF NOT EXISTS `users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `username` VARCHAR(100) NOT NULL UNIQUE,
    `password_hash` VARCHAR(255) NOT NULL,
    `fullname` VARCHAR(255) NOT NULL,
    `dob` DATE NULL,
    `gender` ENUM('Nam', 'Nữ', 'Khác') DEFAULT 'Nam',
    `phone` VARCHAR(20) NOT NULL,
    `email` VARCHAR(255) NULL,
    `role` ENUM('user', 'admin') DEFAULT 'user',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_username` (`username`),
    INDEX `idx_role` (`role`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Bảng quản lý cuộc họp (Meetings)
CREATE TABLE IF NOT EXISTS `meetings` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NULL,
    `title` VARCHAR(255) NOT NULL DEFAULT 'Cuộc họp mới',
    `audio_filename` VARCHAR(255) NOT NULL,
    `audio_path` VARCHAR(500) NOT NULL,
    `duration_seconds` FLOAT DEFAULT 0.0,
    `status` ENUM('UPLOADED', 'PROCESSING', 'COMPLETED', 'FAILED') DEFAULT 'UPLOADED',
    `error_message` TEXT NULL,
    `summary` LONGTEXT NULL,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_meetings_user` FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE SET NULL,
    INDEX `idx_meeting_status` (`status`),
    INDEX `idx_meeting_user` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Bảng lưu kịch bản bóc băng từng câu theo người nói
CREATE TABLE IF NOT EXISTS `transcript_segments` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `meeting_id` INT NOT NULL,
    `speaker` VARCHAR(50) NOT NULL DEFAULT 'Người nói A',
    `start_time` FLOAT NOT NULL,
    `end_time` FLOAT NOT NULL,
    `text` TEXT NOT NULL,
    `sequence_order` INT NOT NULL DEFAULT 0,
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT `fk_segments_meeting` 
        FOREIGN KEY (`meeting_id`) REFERENCES `meetings`(`id`) 
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX `idx_meeting_time` (`meeting_id`, `start_time`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Bảng lưu danh sách việc cần làm bóc tách được (NER)
CREATE TABLE IF NOT EXISTS `action_items` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `meeting_id` INT NOT NULL,
    `assignee` VARCHAR(100) NOT NULL DEFAULT 'Chưa phân công',
    `task_description` TEXT NOT NULL,
    `deadline_raw` VARCHAR(255) NULL,
    `deadline_date` DATE NULL,
    `status` ENUM('TODO', 'IN_PROGRESS', 'DONE') DEFAULT 'TODO',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    `updated_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT `fk_actions_meeting` 
        FOREIGN KEY (`meeting_id`) REFERENCES `meetings`(`id`) 
        ON DELETE CASCADE ON UPDATE CASCADE,
    INDEX `idx_meeting_action` (`meeting_id`, `status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
