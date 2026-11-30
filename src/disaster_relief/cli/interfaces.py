"""Small functional command-line interface (alternative to the Tkinter GUI)."""
from getpass import getpass
from disaster_relief.core.database import DatabaseManager

def main():
    db=DatabaseManager()
    while True:
        print('\nDISASTER RELIEF MANAGEMENT')
        print('1. Login   2. Register victim   3. Register volunteer   4. Exit')
        choice=input('Choose: ').strip()
        if choice=='4': return
        if choice in ('2','3'):
            role='user' if choice=='2' else 'volunteer'
            username=input('Username: '); email=input('Email: '); password=getpass('Password: ')
            location=input('Location: '); contact=input('Contact: ')
            extra=input('Emergency type: ') if role=='user' else ''
            skills=input('Skills: ') if role=='volunteer' else ''
            availability=input('Availability: ') if role=='volunteer' else ''
            try:
                ok=db.register(role,username,email,password,location,contact,extra,skills,availability)
                print('Registration successful.' if ok else 'Username or email already exists.')
            except ValueError as e: print(e)
            continue
        if choice!='1': print('Invalid choice.'); continue
        user=db.authenticate_user(input('Email: '),getpass('Password: '))
        if not user: print('Invalid credentials.'); continue
        print(f"Logged in as {user['username']} ({user['role']}).")
        if user['role']=='user':
            text=input('Request type (blank to return): ')
            if text:
                desc=input('Description: '); priority=input('Priority [Low/Medium/High/Critical]: ') or 'Medium'
                rid=db.create_emergency_request(user['id'],text,desc,priority,user['location'],user['contact_info'])
                print(f'Request #{rid} submitted.')
            for r in db.get_user_emergency_requests(user['id']): print(f"#{r['id']} {r['request_type']} | {r['status']} | {r['priority']}")
        elif user['role']=='volunteer':
            for r in db.get_volunteer_assignments(user['id']): print(f"#{r['id']} {r['request_type']} | {r['status']} | {r['location']}")
        else:
            for r in db.get_emergency_requests(): print(f"#{r['id']} {r['username']} | {r['request_type']} | {r['priority']} | {r['status']}")
