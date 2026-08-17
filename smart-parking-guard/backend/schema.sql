-- Smart Parking Guard — SQLite schema
-- One shared DB file: smart_parking_guard.db (created/used by the backend)

PRAGMA foreign_keys = ON;

-- Authorized / registered vehicles
CREATE TABLE IF NOT EXISTS vehicles (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    plate_number    VARCHAR(32)  NOT NULL UNIQUE,
    owner_name      VARCHAR(120) NOT NULL,
    employee_id     VARCHAR(64)  NOT NULL DEFAULT '',
    department      VARCHAR(120) NOT NULL DEFAULT '',
    vehicle_type    VARCHAR(32)  NOT NULL DEFAULT 'car',
    authorized      BOOLEAN      NOT NULL DEFAULT 1,
    created_at      DATETIME,
    updated_at      DATETIME
);

CREATE INDEX IF NOT EXISTS ix_vehicles_plate_number ON vehicles (plate_number);

-- Reserved parking zones (polygon as JSON: [[x,y], ...])
CREATE TABLE IF NOT EXISTS parking_zones (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            VARCHAR(120) NOT NULL,
    camera_id       VARCHAR(64),
    coordinates     JSON         NOT NULL,
    active          BOOLEAN      NOT NULL DEFAULT 1,
    created_at      DATETIME,
    updated_at      DATETIME
);

CREATE INDEX IF NOT EXISTS ix_parking_zones_camera_id ON parking_zones (camera_id);

-- AI detection / evidence path records
CREATE TABLE IF NOT EXISTS detections (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    plate_number         VARCHAR(32) NOT NULL,
    vehicle_confidence   FLOAT       NOT NULL DEFAULT 0.0,
    ocr_confidence       FLOAT       NOT NULL DEFAULT 0.0,
    image_path           VARCHAR(512),
    vehicle_image_path   VARCHAR(512),
    plate_image_path     VARCHAR(512),
    zone_id              INTEGER,
    status               VARCHAR(32) NOT NULL DEFAULT 'unknown',
    detection_time       DATETIME
);

CREATE INDEX IF NOT EXISTS ix_detections_plate_number   ON detections (plate_number);
CREATE INDEX IF NOT EXISTS ix_detections_zone_id        ON detections (zone_id);
CREATE INDEX IF NOT EXISTS ix_detections_status         ON detections (status);
CREATE INDEX IF NOT EXISTS ix_detections_detection_time ON detections (detection_time);

-- Unauthorized vehicle alerts
CREATE TABLE IF NOT EXISTS alerts (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    detection_id     INTEGER      NOT NULL,
    plate_number     VARCHAR(32)  NOT NULL,
    image_path       VARCHAR(512),
    alert_status     VARCHAR(32)  NOT NULL DEFAULT 'active',
    acknowledged_by  VARCHAR(120),
    acknowledged_at  DATETIME,
    resolved_at      DATETIME,
    created_at       DATETIME,
    last_seen_at     DATETIME,
    sighting_count   INTEGER      NOT NULL DEFAULT 1,
    FOREIGN KEY (detection_id) REFERENCES detections (id)
);

CREATE INDEX IF NOT EXISTS ix_alerts_detection_id ON alerts (detection_id);
CREATE INDEX IF NOT EXISTS ix_alerts_plate_number ON alerts (plate_number);
CREATE INDEX IF NOT EXISTS ix_alerts_alert_status ON alerts (alert_status);
CREATE INDEX IF NOT EXISTS ix_alerts_created_at   ON alerts (created_at);
