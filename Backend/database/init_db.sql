USE [master];
GO

IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = 'sensors_db')
    CREATE DATABASE sensors_db;
GO

USE sensors_db;
GO

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'sensors')
BEGIN
    CREATE TABLE sensors (
        id INT PRIMARY KEY IDENTITY(1,1),
        sensor_id NVARCHAR(100) UNIQUE NOT NULL,   
        sensor_type NVARCHAR(50) NOT NULL,         
        sensor_name NVARCHAR(100) NOT NULL,        
        registered_at DATETIME2 DEFAULT CURRENT_TIMESTAMP
    );
END

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'sensor_data')
BEGIN
    CREATE TABLE sensor_data (
        id INT PRIMARY KEY IDENTITY(1,1),
        sensor_id NVARCHAR(100) NOT NULL,           
        value FLOAT NOT NULL,
        timestamp DATETIME2 DEFAULT CURRENT_TIMESTAMP
    );
    CREATE UNIQUE INDEX uniq_sensor_time ON sensor_data(sensor_id, timestamp);
END

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'outliers')
BEGIN
    CREATE TABLE outliers (
        id INT PRIMARY KEY IDENTITY(1,1),
        sensor_id NVARCHAR(100) NOT NULL,
        value FLOAT NOT NULL,
        timestamp DATETIME2 DEFAULT CURRENT_TIMESTAMP,
        source_data_id INT
    );
END
