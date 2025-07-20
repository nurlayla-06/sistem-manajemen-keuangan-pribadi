# auth.py

from flask import Blueprint, render_template, request, redirect, flash, url_for, current_app
from models import db, User 
from flask_bcrypt import Bcrypt
from flask_login import login_user, logout_user, login_required, current_user 

bcrypt = Bcrypt()

auth = Blueprint('auth', __name__)

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('routes.home')) 
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email') 
        telepon = request.form.get('telepon')
        password_input = request.form.get('password') 

        if not full_name or not email or not telepon or not password_input:
            flash('Semua field harus diisi.', 'danger')
            return render_template('register.html')

        if '@' not in email or '.' not in email:
            flash('Format email tidak valid.', 'danger')
            return render_template('register.html')

        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email sudah terdaftar. Silakan gunakan email lain.', 'warning')
            return render_template('register.html')

        hashed_password = bcrypt.generate_password_hash(password_input).decode('utf-8')

        new_user = User(
            full_name=full_name, 
            email=email,
            telepon=telepon,
            password=hashed_password
        )

        try:
            db.session.add(new_user)
            db.session.commit()
            flash("Akun Anda berhasil dibuat! Silakan login.", 'success')
            return redirect(url_for('auth.login')) 

        except Exception as e:
            db.session.rollback() 
            current_app.logger.error(f"Error during user registration: {e}")
            flash(f"Terjadi kesalahan saat pendaftaran. Silakan coba lagi. {e}", 'danger')
            return render_template('register.html')

    return render_template('register.html')


@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('routes.dashboard')) 

    if request.method == 'POST':
        email = request.form.get('email') 
        password = request.form.get('password') 

        if not email or not password:
            flash('Email dan password harus diisi.', 'danger')
            return render_template('login.html')

        user = User.query.filter_by(email=email).first()

        if user and bcrypt.check_password_hash(user.password, password):
            login_user(user) 
            flash("Login berhasil!", 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('routes.home')) # Ganti 'routes.home'
        else:
            flash("Login gagal. Periksa email atau password Anda.", 'danger')
    return render_template('login.html') # Pastikan Anda punya template login.html

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Anda telah logout.", 'info')
    return redirect(url_for('auth.login')) # Menggunakan url_for