-- Smart Parking Guard — Microsoft SQL Server schema (SSMS)
-- Database name: smart_parking_guard
-- Images and videos are stored as VARBINARY(MAX) in media_files.

IF DB_ID(N'smart_parking_guard') IS NULL
BEGIN
    CREATE DATABASE smart_parking_guard;
END
GO

USE smart_parking_guard;
GO

-- Security operators (JWT login)
IF OBJECT_ID(N'dbo.users', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.users (
        id              INT            IDENTITY(1,1) NOT NULL PRIMARY KEY,
        email           NVARCHAR(255)  NOT NULL,
        password_hash   NVARCHAR(255)  NOT NULL,
        name            NVARCHAR(120)  NOT NULL,
        role            NVARCHAR(32)   NOT NULL CONSTRAINT DF_users_role DEFAULT (N'admin'),
        is_active       BIT            NOT NULL CONSTRAINT DF_users_is_active DEFAULT (1),
        created_at      DATETIME2(0)   NULL,
        updated_at      DATETIME2(0)   NULL,
        CONSTRAINT UQ_users_email UNIQUE (email)
    );
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_users_email' AND object_id = OBJECT_ID(N'dbo.users')
)
BEGIN
    CREATE INDEX ix_users_email ON dbo.users (email);
END
GO

-- Binary media storage (evidence, demo camera assets, live frame)
IF OBJECT_ID(N'dbo.media_files', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.media_files (
        id              INT            IDENTITY(1,1) NOT NULL PRIMARY KEY,
        category        NVARCHAR(32)   NOT NULL,
        media_type      NVARCHAR(16)   NOT NULL,
        content_type    NVARCHAR(64)   NOT NULL,
        file_name       NVARCHAR(255)  NULL,
        data            VARBINARY(MAX) NOT NULL,
        created_at      DATETIME2(0)   NULL
    );
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_media_files_category' AND object_id = OBJECT_ID(N'dbo.media_files')
)
BEGIN
    CREATE INDEX ix_media_files_category ON dbo.media_files (category);
END
GO

-- Authorized / registered vehicles
IF OBJECT_ID(N'dbo.vehicles', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.vehicles (
        id              INT            IDENTITY(1,1) NOT NULL PRIMARY KEY,
        plate_number    NVARCHAR(32)   NOT NULL,
        owner_name      NVARCHAR(120)  NOT NULL,
        employee_id     NVARCHAR(64)   NOT NULL CONSTRAINT DF_vehicles_employee_id DEFAULT (N''),
        department      NVARCHAR(120)  NOT NULL CONSTRAINT DF_vehicles_department DEFAULT (N''),
        vehicle_type    NVARCHAR(32)   NOT NULL CONSTRAINT DF_vehicles_vehicle_type DEFAULT (N'car'),
        authorized      BIT            NOT NULL CONSTRAINT DF_vehicles_authorized DEFAULT (1),
        created_at      DATETIME2(0)   NULL,
        updated_at      DATETIME2(0)   NULL,
        CONSTRAINT UQ_vehicles_plate_number UNIQUE (plate_number)
    );
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_vehicles_plate_number' AND object_id = OBJECT_ID(N'dbo.vehicles')
)
BEGIN
    CREATE INDEX ix_vehicles_plate_number ON dbo.vehicles (plate_number);
END
GO

-- Reserved parking zones (polygon as JSON text: [[x,y], ...])
IF OBJECT_ID(N'dbo.parking_zones', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.parking_zones (
        id              INT            IDENTITY(1,1) NOT NULL PRIMARY KEY,
        name            NVARCHAR(120)  NOT NULL,
        camera_id       NVARCHAR(64)   NULL,
        coordinates     NVARCHAR(MAX)  NOT NULL,
        active          BIT            NOT NULL CONSTRAINT DF_parking_zones_active DEFAULT (1),
        created_at      DATETIME2(0)   NULL,
        updated_at      DATETIME2(0)   NULL
    );
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_parking_zones_camera_id' AND object_id = OBJECT_ID(N'dbo.parking_zones')
)
BEGIN
    CREATE INDEX ix_parking_zones_camera_id ON dbo.parking_zones (camera_id);
