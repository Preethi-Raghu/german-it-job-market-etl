FROM apache/airflow:3.1.0-python3.12

USER root

# Install system dependencies and SQL Server ODBC driver
RUN apt-get update \
    && ACCEPT_EULA=Y apt-get install -y \
    unixodbc \
    unixodbc-dev \
    msodbcsql18 \
    && rm -rf /var/lib/apt/lists/*

USER airflow

# Install Python dependencies
RUN pip install --no-cache-dir \
    "apache-airflow==3.1.0" \
    pandas \
    pyarrow \
    pyodbc \
    python-dotenv