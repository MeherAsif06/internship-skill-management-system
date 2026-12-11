-- ============================================================================
-- Internship & Skill Management System - MySQL Setup Script
-- ============================================================================
-- Run these commands as a MySQL administrator (e.g., root) in MySQL Workbench
-- or MySQL Command Line Client BEFORE starting the backend for the first time.
-- Replace 'your_secure_password_here' with your chosen password, and put the
-- exact same credentials in src/backend/.env
-- ============================================================================

CREATE DATABASE IF NOT EXISTS internship_skill_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'internship_dev'@'localhost'
    IDENTIFIED BY 'your_secure_password_here';

GRANT ALL PRIVILEGES ON internship_skill_db.*
    TO 'internship_dev'@'localhost';

FLUSH PRIVILEGES;
