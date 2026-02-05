from flask import Flask, render_template, request, jsonify, session, redirect, url_for, send_file
from flask_sqlalchemy import SQLAlchemy
from models import db, User, Assignment, Submission, Challenge, ChallengeAnswer
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from functools import wraps

app = Flask(__name__)  # Tạo ứng dụng Flask

#Phần cấu hình
app.config['SECRET_KEY'] = 'your-secret-key-here-change-it-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///classroom.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max file size
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')

# Tạo thư mục uploads nếu chưa tồn tại
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'assignments'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'submissions'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'challenges'), exist_ok=True)

db.init_app(app)

# ===== DECORATORS =====
def login_required(f):
    """Yêu cầu đăng nhập"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def teacher_required(f):
    """Yêu cầu role giáo viên"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user or user.role != 'teacher':
            return jsonify({'error': 'Chỉ giáo viên mới có quyền truy cập'}), 403
        return f(*args, **kwargs)
    return decorated_function

def get_current_user():
    """Lấy người dùng hiện tại"""
    if 'user_id' in session:
        return User.query.get(session['user_id'])
    return None

# ===== AUTHENTICATION ROUTES =====
@app.route('/')
def home():
    """Trang chủ"""
    user = get_current_user()
    if user:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Đăng ký tài khoản"""
    if request.method == 'POST':
        data = request.get_json()
        
        # Kiểm tra username đã tồn tại
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Username đã tồn tại'}), 400
        
        # Kiểm tra email đã tồn tại
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'Email đã tồn tại'}), 400
        
        # Tạo user mới
        user = User(
            username=data['username'],
            full_name=data['full_name'],
            email=data['email'],
            phone=data.get('phone', ''),
            role=data.get('role', 'student')
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        return jsonify({'message': 'Đăng ký thành công', 'user_id': user.id}), 201
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Đăng nhập"""
    if request.method == 'POST':
        data = request.get_json()
        user = User.query.filter_by(username=data['username']).first()
        
        if user and user.check_password(data['password']):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            return jsonify({'message': 'Đăng nhập thành công', 'redirect': url_for('dashboard')}), 200
        
        return jsonify({'error': 'Username hoặc mật khẩu sai'}), 401
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Đăng xuất"""
    session.clear()
    return redirect(url_for('login'))

# ===== DASHBOARD =====
@app.route('/dashboard')
@login_required
def dashboard():
    """Trang dashboard"""
    user = get_current_user()
    return render_template('dashboard.html', user=user)

# ===== USER MANAGEMENT =====
@app.route('/api/users', methods=['GET'])
@login_required
def get_users():
    """Lấy danh sách người dùng"""
    users = User.query.all()
    return jsonify([user.to_dict() for user in users])

@app.route('/api/users/<int:user_id>', methods=['GET'])
@login_required
def get_user(user_id):
    """Lấy thông tin chi tiết người dùng"""
    user = User.query.get_or_404(user_id)
    return jsonify(user.to_dict())

@app.route('/api/users', methods=['POST'])
@teacher_required
def create_user():
    """Giáo viên tạo user (sinh viên)"""
    data = request.get_json()
    
    # Kiểm tra trùng username
    if User.query.filter_by(username=data['username']).first():
        return jsonify({'error': 'Username đã tồn tại'}), 400
    
    user = User(
        username=data['username'],
        full_name=data['full_name'],
        email=data['email'],
        phone=data.get('phone', ''),
        role=data.get('role', 'student')
    )
    user.set_password(data['password'])
    
    db.session.add(user)
    db.session.commit()
    
    return jsonify({'message': 'Tạo user thành công', 'user': user.to_dict()}), 201

@app.route('/api/users/<int:user_id>', methods=['PUT'])
@login_required
def update_user(user_id):
    """Cập nhật thông tin user"""
    user = User.query.get_or_404(user_id)
    current_user = get_current_user()
    data = request.get_json()
    
    # Kiểm tra quyền
    if current_user.id != user_id and current_user.role != 'teacher':
        return jsonify({'error': 'Bạn không có quyền chỉnh sửa'}), 403
    
    # Sinh viên không được sửa username và full_name
    if current_user.role == 'student' and current_user.id == user_id:
        if 'username' in data or 'full_name' in data:
            return jsonify({'error': 'Sinh viên không được sửa username và họ tên'}), 403
    
    # Cập nhật thông tin
    if 'email' in data:
        user.email = data['email']
    if 'phone' in data:
        user.phone = data['phone']
    if 'password' in data and data['password']:
        user.set_password(data['password'])
    if current_user.role == 'teacher':
        if 'full_name' in data:
            user.full_name = data['full_name']
    
    user.updated_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify({'message': 'Cập nhật thành công', 'user': user.to_dict()})

@app.route('/api/users/<int:user_id>', methods=['DELETE'])
@teacher_required
def delete_user(user_id):
    """Giáo viên xóa user"""
    user = User.query.get_or_404(user_id)
    
    # Không cho xóa giáo viên
    if user.role == 'teacher':
        return jsonify({'error': 'Không được xóa tài khoản giáo viên'}), 403
    
    db.session.delete(user)
    db.session.commit()
    
    return jsonify({'message': 'Xóa user thành công'})

# ===== ASSIGNMENTS =====
@app.route('/api/assignments', methods=['GET'])
@login_required
def get_assignments():
    """Lấy danh sách bài tập"""
    assignments = Assignment.query.all()
    return jsonify([a.to_dict() for a in assignments])

@app.route('/api/assignments', methods=['POST'])
@teacher_required
def create_assignment():
    """Giáo viên tạo bài tập"""
    if 'file' not in request.files:
        return jsonify({'error': 'Không có file'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Không chọn file'}), 400
    
    filename = secure_filename(file.filename)
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S_')
    filename = timestamp + filename
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], 'assignments', filename)
    file.save(file_path)
    
    assignment = Assignment(
        title=request.form.get('title'),
        description=request.form.get('description'),
        teacher_id=session['user_id'],
        file_path=file_path
    )
    
    db.session.add(assignment)
    db.session.commit()
    
    return jsonify({'message': 'Tạo bài tập thành công', 'assignment': assignment.to_dict()}), 201

@app.route('/api/assignments/<int:assignment_id>', methods=['DELETE'])
@teacher_required
def delete_assignment(assignment_id):
    """Giáo viên xóa bài tập"""
    assignment = Assignment.query.get_or_404(assignment_id)
    
    if assignment.teacher_id != session['user_id']:
        return jsonify({'error': 'Bạn không có quyền xóa'}), 403
    
    # Xóa file
    if os.path.exists(assignment.file_path):
        os.remove(assignment.file_path)
    
    db.session.delete(assignment)
    db.session.commit()
    
    return jsonify({'message': 'Xóa bài tập thành công'})

@app.route('/api/assignments/<int:assignment_id>/download')
@login_required
def download_assignment(assignment_id):
    """Tải file bài tập"""
    assignment = Assignment.query.get_or_404(assignment_id)
    
    if not os.path.exists(assignment.file_path):
        return jsonify({'error': 'File không tồn tại'}), 404
    
    return send_file(assignment.file_path, as_attachment=True)

# ===== SUBMISSIONS =====
@app.route('/api/submissions', methods=['GET'])
@login_required
def get_submissions():
    """Lấy danh sách bài nộp"""
    user = get_current_user()
    
    if user.role == 'teacher':
        # Giáo viên xem tất cả bài nộp
        submissions = Submission.query.all()
    else:
        # Sinh viên xem bài của mình
        submissions = Submission.query.filter_by(student_id=user.id).all()
    
    data = []
    for s in submissions:
        sub_data = s.to_dict()
        sub_data['assignment_title'] = s.assignment.title
        sub_data['student_name'] = s.student.full_name
        sub_data['student_id'] = s.student.id
        sub_data['assignment_id'] = s.assignment.id
        data.append(sub_data)
    
    return jsonify(data)

@app.route('/api/assignments/<int:assignment_id>/submit', methods=['POST'])
@login_required
def submit_assignment(assignment_id):
    """Sinh viên nộp bài"""
    user = get_current_user()
    if user.role != 'student':
        return jsonify({'error': 'Chỉ sinh viên mới nộp bài'}), 403
    
    assignment = Assignment.query.get_or_404(assignment_id)
    
    if 'file' not in request.files:
        return jsonify({'error': 'Không có file'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Không chọn file'}), 400
    
    # Kiểm tra đã nộp chưa
    existing = Submission.query.filter_by(
        assignment_id=assignment_id,
        student_id=user.id
    ).first()
    
    if existing:
        # Xóa file cũ
        if os.path.exists(existing.file_path):
            os.remove(existing.file_path)
        db.session.delete(existing)
    
    filename = secure_filename(file.filename)
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S_')
    filename = f"{assignment_id}_{user.id}_{timestamp}{filename}"
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], 'submissions', filename)
    file.save(file_path)
    
    submission = Submission(
        assignment_id=assignment_id,
        student_id=user.id,
        file_path=file_path
    )
    
    db.session.add(submission)
    db.session.commit()
    
    return jsonify({'message': 'Nộp bài thành công', 'submission': submission.to_dict()}), 201

@app.route('/api/submissions/<int:submission_id>/download')
@login_required
def download_submission(submission_id):
    """Tải file bài nộp (chỉ giáo viên)"""
    submission = Submission.query.get_or_404(submission_id)
    user = get_current_user()
    
    if user.role != 'teacher':
        return jsonify({'error': 'Chỉ giáo viên mới tải được'}), 403
    
    if not os.path.exists(submission.file_path):
        return jsonify({'error': 'File không tồn tại'}), 404
    
    return send_file(submission.file_path, as_attachment=True)

# ===== CHALLENGES =====
@app.route('/api/challenges', methods=['GET'])
@login_required
def get_challenges():
    """Lấy danh sách challenge"""
    challenges = Challenge.query.all()
    return jsonify([c.to_dict() for c in challenges])

@app.route('/api/challenges', methods=['POST'])
@teacher_required
def create_challenge():
    """Giáo viên tạo challenge"""
    if 'file' not in request.files:
        return jsonify({'error': 'Không có file'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Không chọn file'}), 400
    
    # Lưu file với tên không dấu
    answer_file_name = request.form.get('answer_file_name')  # Tên không dấu, cách bởi khoảng trắng
    if not answer_file_name:
        return jsonify({'error': 'Chưa nhập tên đáp án'}), 400
    
    filename = secure_filename(file.filename)
    timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S_')
    filename = timestamp + filename
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], 'challenges', filename)
    file.save(file_path)
    
    challenge = Challenge(
        title=request.form.get('title'),
        hint=request.form.get('hint'),
        answer_file_name=answer_file_name,
        answer_file_path=file_path,
        teacher_id=session['user_id']
    )
    
    db.session.add(challenge)
    db.session.commit()
    
    return jsonify({'message': 'Tạo challenge thành công', 'challenge': challenge.to_dict()}), 201

@app.route('/api/challenges/<int:challenge_id>/submit', methods=['POST'])
@login_required
def submit_challenge(challenge_id):
    """Sinh viên trả lời challenge"""
    user = get_current_user()
    if user.role != 'student':
        return jsonify({'error': 'Chỉ sinh viên mới trả lời'}), 403
    
    challenge = Challenge.query.get_or_404(challenge_id)
    data = request.get_json()
    submitted_answer = data.get('answer', '').strip()
    
    # Chuẩn hóa đáp án (chuyển thành chữ thường, loại bỏ dấu cách thừa)
    submitted_normalized = ' '.join(submitted_answer.lower().split())
    answer_file_normalized = ' '.join(challenge.answer_file_name.lower().split())
    
    # Kiểm tra đáp án
    is_correct = submitted_normalized == answer_file_normalized
    
    # Kiểm tra đã trả lời chưa
    existing = ChallengeAnswer.query.filter_by(
        challenge_id=challenge_id,
        student_id=user.id
    ).first()
    
    if existing:
        return jsonify({'error': 'Bạn đã trả lời challenge này rồi'}), 400
    
    answer = ChallengeAnswer(
        challenge_id=challenge_id,
        student_id=user.id,
        submitted_answer=submitted_answer,
        is_correct=is_correct
    )
    
    db.session.add(answer)
    db.session.commit()
    
    response_data = {
        'is_correct': is_correct,
        'message': 'Đúng rồi! 🎉' if is_correct else 'Sai rồi, thử lại nhé!'
    }
    
    # Nếu đúng, trả về nội dung file
    if is_correct:
        try:
            with open(challenge.answer_file_path, 'r', encoding='utf-8') as f:
                response_data['content'] = f.read()
        except:
            response_data['content'] = 'Không thể đọc file'
    
    return jsonify(response_data), 201

@app.route('/api/challenges/<int:challenge_id>', methods=['DELETE'])
@teacher_required
def delete_challenge(challenge_id):
    """Giáo viên xóa challenge"""
    challenge = Challenge.query.get_or_404(challenge_id)
    
    if challenge.teacher_id != session['user_id']:
        return jsonify({'error': 'Bạn không có quyền xóa'}), 403
    
    # Xóa file
    if os.path.exists(challenge.answer_file_path):
        os.remove(challenge.answer_file_path)
    
    db.session.delete(challenge)
    db.session.commit()
    
    return jsonify({'message': 'Xóa challenge thành công'})

# ===== ERROR HANDLERS =====
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Không tìm thấy'}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Lỗi server'}), 500

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=True)
