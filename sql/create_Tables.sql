USE GermanITJobMarket;
GO

-- Create warehouse schema
IF SCHEMA_ID('dw') IS NULL
    EXEC('CREATE SCHEMA dw');
GO

-- Dimension 1: Region
IF OBJECT_ID('dw.DimRegion', 'U') IS NULL
BEGIN
    CREATE TABLE dw.DimRegion (
        region_key INT IDENTITY(1,1) PRIMARY KEY,
        region_name NVARCHAR(100) NOT NULL UNIQUE,
        nuts_code NVARCHAR(20)
    );
END;
GO

-- Dimension 2: Employer
IF OBJECT_ID('dw.DimEmployer', 'U') IS NULL
BEGIN
    CREATE TABLE dw.DimEmployer (
        employer_key INT IDENTITY(1,1) PRIMARY KEY,
        employer_name NVARCHAR(255) NOT NULL UNIQUE
    );
END;
GO

-- Dimension 3: Job
IF OBJECT_ID('dw.DimJob', 'U') IS NULL
BEGIN
    CREATE TABLE dw.DimJob (
        job_key INT IDENTITY(1,1) PRIMARY KEY,
        job_title NVARCHAR(500) NOT NULL,
        seniority NVARCHAR(50) NOT NULL,

        CONSTRAINT UQ_DimJob
            UNIQUE NONCLUSTERED (job_title, seniority)
    );
END;
GO

-- Dimension 4: Date
IF OBJECT_ID('dw.DimDate', 'U') IS NULL
BEGIN
    CREATE TABLE dw.DimDate (
        date_key INT PRIMARY KEY,
        full_date DATE NOT NULL UNIQUE,
        day_number INT NOT NULL,
        month_number INT NOT NULL,
        month_name NVARCHAR(20) NOT NULL,
        quarter_number INT NOT NULL,
        year_number INT NOT NULL
    );
END;
GO

-- Fact table
IF OBJECT_ID('dw.FactJobPostings', 'U') IS NULL
BEGIN
    CREATE TABLE dw.FactJobPostings (
        fact_key BIGINT IDENTITY(1,1) PRIMARY KEY,
        job_id NVARCHAR(100) NOT NULL UNIQUE,

        job_key INT NOT NULL,
        employer_key INT NOT NULL,
        region_key INT NOT NULL,
        date_key INT NOT NULL,

        is_green BIT,
        job_count INT NOT NULL DEFAULT 1,

        fetched_at DATETIMEOFFSET(7),

        CONSTRAINT FK_Fact_Job
            FOREIGN KEY (job_key)
            REFERENCES dw.DimJob(job_key),

        CONSTRAINT FK_Fact_Employer
            FOREIGN KEY (employer_key)
            REFERENCES dw.DimEmployer(employer_key),

        CONSTRAINT FK_Fact_Region
            FOREIGN KEY (region_key)
            REFERENCES dw.DimRegion(region_key),

        CONSTRAINT FK_Fact_Date
            FOREIGN KEY (date_key)
            REFERENCES dw.DimDate(date_key),

        CONSTRAINT CK_Fact_JobCount
            CHECK (job_count = 1)
    );
END;
GO