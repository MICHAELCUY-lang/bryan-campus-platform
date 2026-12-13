CREATE DATABASE IF NOT EXISTS campus;
USE campus;

CREATE TABLE IF NOT EXISTS episodes (
  id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(200) NOT NULL,
  description TEXT NOT NULL,
  podcast_title VARCHAR(200) NOT NULL DEFAULT '',
  episode_number INT NULL,
  created_at DATETIME NOT NULL,
  attachment_key VARCHAR(300) NULL,
  attachment_name VARCHAR(200) NULL,
  attachment_type VARCHAR(100) NULL
);
