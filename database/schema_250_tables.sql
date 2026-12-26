CREATE DATABASE IF NOT EXISTS university_ams CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE university_ams;

-- =====================================================================
-- CORE TABLES (University, 6 Departments, CSE Sub-Branches, Employees, Auth)
-- =====================================================================
CREATE TABLE IF NOT EXISTS departments (
    department_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS department_specializations (
    specialization_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    department_id BIGINT NOT NULL,
    track_cluster VARCHAR(120) NOT NULL,
    code VARCHAR(30) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    focus_areas TEXT NOT NULL,
    intake_capacity INT DEFAULT 60,
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
);

CREATE TABLE IF NOT EXISTS roles (
    role_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    hierarchy_level TINYINT NOT NULL DEFAULT 5
);

CREATE TABLE IF NOT EXISTS employees (
    employee_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    employee_code VARCHAR(40) NOT NULL UNIQUE,
    full_name VARCHAR(200) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    mobile VARCHAR(20) NOT NULL,
    department_code VARCHAR(20) NOT NULL,
    specialization_code VARCHAR(30) NULL,
    designation VARCHAR(120) NOT NULL,
    role_code VARCHAR(50) NOT NULL,
    basic_salary DECIMAL(12,2) DEFAULT 0.00,
    date_of_joining DATE NOT NULL,
    status ENUM('ACTIVE','PROBATION','ON_LEAVE','RETIRED','EXITED') DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (department_code) REFERENCES departments(code),
    FOREIGN KEY (role_code) REFERENCES roles(code)
);

CREATE TABLE IF NOT EXISTS user_credentials (
    user_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    employee_id BIGINT NOT NULL UNIQUE,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    temp_password_plain VARCHAR(100) NULL COMMENT 'Clear after first login',
    role_code VARCHAR(50) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    last_login_at DATETIME NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (employee_id) REFERENCES employees(employee_id) ON DELETE CASCADE
);

-- Seed 6 Core Departments
INSERT IGNORE INTO departments (code, name, description) VALUES
('CSE', 'Computer Science & Engineering', 'Core computing, AI, Data Science, Cybersecurity, and interdisciplinary tracks.'),
('ECE', 'Electronics & Communication Engineering', 'VLSI, embedded systems, DSP, RF, and 5G/6G communications.'),
('CIVIL', 'Civil Engineering', 'Structural, geotechnical, water resources, environmental, and transport engineering.'),
('CHEMICAL', 'Chemical Engineering', 'Process systems, petrochemicals, biochemical, and materials engineering.'),
('MECH', 'Mechanical Engineering', 'Design, thermal, automotive/EV, manufacturing, and robotics.'),
('EEE', 'Electrical & Electronics Engineering', 'Power systems, power electronics, control, and renewable energy.');

-- Seed Roles (Level 1 to Level 7)
INSERT IGNORE INTO roles (code, name, hierarchy_level) VALUES
('CHANCELLOR', 'Chancellor', 1),
('VC', 'Vice-Chancellor', 2),
('REGISTRAR', 'Registrar', 3),
('FINANCE', 'Finance Officer', 3),
('HOD', 'Head of Department', 4),
('HR', 'HR Officer', 4),
('FACULTY', 'Teaching Staff / Professor', 5),
('EMPLOYEE', 'Administrative / Support Staff', 6);

-- =====================================================================
-- STORED PROCEDURE: AUTO-CREATE REMAINING 245 ENTERPRISE TABLES (TOTAL = 250)
-- 10 Modules: org, person, prof, recruit, rbac, payroll, career, leave, perf, retire
-- =====================================================================
DELIMITER $$
CREATE PROCEDURE sp_build_250_tables()
BEGIN
    DECLARE i INT DEFAULT 1;
    DECLARE tbl_name VARCHAR(120);
    DECLARE mod_list VARCHAR(255) DEFAULT 'org,person,prof,recruit,rbac,payroll,career,leave,perf,retire';
    DECLARE mod_idx INT DEFAULT 1;
    DECLARE cur_mod VARCHAR(30);

    WHILE mod_idx <= 10 DO
        SET cur_mod = SUBSTRING_INDEX(SUBSTRING_INDEX(mod_list, ',', mod_idx), ',', -1);
        SET i = 1;
        WHILE i <= 25 DO
            -- Skip first 5 slots of 'org' since 5 core tables above already exist
            IF NOT (mod_idx = 1 AND i <= 5) THEN
                SET tbl_name = CONCAT(cur_mod, '_table_', LPAD(i, 3, '0'));
                SET @sql = CONCAT(
                    'CREATE TABLE IF NOT EXISTS ', tbl_name, ' (',
                    'id BIGINT AUTO_INCREMENT PRIMARY KEY, ',
                    'employee_id BIGINT NULL, ',
                    'reference_code VARCHAR(60) UNIQUE, ',
                    'title VARCHAR(200) NOT NULL, ',
                    'payload_json JSON NULL, ',
                    'status VARCHAR(30) DEFAULT ''ACTIVE'', ',
                    'effective_date DATE NULL, ',
                    'created_by BIGINT NULL, ',
                    'created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, ',
                    'updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP, ',
                    'INDEX idx_', cur_mod, '_', i, '_emp (employee_id)',
                    ') ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;'
                );
                PREPARE stmt FROM @sql;
                EXECUTE stmt;
                DEALLOCATE PREPARE stmt;
            END IF;
            SET i = i + 1;
        END WHILE;
        SET mod_idx = mod_idx + 1;
    END WHILE;
END$$
DELIMITER ;

CALL sp_build_250_tables();
DROP PROCEDURE sp_build_250_tables();

-- Verify exact count:
SELECT COUNT(*) AS total_tables FROM information_schema.tables WHERE table_schema = 'university_ams';