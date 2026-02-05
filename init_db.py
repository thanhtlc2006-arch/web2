"""
Script khởi tạo database với dữ liệu test
Chạy trước khi sử dụng ứng dụng lần đầu
"""

import os
import sys
from app import app, db
from models import User, Assignment, Challenge

def init_database():
    """Khởi tạo database và thêm dữ liệu test"""
    
    with app.app_context():
        # Xóa database cũ
        if os.path.exists('classroom.db'):
            os.remove('classroom.db')
            print("✓ Xóa database cũ")
        
        # Tạo tables
        db.create_all()
        print("✓ Tạo database mới")
        
        # Tạo giáo viên
        teacher = User(
            username='teacher',
            full_name='Nguyễn Văn A',
            email='teacher@example.com',
            phone='0123456789',
            role='teacher'
        )
        teacher.set_password('123456')
        db.session.add(teacher)
        print("✓ Tạo tài khoản giáo viên: teacher / 123456")
        
        # Tạo sinh viên
        students = [
            {
                'username': 'student1',
                'full_name': 'Trần Thị B',
                'email': 'student1@example.com',
                'phone': '0987654321'
            },
            {
                'username': 'student2',
                'full_name': 'Lê Văn C',
                'email': 'student2@example.com',
                'phone': '0912345678'
            },
            {
                'username': 'student3',
                'full_name': 'Phạm Thị D',
                'email': 'student3@example.com',
                'phone': '0934567890'
            }
        ]
        
        for student_data in students:
            student = User(
                username=student_data['username'],
                full_name=student_data['full_name'],
                email=student_data['email'],
                phone=student_data['phone'],
                role='student'
            )
            student.set_password('123456')
            db.session.add(student)
        
        print(f"✓ Tạo {len(students)} tài khoản sinh viên (mật khẩu: 123456)")
        
        db.session.commit()
        
        print("\n" + "="*50)
        print("✨ Khởi tạo database thành công!")
        print("="*50)
        print("\n📋 Danh sách tài khoản test:\n")
        print("👨‍🏫 GIÁO VIÊN:")
        print("  Username: teacher")
        print("  Mật khẩu: 123456")
        print("  Email: teacher@example.com")
        print("\n👨‍🎓 SINH VIÊN:")
        for student_data in students:
            print(f"  Username: {student_data['username']}")
            print(f"  Họ tên: {student_data['full_name']}")
            print(f"  Mật khẩu: 123456")
            print()

if __name__ == '__main__':
    init_database()
