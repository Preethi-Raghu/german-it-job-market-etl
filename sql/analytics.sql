USE GermanITJobMarket;
GO

-- 1. Total IT job postings

SELECT SUM(job_count) AS total_jobs
FROM dw.FactJobPostings;


-- 2. IT job demand by German federal state

SELECT
    r.region_name,
    SUM(f.job_count) AS total_jobs
FROM dw.FactJobPostings AS f
JOIN dw.DimRegion AS r
    ON f.region_key = r.region_key
GROUP BY r.region_name
ORDER BY total_jobs DESC;


-- 3. Top 10 employers by job postings

SELECT TOP 10
    e.employer_name,
    SUM(f.job_count) AS total_jobs
FROM dw.FactJobPostings AS f
JOIN dw.DimEmployer AS e
    ON f.employer_key = e.employer_key
GROUP BY e.employer_name
ORDER BY total_jobs DESC;


-- 4. Monthly job posting trends

SELECT
    d.year_number,
    d.month_number,
    d.month_name,
    SUM(f.job_count) AS total_jobs
FROM dw.FactJobPostings AS f
JOIN dw.DimDate AS d
    ON f.date_key = d.date_key
GROUP BY
    d.year_number,
    d.month_number,
    d.month_name
ORDER BY
    d.year_number,
    d.month_number;


-- 5. Job postings by seniority

SELECT
    j.seniority,
    SUM(f.job_count) AS total_jobs,
    ROUND(
        100.0 * SUM(f.job_count)
        / SUM(SUM(f.job_count)) OVER (),
        2
    ) AS percentage
FROM dw.FactJobPostings AS f
JOIN dw.DimJob AS j
    ON f.job_key = j.job_key
GROUP BY j.seniority
ORDER BY total_jobs DESC;


-- 6. Data Engineer postings by region

SELECT
    r.region_name,
    SUM(f.job_count) AS total_jobs
FROM dw.FactJobPostings AS f
JOIN dw.DimRegion AS r
    ON f.region_key = r.region_key
JOIN dw.DimJob AS j
    ON f.job_key = j.job_key
WHERE j.job_title LIKE '%data engineer%'
   OR j.job_title LIKE '%dateningenieur%'
GROUP BY r.region_name
ORDER BY total_jobs DESC;


-- 7. Junior and entry-level IT jobs by region

SELECT
    r.region_name,
    SUM(f.job_count) AS total_jobs
FROM dw.FactJobPostings AS f
JOIN dw.DimRegion AS r
    ON f.region_key = r.region_key
JOIN dw.DimJob AS j
    ON f.job_key = j.job_key
WHERE j.seniority IN ('junior', 'entry')
GROUP BY r.region_name
ORDER BY total_jobs DESC;


-- 8. Top 3 employers in each region

WITH EmployerJobs AS (
    SELECT
        r.region_name,
        e.employer_name,
        SUM(f.job_count) AS total_jobs
    FROM dw.FactJobPostings AS f
    JOIN dw.DimRegion AS r
        ON f.region_key = r.region_key
    JOIN dw.DimEmployer AS e
        ON f.employer_key = e.employer_key
    GROUP BY
        r.region_name,
        e.employer_name
),
RankedEmployers AS (
    SELECT *,
        DENSE_RANK() OVER (
            PARTITION BY region_name
            ORDER BY total_jobs DESC
        ) AS employer_rank
    FROM EmployerJobs
)
SELECT *
FROM RankedEmployers
WHERE employer_rank <= 3
ORDER BY region_name, employer_rank;