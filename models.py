from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(db.Model):
    """Model cho người dùng"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    role = db.Column(db.String(20), nullable=False)  # 'teacher' hoặc 'student'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    submissions = db.relationship('Submission', backref='student', lazy=True, foreign_keys='Submission.student_id')
    challenge_answers = db.relationship('ChallengeAnswer', backref='student', lazy=True)
    
    def set_password(self, password):
        """Mã hóa mật khẩu"""
        self.password = generate_password_hash(password)
    
    def check_password(self, password):
        """Kiểm tra mật khẩu"""
        return check_password_hash(self.password, password)
    
    def to_dict(self, include_sensitive=False):
        """Chuyển đổi thành dictionary"""
        data = {
            'id': self.id,
            'username': self.username,
            'full_name': self.full_name,
            'email': self.email,
            'phone': self.phone,
            'role': self.role,
            'created_at': self.created_at.isoformat()
        }
        if include_sensitive:
            data['password'] = self.password
        return data

class Assignment(db.Model):
    """Model cho bài tập"""
    __tablename__ = 'assignments'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    teacher = db.relationship('User', backref='assignments')
    submissions = db.relationship('Submission', backref='assignment', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'teacher_id': self.teacher_id,
            'created_at': self.created_at.isoformat()
        }

class Submission(db.Model):
    """Model cho bài nộp"""
    __tablename__ = 'submissions'
    
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey('assignments.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    file_path = db.Column(db.String(255), nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Unique constraint: mỗi sinh viên chỉ nộp 1 bài cho 1 bài tập
    __table_args__ = (db.UniqueConstraint('assignment_id', 'student_id', name='unique_submission'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'assignment_id': self.assignment_id,
            'student_id': self.student_id,
            'submitted_at': self.submitted_at.isoformat()
        }

class Challenge(db.Model):
    """Model cho challenge (trò chơi giải đố)"""
    __tablename__ = 'challenges'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    hint = db.Column(db.Text, nullable=False)
    answer_file_name = db.Column(db.String(255), nullable=False)  # Tên file (không dấu, cách bởi khoảng trắng)
    answer_file_path = db.Column(db.String(255), nullable=False)  # Đường dẫn thực tế
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    teacher = db.relationship('User', backref='challenges')
    answers = db.relationship('ChallengeAnswer', backref='challenge', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'hint': self.hint,
            'teacher_id': self.teacher_id,
            'created_at': self.created_at.isoformat()
        }

class ChallengeAnswer(db.Model):
    """Model cho đáp án của challenge"""
    __tablename__ = 'challenge_answers'
    
    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    submitted_answer = db.Column(db.String(255), nullable=False)  # Đáp án người dùng gửi
    is_correct = db.Column(db.Boolean, default=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Unique constraint: mỗi sinh viên chỉ trả lời 1 lần cho 1 challenge
    __table_args__ = (db.UniqueConstraint('challenge_id', 'student_id', name='unique_challenge_answer'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'challenge_id': self.challenge_id,
            'student_id': self.student_id,
            'is_correct': self.is_correct,
            'submitted_at': self.submitted_at.isoformat()
        }
