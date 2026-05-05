drop database tobacco_db;
CREATE DATABASE tobacco_db;
USE tobacco_db;
CREATE TABLE germplasm_master (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category VARCHAR(100) NOT NULL,
    category_code VARCHAR(20),
    accession_no INT,
    accession_name VARCHAR(150),
    remarks TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE germplasm (
    id INT AUTO_INCREMENT PRIMARY KEY,
    accession_code VARCHAR(100),
    accession_name VARCHAR(150)
);
select* from germplasm;
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE,
    password VARCHAR(50)
);
ALTER TABLE users ADD COLUMN role VARCHAR(20) DEFAULT 'admin';
INSERT INTO users (username, password)
VALUES ('admin', 'admin');
DESC germplasm;
SELECT DISTINCT
SUBSTRING_INDEX(accession_code, '-', 1) AS main_type
FROM germplasm;
select * from germplasm;
CREATE TABLE main_types (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_code VARCHAR(20) UNIQUE NOT NULL,
    category_name VARCHAR(150) NOT NULL
);

CREATE OR REPLACE VIEW germplasm_view AS
SELECT
    mt.category_code,
    mt.category_name,
    g.accession_code,
    g.accession_name
FROM germplasm g
JOIN main_types mt
ON SUBSTRING_INDEX(g.accession_code, '-', 1) = mt.category_code
ORDER BY
    mt.category_name,
    CAST(SUBSTRING_INDEX(g.accession_code, '-', -1) AS UNSIGNED);

SELECT * FROM germplasm_view;
SELECT DISTINCT category_code, category_name
FROM main_types
ORDER BY category_name;
SELECT accession_code, accession_name
FROM germplasm
WHERE SUBSTRING_INDEX(accession_code,'-',1) = 'ABL'
ORDER BY CAST(SUBSTRING_INDEX(accession_code,'-',-1) AS UNSIGNED);
SELECT * FROM germplasm ORDER BY accession_code DESC LIMIT 10;
CREATE TABLE germplasm_backup AS SELECT * FROM germplasm;
USE tobacco_db;
CREATE TABLE sub_types (
  id INT AUTO_INCREMENT PRIMARY KEY,
  main_code VARCHAR(20) NOT NULL,
  sub_code  VARCHAR(50) NOT NULL,
  sub_name  VARCHAR(150) NOT NULL,
  UNIQUE (main_code, sub_code)
);
-- Each subtype ki many features store cheyyadaniki
CREATE TABLE IF NOT EXISTS features (
  id INT AUTO_INCREMENT PRIMARY KEY,
  sub_code VARCHAR(50) NOT NULL,
  feature_name VARCHAR(100) NOT NULL,
  feature_value VARCHAR(50) NOT NULL,
  INDEX idx_sub_code (sub_code),
  UNIQUE KEY uq_sub_feature (sub_code, feature_name)
);


-- Code -> Description mapping (PS=1 -> Conical)
CREATE TABLE IF NOT EXISTS feature_decoder (
  id INT AUTO_INCREMENT PRIMARY KEY,
  feature_name VARCHAR(100) NOT NULL,
  code VARCHAR(50) NOT NULL,
  description VARCHAR(255) NOT NULL,
  UNIQUE KEY uq_feature_code (feature_name, code)
);
INSERT IGNORE INTO feature_decoder(feature_name, code, description) VALUES


-- PS (Plant Shape)
('PS','1','Conical'),
('PS','2','Cylindrical'),
('PS','3','Elongated'),
('PS','4','Inverted Conical'),

-- PHT (Plant Height)
('PHT','1','Very Short'),
('PHT','3','Short'),
('PHT','5','Medium'),
('PHT','7','Tall'),
('PHT','9','Very Tall'),

-- PH (Plant Habit)
('PH','1','Open'),
('PH','3','Erect'),
('PH','5','Semi Erect'),
('PH','7','Squattering'),
('PH','9','Bouquet'),


-- PI (Plant Inclination)
('PI','1','Erect'),
('PI','2','Semi Erect'),
('PI','3','Horizontal'),

-- PN (Plant Number)
('PN','1','Low'),
('PN','2','Medium'),
('PN','3','High'),

-- LT (Leaf Type)
('LT','1','Sessile'),
('LT','2','Petiolate'),

-- LAI (Leaf Angle of Insertion)
('LAI','1','Acute'),
('LAI','2','Right Angle'),
('LAI','3','Obtuse'),

-- LL (Leaf Length)
('LL','1','Short'),
('LL','3','Medium'),
('LL','5','Long'),

-- LW (Leaf Width)
('LW','1','Narrow'),
('LW','3','Medium'),
('LW','5','Broad'),

-- LM (Leaf Margin)
('LM','1','Entire'),
('LM','2','Wavy'),
('LM','3','Undulated'),
-- LUM 
('LUM','1','Absent or Weak'),
('LUM','3','Weak'),
('LUM','5','Medium'),
('LUM','7','Strong'),

-- LVT (Leaf Venation Type)
('LVT','1','Reticulate'),
('LVT','2','Parallel'),

