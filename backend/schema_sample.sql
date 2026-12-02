-- Student AI: tables the code expects + SAMPLE data.
-- Run:  mysql -u root -p YOUR_DB_NAME < schema_sample.sql
-- The data below is placeholder text. Replace it with your real UIET
-- rules, fees, notices etc. before showing this to anyone.

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(100) NOT NULL,
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS refresh_tokens (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  token_hash CHAR(64) NOT NULL,
  expires_at DATETIME NOT NULL,
  revoked_at DATETIME NULL,
  INDEX (token_hash),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS chat_logs (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  question TEXT NOT NULL,
  answer TEXT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_chat_logs_user (user_id, id)
);

CREATE TABLE IF NOT EXISTS students (
  student_id INT AUTO_INCREMENT PRIMARY KEY,
  roll_number VARCHAR(30) UNIQUE,
  name VARCHAR(100),
  email VARCHAR(255),          -- must match the email used to log in
  branch VARCHAR(100),
  semester INT,
  section VARCHAR(10)
);

CREATE TABLE IF NOT EXISTS courses (
  course_id INT AUTO_INCREMENT PRIMARY KEY,
  course_code VARCHAR(30),
  course_name VARCHAR(150),
  branch VARCHAR(100),
  semester INT,
  credits INT,
  description TEXT
);

CREATE TABLE IF NOT EXISTS attendance (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  course_id INT NOT NULL,
  total_classes INT,
  attended_classes INT,
  attendance_percentage DECIMAL(5,2),
  FOREIGN KEY (student_id) REFERENCES students(student_id),
  FOREIGN KEY (course_id) REFERENCES courses(course_id)
);

CREATE TABLE IF NOT EXISTS attendance_rules (
  rule_id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200), content TEXT, source VARCHAR(200), year VARCHAR(20)
);
CREATE TABLE IF NOT EXISTS exam_rules (
  rule_id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200), content TEXT, source VARCHAR(200), year VARCHAR(20)
);
CREATE TABLE IF NOT EXISTS library_rules (
  rule_id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200), content TEXT, source VARCHAR(200)
);
CREATE TABLE IF NOT EXISTS hostel_rules (
  rule_id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200), content TEXT, source VARCHAR(200)
);
CREATE TABLE IF NOT EXISTS fees (
  fee_id INT AUTO_INCREMENT PRIMARY KEY,
  branch VARCHAR(100), semester INT, fee_type VARCHAR(100),
  amount DECIMAL(10,2), academic_year VARCHAR(20), description TEXT
);
CREATE TABLE IF NOT EXISTS notices (
  notice_id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200), content TEXT, notice_date DATE,
  department VARCHAR(100), is_important BOOLEAN DEFAULT FALSE
);
CREATE TABLE IF NOT EXISTS pyqs (
  pyq_id INT AUTO_INCREMENT PRIMARY KEY,
  year INT, branch VARCHAR(100), semester INT, subject_code VARCHAR(30),
  subject_name VARCHAR(150), exam_type VARCHAR(50), question TEXT
);
CREATE TABLE IF NOT EXISTS faqs (
  faq_id INT AUTO_INCREMENT PRIMARY KEY,
  question VARCHAR(300), answer TEXT, category VARCHAR(100)
);
CREATE TABLE IF NOT EXISTS scholarships (
  scholarship_id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(200), eligibility TEXT, amount VARCHAR(100),
  deadline DATE, description TEXT
);
CREATE TABLE IF NOT EXISTS academic_calendar (
  calendar_id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200), event_name VARCHAR(200), event_date DATE,
  description TEXT, academic_year VARCHAR(20)
);

-- ---------------- SAMPLE DATA (replace with real info) ----------------
INSERT INTO attendance_rules (title, content, source, year) VALUES
('Minimum attendance', 'Students must maintain the minimum attendance required by the university (sample: 75% in each course) to be allowed in exams.', 'Sample', '2026');

INSERT INTO fees (branch, semester, fee_type, amount, academic_year, description) VALUES
('Information Technology', 5, 'Tuition fee', 50000.00, '2026-27', 'Sample tuition fee per semester. Replace with the real amount.'),
('Information Technology', 5, 'Exam fee', 2000.00, '2026-27', 'Sample examination fee per semester.');

INSERT INTO library_rules (title, content, source) VALUES
('Borrowing limit', 'Sample rule: a student can borrow up to 3 books for 14 days. A late fine applies after the due date.', 'Sample');

INSERT INTO hostel_rules (title, content, source) VALUES
('Hostel timings', 'Sample rule: hostel gate closes at 10 PM. Visitors are allowed only in the visitor area.', 'Sample');

INSERT INTO exam_rules (title, content, source, year) VALUES
('Mid semester examination notice', 'Sample: mid semester exams are held in the middle of the semester. Carry your ID card to the exam hall.', 'Sample', '2026');

INSERT INTO notices (title, content, notice_date, department, is_important) VALUES
('Mid semester examination notice', 'Sample notice: the mid semester examination schedule will be announced by the department.', CURDATE(), 'Examination', TRUE);

INSERT INTO scholarships (name, eligibility, amount, deadline, description) VALUES
('Merit Scholarship (sample)', 'Sample: students with a high CGPA in the previous year.', 'Sample amount', DATE_ADD(CURDATE(), INTERVAL 60 DAY), 'Sample scholarship description. Replace with a real scheme.');

INSERT INTO academic_calendar (title, event_name, event_date, description, academic_year) VALUES
('Mid semester exams', 'Mid semester examination', DATE_ADD(CURDATE(), INTERVAL 30 DAY), 'Sample date.', '2026-27');

INSERT INTO faqs (question, answer, category) VALUES
('How can I check my attendance?', 'Ask the assistant: "What is my attendance?" after logging in.', 'General');

-- Link YOUR login to a student row (use the exact email you log in with):
-- INSERT INTO students (roll_number, name, email, branch, semester, section)
-- VALUES ('UE248037', 'Himanshu Kumar', 'your_login_email@gmail.com', 'Information Technology', 5, 'A');
