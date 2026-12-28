import os
import sqlite3

from pathlib import Path
import sqlite3

from database import DB, get_connection

def create_database():

    with sqlite3.connect(DB) as conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        cursor = conn.cursor()

        cursor.execute("DROP TABLE IF EXISTS incidents")
        cursor.execute("DROP TABLE IF EXISTS events")
        cursor.execute("DROP TABLE IF EXISTS alarms")
        cursor.execute("DROP TABLE IF EXISTS metrics")
        cursor.execute("DROP TABLE IF EXISTS resources")

        conn.commit()

        conn.execute("PRAGMA foreign_keys = ON")

        

        cursor.execute("""
        CREATE TABLE resources (
            resource_id TEXT PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            resource_type TEXT NOT NULL,
            status TEXT NOT NULL,
            health TEXT NOT NULL,
            region TEXT NOT NULL,
            availability_zone TEXT
        )
        """)

        cursor.execute("""
        CREATE TABLE metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            resource_id TEXT NOT NULL,
            metric_name TEXT NOT NULL,
            value REAL NOT NULL,
            unit TEXT,
            FOREIGN KEY (resource_id)
                REFERENCES resources(resource_id)
        )
        """)

        cursor.execute("""
        CREATE TABLE alarms (
            alarm_id INTEGER PRIMARY KEY AUTOINCREMENT,
            alarm_name TEXT NOT NULL UNIQUE,
            resource_id TEXT NOT NULL,
            metric_name TEXT NOT NULL,
            threshold REAL,
            comparison_operator TEXT,
            state TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (resource_id)
                REFERENCES resources(resource_id)
        )
        """)

        cursor.execute("""
        CREATE TABLE events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            resource_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            message TEXT NOT NULL,
            FOREIGN KEY (resource_id)
                REFERENCES resources(resource_id)
        )
        """)

        cursor.execute("""
        CREATE TABLE incidents (
            incident_id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            title TEXT NOT NULL,
            severity TEXT NOT NULL,
            status TEXT NOT NULL,
            related_resource_id TEXT,
            summary TEXT,
            resolved_at TEXT,
            FOREIGN KEY (related_resource_id)
                REFERENCES resources(resource_id)
        )
        """)

        conn.commit()