-- LVAM (Leaf Venation at Midrib)
('LVAM','1','Prominent'),
('LVAM','2','Moderate'),
('LVAM','3','Weak'),

-- LBS (Leaf Blade Shape)
('LBS','1','Elliptic'),
('LBS','2','Ovate'),
('LBS','3','Lanceolate'),
('LBS','4','Oblanceolate'),

-- LTS (Leaf Tip Shape)
('LTS','1','Acute'),
('LTS','2','Obtuse'),
('LTS','3','Pointed'),

-- LBB (Leaf Blade Base)
('LBB','1','Cordate'),
('LBB','2','Rounded'),
('LBB','3','Tapering'),

-- LUM (Leaf Upper Midrib)
('LUM','1','Flat'),
('LUM','2','Raised'),

-- LDA (Leaf Density)
('LDA','1','Sparse'),
('LDA','2','Medium'),
('LDA','3','Dense'),

-- LCB (Leaf Colour Base)
('LCB','1','Light Green'),
('LCB','2','Green'),
('LCB','3','Dark Green'),

-- LCM (Leaf Colour Midrib)
('LCM','1','Light'),
('LCM','2','Medium'),
('LCM','3','Dark'),

-- TFF (Time of Flowering)
('TFF','1','Early'),
('TFF','3','Medium'),
('TFF','5','Late'),

-- IS (Inflorescence Shape)
('IS','1','Compact'),
('IS','2','Loose'),

-- IC (Inflorescence Colour)
('IC','1','Pink'),
('IC','2','White'),
('IC','3','Light Pink'),

-- IPRUL
('IPRUL','1','Low'),
('IPRUL','2','Medium'),
('IPRUL','3','High'),

-- FL (Flower Length)
('FL','1','Short'),
('FL','2','Medium'),
('FL','3','Long'),

-- FETC (Flower External Tube Colour)
('FETC','1','Green'),
('FETC','2','Pink'),
('FETC','3','Light Green'),

-- FCC (Flower Corolla Colour)
('FCC','1','White'),
('FCC','2','Pink'),
('FCC','3','Red'),

-- FLPRS
('FLPRS','1','Low'),
('FLPRS','2','Medium'),
('FLPRS','3','High'),

-- DS (Disease Score)
('DS','1','Resistant'),
('DS','3','Moderately Resistant'),
('DS','5','Susceptible'),

-- FF (Flower Feature)
('FF','1','Low'),
('FF','2','Medium'),
('FF','3','High'),

-- TC (Tobacco Character)
('TC','1','Poor'),
('TC','3','Average'),
('TC','5','Good'),
('TC','7','Very Good'),
('TC','9','Excellent');

ALTER TABLE feature_decoder
ADD COLUMN feature_full_name VARCHAR(150);
UPDATE feature_decoder SET feature_full_name='Plant Shape' WHERE feature_name='PS';
UPDATE feature_decoder SET feature_full_name='Plant Height' WHERE feature_name='PHT';
UPDATE feature_decoder SET feature_full_name='Plant Habit' WHERE feature_name='PH';
UPDATE feature_decoder SET feature_full_name='Plant Inclination' WHERE feature_name='PI';
UPDATE feature_decoder SET feature_full_name='Plant Number' WHERE feature_name='PN';
UPDATE feature_decoder SET feature_full_name='Leaf Type' WHERE feature_name='LT';
UPDATE feature_decoder SET feature_full_name='Leaf Angle of Insertion' WHERE feature_name='LAI';
UPDATE feature_decoder SET feature_full_name='Leaf Length' WHERE feature_name='LL';
UPDATE feature_decoder SET feature_full_name='Leaf Width' WHERE feature_name='LW';
UPDATE feature_decoder SET feature_full_name='Leaf Margin' WHERE feature_name='LM';
UPDATE feature_decoder SET feature_full_name='Leaf Venation Type' WHERE feature_name='LVT';
UPDATE feature_decoder SET feature_full_name='Leaf Venation at Midrib' WHERE feature_name='LVAM';
UPDATE feature_decoder SET feature_full_name='Leaf Blade Shape' WHERE feature_name='LBS';
UPDATE feature_decoder SET feature_full_name='Leaf Tip Shape' WHERE feature_name='LTS';
UPDATE feature_decoder SET feature_full_name='Leaf Blade Base' WHERE feature_name='LBB';
UPDATE feature_decoder SET feature_full_name='Leaf Upper Midrib' WHERE feature_name='LUM';
UPDATE feature_decoder SET feature_full_name='Leaf Density' WHERE feature_name='LDA';
UPDATE feature_decoder SET feature_full_name='Leaf Colour Base' WHERE feature_name='LCB';
UPDATE feature_decoder SET feature_full_name='Leaf Colour Midrib' WHERE feature_name='LCM';
UPDATE feature_decoder SET feature_full_name='Time of Flowering' WHERE feature_name='TFF';
UPDATE feature_decoder SET feature_full_name='Inflorescence Shape' WHERE feature_name='IS';
UPDATE feature_decoder SET feature_full_name='Inflorescence Colour' WHERE feature_name='IC';
UPDATE feature_decoder SET feature_full_name='IPRUL' WHERE feature_name='IPRUL';
UPDATE feature_decoder SET feature_full_name='Flower Length' WHERE feature_name='FL';
UPDATE feature_decoder SET feature_full_name='Flower External Tube Colour' WHERE feature_name='FETC';
UPDATE feature_decoder SET feature_full_name='Flower Corolla Colour' WHERE feature_name='FCC';
UPDATE feature_decoder SET feature_full_name='FLPRS' WHERE feature_name='FLPRS';
UPDATE feature_decoder SET feature_full_name='Disease Score' WHERE feature_name='DS';
UPDATE feature_decoder SET feature_full_name='Flower Feature' WHERE feature_name='FF';
UPDATE feature_decoder SET feature_full_name='Tobacco Character' WHERE feature_name='TC';
UPDATE feature_decoder SET feature_full_name='Leaf undulations of margin
' WHERE feature_name='LUM';


