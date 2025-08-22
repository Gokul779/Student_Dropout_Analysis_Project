-- Create the database
CREATE DATABASE IF NOT EXISTS smart_education_db;
USE smart_education_db;

-- Drop tables if they exist to allow for a clean start
-- CAUTION: Running this will delete all existing data in these tables.
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS schools;
DROP TABLE IF EXISTS feedback;
DROP TABLE IF EXISTS support_requests; -- New: Drop support_requests table
DROP TABLE IF EXISTS users;

-- Create the users table with a role column, last_login, name, and email
CREATE TABLE IF NOT EXISTS users (
  id INT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(100) UNIQUE,
  password VARCHAR(255),
  name VARCHAR(255), -- New column for user's full name
  email VARCHAR(255) UNIQUE, -- New column for user's email
  role VARCHAR(50) DEFAULT 'user',
  last_login DATETIME NULL DEFAULT NULL
);

-- Create the schools table (kept for compatibility, not actively used by current app.py for analytics)
CREATE TABLE IF NOT EXISTS schools (
  id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(255),
  district VARCHAR(100),
  block VARCHAR(100),
  category VARCHAR(50)
);

-- Create the students table (kept for compatibility, not actively used by current app.py for analytics)
CREATE TABLE IF NOT EXISTS students (
  id INT PRIMARY KEY AUTO_INCREMENT,
  school_id INT,
  name VARCHAR(100),
  gender VARCHAR(10),
  caste VARCHAR(20),
  class INT,
  age INT,
  dropout BOOLEAN,
  dropout_reason TEXT,
  FOREIGN KEY (school_id) REFERENCES schools(id)
);

-- Create the feedback table
CREATE TABLE IF NOT EXISTS feedback (
  id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(255) NOT NULL,
  phone_number VARCHAR(20),
  email VARCHAR(255) NOT NULL,
  address TEXT,
  feedback_text TEXT NOT NULL,
  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- NEW: Create the support_requests table for password reset requests
CREATE TABLE IF NOT EXISTS support_requests (
  id INT PRIMARY KEY AUTO_INCREMENT,
  name VARCHAR(255) NOT NULL,
  username VARCHAR(100) NOT NULL,
  email VARCHAR(255) NOT NULL,
  request_type VARCHAR(50) DEFAULT 'password_reset', -- e.g., 'password_reset', 'other'
  status VARCHAR(50) DEFAULT 'pending', -- e.g., 'pending', 'resolved'
  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);


-- Insert the admin user with a hashed password for 'Admin@123'
-- Note: name and email are added for Admin, last_login will be NULL initially and updated on first login
INSERT INTO users (username, password, name, email, role) VALUES ('Admin', SHA2('Admin@123', 256), 'Administrator', 'admin@example.com', 'admin');

-- Insert a sample regular user
INSERT INTO users (username, password, name, email, role) VALUES ('user1', SHA2('user123', 256), 'Test User', 'user1@example.com', 'user');

-- Sample data for schools (kept for compatibility, not actively used by current app.py for analytics)
INSERT INTO schools (name, district, block, category) VALUES
('Kendriya Vidyalaya ASC Centre', 'Bangalore', 'A', 'Government'),
('Bishop Cotton Boys\' School', 'Bangalore', 'B', 'Private'),
('Govt. High School Mysore', 'Mysore', 'C', 'Government'),
('Podar International School', 'Mysore', 'D', 'Private'),
('Govt. High School Belgaum', 'Belgaum', 'E', 'Government'),
('KLE Society\'s English Medium School', 'Belgaum', 'F', 'Private'),
('Govt. High School Gulbarga', 'Gulbarga', 'G', 'Government'),
('Navodaya School Gulbarga', 'Gulbarga', 'H', 'Private'),
('Govt. Higher Primary School', 'Mangalore', 'I', 'Government'),
('St. Aloysius School', 'Mangalore', 'J', 'Private'),
('Kendriya Vidyalaya No. 2', 'Hubli', 'K', 'Government'),
('Lions English Medium School', 'Hubli', 'L', 'Private'),
('Kendriya Vidyalaya Davangere', 'Davangere', 'M', 'Government'),
('Smt Pushpa Shamanur Mahalingappa Residential School', 'Davangere', 'N', 'Private'),
('Govt. Higher Primary School Tumkur', 'Tumkur', 'O', 'Government'),
('Jyothi School', 'Tumkur', 'P', 'Private'),
('Govt. High School Bijapur', 'Bijapur', 'Q', 'Government'),
('S.S. High School', 'Bijapur', 'R', 'Private'),
('Govt. High School Shimoga', 'Shimoga', 'S', 'Government'),
('T.N.R. School', 'Shimoga', 'T', 'Private');

-- Sample student data (kept for compatibility, not actively used by current app.py for analytics)
INSERT INTO students (school_id, name, gender, caste, class, age, dropout, dropout_reason) VALUES
(1, 'Ravi Kumar', 'Male', 'SC', 8, 14, TRUE, 'Family issues'),
(1, 'Swati Rai', 'Female', 'OBC', 9, 15, FALSE, 'N/A'),
(2, 'Amit Sharma', 'Male', 'General', 10, 16, TRUE, 'Moved to new city'),
(2, 'Priya Singh', 'Female', 'OBC', 7, 13, FALSE, 'N/A');
