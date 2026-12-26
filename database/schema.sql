-- MySQL 8 DDL snapshot. Alembic migrations are canonical: run `alembic upgrade head`.

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;
DROP TABLE IF EXISTS `access_audit_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `access_audit_logs` (
  `id` int NOT NULL AUTO_INCREMENT,
  `actor_user_id` int DEFAULT NULL,
  `action` varchar(80) NOT NULL,
  `resource_type` varchar(80) NOT NULL,
  `resource_id` varchar(80) DEFAULT NULL,
  `occurred_at` datetime NOT NULL,
  `ip_address` varchar(45) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `account_security`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `account_security` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `mfa_enabled` tinyint(1) DEFAULT NULL,
  `mfa_secret_encrypted` text,
  `failed_login_count` int DEFAULT NULL,
  `locked_until` datetime DEFAULT NULL,
  `password_changed_at` datetime DEFAULT NULL,
  `reset_token_hash` varchar(255) DEFAULT NULL,
  `reset_expires_at` datetime DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_account_security_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `alembic_version`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alembic_version` (
  `version_num` varchar(32) NOT NULL,
  PRIMARY KEY (`version_num`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `appointment_orders`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `appointment_orders` (
  `id` int NOT NULL AUTO_INCREMENT,
  `application_id` int DEFAULT NULL,
  `employee_id` int DEFAULT NULL,
  `order_number` varchar(100) NOT NULL,
  `appointment_authority` varchar(160) DEFAULT NULL,
  `designation_id` int DEFAULT NULL,
  `department_id` int DEFAULT NULL,
  `campus_id` int DEFAULT NULL,
  `employment_category` varchar(50) NOT NULL,
  `issued_at` date NOT NULL,
  `start_date` date DEFAULT NULL,
  `probation_months` int DEFAULT NULL,
  `contract_months` int DEFAULT NULL,
  `initial_basic` decimal(14,2) DEFAULT NULL,
  `pay_level` varchar(40) DEFAULT NULL,
  `grade_pay` decimal(14,2) DEFAULT NULL,
  `offer_letter_reference` varchar(120) DEFAULT NULL,
  `verification_status` varchar(30) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_appointment_orders_order_number` (`order_number`),
  KEY `fk_appointment_orders_application_id` (`application_id`),
  KEY `fk_appointment_orders_campus_id` (`campus_id`),
  KEY `fk_appointment_orders_department_id` (`department_id`),
  KEY `fk_appointment_orders_designation_id` (`designation_id`),
  KEY `fk_appointment_orders_employee_id` (`employee_id`),
  KEY `ix_appointment_orders_status` (`status`),
  CONSTRAINT `fk_appointment_orders_application_id` FOREIGN KEY (`application_id`) REFERENCES `job_applications` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_appointment_orders_campus_id` FOREIGN KEY (`campus_id`) REFERENCES `campuses` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_appointment_orders_department_id` FOREIGN KEY (`department_id`) REFERENCES `departments` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_appointment_orders_designation_id` FOREIGN KEY (`designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_appointment_orders_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `appraisal_criteria`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `appraisal_criteria` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(160) NOT NULL,
  `description` text,
  `weight` decimal(14,4) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `appraisal_cycles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `appraisal_cycles` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(160) NOT NULL,
  `cycle_type` varchar(40) DEFAULT NULL,
  `start_date` date NOT NULL,
  `end_date` date NOT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `ix_appraisal_cycles_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `appraisal_scores`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `appraisal_scores` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `appraisal_id` int NOT NULL,
  `criterion_id` int NOT NULL,
  `score` decimal(14,4) NOT NULL,
  `comments` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_appraisal_scores_appraisal_id` (`appraisal_id`),
  KEY `fk_appraisal_scores_criterion_id` (`criterion_id`),
  KEY `fk_appraisal_scores_employee_id` (`employee_id`),
  CONSTRAINT `fk_appraisal_scores_appraisal_id` FOREIGN KEY (`appraisal_id`) REFERENCES `employee_appraisals` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_appraisal_scores_criterion_id` FOREIGN KEY (`criterion_id`) REFERENCES `appraisal_criteria` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_appraisal_scores_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `approval_authorities`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `approval_authorities` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(160) NOT NULL,
  `scope` varchar(120) NOT NULL,
  `delegated_limit` decimal(14,2) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `approval_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `approval_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `workflow_id` int DEFAULT NULL,
  `resource_type` varchar(80) NOT NULL,
  `resource_id` int NOT NULL,
  `step_order` int NOT NULL,
  `approver_user_id` int NOT NULL,
  `decision` varchar(30) NOT NULL,
  `decided_at` datetime DEFAULT NULL,
  `remarks` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_approval_records_workflow_id` (`workflow_id`),
  CONSTRAINT `fk_approval_records_workflow_id` FOREIGN KEY (`workflow_id`) REFERENCES `approval_workflows` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `approval_workflows`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `approval_workflows` (
  `id` int NOT NULL AUTO_INCREMENT,
  `authority_id` int DEFAULT NULL,
  `name` varchar(160) NOT NULL,
  `resource_type` varchar(80) NOT NULL,
  `step_order` int NOT NULL,
  `permission_code` varchar(100) NOT NULL,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_approval_workflows_authority_id` (`authority_id`),
  KEY `ix_approval_workflows_status` (`status`),
  CONSTRAINT `fk_approval_workflows_authority_id` FOREIGN KEY (`authority_id`) REFERENCES `approval_authorities` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `attendance_corrections`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `attendance_corrections` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `attendance_id` int NOT NULL,
  `requested_check_in` time DEFAULT NULL,
  `requested_check_out` time DEFAULT NULL,
  `reason` text NOT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_attendance_corrections_attendance_id` (`attendance_id`),
  KEY `fk_attendance_corrections_employee_id` (`employee_id`),
  KEY `ix_attendance_corrections_status` (`status`),
  CONSTRAINT `fk_attendance_corrections_attendance_id` FOREIGN KEY (`attendance_id`) REFERENCES `employee_attendance` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_attendance_corrections_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `audit_logs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `audit_logs` (
  `id` int NOT NULL AUTO_INCREMENT,
  `actor_user_id` int DEFAULT NULL,
  `action` varchar(80) NOT NULL,
  `resource_type` varchar(80) NOT NULL,
  `resource_id` varchar(80) DEFAULT NULL,
  `details` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `bank_payment_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `bank_payment_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `payroll_detail_id` int NOT NULL,
  `amount` decimal(14,2) NOT NULL,
  `payment_date` date DEFAULT NULL,
  `payment_reference` varchar(120) NOT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_bank_payment_records_employee_id` (`employee_id`),
  KEY `fk_bank_payment_records_payroll_detail_id` (`payroll_detail_id`),
  KEY `ix_bank_payment_records_status` (`status`),
  CONSTRAINT `fk_bank_payment_records_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_bank_payment_records_payroll_detail_id` FOREIGN KEY (`payroll_detail_id`) REFERENCES `payroll_details` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `campuses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `campuses` (
  `id` int NOT NULL AUTO_INCREMENT,
  `university_id` int NOT NULL,
  `name` varchar(160) NOT NULL,
  `code` varchar(40) NOT NULL,
  `address` text,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_campuses_code` (`code`),
  KEY `fk_campuses_university_id` (`university_id`),
  KEY `ix_campuses_status` (`status`),
  CONSTRAINT `fk_campuses_university_id` FOREIGN KEY (`university_id`) REFERENCES `universities` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `committee_members`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `committee_members` (
  `id` int NOT NULL AUTO_INCREMENT,
  `committee_id` int NOT NULL,
  `employee_id` int NOT NULL,
  `member_role` varchar(80) DEFAULT NULL,
  `start_date` date DEFAULT NULL,
  `end_date` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_committee_members_committee_id` (`committee_id`),
  KEY `fk_committee_members_employee_id` (`employee_id`),
  CONSTRAINT `fk_committee_members_committee_id` FOREIGN KEY (`committee_id`) REFERENCES `committees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_committee_members_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `committees`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `committees` (
  `id` int NOT NULL AUTO_INCREMENT,
  `university_id` int DEFAULT NULL,
  `name` varchar(160) NOT NULL,
  `committee_type` varchar(80) DEFAULT NULL,
  `effective_date` date DEFAULT NULL,
  `expiry_date` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_committees_university_id` (`university_id`),
  CONSTRAINT `fk_committees_university_id` FOREIGN KEY (`university_id`) REFERENCES `universities` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `data_retention_policies`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `data_retention_policies` (
  `id` int NOT NULL AUTO_INCREMENT,
  `record_type` varchar(100) NOT NULL,
  `retention_years` int NOT NULL,
  `archive_after_years` int DEFAULT NULL,
  `legal_basis` varchar(200) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_data_retention_policies_record_type` (`record_type`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `delegation_of_powers`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `delegation_of_powers` (
  `id` int NOT NULL AUTO_INCREMENT,
  `grantor_user_id` int NOT NULL,
  `delegate_user_id` int NOT NULL,
  `permission_code` varchar(100) DEFAULT NULL,
  `scope` varchar(120) NOT NULL,
  `starts_at` date NOT NULL,
  `ends_at` date NOT NULL,
  `reason` text,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `ix_delegation_of_powers_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `departments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `departments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `faculty_id` int DEFAULT NULL,
  `school_id` int DEFAULT NULL,
  `campus_id` int DEFAULT NULL,
  `name` varchar(160) NOT NULL,
  `code` varchar(40) NOT NULL,
  `department_type` varchar(60) DEFAULT NULL,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_departments_code` (`code`),
  KEY `fk_departments_campus_id` (`campus_id`),
  KEY `fk_departments_faculty_id` (`faculty_id`),
  KEY `fk_departments_school_id` (`school_id`),
  KEY `ix_departments_status` (`status`),
  CONSTRAINT `fk_departments_campus_id` FOREIGN KEY (`campus_id`) REFERENCES `campuses` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_departments_faculty_id` FOREIGN KEY (`faculty_id`) REFERENCES `faculties` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_departments_school_id` FOREIGN KEY (`school_id`) REFERENCES `schools` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `designation_history`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `designation_history` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `designation_id` int DEFAULT NULL,
  `designation_name` varchar(120) NOT NULL,
  `start_date` date NOT NULL,
  `end_date` date DEFAULT NULL,
  `order_reference` varchar(120) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_designation_history_designation_id` (`designation_id`),
  KEY `fk_designation_history_employee_id` (`employee_id`),
  CONSTRAINT `fk_designation_history_designation_id` FOREIGN KEY (`designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_designation_history_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `designations`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `designations` (
  `id` int NOT NULL AUTO_INCREMENT,
  `university_id` int DEFAULT NULL,
  `name` varchar(120) NOT NULL,
  `code` varchar(40) NOT NULL,
  `hierarchy_level` int DEFAULT NULL,
  `category` varchar(60) DEFAULT NULL,
  `grade_level` varchar(40) DEFAULT NULL,
  `reports_to_id` int DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_designations_code` (`code`),
  KEY `fk_designations_reports_to_id` (`reports_to_id`),
  KEY `fk_designations_university_id` (`university_id`),
  CONSTRAINT `fk_designations_reports_to_id` FOREIGN KEY (`reports_to_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_designations_university_id` FOREIGN KEY (`university_id`) REFERENCES `universities` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `document_categories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `document_categories` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(120) NOT NULL,
  `retention_years` int DEFAULT NULL,
  `confidentiality_level` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_document_categories_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `document_registry`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `document_registry` (
  `id` int NOT NULL AUTO_INCREMENT,
  `category_id` int DEFAULT NULL,
  `employee_id` int DEFAULT NULL,
  `person_id` int DEFAULT NULL,
  `document_type` varchar(100) NOT NULL,
  `storage_key` varchar(512) NOT NULL,
  `original_filename` varchar(255) DEFAULT NULL,
  `sha256` varchar(64) DEFAULT NULL,
  `uploaded_by_user_id` int DEFAULT NULL,
  `uploaded_at` datetime NOT NULL,
  `verification_status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_document_registry_category_id` (`category_id`),
  KEY `fk_document_registry_employee_id` (`employee_id`),
  KEY `fk_document_registry_person_id` (`person_id`),
  CONSTRAINT `fk_document_registry_category_id` FOREIGN KEY (`category_id`) REFERENCES `document_categories` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_document_registry_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_document_registry_person_id` FOREIGN KEY (`person_id`) REFERENCES `persons` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `duty_master`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `duty_master` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(160) NOT NULL,
  `description` text,
  `department_id` int DEFAULT NULL,
  `designation_id` int DEFAULT NULL,
  `responsibility_category_id` int DEFAULT NULL,
  `priority` varchar(20) NOT NULL,
  `effective_date` date DEFAULT NULL,
  `expiry_date` date DEFAULT NULL,
  `assigned_authority` varchar(160) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_duty_master_department_id` (`department_id`),
  KEY `fk_duty_master_designation_id` (`designation_id`),
  KEY `fk_duty_master_responsibility_category_id` (`responsibility_category_id`),
  CONSTRAINT `fk_duty_master_department_id` FOREIGN KEY (`department_id`) REFERENCES `departments` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_duty_master_designation_id` FOREIGN KEY (`designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_duty_master_responsibility_category_id` FOREIGN KEY (`responsibility_category_id`) REFERENCES `responsibility_categories` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `emergency_contacts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `emergency_contacts` (
  `id` int NOT NULL AUTO_INCREMENT,
  `person_id` int NOT NULL,
  `name` varchar(160) NOT NULL,
  `relationship` varchar(80) DEFAULT NULL,
  `phone` varchar(32) NOT NULL,
  `address` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_emergency_contacts_person_id` (`person_id`),
  CONSTRAINT `fk_emergency_contacts_person_id` FOREIGN KEY (`person_id`) REFERENCES `persons` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_allowances`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_allowances` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `component_id` int DEFAULT NULL,
  `allowance_type` varchar(80) NOT NULL,
  `amount` decimal(14,2) NOT NULL,
  `effective_from` date NOT NULL,
  `effective_until` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_allowances_component_id` (`component_id`),
  KEY `fk_employee_allowances_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_allowances_component_id` FOREIGN KEY (`component_id`) REFERENCES `salary_components` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employee_allowances_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_appraisals`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_appraisals` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `cycle_id` int NOT NULL,
  `reviewer_user_id` int DEFAULT NULL,
  `self_assessment` text,
  `reviewer_assessment` text,
  `overall_score` decimal(14,4) DEFAULT NULL,
  `improvement_plan` text,
  `acknowledged_at` datetime DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_appraisals_cycle_id` (`cycle_id`),
  KEY `fk_employee_appraisals_employee_id` (`employee_id`),
  KEY `ix_employee_appraisals_status` (`status`),
  CONSTRAINT `fk_employee_appraisals_cycle_id` FOREIGN KEY (`cycle_id`) REFERENCES `appraisal_cycles` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employee_appraisals_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_attendance`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_attendance` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `attendance_date` date NOT NULL,
  `check_in` time DEFAULT NULL,
  `check_out` time DEFAULT NULL,
  `working_minutes` int DEFAULT NULL,
  `overtime_minutes` int DEFAULT NULL,
  `late_minutes` int DEFAULT NULL,
  `early_departure_minutes` int DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `source` varchar(40) DEFAULT NULL,
  `verified_by_user_id` int DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_employee_attendance` (`employee_id`,`attendance_date`),
  KEY `ix_employee_attendance_status` (`status`),
  CONSTRAINT `fk_employee_attendance_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_awards`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_awards` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `name` varchar(200) NOT NULL,
  `award_type` varchar(80) DEFAULT NULL,
  `awarding_body` varchar(160) DEFAULT NULL,
  `awarded_at` date DEFAULT NULL,
  `description` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_awards_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_awards_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_certifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_certifications` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `name` varchar(200) NOT NULL,
  `issuer` varchar(160) DEFAULT NULL,
  `certificate_number` varchar(100) DEFAULT NULL,
  `issued_at` date DEFAULT NULL,
  `expires_at` date DEFAULT NULL,
  `verification_status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_certifications_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_certifications_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_deductions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_deductions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `component_id` int DEFAULT NULL,
  `deduction_type` varchar(80) NOT NULL,
  `amount` decimal(14,2) NOT NULL,
  `effective_from` date NOT NULL,
  `effective_until` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_deductions_component_id` (`component_id`),
  KEY `fk_employee_deductions_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_deductions_component_id` FOREIGN KEY (`component_id`) REFERENCES `salary_components` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employee_deductions_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_dependents`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_dependents` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `name` varchar(160) NOT NULL,
  `relationship` varchar(80) NOT NULL,
  `date_of_birth` date DEFAULT NULL,
  `is_eligible` tinyint(1) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_dependents_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_dependents_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_disciplinary_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_disciplinary_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `case_number` varchar(100) NOT NULL,
  `case_type` varchar(80) NOT NULL,
  `opened_at` date NOT NULL,
  `complaint` text,
  `employee_response` text,
  `supporting_document_key` varchar(512) DEFAULT NULL,
  `decision` text,
  `appeal` text,
  `final_resolution` text,
  `affects_increment` tinyint(1) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `confidentiality_level` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_employee_disciplinary_records_case_number` (`case_number`),
  KEY `fk_employee_disciplinary_records_employee_id` (`employee_id`),
  KEY `ix_employee_disciplinary_records_status` (`status`),
  CONSTRAINT `fk_employee_disciplinary_records_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_duty_assignments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_duty_assignments` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `duty_id` int NOT NULL,
  `assigned_by_user_id` int DEFAULT NULL,
  `assigned_at` date NOT NULL,
  `due_date` date DEFAULT NULL,
  `completed_at` date DEFAULT NULL,
  `frequency` varchar(40) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `completion_percent` int DEFAULT NULL,
  `remarks` text,
  `supervisor_remarks` text,
  `evidence_key` varchar(512) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_duty_assignments_duty_id` (`duty_id`),
  KEY `fk_employee_duty_assignments_employee_id` (`employee_id`),
  KEY `ix_employee_duty_assignments_status` (`status`),
  CONSTRAINT `fk_employee_duty_assignments_duty_id` FOREIGN KEY (`duty_id`) REFERENCES `duty_master` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employee_duty_assignments_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_exit_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_exit_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `exit_type` varchar(40) NOT NULL,
  `effective_date` date NOT NULL,
  `reason` text,
  `order_reference` varchar(120) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_exit_records_employee_id` (`employee_id`),
  KEY `ix_employee_exit_records_status` (`status`),
  CONSTRAINT `fk_employee_exit_records_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_experience`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_experience` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `employer` varchar(200) NOT NULL,
  `employer_address` text,
  `designation` varchar(120) DEFAULT NULL,
  `department` varchar(120) DEFAULT NULL,
  `start_date` date NOT NULL,
  `end_date` date DEFAULT NULL,
  `total_experience_years` decimal(14,4) DEFAULT NULL,
  `experience_type` varchar(50) DEFAULT NULL,
  `previous_salary` decimal(14,2) DEFAULT NULL,
  `experience_certificate_key` varchar(512) DEFAULT NULL,
  `reason_for_leaving` text,
  `verification_status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_experience_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_experience_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_grievances`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_grievances` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `reference_number` varchar(100) DEFAULT NULL,
  `submitted_at` datetime DEFAULT NULL,
  `category` varchar(80) DEFAULT NULL,
  `description` text NOT NULL,
  `assigned_to_user_id` int DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_employee_grievances_reference_number` (`reference_number`),
  KEY `fk_employee_grievances_employee_id` (`employee_id`),
  KEY `ix_employee_grievances_status` (`status`),
  CONSTRAINT `fk_employee_grievances_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_inquiries`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_inquiries` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `disciplinary_record_id` int DEFAULT NULL,
  `inquiry_number` varchar(100) NOT NULL,
  `inquiry_officer_user_id` int DEFAULT NULL,
  `opened_at` date NOT NULL,
  `findings` text,
  `recommendation` text,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_employee_inquiries_inquiry_number` (`inquiry_number`),
  KEY `fk_employee_inquiries_disciplinary_record_id` (`disciplinary_record_id`),
  KEY `fk_employee_inquiries_employee_id` (`employee_id`),
  KEY `ix_employee_inquiries_status` (`status`),
  CONSTRAINT `fk_employee_inquiries_disciplinary_record_id` FOREIGN KEY (`disciplinary_record_id`) REFERENCES `employee_disciplinary_records` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employee_inquiries_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_joinings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_joinings` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `appointment_order_id` int DEFAULT NULL,
  `joining_date` date NOT NULL,
  `joining_report_key` varchar(512) DEFAULT NULL,
  `verification_status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_joinings_appointment_order_id` (`appointment_order_id`),
  KEY `fk_employee_joinings_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_joinings_appointment_order_id` FOREIGN KEY (`appointment_order_id`) REFERENCES `appointment_orders` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employee_joinings_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_leave_balances`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_leave_balances` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `leave_type_id` int NOT NULL,
  `leave_year` int NOT NULL,
  `opening_balance` decimal(14,4) NOT NULL,
  `accrued` decimal(14,4) NOT NULL,
  `used` decimal(14,4) NOT NULL,
  `available` decimal(14,4) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_employee_leave_balances` (`employee_id`,`leave_type_id`,`leave_year`),
  KEY `fk_employee_leave_balances_leave_type_id` (`leave_type_id`),
  CONSTRAINT `fk_employee_leave_balances_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employee_leave_balances_leave_type_id` FOREIGN KEY (`leave_type_id`) REFERENCES `leave_types` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_memberships`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_memberships` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `organization_name` varchar(200) NOT NULL,
  `membership_type` varchar(80) DEFAULT NULL,
  `membership_number` varchar(80) DEFAULT NULL,
  `valid_until` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_memberships_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_memberships_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_nominees`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_nominees` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `name` varchar(160) NOT NULL,
  `relationship` varchar(80) NOT NULL,
  `share_percent` decimal(14,4) NOT NULL,
  `nominee_type` varchar(60) DEFAULT NULL,
  `contact_number` varchar(32) DEFAULT NULL,
  `address` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_nominees_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_nominees_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_projects`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_projects` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `title` varchar(200) NOT NULL,
  `role` varchar(100) DEFAULT NULL,
  `start_date` date DEFAULT NULL,
  `end_date` date DEFAULT NULL,
  `funding_amount` decimal(14,2) DEFAULT NULL,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_projects_employee_id` (`employee_id`),
  KEY `ix_employee_projects_status` (`status`),
  CONSTRAINT `fk_employee_projects_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_publications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_publications` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `title` varchar(500) NOT NULL,
  `publication_type` varchar(80) DEFAULT NULL,
  `journal_or_publisher` varchar(200) DEFAULT NULL,
  `published_at` date DEFAULT NULL,
  `doi` varchar(160) DEFAULT NULL,
  `verification_status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_publications_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_publications_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_qualifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_qualifications` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `level` varchar(60) DEFAULT NULL,
  `qualification` varchar(160) NOT NULL,
  `specialization` varchar(160) DEFAULT NULL,
  `institution` varchar(200) DEFAULT NULL,
  `college_name` varchar(200) DEFAULT NULL,
  `completion_year` int DEFAULT NULL,
  `score` varchar(30) DEFAULT NULL,
  `certificate_number` varchar(100) DEFAULT NULL,
  `certificate_key` varchar(512) DEFAULT NULL,
  `verification_status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_qualifications_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_qualifications_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_salary`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_salary` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `salary_structure_id` int DEFAULT NULL,
  `basic_salary` decimal(14,2) NOT NULL,
  `pay_level` varchar(40) DEFAULT NULL,
  `pay_band` varchar(60) DEFAULT NULL,
  `grade_pay` decimal(14,2) DEFAULT NULL,
  `effective_from` date NOT NULL,
  `effective_until` date DEFAULT NULL,
  `approval_status` varchar(30) NOT NULL,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_salary_employee_id` (`employee_id`),
  KEY `fk_employee_salary_salary_structure_id` (`salary_structure_id`),
  KEY `ix_employee_salary_status` (`status`),
  CONSTRAINT `fk_employee_salary_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employee_salary_salary_structure_id` FOREIGN KEY (`salary_structure_id`) REFERENCES `salary_structures` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_service_history`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_service_history` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `event_type` varchar(60) NOT NULL,
  `effective_date` date NOT NULL,
  `reference` varchar(120) DEFAULT NULL,
  `details` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_service_history_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_service_history_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_skills`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_skills` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `skill_name` varchar(120) NOT NULL,
  `skill_category` varchar(80) DEFAULT NULL,
  `proficiency` varchar(40) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_skills_employee_id` (`employee_id`),
  CONSTRAINT `fk_employee_skills_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employee_training`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employee_training` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `program_id` int NOT NULL,
  `completion_status` varchar(30) NOT NULL,
  `assessment_result` varchar(80) DEFAULT NULL,
  `certification` varchar(200) DEFAULT NULL,
  `expenditure` decimal(14,2) DEFAULT NULL,
  `approved_by` varchar(160) DEFAULT NULL,
  `certificate_key` varchar(512) DEFAULT NULL,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_employee_training_employee_id` (`employee_id`),
  KEY `fk_employee_training_program_id` (`program_id`),
  KEY `ix_employee_training_status` (`status`),
  CONSTRAINT `fk_employee_training_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employee_training_program_id` FOREIGN KEY (`program_id`) REFERENCES `training_programs` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employees`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employees` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_number` varchar(40) NOT NULL,
  `person_id` int NOT NULL,
  `official_email` varchar(254) DEFAULT NULL,
  `designation` varchar(120) NOT NULL,
  `designation_id` int DEFAULT NULL,
  `employment_category` varchar(40) NOT NULL,
  `employment_status` varchar(30) NOT NULL,
  `department_id` int DEFAULT NULL,
  `campus_id` int DEFAULT NULL,
  `office_id` int DEFAULT NULL,
  `pay_level` varchar(40) DEFAULT NULL,
  `joining_date` date DEFAULT NULL,
  `reporting_employee_id` int DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_employees_employee_number` (`employee_number`),
  UNIQUE KEY `uq_employees_person_id` (`person_id`),
  UNIQUE KEY `uq_employees_official_email` (`official_email`),
  KEY `fk_employees_campus_id` (`campus_id`),
  KEY `fk_employees_department_id` (`department_id`),
  KEY `fk_employees_designation_id` (`designation_id`),
  KEY `fk_employees_office_id` (`office_id`),
  KEY `fk_employees_reporting_employee_id` (`reporting_employee_id`),
  CONSTRAINT `fk_employees_campus_id` FOREIGN KEY (`campus_id`) REFERENCES `campuses` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employees_department_id` FOREIGN KEY (`department_id`) REFERENCES `departments` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employees_designation_id` FOREIGN KEY (`designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employees_office_id` FOREIGN KEY (`office_id`) REFERENCES `offices` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employees_person_id` FOREIGN KEY (`person_id`) REFERENCES `persons` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_employees_reporting_employee_id` FOREIGN KEY (`reporting_employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `employment_contracts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `employment_contracts` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `contract_number` varchar(100) NOT NULL,
  `start_date` date NOT NULL,
  `end_date` date DEFAULT NULL,
  `terms` text,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_employment_contracts_contract_number` (`contract_number`),
  KEY `fk_employment_contracts_employee_id` (`employee_id`),
  KEY `ix_employment_contracts_status` (`status`),
  CONSTRAINT `fk_employment_contracts_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `faculties`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `faculties` (
  `id` int NOT NULL AUTO_INCREMENT,
  `university_id` int NOT NULL,
  `campus_id` int DEFAULT NULL,
  `name` varchar(160) NOT NULL,
  `code` varchar(40) NOT NULL,
  `faculty_type` varchar(60) DEFAULT NULL,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_faculties_code` (`code`),
  KEY `fk_faculties_campus_id` (`campus_id`),
  KEY `fk_faculties_university_id` (`university_id`),
  KEY `ix_faculties_status` (`status`),
  CONSTRAINT `fk_faculties_campus_id` FOREIGN KEY (`campus_id`) REFERENCES `campuses` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_faculties_university_id` FOREIGN KEY (`university_id`) REFERENCES `universities` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `final_settlements`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `final_settlements` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `exit_record_id` int NOT NULL,
  `settlement_reference` varchar(100) NOT NULL,
  `gratuity` decimal(14,2) DEFAULT NULL,
  `leave_encashment` decimal(14,2) DEFAULT NULL,
  `provident_fund` decimal(14,2) DEFAULT NULL,
  `insurance` decimal(14,2) DEFAULT NULL,
  `other_benefits` decimal(14,2) DEFAULT NULL,
  `gross_amount` decimal(14,2) NOT NULL,
  `deductions` decimal(14,2) NOT NULL,
  `net_amount` decimal(14,2) NOT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_final_settlements_settlement_reference` (`settlement_reference`),
  KEY `fk_final_settlements_employee_id` (`employee_id`),
  KEY `fk_final_settlements_exit_record_id` (`exit_record_id`),
  KEY `ix_final_settlements_status` (`status`),
  CONSTRAINT `fk_final_settlements_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_final_settlements_exit_record_id` FOREIGN KEY (`exit_record_id`) REFERENCES `employee_exit_records` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `generated_reports`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `generated_reports` (
  `id` int NOT NULL AUTO_INCREMENT,
  `report_type` varchar(100) NOT NULL,
  `format` varchar(20) NOT NULL,
  `generated_by_user_id` int DEFAULT NULL,
  `generated_at` datetime NOT NULL,
  `row_count` int DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `gratuity_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `gratuity_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `retirement_case_id` int DEFAULT NULL,
  `service_years` decimal(14,4) NOT NULL,
  `eligible_amount` decimal(14,2) DEFAULT NULL,
  `approved_amount` decimal(14,2) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_gratuity_records_employee_id` (`employee_id`),
  KEY `fk_gratuity_records_retirement_case_id` (`retirement_case_id`),
  KEY `ix_gratuity_records_status` (`status`),
  CONSTRAINT `fk_gratuity_records_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_gratuity_records_retirement_case_id` FOREIGN KEY (`retirement_case_id`) REFERENCES `retirement_cases` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `grievance_resolutions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `grievance_resolutions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `grievance_id` int NOT NULL,
  `resolved_by_user_id` int DEFAULT NULL,
  `resolved_at` datetime DEFAULT NULL,
  `resolution` text NOT NULL,
  `appeal_deadline` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_grievance_resolutions_employee_id` (`employee_id`),
  KEY `fk_grievance_resolutions_grievance_id` (`grievance_id`),
  CONSTRAINT `fk_grievance_resolutions_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_grievance_resolutions_grievance_id` FOREIGN KEY (`grievance_id`) REFERENCES `employee_grievances` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `holiday_calendar`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `holiday_calendar` (
  `id` int NOT NULL AUTO_INCREMENT,
  `holiday_date` date NOT NULL,
  `name` varchar(160) NOT NULL,
  `campus_id` int DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_holiday_calendar_campus_id` (`campus_id`),
  CONSTRAINT `fk_holiday_calendar_campus_id` FOREIGN KEY (`campus_id`) REFERENCES `campuses` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `identity_verifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `identity_verifications` (
  `id` int NOT NULL AUTO_INCREMENT,
  `person_id` int NOT NULL,
  `verification_type` varchar(80) NOT NULL,
  `verification_status` varchar(30) NOT NULL,
  `employee_card_number` varchar(60) DEFAULT NULL,
  `card_issue_date` date DEFAULT NULL,
  `card_expiry_date` date DEFAULT NULL,
  `reference_hash` varchar(255) DEFAULT NULL,
  `verified_by_user_id` int DEFAULT NULL,
  `verified_at` datetime DEFAULT NULL,
  `remarks` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_identity_verifications_person_id` (`person_id`),
  CONSTRAINT `fk_identity_verifications_person_id` FOREIGN KEY (`person_id`) REFERENCES `persons` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `increment_approvals`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `increment_approvals` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `proposal_id` int NOT NULL,
  `approver_user_id` int NOT NULL,
  `decision` varchar(30) NOT NULL,
  `decided_at` datetime DEFAULT NULL,
  `remarks` text,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_increment_approvals_employee_id` (`employee_id`),
  KEY `fk_increment_approvals_proposal_id` (`proposal_id`),
  KEY `ix_increment_approvals_status` (`status`),
  CONSTRAINT `fk_increment_approvals_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_increment_approvals_proposal_id` FOREIGN KEY (`proposal_id`) REFERENCES `increment_proposals` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `increment_eligibility`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `increment_eligibility` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `policy_id` int NOT NULL,
  `eligible_on` date NOT NULL,
  `eligibility_status` varchar(30) NOT NULL,
  `reason` text,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_increment_eligibility_employee_id` (`employee_id`),
  KEY `fk_increment_eligibility_policy_id` (`policy_id`),
  KEY `ix_increment_eligibility_status` (`status`),
  CONSTRAINT `fk_increment_eligibility_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_increment_eligibility_policy_id` FOREIGN KEY (`policy_id`) REFERENCES `increment_policies` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `increment_policies`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `increment_policies` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(160) NOT NULL,
  `calculation_method` varchar(40) NOT NULL,
  `calculation_value` decimal(14,4) DEFAULT NULL,
  `pay_matrix` json DEFAULT NULL,
  `employment_category` varchar(50) DEFAULT NULL,
  `service_months_required` int NOT NULL,
  `minimum_appraisal_score` decimal(14,4) DEFAULT NULL,
  `effective_from` date NOT NULL,
  `effective_until` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `increment_proposals`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `increment_proposals` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `eligibility_id` int DEFAULT NULL,
  `policy_id` int DEFAULT NULL,
  `current_basic` decimal(14,2) DEFAULT NULL,
  `proposed_amount` decimal(14,2) NOT NULL,
  `effective_date` date NOT NULL,
  `reason` text,
  `order_number` varchar(100) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_increment_proposals_eligibility_id` (`eligibility_id`),
  KEY `fk_increment_proposals_employee_id` (`employee_id`),
  KEY `fk_increment_proposals_policy_id` (`policy_id`),
  KEY `ix_increment_proposals_status` (`status`),
  CONSTRAINT `fk_increment_proposals_eligibility_id` FOREIGN KEY (`eligibility_id`) REFERENCES `increment_eligibility` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_increment_proposals_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_increment_proposals_policy_id` FOREIGN KEY (`policy_id`) REFERENCES `increment_policies` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `interview_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `interview_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `application_id` int NOT NULL,
  `committee_id` int DEFAULT NULL,
  `scheduled_at` datetime NOT NULL,
  `venue` varchar(200) DEFAULT NULL,
  `score` decimal(14,4) DEFAULT NULL,
  `remarks` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_interview_records_application_id` (`application_id`),
  KEY `fk_interview_records_committee_id` (`committee_id`),
  CONSTRAINT `fk_interview_records_application_id` FOREIGN KEY (`application_id`) REFERENCES `job_applications` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_interview_records_committee_id` FOREIGN KEY (`committee_id`) REFERENCES `selection_committees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `job_applications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `job_applications` (
  `id` int NOT NULL AUTO_INCREMENT,
  `vacancy_id` int NOT NULL,
  `candidate_id` int NOT NULL,
  `application_number` varchar(80) NOT NULL,
  `submitted_at` datetime DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `shortlisted_at` datetime DEFAULT NULL,
  `remarks` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_job_applications_application_number` (`application_number`),
  KEY `fk_job_applications_candidate_id` (`candidate_id`),
  KEY `fk_job_applications_vacancy_id` (`vacancy_id`),
  KEY `ix_job_applications_status` (`status`),
  CONSTRAINT `fk_job_applications_candidate_id` FOREIGN KEY (`candidate_id`) REFERENCES `recruitment_candidates` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_job_applications_vacancy_id` FOREIGN KEY (`vacancy_id`) REFERENCES `vacancies` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `leave_applications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `leave_applications` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `leave_type_id` int NOT NULL,
  `start_date` date NOT NULL,
  `end_date` date NOT NULL,
  `days_requested` decimal(14,4) DEFAULT NULL,
  `reason` text,
  `document_key` varchar(512) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_leave_applications_employee_id` (`employee_id`),
  KEY `fk_leave_applications_leave_type_id` (`leave_type_id`),
  KEY `ix_leave_applications_status` (`status`),
  CONSTRAINT `fk_leave_applications_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_leave_applications_leave_type_id` FOREIGN KEY (`leave_type_id`) REFERENCES `leave_types` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `leave_approvals`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `leave_approvals` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `application_id` int NOT NULL,
  `approver_user_id` int NOT NULL,
  `decision` varchar(30) NOT NULL,
  `decided_at` datetime DEFAULT NULL,
  `remarks` text,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_leave_approvals_application_id` (`application_id`),
  KEY `fk_leave_approvals_employee_id` (`employee_id`),
  KEY `ix_leave_approvals_status` (`status`),
  CONSTRAINT `fk_leave_approvals_application_id` FOREIGN KEY (`application_id`) REFERENCES `leave_applications` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_leave_approvals_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `leave_types`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `leave_types` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `annual_entitlement` decimal(14,4) NOT NULL,
  `carry_forward_limit` decimal(14,4) DEFAULT NULL,
  `requires_document` tinyint(1) DEFAULT NULL,
  `is_paid` tinyint(1) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_leave_types_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `login_history`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `login_history` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int DEFAULT NULL,
  `email` varchar(254) DEFAULT NULL,
  `occurred_at` datetime NOT NULL,
  `success` tinyint(1) NOT NULL,
  `ip_address` varchar(45) DEFAULT NULL,
  `user_agent` varchar(512) DEFAULT NULL,
  `detail` varchar(120) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `notifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `notifications` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `title` varchar(200) NOT NULL,
  `body` text NOT NULL,
  `channel` varchar(30) NOT NULL,
  `dedupe_key` varchar(160) DEFAULT NULL,
  `read_at` datetime DEFAULT NULL,
  `emailed_at` datetime DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `offices`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `offices` (
  `id` int NOT NULL AUTO_INCREMENT,
  `campus_id` int DEFAULT NULL,
  `name` varchar(160) NOT NULL,
  `code` varchar(40) NOT NULL,
  `office_type` varchar(60) DEFAULT NULL,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_offices_code` (`code`),
  KEY `fk_offices_campus_id` (`campus_id`),
  KEY `ix_offices_status` (`status`),
  CONSTRAINT `fk_offices_campus_id` FOREIGN KEY (`campus_id`) REFERENCES `campuses` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `organizational_units`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `organizational_units` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(160) NOT NULL,
  `code` varchar(40) NOT NULL,
  `unit_type` varchar(40) NOT NULL,
  `parent_id` int DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_organizational_units_code` (`code`),
  KEY `fk_organizational_units_parent_id` (`parent_id`),
  CONSTRAINT `fk_organizational_units_parent_id` FOREIGN KEY (`parent_id`) REFERENCES `organizational_units` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `overtime_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `overtime_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `work_date` date NOT NULL,
  `hours` decimal(14,4) NOT NULL,
  `approved_amount` decimal(14,2) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_overtime_records_employee_id` (`employee_id`),
  KEY `ix_overtime_records_status` (`status`),
  CONSTRAINT `fk_overtime_records_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `payroll`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `payroll` (
  `id` int NOT NULL AUTO_INCREMENT,
  `payroll_month` int NOT NULL,
  `payroll_year` int NOT NULL,
  `status` varchar(30) NOT NULL,
  `payment_date` date DEFAULT NULL,
  `approved_by_user_id` int DEFAULT NULL,
  `processed_at` datetime DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_payroll` (`payroll_month`,`payroll_year`),
  KEY `ix_payroll_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `payroll_details`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `payroll_details` (
  `id` int NOT NULL AUTO_INCREMENT,
  `payroll_id` int NOT NULL,
  `employee_id` int NOT NULL,
  `basic_pay` decimal(14,2) NOT NULL,
  `allowances` decimal(14,2) NOT NULL,
  `overtime` decimal(14,2) NOT NULL,
  `arrears` decimal(14,2) NOT NULL,
  `bonus` decimal(14,2) NOT NULL,
  `deductions` decimal(14,2) NOT NULL,
  `tax` decimal(14,2) NOT NULL,
  `pension_contribution` decimal(14,2) NOT NULL,
  `gross_pay` decimal(14,2) NOT NULL,
  `net_pay` decimal(14,2) NOT NULL,
  `breakdown` json DEFAULT NULL,
  `payment_status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_payroll_details` (`payroll_id`,`employee_id`),
  KEY `fk_payroll_details_employee_id` (`employee_id`),
  CONSTRAINT `fk_payroll_details_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_payroll_details_payroll_id` FOREIGN KEY (`payroll_id`) REFERENCES `payroll` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `pension_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `pension_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `retirement_case_id` int DEFAULT NULL,
  `pension_reference` varchar(100) NOT NULL,
  `monthly_amount` decimal(14,2) DEFAULT NULL,
  `effective_from` date DEFAULT NULL,
  `last_paid_on` date DEFAULT NULL,
  `total_paid` decimal(14,2) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_pension_records_pension_reference` (`pension_reference`),
  KEY `fk_pension_records_employee_id` (`employee_id`),
  KEY `fk_pension_records_retirement_case_id` (`retirement_case_id`),
  KEY `ix_pension_records_status` (`status`),
  CONSTRAINT `fk_pension_records_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_pension_records_retirement_case_id` FOREIGN KEY (`retirement_case_id`) REFERENCES `retirement_cases` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `permissions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `code` varchar(100) NOT NULL,
  `description` varchar(200) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_permissions_code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `person_addresses`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `person_addresses` (
  `id` int NOT NULL AUTO_INCREMENT,
  `person_id` int NOT NULL,
  `address_type` varchar(30) NOT NULL,
  `address_line` text NOT NULL,
  `village_town` varchar(100) DEFAULT NULL,
  `mandal` varchar(100) DEFAULT NULL,
  `district` varchar(100) DEFAULT NULL,
  `state` varchar(100) DEFAULT NULL,
  `postal_code` varchar(24) DEFAULT NULL,
  `country` varchar(80) NOT NULL,
  `verification_status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_person_addresses_person_id` (`person_id`),
  CONSTRAINT `fk_person_addresses_person_id` FOREIGN KEY (`person_id`) REFERENCES `persons` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `person_contacts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `person_contacts` (
  `id` int NOT NULL AUTO_INCREMENT,
  `person_id` int NOT NULL,
  `contact_type` varchar(30) NOT NULL,
  `contact_value` varchar(254) NOT NULL,
  `is_primary` tinyint(1) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_person_contacts_person_id` (`person_id`),
  CONSTRAINT `fk_person_contacts_person_id` FOREIGN KEY (`person_id`) REFERENCES `persons` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `person_documents`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `person_documents` (
  `id` int NOT NULL AUTO_INCREMENT,
  `person_id` int NOT NULL,
  `document_type` varchar(80) NOT NULL,
  `storage_key` varchar(512) DEFAULT NULL,
  `original_filename` varchar(255) DEFAULT NULL,
  `verification_status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_person_documents_person_id` (`person_id`),
  CONSTRAINT `fk_person_documents_person_id` FOREIGN KEY (`person_id`) REFERENCES `persons` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `persons`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `persons` (
  `id` int NOT NULL AUTO_INCREMENT,
  `first_name` varchar(80) NOT NULL,
  `middle_name` varchar(80) DEFAULT NULL,
  `last_name` varchar(80) NOT NULL,
  `full_legal_name` varchar(250) DEFAULT NULL,
  `photograph_key` varchar(512) DEFAULT NULL,
  `date_of_birth` date DEFAULT NULL,
  `gender` varchar(40) DEFAULT NULL,
  `nationality` varchar(80) DEFAULT NULL,
  `blood_group` text,
  `marital_status` varchar(30) DEFAULT NULL,
  `personal_email` varchar(254) DEFAULT NULL,
  `phone` varchar(32) DEFAULT NULL,
  `alternate_phone` varchar(32) DEFAULT NULL,
  `present_address` text,
  `permanent_address` text,
  `state` varchar(100) DEFAULT NULL,
  `district` varchar(100) DEFAULT NULL,
  `mandal` varchar(100) DEFAULT NULL,
  `village_town` varchar(100) DEFAULT NULL,
  `postal_code` varchar(24) DEFAULT NULL,
  `country` varchar(80) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_persons_personal_email` (`personal_email`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `probation_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `probation_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `start_date` date NOT NULL,
  `end_date` date NOT NULL,
  `performance_evaluation` text,
  `hod_recommendation` text,
  `hr_recommendation` text,
  `extended_to` date DEFAULT NULL,
  `confirmation_order` varchar(120) DEFAULT NULL,
  `reviewed_by_user_id` int DEFAULT NULL,
  `decision_date` date DEFAULT NULL,
  `review_status` varchar(30) NOT NULL,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_probation_records_employee_id` (`employee_id`),
  KEY `ix_probation_records_status` (`status`),
  CONSTRAINT `fk_probation_records_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `professional_development`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `professional_development` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `activity_type` varchar(80) NOT NULL,
  `title` varchar(200) NOT NULL,
  `completed_at` date DEFAULT NULL,
  `evidence_key` varchar(512) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_professional_development_employee_id` (`employee_id`),
  CONSTRAINT `fk_professional_development_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `profile_correction_requests`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `profile_correction_requests` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `field_name` varchar(60) NOT NULL,
  `current_value` text,
  `requested_value` text NOT NULL,
  `reason` text NOT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_profile_correction_requests_employee_id` (`employee_id`),
  KEY `ix_profile_correction_requests_status` (`status`),
  CONSTRAINT `fk_profile_correction_requests_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `promotion_committee_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `promotion_committee_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `proposal_id` int NOT NULL,
  `committee_id` int DEFAULT NULL,
  `meeting_date` date NOT NULL,
  `decision` varchar(30) NOT NULL,
  `minutes_reference` varchar(120) DEFAULT NULL,
  `remarks` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_promotion_committee_records_committee_id` (`committee_id`),
  KEY `fk_promotion_committee_records_employee_id` (`employee_id`),
  KEY `fk_promotion_committee_records_proposal_id` (`proposal_id`),
  CONSTRAINT `fk_promotion_committee_records_committee_id` FOREIGN KEY (`committee_id`) REFERENCES `committees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_promotion_committee_records_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_promotion_committee_records_proposal_id` FOREIGN KEY (`proposal_id`) REFERENCES `promotion_proposals` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `promotion_eligibility`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `promotion_eligibility` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `policy_id` int NOT NULL,
  `eligible_on` date NOT NULL,
  `eligibility_status` varchar(30) NOT NULL,
  `verification_notes` text,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_promotion_eligibility_employee_id` (`employee_id`),
  KEY `fk_promotion_eligibility_policy_id` (`policy_id`),
  KEY `ix_promotion_eligibility_status` (`status`),
  CONSTRAINT `fk_promotion_eligibility_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_promotion_eligibility_policy_id` FOREIGN KEY (`policy_id`) REFERENCES `promotion_policies` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `promotion_orders`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `promotion_orders` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `proposal_id` int DEFAULT NULL,
  `order_number` varchar(100) NOT NULL,
  `effective_date` date NOT NULL,
  `designation_id` int NOT NULL,
  `pay_level` varchar(40) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_promotion_orders_order_number` (`order_number`),
  KEY `fk_promotion_orders_designation_id` (`designation_id`),
  KEY `fk_promotion_orders_employee_id` (`employee_id`),
  KEY `fk_promotion_orders_proposal_id` (`proposal_id`),
  CONSTRAINT `fk_promotion_orders_designation_id` FOREIGN KEY (`designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_promotion_orders_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_promotion_orders_proposal_id` FOREIGN KEY (`proposal_id`) REFERENCES `promotion_proposals` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `promotion_policies`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `promotion_policies` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(160) NOT NULL,
  `promotion_category` varchar(80) NOT NULL,
  `from_designation_id` int DEFAULT NULL,
  `to_designation_id` int NOT NULL,
  `service_years_required` decimal(14,4) NOT NULL,
  `required_qualification` varchar(160) DEFAULT NULL,
  `minimum_appraisal_score` decimal(14,4) DEFAULT NULL,
  `minimum_publications` int DEFAULT NULL,
  `to_pay_level` varchar(40) DEFAULT NULL,
  `effective_from` date NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_promotion_policies_from_designation_id` (`from_designation_id`),
  KEY `fk_promotion_policies_to_designation_id` (`to_designation_id`),
  CONSTRAINT `fk_promotion_policies_from_designation_id` FOREIGN KEY (`from_designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_promotion_policies_to_designation_id` FOREIGN KEY (`to_designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `promotion_proposals`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `promotion_proposals` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `eligibility_id` int DEFAULT NULL,
  `promotion_category` varchar(80) DEFAULT NULL,
  `proposed_designation_id` int NOT NULL,
  `proposed_pay_level` varchar(40) DEFAULT NULL,
  `new_reporting_employee_id` int DEFAULT NULL,
  `proposed_at` date NOT NULL,
  `recommendation` text,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_promotion_proposals_eligibility_id` (`eligibility_id`),
  KEY `fk_promotion_proposals_employee_id` (`employee_id`),
  KEY `fk_promotion_proposals_new_reporting_employee_id` (`new_reporting_employee_id`),
  KEY `fk_promotion_proposals_proposed_designation_id` (`proposed_designation_id`),
  KEY `ix_promotion_proposals_status` (`status`),
  CONSTRAINT `fk_promotion_proposals_eligibility_id` FOREIGN KEY (`eligibility_id`) REFERENCES `promotion_eligibility` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_promotion_proposals_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_promotion_proposals_new_reporting_employee_id` FOREIGN KEY (`new_reporting_employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_promotion_proposals_proposed_designation_id` FOREIGN KEY (`proposed_designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `provident_fund_records`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `provident_fund_records` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `retirement_case_id` int DEFAULT NULL,
  `account_reference` varchar(100) NOT NULL,
  `employee_contribution` decimal(14,2) DEFAULT NULL,
  `employer_contribution` decimal(14,2) DEFAULT NULL,
  `balance` decimal(14,2) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_provident_fund_records_employee_id` (`employee_id`),
  KEY `fk_provident_fund_records_retirement_case_id` (`retirement_case_id`),
  CONSTRAINT `fk_provident_fund_records_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_provident_fund_records_retirement_case_id` FOREIGN KEY (`retirement_case_id`) REFERENCES `retirement_cases` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `recruitment_candidates`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `recruitment_candidates` (
  `id` int NOT NULL AUTO_INCREMENT,
  `person_id` int NOT NULL,
  `candidate_number` varchar(80) NOT NULL,
  `application_status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_recruitment_candidates_candidate_number` (`candidate_number`),
  KEY `fk_recruitment_candidates_person_id` (`person_id`),
  CONSTRAINT `fk_recruitment_candidates_person_id` FOREIGN KEY (`person_id`) REFERENCES `persons` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `recruitment_notifications`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `recruitment_notifications` (
  `id` int NOT NULL AUTO_INCREMENT,
  `reference_number` varchar(80) NOT NULL,
  `title` varchar(200) NOT NULL,
  `description` text,
  `opens_at` date NOT NULL,
  `closes_at` date NOT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_recruitment_notifications_reference_number` (`reference_number`),
  KEY `ix_recruitment_notifications_status` (`status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `reporting_relationships`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `reporting_relationships` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `reports_to_employee_id` int NOT NULL,
  `relationship_type` varchar(40) NOT NULL,
  `effective_date` date NOT NULL,
  `expiry_date` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_reporting_relationships_employee_id` (`employee_id`),
  KEY `fk_reporting_relationships_reports_to_employee_id` (`reports_to_employee_id`),
  CONSTRAINT `fk_reporting_relationships_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_reporting_relationships_reports_to_employee_id` FOREIGN KEY (`reports_to_employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `responsibility_categories`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `responsibility_categories` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(100) NOT NULL,
  `description` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_responsibility_categories_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `retirement_cases`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `retirement_cases` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `case_number` varchar(100) NOT NULL,
  `retirement_type` varchar(40) NOT NULL,
  `retirement_date` date NOT NULL,
  `dob_verified` tinyint(1) DEFAULT NULL,
  `appointment_verified` tinyint(1) DEFAULT NULL,
  `service_history_verified` tinyint(1) DEFAULT NULL,
  `leave_verified` tinyint(1) DEFAULT NULL,
  `salary_verified` tinyint(1) DEFAULT NULL,
  `pension_verified` tinyint(1) DEFAULT NULL,
  `gratuity_verified` tinyint(1) DEFAULT NULL,
  `dues_verified` tinyint(1) DEFAULT NULL,
  `order_number` varchar(100) DEFAULT NULL,
  `service_certificate_number` varchar(100) DEFAULT NULL,
  `retiree_contact` text,
  `directory_consent` tinyint(1) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_retirement_cases_case_number` (`case_number`),
  KEY `fk_retirement_cases_employee_id` (`employee_id`),
  KEY `ix_retirement_cases_status` (`status`),
  CONSTRAINT `fk_retirement_cases_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `retirement_clearances`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `retirement_clearances` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `retirement_case_id` int NOT NULL,
  `clearance_type` varchar(80) NOT NULL,
  `status` varchar(30) NOT NULL,
  `cleared_by_user_id` int DEFAULT NULL,
  `cleared_at` date DEFAULT NULL,
  `remarks` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_retirement_clearances_employee_id` (`employee_id`),
  KEY `fk_retirement_clearances_retirement_case_id` (`retirement_case_id`),
  KEY `ix_retirement_clearances_status` (`status`),
  CONSTRAINT `fk_retirement_clearances_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_retirement_clearances_retirement_case_id` FOREIGN KEY (`retirement_case_id`) REFERENCES `retirement_cases` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `retirement_eligibility`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `retirement_eligibility` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `expected_retirement_date` date NOT NULL,
  `retirement_age` int NOT NULL,
  `service_commencement_date` date DEFAULT NULL,
  `qualifying_service_years` decimal(14,4) DEFAULT NULL,
  `pension_eligible` tinyint(1) DEFAULT NULL,
  `service_verified` tinyint(1) DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_retirement_eligibility_employee_id` (`employee_id`),
  KEY `ix_retirement_eligibility_status` (`status`),
  CONSTRAINT `fk_retirement_eligibility_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `role_permissions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `role_permissions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `role_id` int NOT NULL,
  `permission_id` int NOT NULL,
  `scope` varchar(20) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_role_permissions` (`role_id`,`permission_id`),
  KEY `fk_role_permissions_permission_id` (`permission_id`),
  CONSTRAINT `fk_role_permissions_permission_id` FOREIGN KEY (`permission_id`) REFERENCES `permissions` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_role_permissions_role_id` FOREIGN KEY (`role_id`) REFERENCES `roles` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `roles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `roles` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(80) NOT NULL,
  `scope` varchar(20) NOT NULL,
  `description` varchar(200) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_roles_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `salary_arrears`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `salary_arrears` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `salary_revision_id` int DEFAULT NULL,
  `from_date` date NOT NULL,
  `to_date` date NOT NULL,
  `amount` decimal(14,2) NOT NULL,
  `payroll_id` int DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_salary_arrears_employee_id` (`employee_id`),
  KEY `fk_salary_arrears_payroll_id` (`payroll_id`),
  KEY `fk_salary_arrears_salary_revision_id` (`salary_revision_id`),
  KEY `ix_salary_arrears_status` (`status`),
  CONSTRAINT `fk_salary_arrears_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_salary_arrears_payroll_id` FOREIGN KEY (`payroll_id`) REFERENCES `payroll` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_salary_arrears_salary_revision_id` FOREIGN KEY (`salary_revision_id`) REFERENCES `salary_revisions` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `salary_components`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `salary_components` (
  `id` int NOT NULL AUTO_INCREMENT,
  `salary_structure_id` int NOT NULL,
  `name` varchar(120) NOT NULL,
  `component_type` varchar(30) NOT NULL,
  `category` varchar(60) NOT NULL,
  `calculation_method` varchar(40) NOT NULL,
  `value` decimal(14,4) NOT NULL,
  `slabs` json DEFAULT NULL,
  `is_taxable` tinyint(1) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_salary_components_salary_structure_id` (`salary_structure_id`),
  CONSTRAINT `fk_salary_components_salary_structure_id` FOREIGN KEY (`salary_structure_id`) REFERENCES `salary_structures` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `salary_revisions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `salary_revisions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `previous_basic` decimal(14,2) NOT NULL,
  `revised_basic` decimal(14,2) NOT NULL,
  `effective_date` date NOT NULL,
  `reason` text,
  `approval_reference` varchar(120) DEFAULT NULL,
  `salary_order` varchar(120) DEFAULT NULL,
  `approved_by_user_id` int DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_salary_revisions_employee_id` (`employee_id`),
  CONSTRAINT `fk_salary_revisions_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `salary_slips`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `salary_slips` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `payroll_detail_id` int NOT NULL,
  `slip_number` varchar(100) NOT NULL,
  `generated_at` datetime NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_salary_slips_payroll_detail_id` (`payroll_detail_id`),
  UNIQUE KEY `uq_salary_slips_slip_number` (`slip_number`),
  KEY `fk_salary_slips_employee_id` (`employee_id`),
  CONSTRAINT `fk_salary_slips_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_salary_slips_payroll_detail_id` FOREIGN KEY (`payroll_detail_id`) REFERENCES `payroll_details` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `salary_structures`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `salary_structures` (
  `id` int NOT NULL AUTO_INCREMENT,
  `university_id` int DEFAULT NULL,
  `name` varchar(160) NOT NULL,
  `employment_category` varchar(50) NOT NULL,
  `pay_level` varchar(40) DEFAULT NULL,
  `pay_band` varchar(60) DEFAULT NULL,
  `grade_pay` decimal(14,2) DEFAULT NULL,
  `valid_from` date NOT NULL,
  `valid_until` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_salary_structures_university_id` (`university_id`),
  CONSTRAINT `fk_salary_structures_university_id` FOREIGN KEY (`university_id`) REFERENCES `universities` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `schools`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `schools` (
  `id` int NOT NULL AUTO_INCREMENT,
  `faculty_id` int NOT NULL,
  `name` varchar(160) NOT NULL,
  `code` varchar(40) NOT NULL,
  `status` varchar(30) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_schools_code` (`code`),
  KEY `fk_schools_faculty_id` (`faculty_id`),
  KEY `ix_schools_status` (`status`),
  CONSTRAINT `fk_schools_faculty_id` FOREIGN KEY (`faculty_id`) REFERENCES `faculties` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `selection_committees`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `selection_committees` (
  `id` int NOT NULL AUTO_INCREMENT,
  `vacancy_id` int NOT NULL,
  `name` varchar(160) NOT NULL,
  `members` text,
  `scheduled_at` datetime DEFAULT NULL,
  `examination_details` text,
  `minutes_reference` varchar(120) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_selection_committees_vacancy_id` (`vacancy_id`),
  CONSTRAINT `fk_selection_committees_vacancy_id` FOREIGN KEY (`vacancy_id`) REFERENCES `vacancies` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `selection_results`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `selection_results` (
  `id` int NOT NULL AUTO_INCREMENT,
  `application_id` int NOT NULL,
  `rank` int DEFAULT NULL,
  `marks` decimal(14,4) DEFAULT NULL,
  `result_status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_selection_results_application_id` (`application_id`),
  CONSTRAINT `fk_selection_results_application_id` FOREIGN KEY (`application_id`) REFERENCES `job_applications` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `statutory_authorities`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `statutory_authorities` (
  `id` int NOT NULL AUTO_INCREMENT,
  `university_id` int DEFAULT NULL,
  `name` varchar(160) NOT NULL,
  `authority_type` varchar(80) NOT NULL,
  `powers` text,
  `effective_date` date DEFAULT NULL,
  `expiry_date` date DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_statutory_authorities_university_id` (`university_id`),
  CONSTRAINT `fk_statutory_authorities_university_id` FOREIGN KEY (`university_id`) REFERENCES `universities` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `system_settings`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `system_settings` (
  `id` int NOT NULL AUTO_INCREMENT,
  `setting_key` varchar(120) NOT NULL,
  `setting_value` text,
  `value_type` varchar(30) NOT NULL,
  `is_sensitive` tinyint(1) DEFAULT NULL,
  `description` varchar(200) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_system_settings_setting_key` (`setting_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `training_programs`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `training_programs` (
  `id` int NOT NULL AUTO_INCREMENT,
  `title` varchar(200) NOT NULL,
  `provider` varchar(160) DEFAULT NULL,
  `category` varchar(80) DEFAULT NULL,
  `start_date` date DEFAULT NULL,
  `end_date` date DEFAULT NULL,
  `duration_hours` decimal(14,4) DEFAULT NULL,
  `budget` decimal(14,2) DEFAULT NULL,
  `approval_authority` varchar(160) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `transfer_orders`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `transfer_orders` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `request_id` int NOT NULL,
  `order_number` varchar(100) NOT NULL,
  `effective_date` date NOT NULL,
  `joining_confirmed_at` date DEFAULT NULL,
  `handover_reference` varchar(120) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_transfer_orders_order_number` (`order_number`),
  KEY `fk_transfer_orders_employee_id` (`employee_id`),
  KEY `fk_transfer_orders_request_id` (`request_id`),
  CONSTRAINT `fk_transfer_orders_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_transfer_orders_request_id` FOREIGN KEY (`request_id`) REFERENCES `transfer_requests` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `transfer_requests`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `transfer_requests` (
  `id` int NOT NULL AUTO_INCREMENT,
  `employee_id` int NOT NULL,
  `transfer_type` varchar(40) NOT NULL,
  `current_campus_id` int DEFAULT NULL,
  `new_campus_id` int DEFAULT NULL,
  `current_department_id` int DEFAULT NULL,
  `new_department_id` int DEFAULT NULL,
  `current_designation_id` int DEFAULT NULL,
  `new_designation_id` int DEFAULT NULL,
  `external_institution` varchar(200) DEFAULT NULL,
  `reason` text NOT NULL,
  `recommendation` text,
  `effective_date` date NOT NULL,
  `requested_by_user_id` int DEFAULT NULL,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  KEY `fk_transfer_requests_current_campus_id` (`current_campus_id`),
  KEY `fk_transfer_requests_current_department_id` (`current_department_id`),
  KEY `fk_transfer_requests_current_designation_id` (`current_designation_id`),
  KEY `fk_transfer_requests_employee_id` (`employee_id`),
  KEY `fk_transfer_requests_new_campus_id` (`new_campus_id`),
  KEY `fk_transfer_requests_new_department_id` (`new_department_id`),
  KEY `fk_transfer_requests_new_designation_id` (`new_designation_id`),
  KEY `ix_transfer_requests_status` (`status`),
  CONSTRAINT `fk_transfer_requests_current_campus_id` FOREIGN KEY (`current_campus_id`) REFERENCES `campuses` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_transfer_requests_current_department_id` FOREIGN KEY (`current_department_id`) REFERENCES `departments` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_transfer_requests_current_designation_id` FOREIGN KEY (`current_designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_transfer_requests_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_transfer_requests_new_campus_id` FOREIGN KEY (`new_campus_id`) REFERENCES `campuses` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_transfer_requests_new_department_id` FOREIGN KEY (`new_department_id`) REFERENCES `departments` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_transfer_requests_new_designation_id` FOREIGN KEY (`new_designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `universities`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `universities` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(200) NOT NULL,
  `code` varchar(40) NOT NULL,
  `act_reference` varchar(160) DEFAULT NULL,
  `established_on` date DEFAULT NULL,
  `chancellor_title` varchar(80) DEFAULT NULL,
  `address` text,
  `website` varchar(200) DEFAULT NULL,
  `email` varchar(254) DEFAULT NULL,
  `phone` varchar(32) DEFAULT NULL,
  `country` varchar(80) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_universities_code` (`code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `user_roles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user_roles` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `role_id` int NOT NULL,
  `expires_at` datetime DEFAULT NULL,
  `reason` text,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_user_roles` (`user_id`,`role_id`),
  KEY `fk_user_roles_role_id` (`role_id`),
  CONSTRAINT `fk_user_roles_role_id` FOREIGN KEY (`role_id`) REFERENCES `roles` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `user_sessions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `user_sessions` (
  `id` int NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `token_hash` varchar(255) NOT NULL,
  `expires_at` datetime NOT NULL,
  `revoked_at` datetime DEFAULT NULL,
  `ip_address` varchar(45) DEFAULT NULL,
  `user_agent` varchar(512) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_user_sessions_token_hash` (`token_hash`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `users`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `users` (
  `id` int NOT NULL AUTO_INCREMENT,
  `email` varchar(254) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `employee_id` int DEFAULT NULL,
  `is_active` tinyint(1) DEFAULT NULL,
  `must_change_password` tinyint(1) DEFAULT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_users_email` (`email`),
  UNIQUE KEY `uq_users_employee_id` (`employee_id`),
  CONSTRAINT `fk_users_employee_id` FOREIGN KEY (`employee_id`) REFERENCES `employees` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
DROP TABLE IF EXISTS `vacancies`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `vacancies` (
  `id` int NOT NULL AUTO_INCREMENT,
  `notification_id` int NOT NULL,
  `department_id` int DEFAULT NULL,
  `designation_id` int DEFAULT NULL,
  `vacancy_code` varchar(80) NOT NULL,
  `title` varchar(200) NOT NULL,
  `position` varchar(160) DEFAULT NULL,
  `job_description` text,
  `required_qualifications` text,
  `required_experience_years` decimal(14,4) DEFAULT NULL,
  `vacancy_count` int NOT NULL,
  `employment_category` varchar(50) DEFAULT NULL,
  `pay_scale` varchar(120) DEFAULT NULL,
  `selection_criteria` text,
  `status` varchar(30) NOT NULL,
  `created_at` datetime NOT NULL DEFAULT (now()),
  `updated_at` datetime NOT NULL DEFAULT (now()),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_vacancies_vacancy_code` (`vacancy_code`),
  KEY `fk_vacancies_department_id` (`department_id`),
  KEY `fk_vacancies_designation_id` (`designation_id`),
  KEY `fk_vacancies_notification_id` (`notification_id`),
  KEY `ix_vacancies_status` (`status`),
  CONSTRAINT `fk_vacancies_department_id` FOREIGN KEY (`department_id`) REFERENCES `departments` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_vacancies_designation_id` FOREIGN KEY (`designation_id`) REFERENCES `designations` (`id`) ON DELETE RESTRICT,
  CONSTRAINT `fk_vacancies_notification_id` FOREIGN KEY (`notification_id`) REFERENCES `recruitment_notifications` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

