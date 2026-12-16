
USE GermanITJobMarket;
GO

SET ANSI_NULLS ON;
GO

SET QUOTED_IDENTIFIER ON;
GO

IF OBJECT_ID('dbo.JobPostings', 'U') IS NULL
BEGIN

    CREATE TABLE dbo.JobPostings (
        id NVARCHAR(100) NOT NULL,
        source NVARCHAR(50) NULL,
        source_url NVARCHAR(500) NULL,
        license NVARCHAR(50) NULL,
        provenance NVARCHAR(255) NULL,
        fetched_at DATETIMEOFFSET(7) NULL,
        posted_date DATE NULL,
        lang NVARCHAR(10) NULL,
        title NVARCHAR(500) NOT NULL,
        employer NVARCHAR(255) NULL,
        region NVARCHAR(100) NOT NULL,
        nuts_code NVARCHAR(20) NULL,
        esco_occupation NVARCHAR(500) NULL,
        esco_skills NVARCHAR(MAX) NULL,
        is_green BIT NULL,
        kldb_2010 NVARCHAR(20) NULL,
        seniority NVARCHAR(50) NULL,
        salary_range NVARCHAR(MAX) NULL,

        CONSTRAINT PK_JobPostings
            PRIMARY KEY CLUSTERED (id)
    );

END;
GO
