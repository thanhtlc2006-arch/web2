import requests
import time
import os
import sys

BASES = ['http://127.0.0.1:5000', 'http://192.168.54.101:5000']

s = requests.Session()


def wait_server(timeout=20):
    start = time.time()
    while time.time() - start < timeout:
        for base in BASES:
            try:
                r = requests.get(base, timeout=2)
                print('probe', base, r.status_code)
                if r.status_code in (200, 302):
                    # return the working base
                    return base
            except Exception as e:
                print('probe error', base, str(e))
        time.sleep(0.5)
    return None


working = wait_server(30)
if not working:
    print('Server not ready (probed addresses:', BASES, ')')
    sys.exit(2)
else:
    BASE = working

# Helper to safe-register (ignore if exists)
def safe_register(username, full_name, email, role, password):
    payload = {
        'username': username,
        'full_name': full_name,
        'email': email,
        'role': role,
        'password': password
    }
    r = requests.post(BASE + '/register', json=payload)
    if r.status_code in (200,201):
        print('Registered', username)
    else:
        print('Register response for', username, r.status_code, r.text)

# Create teacher and student
safe_register('teacher1', 'Giao Vien', 'teacher1@example.test', 'teacher', 'pass123')
safe_register('student1', 'Sinh Vien', 'student1@example.test', 'student', 'pass123')

# Login as teacher and create assignment
r = s.post(BASE + '/login', json={'username':'teacher1','password':'pass123'})
print('Teacher login', r.status_code, r.text)

# Create an assignment file to upload
assign_file = 'sample_assignment.txt'
with open(assign_file, 'w', encoding='utf-8') as f:
    f.write('This is a sample assignment file for smoke test.')

files = {'file': open(assign_file, 'rb')}
data = {'title': 'Smoke Test Assignment', 'description': 'Auto-created by smoke test'}
r = s.post(BASE + '/api/assignments', files=files, data=data)
print('Create assignment', r.status_code, r.text)
files['file'].close()

# Get assignments to find id
r = s.get(BASE + '/api/assignments')
assignments = r.json() if r.ok else []
print('Assignments:', assignments)
if not assignments:
    print('No assignments found')
    sys.exit(3)
assignment_id = assignments[0]['id']
print('Using assignment id', assignment_id)

# Login as student using a new session
s2 = requests.Session()
r = s2.post(BASE + '/login', json={'username':'student1','password':'pass123'})
print('Student login', r.status_code, r.text)

# Submit assignment
submit_file = 'sample_submission.txt'
with open(submit_file, 'w', encoding='utf-8') as f:
    f.write('This is a sample submission file.')

files = {'file': open(submit_file, 'rb')}
r = s2.post(f"{BASE}/api/assignments/{assignment_id}/submit", files=files)
print('Submit assignment', r.status_code, r.text)
files['file'].close()

# Check submissions for student
r = s2.get(BASE + '/api/submissions')
print('Student submissions', r.status_code, r.text)

print('Smoke test finished')
