import os
import sqlite3
from datetime import datetime

DB = "data/cloudops.db"
os.makedirs("data", exist_ok=True)

from contextlib import contextmanager

@contextmanager
def get_connection():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row

    try:
        yield conn
    finally:
        conn.close()

def list_resources():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                resource_id,
                name,
                resource_type,
                status,
                health,
                region,
                availability_zone
            FROM resources
        """)

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

def get_instance_status(instance_id):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                resource_id,
                name,
                resource_type,
                status,
                health,
                region,
                availability_zone
            FROM resources
            WHERE resource_id = ?
            AND resource_type = 'EC2'
        """, (instance_id,))

        row = cursor.fetchone()

        if row:
            return dict(row)

        return {"error": "EC2 instance not found"}

def get_recent_metrics(resource_id, metric_name=None):
    with get_connection() as conn:
        cursor = conn.cursor()

        if metric_name:
            cursor.execute("""
                SELECT
                    timestamp,
                    resource_id,
                    metric_name,
                    value,
                    unit
                FROM metrics
                WHERE resource_id = ?
                AND metric_name = ?
                ORDER BY timestamp
            """, (resource_id, metric_name))

        else:
            cursor.execute("""
                SELECT
                    timestamp,
                    resource_id,
                    metric_name,
                    value,
                    unit
                FROM metrics
                WHERE resource_id = ?
                ORDER BY timestamp
            """, (resource_id,))

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

def get_active_alarms():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                alarm_name,
                resource_id,
                metric_name,
                threshold,
                comparison_operator,
                state,
                updated_at
            FROM alarms
            WHERE state = 'ALARM'
            ORDER BY updated_at
        """)

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

def get_recent_events(resource_id=None):
    with get_connection() as conn:
        cursor = conn.cursor()

        if resource_id:
            cursor.execute("""
                SELECT
                    timestamp,
                    resource_id,
                    event_type,
                    message
                FROM events
                WHERE resource_id = ?
                ORDER BY timestamp
            """, (resource_id,))

        else:
            cursor.execute("""
                SELECT
                    timestamp,
                    resource_id,
                    event_type,
                    message
                FROM events
                ORDER BY timestamp
            """)

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

def create_incident(
    title,
    severity,
    related_resource_id,
    summary
):
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO incidents (
                created_at,
                title,
                severity,
                status,
                related_resource_id,
                summary,
                resolved_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            created_at,
            title,
            severity,
            "OPEN",
            related_resource_id,
            summary,
            None
        ))

        conn.commit()

        incident_id = cursor.lastrowid

    return {
        "incident_id": incident_id,
        "status": "OPEN",
        "message": "Incident created successfully"
    }

def list_incidents():
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM incidents
            ORDER BY created_at DESC
        """)

        rows = cursor.fetchall()

        return [dict(row) for row in rows]

