import sqlite3
import os
from datetime import datetime

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'plates.db')

def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS plates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_text TEXT NOT NULL,
            confidence REAL,
            image_path TEXT,
            detected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            vehicle_type TEXT,
            notes TEXT
        )
    ''')
    conn.commit()
    conn.close()

def insert_plate(plate_text, confidence, image_path, vehicle_type=None, notes=None):
    conn = get_db_connection()
    cursor = conn.execute('''
        INSERT INTO plates (plate_text, confidence, image_path, vehicle_type, notes)
        VALUES (?, ?, ?, ?, ?)
    ''', (plate_text, confidence, image_path, vehicle_type, notes))
    conn.commit()
    plate_id = cursor.lastrowid
    conn.close()
    return plate_id

def get_all_plates(page=1, per_page=50):
    conn = get_db_connection()
    offset = (page - 1) * per_page
    plates = conn.execute('''
        SELECT * FROM plates ORDER BY detected_at DESC LIMIT ? OFFSET ?
    ''', (per_page, offset)).fetchall()
    conn.close()
    return [dict(p) for p in plates]

def get_plate_by_id(plate_id):
    conn = get_db_connection()
    plate = conn.execute('SELECT * FROM plates WHERE id = ?', (plate_id,)).fetchone()
    conn.close()
    return dict(plate) if plate else None

def delete_plate(plate_id):
    conn = get_db_connection()
    plate = conn.execute('SELECT image_path FROM plates WHERE id = ?', (plate_id,)).fetchone()
    if plate and plate['image_path']:
        try:
            if os.path.exists(plate['image_path']):
                os.remove(plate['image_path'])
        except Exception:
            pass
    conn.execute('DELETE FROM plates WHERE id = ?', (plate_id,))
    conn.commit()
    conn.close()
    return plate is not None

def search_plates(query):
    conn = get_db_connection()
    plates = conn.execute('''
        SELECT * FROM plates 
        WHERE plate_text LIKE ? OR notes LIKE ?
        ORDER BY detected_at DESC
    ''', (f'%{query}%', f'%{query}%')).fetchall()
    conn.close()
    return [dict(p) for p in plates]

def get_stats():
    conn = get_db_connection()
    total = conn.execute('SELECT COUNT(*) as count FROM plates').fetchone()['count']
    today = conn.execute('''
        SELECT COUNT(*) as count FROM plates 
        WHERE DATE(detected_at) = DATE('now')
    ''').fetchone()['count']
    unique = conn.execute('SELECT COUNT(DISTINCT plate_text) as count FROM plates').fetchone()['count']
    conn.close()
    return {'total': total, 'today': today, 'unique': unique}