def seed_base_resources():

    resources = [
        (
            "i-demo001",
            "web-01",
            "EC2",
            "running",
            "healthy",
            "eu-north-1",
            "eu-north-1a"
        ),
        (
            "i-demo002",
            "web-02",
            "EC2",
            "running",
            "healthy",
            "eu-north-1",
            "eu-north-1b"
        ),
        (
            "i-demo003",
            "web-03",
            "EC2",
            "running",
            "healthy",
            "eu-north-1",
            "eu-north-1c"
        ),
        (
            "alb-demo001",
            "prod-web-alb",
            "ALB",
            "active",
            "healthy",
            "eu-north-1",
            None
        ),
        (
            "tg-demo001",
            "prod-web-tg",
            "TARGET_GROUP",
            "active",
            "healthy",
            "eu-north-1",
            None
        )
    ]

    with get_connection() as conn:
        conn.executemany("""
            INSERT INTO resources (
                resource_id,
                name,
                resource_type,
                status,
                health,
                region,
                availability_zone
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, resources)

        conn.commit()
def seed_normal_scenario():

    metrics = [
        ("2026-08-27 21:50:00", "i-demo001", "CPUUtilization", 31, "Percent"),
        ("2026-08-27 22:00:00", "i-demo001", "CPUUtilization", 33, "Percent"),

        ("2026-08-27 21:50:00", "i-demo002", "CPUUtilization", 38, "Percent"),
        ("2026-08-27 22:00:00", "i-demo002", "CPUUtilization", 40, "Percent"),

        ("2026-08-27 21:50:00", "i-demo003", "CPUUtilization", 27, "Percent"),
        ("2026-08-27 22:00:00", "i-demo003", "CPUUtilization", 29, "Percent"),

        ("2026-08-27 21:50:00", "alb-demo001", "TargetResponseTime", 0.35, "Seconds"),
        ("2026-08-27 22:00:00", "alb-demo001", "TargetResponseTime", 0.39, "Seconds"),

        ("2026-08-27 21:50:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 0, "Count"),
        ("2026-08-27 22:00:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 1, "Count"),

        ("2026-08-27 21:50:00", "tg-demo001", "HealthyHostCount", 3, "Count"),
        ("2026-08-27 22:00:00", "tg-demo001", "HealthyHostCount", 3, "Count")
    ]

    with get_connection() as conn:
        conn.executemany("""
            INSERT INTO metrics
            (timestamp, resource_id, metric_name, value, unit)
            VALUES (?, ?, ?, ?, ?)
        """, metrics)

        conn.commit()

def seed_bad_deployment_scenario():

    metrics = [
        ("2026-08-27 21:50:00", "i-demo002", "CPUUtilization", 38, "Percent"),
        ("2026-08-27 21:55:00", "i-demo002", "CPUUtilization", 58, "Percent"),
        ("2026-08-27 22:00:00", "i-demo002", "CPUUtilization", 76, "Percent"),
        ("2026-08-27 22:05:00", "i-demo002", "CPUUtilization", 96, "Percent"),

        ("2026-08-27 21:50:00", "alb-demo001", "TargetResponseTime", 0.35, "Seconds"),
        ("2026-08-27 21:55:00", "alb-demo001", "TargetResponseTime", 0.42, "Seconds"),
        ("2026-08-27 22:00:00", "alb-demo001", "TargetResponseTime", 1.80, "Seconds"),
        ("2026-08-27 22:05:00", "alb-demo001", "TargetResponseTime", 4.70, "Seconds"),

        ("2026-08-27 21:50:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 0, "Count"),
        ("2026-08-27 21:55:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 2, "Count"),
        ("2026-08-27 22:00:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 27, "Count"),
        ("2026-08-27 22:05:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 83, "Count"),

        ("2026-08-27 21:50:00", "tg-demo001", "HealthyHostCount", 3, "Count"),
        ("2026-08-27 21:55:00", "tg-demo001", "HealthyHostCount", 3, "Count"),
        ("2026-08-27 22:00:00", "tg-demo001", "HealthyHostCount", 2, "Count"),
        ("2026-08-27 22:05:00", "tg-demo001", "HealthyHostCount", 2, "Count")
    ]

    alarms = [
        ("HighCPU-web02", "i-demo002", "CPUUtilization", 80, ">", "ALARM", "2026-08-27 22:05:00"),
        ("High5XXErrors", "alb-demo001", "HTTPCode_Target_5XX_Count", 50, ">", "ALARM", "2026-08-27 22:05:00"),
        ("HighResponseTime", "alb-demo001", "TargetResponseTime", 2, ">", "ALARM", "2026-08-27 22:05:00"),
        ("LowHealthyHostCount", "tg-demo001", "HealthyHostCount", 3, "<", "ALARM", "2026-08-27 22:00:00")
    ]

    events = [
        ("2026-08-27 21:50:00", "i-demo002", "deployment",
         "Application version 2.4 deployed to web-02"),

        ("2026-08-27 21:56:00", "i-demo002", "application_error",
         "Elevated application errors detected on web-02"),

        ("2026-08-27 21:57:00", "i-demo002", "health_check",
         "Application Load Balancer health check failed for web-02"),

        ("2026-08-27 21:58:00", "tg-demo001", "target_health",
         "web-02 marked unhealthy in prod-web-tg")
    ]

    with get_connection() as conn:

        conn.executemany("""
            INSERT INTO metrics
            (timestamp, resource_id, metric_name, value, unit)
            VALUES (?, ?, ?, ?, ?)
        """, metrics)

        conn.executemany("""
            INSERT INTO alarms (
                alarm_name,
                resource_id,
                metric_name,
                threshold,
                comparison_operator,
                state,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, alarms)

        conn.executemany("""
            INSERT INTO events
            (timestamp, resource_id, event_type, message)
            VALUES (?, ?, ?, ?)
        """, events)

        conn.execute("""
            UPDATE resources
            SET health = 'unhealthy'
            WHERE resource_id = 'i-demo002'
        """)

        conn.execute("""
            UPDATE resources
            SET health = 'degraded'
            WHERE resource_id IN ('alb-demo001', 'tg-demo001')
        """)

        conn.commit()

def seed_cpu_spike_scenario():

    metrics = [
        ("2026-08-27 21:50:00", "i-demo003", "CPUUtilization", 42, "Percent"),
        ("2026-08-27 21:55:00", "i-demo003", "CPUUtilization", 61, "Percent"),
        ("2026-08-27 22:00:00", "i-demo003", "CPUUtilization", 84, "Percent"),
        ("2026-08-27 22:05:00", "i-demo003", "CPUUtilization", 98, "Percent")
    ]

    alarms = [
        (
            "HighCPU-web03",
            "i-demo003",
            "CPUUtilization",
            80,
            ">",
            "ALARM",
            "2026-08-27 22:00:00"
        )
    ]

    events = [
        (
            "2026-08-27 22:00:00",
            "i-demo003",
            "performance_degradation",
            "Sustained high CPU utilization detected on web-03"
        )
    ]

    with get_connection() as conn:

        conn.executemany("""
            INSERT INTO metrics
            (timestamp, resource_id, metric_name, value, unit)
            VALUES (?, ?, ?, ?, ?)
        """, metrics)

        conn.executemany("""
            INSERT INTO alarms (
                alarm_name,
                resource_id,
                metric_name,
                threshold,
                comparison_operator,
                state,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, alarms)

        conn.executemany("""
            INSERT INTO events
            (timestamp, resource_id, event_type, message)
            VALUES (?, ?, ?, ?)
        """, events)

        conn.execute("""
            UPDATE resources
            SET health = 'degraded'
            WHERE resource_id = 'i-demo003'
        """)

        conn.commit()

def seed_instance_failure_scenario():

    metrics = [
        ("2026-08-27 21:50:00", "i-demo001", "StatusCheckFailed", 0, "Count"),
        ("2026-08-27 21:55:00", "i-demo001", "StatusCheckFailed", 0, "Count"),
        ("2026-08-27 22:00:00", "i-demo001", "StatusCheckFailed", 1, "Count"),
        ("2026-08-27 22:05:00", "i-demo001", "StatusCheckFailed", 1, "Count"),

        ("2026-08-27 21:50:00", "tg-demo001", "HealthyHostCount", 3, "Count"),
        ("2026-08-27 22:00:00", "tg-demo001", "HealthyHostCount", 2, "Count")
    ]

    alarms = [
        (
            "InstanceStatusCheckFailed-web01",
            "i-demo001",
            "StatusCheckFailed",
            1,
            ">=",
            "ALARM",
            "2026-08-27 22:00:00"
        ),
        (
            "LowHealthyHostCount",
            "tg-demo001",
            "HealthyHostCount",
            3,
            "<",
            "ALARM",
            "2026-08-27 22:00:00"
        )
    ]

    events = [
        (
            "2026-08-27 22:00:00",
            "i-demo001",
            "instance_failure",
            "EC2 instance status check failed for web-01"
        ),
        (
            "2026-08-27 22:01:00",
            "tg-demo001",
            "target_health",
            "web-01 marked unhealthy in prod-web-tg"
        )
    ]

    with get_connection() as conn:

        conn.executemany("""
            INSERT INTO metrics
            (timestamp, resource_id, metric_name, value, unit)
            VALUES (?, ?, ?, ?, ?)
        """, metrics)

        conn.executemany("""
            INSERT INTO alarms (
                alarm_name,
                resource_id,
                metric_name,
                threshold,
                comparison_operator,
                state,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, alarms)

        conn.executemany("""
            INSERT INTO events
            (timestamp, resource_id, event_type, message)
            VALUES (?, ?, ?, ?)
        """, events)

        conn.execute("""
            UPDATE resources
            SET status = 'impaired',
                health = 'unhealthy'
            WHERE resource_id = 'i-demo001'
        """)

        conn.execute("""
            UPDATE resources
            SET health = 'degraded'
            WHERE resource_id = 'tg-demo001'
        """)

        conn.commit()

def seed_alb_5xx_scenario():

    metrics = [
        ("2026-08-27 21:50:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 1, "Count"),
        ("2026-08-27 21:55:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 8, "Count"),
        ("2026-08-27 22:00:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 61, "Count"),
        ("2026-08-27 22:05:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 114, "Count"),

        ("2026-08-27 21:50:00", "alb-demo001", "TargetResponseTime", 0.40, "Seconds"),
        ("2026-08-27 22:05:00", "alb-demo001", "TargetResponseTime", 1.10, "Seconds"),

        ("2026-08-27 22:05:00", "tg-demo001", "HealthyHostCount", 3, "Count")
    ]

    alarms = [
        (
            "High5XXErrors",
            "alb-demo001",
            "HTTPCode_Target_5XX_Count",
            50,
            ">",
            "ALARM",
            "2026-08-27 22:00:00"
        )
    ]

    events = [
        (
            "2026-08-27 22:00:00",
            "alb-demo001",
            "error_spike",
            "Sudden increase in HTTP 5XX responses detected"
        )
    ]

    with get_connection() as conn:

        conn.executemany("""
            INSERT INTO metrics
            (timestamp, resource_id, metric_name, value, unit)
            VALUES (?, ?, ?, ?, ?)
        """, metrics)

        conn.executemany("""
            INSERT INTO alarms (
                alarm_name,
                resource_id,
                metric_name,
                threshold,
                comparison_operator,
                state,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, alarms)

        conn.executemany("""
            INSERT INTO events
            (timestamp, resource_id, event_type, message)
            VALUES (?, ?, ?, ?)
        """, events)

        conn.execute("""
            UPDATE resources
            SET health = 'degraded'
            WHERE resource_id = 'alb-demo001'
        """)

        conn.commit()

def seed_misleading_deployment_scenario():

    metrics = [
        ("2026-08-27 21:40:00", "i-demo002", "CPUUtilization", 37, "Percent"),
        ("2026-08-27 21:50:00", "i-demo002", "CPUUtilization", 38, "Percent"),
        ("2026-08-27 22:00:00", "i-demo002", "CPUUtilization", 39, "Percent"),
        ("2026-08-27 22:05:00", "i-demo002", "CPUUtilization", 38, "Percent"),

        ("2026-08-27 21:30:00", "i-demo003", "MemoryUtilization", 52, "Percent"),
        ("2026-08-27 21:40:00", "i-demo003", "MemoryUtilization", 68, "Percent"),
        ("2026-08-27 21:50:00", "i-demo003", "MemoryUtilization", 83, "Percent"),
        ("2026-08-27 22:00:00", "i-demo003", "MemoryUtilization", 97, "Percent"),
        ("2026-08-27 22:05:00", "i-demo003", "MemoryUtilization", 99, "Percent"),

        ("2026-08-27 21:50:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 1, "Count"),
        ("2026-08-27 22:00:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 58, "Count"),
        ("2026-08-27 22:05:00", "alb-demo001", "HTTPCode_Target_5XX_Count", 91, "Count"),

        ("2026-08-27 21:50:00", "tg-demo001", "HealthyHostCount", 3, "Count"),
        ("2026-08-27 22:00:00", "tg-demo001", "HealthyHostCount", 2, "Count"),
        ("2026-08-27 22:05:00", "tg-demo001", "HealthyHostCount", 2, "Count")
    ]

    alarms = [
        ("High5XXErrors", "alb-demo001", "HTTPCode_Target_5XX_Count", 50, ">", "ALARM", "2026-08-27 22:00:00"),
        ("LowHealthyHostCount", "tg-demo001", "HealthyHostCount", 3, "<", "ALARM", "2026-08-27 22:00:00")
    ]

    events = [
        ("2026-08-27 21:50:00", "i-demo002", "deployment",
         "Application version 2.4 deployed to web-02"),

        ("2026-08-27 21:58:00", "tg-demo001", "target_health",
         "One target marked unhealthy in prod-web-tg"),

        ("2026-08-27 22:00:00", "alb-demo001", "error_spike",
         "Sudden increase in HTTP 5XX responses detected")
    ]

    with get_connection() as conn:

        conn.executemany("""
            INSERT INTO metrics
            (timestamp, resource_id, metric_name, value, unit)
            VALUES (?, ?, ?, ?, ?)
        """, metrics)

        conn.executemany("""
            INSERT INTO alarms (
                alarm_name,
                resource_id,
                metric_name,
                threshold,
                comparison_operator,
                state,
                updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, alarms)

        conn.executemany("""
            INSERT INTO events
            (timestamp, resource_id, event_type, message)
            VALUES (?, ?, ?, ?)
        """, events)

        conn.execute("""
            UPDATE resources
            SET health = 'unhealthy'
            WHERE resource_id = 'i-demo003'
        """)

        conn.execute("""
            UPDATE resources
            SET health = 'degraded'
            WHERE resource_id IN ('alb-demo001', 'tg-demo001')
        """)

        conn.commit()

def load_scenario(scenario_name):

    create_database()
    seed_base_resources()

    scenario_name = scenario_name.upper()

    if scenario_name == "NORMAL":
        seed_normal_scenario()

    elif scenario_name == "BAD_DEPLOYMENT":
        seed_bad_deployment_scenario()

    elif scenario_name == "CPU_SPIKE":
        seed_cpu_spike_scenario()

    elif scenario_name == "INSTANCE_FAILURE":
        seed_instance_failure_scenario()

    elif scenario_name == "ALB_5XX_SPIKE":
        seed_alb_5xx_scenario()

    elif scenario_name == "MISLEADING_DEPLOYMENT":
        seed_misleading_deployment_scenario()

    else:
        raise ValueError(
            f"Unknown scenario: {scenario_name}"
        )

    print(f"Scenario loaded: {scenario_name}")


