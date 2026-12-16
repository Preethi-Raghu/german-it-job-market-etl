USE GermanITJobMarket;
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;

BEGIN TRY

    BEGIN TRANSACTION;

    -- Validate mandatory dates
    IF EXISTS (
        SELECT 1
        FROM dbo.JobPostings
        WHERE posted_date IS NULL
    )
        THROW 50001, 'Missing posting dates detected.', 1;


    -- STEP 1: Load DimRegion

    INSERT INTO dw.DimRegion (
        region_name,
        nuts_code
    )
    SELECT
        j.region,
        MAX(j.nuts_code)
    FROM dbo.JobPostings AS j
    WHERE NOT EXISTS (
        SELECT 1
        FROM dw.DimRegion AS r
        WHERE r.region_name = j.region
    )
    GROUP BY j.region;

    PRINT 'DimRegion loaded successfully';


    -- STEP 2: Load DimEmployer

    INSERT INTO dw.DimEmployer (
        employer_name
    )
    SELECT DISTINCT
        COALESCE(
            NULLIF(TRIM(j.employer), ''),
            'Unknown'
        )
    FROM dbo.JobPostings AS j
    WHERE NOT EXISTS (
        SELECT 1
        FROM dw.DimEmployer AS e
        WHERE e.employer_name = COALESCE(
            NULLIF(TRIM(j.employer), ''),
            'Unknown'
        )
    );

    PRINT 'DimEmployer loaded successfully';


    -- STEP 3: Load DimJob

    INSERT INTO dw.DimJob (
        job_title,
        seniority
    )
    SELECT DISTINCT
        TRIM(j.title),
        COALESCE(
            NULLIF(TRIM(j.seniority), ''),
            'unknown'
        )
    FROM dbo.JobPostings AS j
    WHERE NOT EXISTS (
        SELECT 1
        FROM dw.DimJob AS d
        WHERE d.job_title = TRIM(j.title)
        AND d.seniority = COALESCE(
            NULLIF(TRIM(j.seniority), ''),
            'unknown'
        )
    );

    PRINT 'DimJob loaded successfully';


    -- STEP 4: Load DimDate

    DECLARE @StartDate DATE;
    DECLARE @EndDate DATE;

    SELECT
        @StartDate = MIN(posted_date),
        @EndDate = MAX(posted_date)
    FROM dbo.JobPostings;

    ;WITH DateSeries AS (
        SELECT @StartDate AS full_date
        WHERE @StartDate IS NOT NULL

        UNION ALL

        SELECT DATEADD(DAY, 1, full_date)
        FROM DateSeries
        WHERE full_date < @EndDate
    )

    INSERT INTO dw.DimDate (
        date_key,
        full_date,
        day_number,
        month_number,
        month_name,
        quarter_number,
        year_number
    )
    SELECT
        CONVERT(INT, CONVERT(CHAR(8), full_date, 112)),
        full_date,
        DAY(full_date),
        MONTH(full_date),
        DATENAME(MONTH, full_date),
        DATEPART(QUARTER, full_date),
        YEAR(full_date)
    FROM DateSeries AS d
    WHERE NOT EXISTS (
        SELECT 1
        FROM dw.DimDate AS existing
        WHERE existing.full_date = d.full_date
    )
    OPTION (MAXRECURSION 0);

    PRINT 'DimDate loaded successfully';
-- STEP 5: Incremental FactJobPostings load

;WITH SourceJobs AS (

    SELECT
        j.id AS job_id,
        dj.job_key,
        de.employer_key,
        dr.region_key,
        dd.date_key,
        j.is_green,
        1 AS job_count,
        j.fetched_at

    FROM dbo.JobPostings AS j

    INNER JOIN dw.DimJob AS dj
        ON dj.job_title = TRIM(j.title)
        AND dj.seniority = COALESCE(
            NULLIF(TRIM(j.seniority), ''),
            'unknown'
        )

    INNER JOIN dw.DimEmployer AS de
        ON de.employer_name = COALESCE(
            NULLIF(TRIM(j.employer), ''),
            'Unknown'
        )

    INNER JOIN dw.DimRegion AS dr
        ON dr.region_name = j.region

    INNER JOIN dw.DimDate AS dd
        ON dd.full_date = j.posted_date
)

MERGE dw.FactJobPostings WITH (HOLDLOCK) AS target

USING SourceJobs AS source

ON target.job_id = source.job_id

WHEN MATCHED AND (

    source.fetched_at > target.fetched_at

    OR (
        target.fetched_at IS NULL
        AND source.fetched_at IS NOT NULL
    )

)

THEN UPDATE SET

    target.job_key = source.job_key,
    target.employer_key = source.employer_key,
    target.region_key = source.region_key,
    target.date_key = source.date_key,
    target.is_green = source.is_green,
    target.job_count = source.job_count,
    target.fetched_at = source.fetched_at

WHEN NOT MATCHED BY TARGET THEN

    INSERT (
        job_id,
        job_key,
        employer_key,
        region_key,
        date_key,
        is_green,
        job_count,
        fetched_at
    )

    VALUES (
        source.job_id,
        source.job_key,
        source.employer_key,
        source.region_key,
        source.date_key,
        source.is_green,
        source.job_count,
        source.fetched_at
    );

PRINT 'Incremental FactJobPostings load completed';

    -- STEP 5: Load FactJobPostings

    -- INSERT INTO dw.FactJobPostings (
    --     job_id,
    --     job_key,
    --     employer_key,
    --     region_key,
    --     date_key,
    --     is_green,
    --     job_count,
    --     fetched_at
    -- )
    -- SELECT
    --     j.id,
    --     dj.job_key,
    --     de.employer_key,
    --     dr.region_key,
    --     dd.date_key,
    --     j.is_green,
    --     1,
    --     j.fetched_at

    -- FROM dbo.JobPostings AS j

    -- INNER JOIN dw.DimJob AS dj
    --     ON dj.job_title = TRIM(j.title)
    --     AND dj.seniority = COALESCE(
    --         NULLIF(TRIM(j.seniority), ''),
    --         'unknown'
    --     )

    -- INNER JOIN dw.DimEmployer AS de
    --     ON de.employer_name = COALESCE(
    --         NULLIF(TRIM(j.employer), ''),
    --         'Unknown'
    --     )

    -- INNER JOIN dw.DimRegion AS dr
    --     ON dr.region_name = j.region

    -- INNER JOIN dw.DimDate AS dd
    --     ON dd.full_date = j.posted_date

    -- WHERE NOT EXISTS (
    --     SELECT 1
    --     FROM dw.FactJobPostings AS f
    --     WHERE f.job_id = j.id
    -- );

    -- PRINT 'FactJobPostings loaded successfully';


    -- STEP 6: Verify all source jobs are loaded

    IF EXISTS (
        SELECT 1
        FROM dbo.JobPostings AS j
        WHERE NOT EXISTS (
            SELECT 1
            FROM dw.FactJobPostings AS f
            WHERE f.job_id = j.id
        )
    )
        THROW 50002, 'Some job postings are missing from the warehouse.', 1;


    COMMIT TRANSACTION;

    PRINT 'Data warehouse loaded successfully!';

END TRY

BEGIN CATCH

    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    THROW;

END CATCH;