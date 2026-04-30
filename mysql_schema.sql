-- MySQL Database Schema for One2One Tracker
-- Run this only after creating/selecting the 'one2one' database in DBeaver

CREATE TABLE IF NOT EXISTS `users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `name` VARCHAR(120) NOT NULL,
    `email` VARCHAR(120) UNIQUE NOT NULL,
    `password_hash` VARCHAR(255) NOT NULL,
    `role` VARCHAR(20) DEFAULT 'user',
    `photo_url` VARCHAR(255)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `one_to_ones` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NOT NULL,
    `month` VARCHAR(20) NOT NULL,
    `due_date` DATE NOT NULL,
    `status` VARCHAR(20) DEFAULT 'PENDING',
    `task_points` TEXT,
    `completion_comment` TEXT,
    `difficulties_comment` TEXT,
    `rating` INT,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `completed_at` DATETIME,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX `idx_user_id` ON `one_to_ones`(`user_id`);
CREATE INDEX `idx_month` ON `one_to_ones`(`month`);
CREATE INDEX `idx_status` ON `one_to_ones`(`status`);
CREATE INDEX `idx_due_date` ON `one_to_ones`(`due_date`);