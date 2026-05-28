#!/usr/bin/env python3
import sqlite3
import json
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime

DB_PATH = 'calligraphy.db'
ALLOWED_FONTS = ['楷书', '行书', '草书', '篆书', '隶书']

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS students
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  name TEXT NOT NULL,
                  age INTEGER,
                  font_style TEXT,
                  enroll_date TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS lessons
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id INTEGER,
                  date TEXT,
                  duration REAL,
                  comment TEXT,
                  FOREIGN KEY (student_id) REFERENCES students(id))''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS works
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  student_id INTEGER,
                  date TEXT,
                  work_name TEXT,
                  score INTEGER,
                  comment TEXT,
                  FOREIGN KEY (student_id) REFERENCES students(id))''')
    
    conn.commit()
    conn.close()

class RequestHandler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode())

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        if self.path == '/':
            self.serve_file('index.html', 'text/html; charset=utf-8')
        elif self.path == '/style.css':
            self.serve_file('style.css', 'text/css; charset=utf-8')
        elif self.path == '/app.js':
            self.serve_file('app.js', 'application/javascript; charset=utf-8')
        elif self.path.startswith('/api/students'):
            self.get_students()
        elif self.path.startswith('/api/lessons'):
            self.get_lessons()
        elif self.path.startswith('/api/works'):
            self.get_works()
        elif self.path.startswith('/api/progress'):
            self.get_progress()
        elif self.path.startswith('/api/excellent-works'):
            self.get_excellent_works()
        else:
            self.send_response(404)
            self.end_headers()

    def serve_file(self, filename, content_type):
        if os.path.exists(filename):
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.end_headers()
            with open(filename, 'rb') as f:
                self.wfile.write(f.read())
        else:
            self.send_response(404)
            self.end_headers()

    def get_students(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('SELECT * FROM students ORDER BY id DESC')
        students = [dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(students)

    def get_lessons(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('''SELECT lessons.*, students.name as student_name 
                     FROM lessons JOIN students ON lessons.student_id = students.id 
                     ORDER BY lessons.date DESC''')
        lessons = [dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(lessons)

    def get_works(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute('''SELECT works.*, students.name as student_name 
                     FROM works JOIN students ON works.student_id = students.id 
                     ORDER BY works.date DESC''')
        works = [dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(works)

    def get_progress(self):
        parts = self.path.split('/')
        student_id = parts[-1] if len(parts) > 3 else None
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        if student_id and student_id.isdigit():
            c.execute('''SELECT students.*, 
                                COALESCE(SUM(lessons.duration), 0) as total_hours,
                                COALESCE(AVG(works.score), 0) as avg_score,
                                COUNT(works.id) as work_count
                         FROM students 
                         LEFT JOIN lessons ON students.id = lessons.student_id
                         LEFT JOIN works ON students.id = works.student_id
                         WHERE students.id = ?
                         GROUP BY students.id''', (student_id,))
        else:
            c.execute('''SELECT students.*, 
                                COALESCE(SUM(lessons.duration), 0) as total_hours,
                                COALESCE(AVG(works.score), 0) as avg_score,
                                COUNT(works.id) as work_count
                         FROM students 
                         LEFT JOIN lessons ON students.id = lessons.student_id
                         LEFT JOIN works ON students.id = works.student_id
                         GROUP BY students.id''')
        
        progress = [dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(progress)

    def get_excellent_works(self):
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        now = datetime.now()
        month_start = f"{now.year}-{now.month:02d}-01"
        c.execute('''SELECT works.*, students.name as student_name 
                     FROM works JOIN students ON works.student_id = students.id 
                     WHERE works.score >= 90 AND works.date >= ?
                     ORDER BY works.score DESC''', (month_start,))
        works = [dict(row) for row in c.fetchall()]
        conn.close()
        self.send_json(works)

    def do_POST(self):
        content_length = int(self.headers['Content-Length'])
        body = self.rfile.read(content_length).decode()
        data = json.loads(body)
        
        if self.path == '/api/students':
            self.add_student(data)
        elif self.path == '/api/lessons':
            self.add_lesson(data)
        elif self.path == '/api/works':
            self.add_work(data)
        else:
            self.send_json({'error': 'Not found'}, 404)

    def add_student(self, data):
        font_style = data.get('font_style')
        if font_style and font_style not in ALLOWED_FONTS:
            self.send_json({'error': f'学习字体必须是以下之一: {", ".join(ALLOWED_FONTS)}'}, 400)
            return
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO students (name, age, font_style, enroll_date) VALUES (?, ?, ?, ?)',
                  (data['name'], data.get('age'), font_style, data.get('enroll_date')))
        conn.commit()
        student_id = c.lastrowid
        conn.close()
        self.send_json({'id': student_id, 'message': '添加成功'})

    def add_lesson(self, data):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO lessons (student_id, date, duration, comment) VALUES (?, ?, ?, ?)',
                  (data['student_id'], data['date'], data['duration'], data.get('comment', '')))
        conn.commit()
        lesson_id = c.lastrowid
        conn.close()
        self.send_json({'id': lesson_id, 'message': '添加成功'})

    def add_work(self, data):
        score = data.get('score')
        if score is None or not isinstance(score, (int, float)) or score < 1 or score > 100:
            self.send_json({'error': '作品得分必须在 1 到 100 之间'}, 400)
            return
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('INSERT INTO works (student_id, date, work_name, score, comment) VALUES (?, ?, ?, ?, ?)',
                  (data['student_id'], data['date'], data['work_name'], int(score), data.get('comment', '')))
        conn.commit()
        work_id = c.lastrowid
        conn.close()
        self.send_json({'id': work_id, 'message': '添加成功'})

    def do_DELETE(self):
        parts = self.path.split('/')
        if len(parts) < 4:
            self.send_json({'error': 'Invalid request'}, 400)
            return
        
        resource = parts[2]
        item_id = parts[3]
        
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        if resource == 'students':
            c.execute('DELETE FROM students WHERE id = ?', (item_id,))
            c.execute('DELETE FROM lessons WHERE student_id = ?', (item_id,))
            c.execute('DELETE FROM works WHERE student_id = ?', (item_id,))
        elif resource == 'lessons':
            c.execute('DELETE FROM lessons WHERE id = ?', (item_id,))
        elif resource == 'works':
            c.execute('DELETE FROM works WHERE id = ?', (item_id,))
        
        conn.commit()
        conn.close()
        self.send_json({'message': '删除成功'})

    def log_message(self, format, *args):
        pass

if __name__ == '__main__':
    init_db()
    server = HTTPServer(('localhost', 6300), RequestHandler)
    print('书法培训班管理系统已启动')
    print('访问地址: http://localhost:6300')
    print('按 Ctrl+C 停止服务器')
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
        print('\n服务器已停止')
