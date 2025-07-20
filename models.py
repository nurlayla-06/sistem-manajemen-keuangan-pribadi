from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    telepon = db.Column(db.String(20), nullable=False)
    # Added full_name column for user registration
    full_name = db.Column(db.String(100), nullable=False) 

class Transaksi(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    tanggal = db.Column(db.Date, nullable=False)
    keterangan = db.Column(db.String(100), nullable=False)
    # Renamed 'jumlah' to 'amount' for clarity, representing the money
    amount = db.Column(db.Float, nullable=False) 
    tipe = db.Column(db.String(10), nullable=False) # 'masuk' or 'keluar'
    kategori = db.Column(db.String(50), nullable=False)