SELECT DATABASE();
SELECT COUNT(*) FROM sub_types;
SELECT COUNT(*) FROM features;
SELECT * FROM features WHERE sub_code='BIDI-1' LIMIT 10;
SELECT 
  COALESCE(d.feature_full_name, f.feature_name) AS feature_name,
  COALESCE(d.description, f.feature_value) AS display_value
FROM features f
LEFT JOIN feature_decoder d
  ON f.feature_name=d.feature_name
 AND f.feature_value=d.code
WHERE f.sub_code='BIDI-1'
ORDER BY feature_name;

SELECT accession_code
FROM germplasm
WHERE accession_code LIKE 'BIDI%'
LIMIT 20;

SELECT SUBSTRING_INDEX(accession_code,'-',1) AS main_code, COUNT(*) cnt
FROM germplasm
GROUP BY main_code
ORDER BY cnt DESC;

SELECT g1.id
FROM germplasm g1
JOIN germplasm g2
  ON g1.accession_code = g2.accession_code
 AND g1.id > g2.id
LIMIT 10;

SELECT feature_name, feature_value
FROM features
WHERE sub_code='BIDI-1'
ORDER BY feature_name;

SELECT feature_name, feature_value
FROM features
WHERE sub_code='BIDI-10'
ORDER BY feature_name;

USE tobacco_db;
TRUNCATE TABLE features;
TRUNCATE TABLE sub_types;

SELECT DISTINCT SUBSTRING_INDEX(sub_code,'-',1) AS main_code
FROM features
ORDER BY main_code;
SELECT DISTINCT SUBSTRING_INDEX(accession_code,'-',1) AS main_code
FROM germplasm
ORDER BY main_code;
USE tobacco_db;

CREATE TABLE IF NOT EXISTS code_map (
  old_code VARCHAR(100) PRIMARY KEY,  -- code from Excel (tobacco_data.xlsx)
  new_code VARCHAR(100) NOT NULL      -- code used in germplasm.accession_code
);
INSERT INTO code_map(old_code, new_code) VALUES
('BURLY-1', 'BURLEY-1'),

('CF-1', 'C.F.-1'),
('TURK-1', 'TT-1'),
('NR538', 'Nr-538'),
('JAC1', 'JAC-1')
ON DUPLICATE KEY UPDATE new_code=VALUES(new_code);
UPDATE features f
JOIN code_map m ON m.old_code = f.sub_code
SET f.sub_code = m.new_code;
TRUNCATE TABLE features;
TRUNCATE TABLE sub_types;
ALTER TABLE features DROP INDEX uq_sub_feature;
SELECT f.sub_code
FROM features f
LEFT JOIN germplasm g ON g.accession_code = f.sub_code
WHERE g.accession_code IS NULL
LIMIT 50;

SELECT f.sub_code
FROM features f
LEFT JOIN germplasm g ON g.accession_code = f.sub_code
WHERE g.accession_code IS NULL
LIMIT 50;

SELECT f.sub_code
FROM features f
LEFT JOIN germplasm g ON g.accession_code = f.sub_code
WHERE g.accession_code IS NULL
LIMIT 50;
USE tobacco_db;

CREATE TABLE IF NOT EXISTS features (
  id INT AUTO_INCREMENT PRIMARY KEY,
  sub_code VARCHAR(50) NOT NULL,
  feature_name VARCHAR(100) NOT NULL,
  feature_value VARCHAR(50) NOT NULL,
  INDEX idx_sub_code (sub_code),
  UNIQUE KEY uq_sub_feature (sub_code, feature_name)
);

CREATE TABLE IF NOT EXISTS feature_decoder (
  id INT AUTO_INCREMENT PRIMARY KEY,
  feature_name VARCHAR(100) NOT NULL,
  code VARCHAR(50) NOT NULL,
  description VARCHAR(255) NOT NULL,
  UNIQUE KEY uq_feature_code (feature_name, code)
);
DESC features;
DESC feature_decoder;

SELECT * 
FROM features 
WHERE sub_code='BIDI-1';


