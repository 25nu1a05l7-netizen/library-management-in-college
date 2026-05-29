"""Authentication routes"""
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from werkzeug.security import check_password_hash, generate_password_hash
from models import db, Member
from utils.notifications import notify_new_member

auth_bp = Blueprint('auth', __name__)

# Hardcoded librarian credentials (in production, use proper database)
LIBRARIAN_USERNAME = 'librarian'
LIBRARIAN_PASSWORD = 'lib@2024'  # Change in production


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        user_type = request.form.get('user_type')
        
        if user_type == 'librarian':
            username = request.form.get('librarian_username') or request.form.get('username')
            password = request.form.get('librarian_password') or request.form.get('password')
        elif user_type == 'member':
            username = request.form.get('member_email') or request.form.get('username')
            password = request.form.get('member_password') or request.form.get('password')
        else:
            username = None
            password = None
        
        if not username or not password or not user_type:
            flash('Please fill all fields', 'error')
            return redirect(url_for('auth.login'))
        
        if user_type == 'librarian':
            if username == LIBRARIAN_USERNAME and password == LIBRARIAN_PASSWORD:
                session['user_id'] = 1
                session['user_type'] = 'librarian'
                session['user_name'] = 'Librarian'
                session.permanent = True
                flash('Welcome Librarian!', 'success')
                return redirect(url_for('dashboard.librarian_dashboard'))
            else:
                flash('Invalid librarian credentials', 'error')
        
        elif user_type == 'member':
            member = Member.query.filter_by(email=username).first()
            if member and member.is_active:
                password_matches = False
                
                if member.password_hash:
                    password_matches = check_password_hash(member.password_hash, password)
                elif password.isdigit():
                    password_matches = member.id == int(password)
                
                if password_matches:
                    session['user_id'] = member.id
                    session['user_type'] = 'member'
                    session['user_name'] = member.name
                    session.permanent = True
                    flash(f'Welcome {member.name}!', 'success')
                    return redirect(url_for('dashboard.member_dashboard'))
                else:
                    flash('Invalid credentials', 'error')
            else:
                flash('Member not found or inactive', 'error')
    
    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Register new member"""
    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            email = request.form.get('email', '').strip()
            phone = request.form.get('phone', '').strip()
            role = request.form.get('role', '').strip()
            course = request.form.get('course', '').strip()
            year = request.form.get('year', type=int)
            department = request.form.get('department', '').strip()
            password = request.form.get('password', '')
            confirm_password = request.form.get('confirm_password', '')
            
            # Validation
            if not name or not email or not role or not department or not password:
                flash('Please fill all required fields', 'error')
                return redirect(url_for('auth.register'))
            
            if len(password) < 6:
                flash('Password must be at least 6 characters long', 'error')
                return redirect(url_for('auth.register'))
            
            if password != confirm_password:
                flash('Passwords do not match', 'error')
                return redirect(url_for('auth.register'))
            
            # Check if email already exists
            if Member.query.filter_by(email=email).first():
                flash('Email already registered', 'error')
                return redirect(url_for('auth.register'))
            
            # Create new member
            member = Member(
                name=name,
                email=email,
                phone=phone,
                role=role,
                course=course,
                year=year,
                department=department,
                password_hash=generate_password_hash(password),
                fine_balance=0.0
            )
            
            db.session.add(member)
            db.session.commit()
            
            # Send welcome notification
            notify_new_member(member)
            
            flash(f'Registration successful! Your Member ID is LIB{member.id:05d}. Please login with your email and password.', 'success')
            return redirect(url_for('auth.login'))
        
        except Exception as e:
            db.session.rollback()
            flash(f'Registration error: {str(e)}', 'error')
            return redirect(url_for('auth.register'))
    
    return render_template('register.html')


@auth_bp.route('/logout', methods=['GET'])
def logout():
    """Logout user"""
    session.clear()
    flash('You have been logged out', 'success')
    return redirect(url_for('auth.login'))
