from urllib.parse import urlparse

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from app import db, limiter
from app.models import User
from app.utils.audit import log as audit_log

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit('10 per minute; 30 per hour')
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Username and password are required', 'error')
            return render_template('auth/login.html')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            if not user.is_approved:
                flash('Your account is pending admin approval. Please check back later.', 'warning')
                return render_template('auth/login.html')
            login_user(user)
            audit_log('login_success', actor_id=user.id, username=username)
            next_page = request.args.get('next')
            if next_page:
                parsed = urlparse(next_page)
                if parsed.netloc != '' or parsed.scheme != '':
                    next_page = None
            return redirect(next_page or url_for('main.dashboard'))
        else:
            audit_log('login_failure', username=username)
            flash('Invalid username or password', 'error')
    
    return render_template('auth/login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))

    # Check live env var so admin toggle takes effect without restart.
    import os
    registration_enabled = os.environ.get('REGISTRATION_ENABLED', 'false').lower() == 'true'
    if not registration_enabled:
        flash('Registration is currently disabled. Contact an administrator to get access.', 'error')
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not all([username, email, password, confirm_password]):
            flash('All fields are required', 'error')
            return render_template('auth/register.html')

        if password != confirm_password:
            flash('Passwords do not match', 'error')
            return render_template('auth/register.html')

        if len(password) < 8:
            flash('Password must be at least 8 characters long', 'error')
            return render_template('auth/register.html')

        existing_user = User.query.filter(
            (User.username == username) | (User.email == email)
        ).first()

        if existing_user:
            flash('Username or email already exists', 'error')
            return render_template('auth/register.html')

        user = User(username=username, email=email, is_approved=False)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash('Account created. An administrator must approve it before you can log in.', 'warning')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        email = request.form.get('email')
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if email != current_user.email:
            # Check if email is already taken
            existing_user = User.query.filter_by(email=email).first()
            if existing_user:
                flash('Email already exists', 'error')
                return render_template('auth/profile.html')
            current_user.email = email
        
        if new_password:
            if not current_password or not current_user.check_password(current_password):
                flash('Current password is incorrect', 'error')
                return render_template('auth/profile.html')
            
            if new_password != confirm_password:
                flash('New passwords do not match', 'error')
                return render_template('auth/profile.html')
            
            if len(new_password) < 8:
                flash('Password must be at least 8 characters long', 'error')
                return render_template('auth/profile.html')
            
            current_user.set_password(new_password)
        
        db.session.commit()
        flash('Profile updated successfully', 'success')
    
    return render_template('auth/profile.html')