END
GO

-- AI detection records (reference media_files IDs)
IF OBJECT_ID(N'dbo.detections', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.detections (
        id                   INT            IDENTITY(1,1) NOT NULL PRIMARY KEY,
        plate_number         NVARCHAR(32)   NOT NULL,
        vehicle_confidence   FLOAT          NOT NULL CONSTRAINT DF_detections_vehicle_confidence DEFAULT (0.0),
        ocr_confidence       FLOAT          NOT NULL CONSTRAINT DF_detections_ocr_confidence DEFAULT (0.0),
        image_media_id       INT            NULL,
        vehicle_media_id     INT            NULL,
        plate_media_id       INT            NULL,
        zone_id              INT            NULL,
        status               NVARCHAR(32)   NOT NULL CONSTRAINT DF_detections_status DEFAULT (N'unknown'),
        detection_time       DATETIME2(0)   NULL,
        CONSTRAINT FK_detections_image_media FOREIGN KEY (image_media_id) REFERENCES dbo.media_files (id),
        CONSTRAINT FK_detections_vehicle_media FOREIGN KEY (vehicle_media_id) REFERENCES dbo.media_files (id),
        CONSTRAINT FK_detections_plate_media FOREIGN KEY (plate_media_id) REFERENCES dbo.media_files (id)
    );
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_detections_plate_number' AND object_id = OBJECT_ID(N'dbo.detections')
)
BEGIN
    CREATE INDEX ix_detections_plate_number ON dbo.detections (plate_number);
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_detections_zone_id' AND object_id = OBJECT_ID(N'dbo.detections')
)
BEGIN
    CREATE INDEX ix_detections_zone_id ON dbo.detections (zone_id);
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_detections_status' AND object_id = OBJECT_ID(N'dbo.detections')
)
BEGIN
    CREATE INDEX ix_detections_status ON dbo.detections (status);
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_detections_detection_time' AND object_id = OBJECT_ID(N'dbo.detections')
)
BEGIN
    CREATE INDEX ix_detections_detection_time ON dbo.detections (detection_time);
END
GO

-- Unauthorized vehicle alerts
IF OBJECT_ID(N'dbo.alerts', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.alerts (
        id               INT            IDENTITY(1,1) NOT NULL PRIMARY KEY,
        detection_id     INT            NOT NULL,
        plate_number     NVARCHAR(32)   NOT NULL,
        image_media_id   INT            NULL,
        alert_status     NVARCHAR(32)   NOT NULL CONSTRAINT DF_alerts_alert_status DEFAULT (N'active'),
        acknowledged_by  NVARCHAR(120)  NULL,
        acknowledged_at  DATETIME2(0)   NULL,
        resolved_at      DATETIME2(0)   NULL,
        created_at       DATETIME2(0)   NULL,
        last_seen_at     DATETIME2(0)   NULL,
        sighting_count   INT            NOT NULL CONSTRAINT DF_alerts_sighting_count DEFAULT (1),
        CONSTRAINT FK_alerts_detections FOREIGN KEY (detection_id) REFERENCES dbo.detections (id),
        CONSTRAINT FK_alerts_image_media FOREIGN KEY (image_media_id) REFERENCES dbo.media_files (id)
    );
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_alerts_detection_id' AND object_id = OBJECT_ID(N'dbo.alerts')
)
BEGIN
    CREATE INDEX ix_alerts_detection_id ON dbo.alerts (detection_id);
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_alerts_plate_number' AND object_id = OBJECT_ID(N'dbo.alerts')
)
BEGIN
    CREATE INDEX ix_alerts_plate_number ON dbo.alerts (plate_number);
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_alerts_alert_status' AND object_id = OBJECT_ID(N'dbo.alerts')
)
BEGIN
    CREATE INDEX ix_alerts_alert_status ON dbo.alerts (alert_status);
END
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = N'ix_alerts_created_at' AND object_id = OBJECT_ID(N'dbo.alerts')
)
BEGIN
    CREATE INDEX ix_alerts_created_at ON dbo.alerts (created_at);
END
GO
