USE GermanITJobMarket;
GO

-- 1. Staging table validation

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT id) AS unique_jobs,
    COUNT(*) - COUNT(DISTINCT id) AS duplicate_jobs
FROM dbo.JobPostings;


-- 2. Fact table validation

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT job_id) AS unique_jobs,
    COUNT(*) - COUNT(DISTINCT job_id) AS duplicate_jobs,
    SUM(job_count) AS total_jobs
FROM dw.FactJobPostings;


-- 3. Missing job postings

SELECT COUNT(*) AS missing_jobs
FROM dbo.JobPostings AS j
WHERE NOT EXISTS (
    SELECT 1
    FROM dw.FactJobPostings AS f
    WHERE f.job_id = j.id
);


-- 4. Unexpected fact records

SELECT COUNT(*) AS unexpected_jobs
FROM dw.FactJobPostings AS f
WHERE NOT EXISTS (
    SELECT 1
    FROM dbo.JobPostings AS j
    WHERE j.id = f.job_id
);


-- 5. Foreign key integrity

SELECT COUNT(*) AS orphan_records
FROM dw.FactJobPostings AS f
LEFT JOIN dw.DimJob AS j
    ON f.job_key = j.job_key
LEFT JOIN dw.DimEmployer AS e
    ON f.employer_key = e.employer_key
LEFT JOIN dw.DimRegion AS r
    ON f.region_key = r.region_key
LEFT JOIN dw.DimDate AS d
    ON f.date_key = d.date_key
WHERE j.job_key IS NULL
   OR e.employer_key IS NULL
   OR r.region_key IS NULL
   OR d.date_key IS NULL;