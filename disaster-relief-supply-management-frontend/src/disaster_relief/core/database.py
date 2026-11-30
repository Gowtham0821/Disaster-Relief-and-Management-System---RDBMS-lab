"""SQLite data layer for the Disaster Relief Supply Management System."""
from __future__ import annotations
import hashlib, hmac, os, sqlite3
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB = ROOT / 'data' / 'disaster_relief.db'

class DatabaseManager:
    def __init__(self, db_path=None):
        self.db_path = str(db_path or DEFAULT_DB)
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_database()

    def connect(self):
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute('PRAGMA foreign_keys = ON')
        return conn

    @staticmethod
    def hash_password(password: str) -> str:
        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 240000)
        return 'pbkdf2_sha256$240000$%s$%s' % (salt.hex(), digest.hex())

    @staticmethod
    def verify_password(password: str, stored: str) -> bool:
        try:
            scheme, rounds, salt_hex, digest_hex = stored.split('$')
            if scheme != 'pbkdf2_sha256':
                # Compatibility with the original prototype's SHA-256 hashes.
                return hmac.compare_digest(hashlib.sha256(password.encode()).hexdigest(), stored)
            digest = hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt_hex), int(rounds))
            return hmac.compare_digest(digest.hex(), digest_hex)
        except (ValueError, TypeError):
            return False

    def init_database(self):
        with self.connect() as c:
            c.executescript('''
            CREATE TABLE IF NOT EXISTS users(
              id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE,
              email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
              emergency_type TEXT NOT NULL, location TEXT NOT NULL, contact_info TEXT NOT NULL,
              created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS volunteers(
              id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE,
              email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, skills TEXT,
              availability TEXT, location TEXT NOT NULL, contact_info TEXT NOT NULL,
              status TEXT NOT NULL DEFAULT 'active', created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS admins(
              id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE,
              email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, role TEXT DEFAULT 'admin');
            CREATE TABLE IF NOT EXISTS emergency_requests(
              id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
              request_type TEXT NOT NULL, description TEXT NOT NULL,
              priority TEXT NOT NULL DEFAULT 'Medium', status TEXT NOT NULL DEFAULT 'Pending',
              location TEXT NOT NULL, contact_info TEXT NOT NULL,
              created_at TEXT DEFAULT CURRENT_TIMESTAMP, updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
              assigned_volunteer_id INTEGER, admin_notes TEXT,
              FOREIGN KEY(user_id) REFERENCES users(id),
              FOREIGN KEY(assigned_volunteer_id) REFERENCES volunteers(id));
            CREATE TABLE IF NOT EXISTS inventory(
              id INTEGER PRIMARY KEY AUTOINCREMENT, item_name TEXT NOT NULL,
              category TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity >= 0),
              unit TEXT NOT NULL, location TEXT NOT NULL, expiry_date TEXT,
              status TEXT NOT NULL DEFAULT 'Available', created_at TEXT DEFAULT CURRENT_TIMESTAMP,
              updated_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS supply_requests(
              id INTEGER PRIMARY KEY AUTOINCREMENT, emergency_request_id INTEGER NOT NULL,
              inventory_id INTEGER NOT NULL, requested_quantity INTEGER NOT NULL,
              allocated_quantity INTEGER NOT NULL DEFAULT 0, status TEXT DEFAULT 'Pending',
              created_at TEXT DEFAULT CURRENT_TIMESTAMP,
              FOREIGN KEY(emergency_request_id) REFERENCES emergency_requests(id),
              FOREIGN KEY(inventory_id) REFERENCES inventory(id));
            ''')
            row = c.execute('SELECT id FROM admins WHERE email=?', ('admin@disaster-relief.com',)).fetchone()
            if not row:
                c.execute('INSERT INTO admins(username,email,password_hash,role) VALUES(?,?,?,?)',
                          ('admin','admin@disaster-relief.com',self.hash_password('admin123'),'admin'))

    def register(self, role, username, email, password, location, contact, emergency_type='', skills='', availability=''):
        if role not in ('user','volunteer'): raise ValueError('Invalid account type')
        if not all(x.strip() for x in (username,email,password,location,contact)): raise ValueError('All required fields must be filled.')
        table = 'users' if role == 'user' else 'volunteers'
        try:
            with self.connect() as c:
                if role == 'user':
                    c.execute('INSERT INTO users(username,email,password_hash,emergency_type,location,contact_info) VALUES(?,?,?,?,?,?)',
                              (username.strip(),email.strip().lower(),self.hash_password(password),emergency_type.strip() or 'General',location.strip(),contact.strip()))
                else:
                    c.execute('INSERT INTO volunteers(username,email,password_hash,skills,availability,location,contact_info) VALUES(?,?,?,?,?,?,?)',
                              (username.strip(),email.strip().lower(),self.hash_password(password),skills.strip(),availability.strip(),location.strip(),contact.strip()))
            return True
        except sqlite3.IntegrityError:
            return False

    def authenticate_user(self,email,password):
        with self.connect() as c:
            for table, role in [('users','user'),('volunteers','volunteer'),('admins','admin')]:
                row=c.execute(f'SELECT * FROM {table} WHERE email=? COLLATE NOCASE',(email.strip(),)).fetchone()
                if row and self.verify_password(password,row['password_hash']):
                    data=dict(row); data['role']=role; data.pop('password_hash',None); return data
        return None

    def create_emergency_request(self,user_id,request_type,description,priority,location,contact_info):
        with self.connect() as c:
            cur=c.execute('INSERT INTO emergency_requests(user_id,request_type,description,priority,location,contact_info) VALUES(?,?,?,?,?,?)',
                          (user_id,request_type,description,priority,location,contact_info))
            return cur.lastrowid

    def get_emergency_requests(self,status=None,user_id=None,volunteer_id=None):
        sql='''SELECT er.*,u.username, v.username AS volunteer_name FROM emergency_requests er
               JOIN users u ON u.id=er.user_id LEFT JOIN volunteers v ON v.id=er.assigned_volunteer_id WHERE 1=1'''
        args=[]
        if status: sql+=' AND er.status=?'; args.append(status)
        if user_id is not None: sql+=' AND er.user_id=?'; args.append(user_id)
        if volunteer_id is not None: sql+=' AND er.assigned_volunteer_id=?'; args.append(volunteer_id)
        sql+=' ORDER BY CASE er.priority WHEN \'Critical\' THEN 1 WHEN \'High\' THEN 2 WHEN \'Medium\' THEN 3 ELSE 4 END, er.created_at DESC'
        with self.connect() as c: return [dict(r) for r in c.execute(sql,args)]

    def update_request_status(self,request_id,status,admin_notes=None,assigned_volunteer_id=None):
        with self.connect() as c:
            cur=c.execute('UPDATE emergency_requests SET status=?,admin_notes=?,assigned_volunteer_id=COALESCE(?,assigned_volunteer_id),updated_at=CURRENT_TIMESTAMP WHERE id=?',
                          (status,admin_notes,assigned_volunteer_id,request_id))
            return cur.rowcount>0

    def get_inventory(self):
        with self.connect() as c: return [dict(r) for r in c.execute('SELECT * FROM inventory ORDER BY item_name')]

    def add_inventory_item(self,item_name,category,quantity,unit,location,expiry_date=None):
        if int(quantity)<0: raise ValueError('Quantity cannot be negative')
        with self.connect() as c:
            c.execute('INSERT INTO inventory(item_name,category,quantity,unit,location,expiry_date) VALUES(?,?,?,?,?,?)',
                      (item_name,category,int(quantity),unit,location,expiry_date or None))
        return True

    def update_inventory_quantity(self,item_id,new_quantity):
        if int(new_quantity)<0: raise ValueError('Quantity cannot be negative')
        with self.connect() as c:
            cur=c.execute('UPDATE inventory SET quantity=?,updated_at=CURRENT_TIMESTAMP WHERE id=?',(int(new_quantity),item_id))
            return cur.rowcount>0

    def get_volunteers(self):
        with self.connect() as c: return [dict(r) for r in c.execute('SELECT id,username,email,skills,availability,location,contact_info,status FROM volunteers ORDER BY username')]

    def assign_request_to_volunteer(self,request_id,volunteer_id,admin_notes=None):
        with self.connect() as c:
            cur=c.execute("UPDATE emergency_requests SET assigned_volunteer_id=?,admin_notes=?,status='Assigned',updated_at=CURRENT_TIMESTAMP WHERE id=?",
                          (volunteer_id,admin_notes,request_id))
            return cur.rowcount>0

    def get_volunteer_assignments(self,volunteer_id):
        return self.get_emergency_requests(volunteer_id=volunteer_id)

    def get_user_emergency_requests(self,user_id,status=None):
        return self.get_emergency_requests(status=status,user_id=user_id)
