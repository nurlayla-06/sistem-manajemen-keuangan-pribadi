from flask import Blueprint, render_template, request, redirect, flash
from flask_login import login_required, current_user
from models import db, Transaksi, User # Pastikan User diimpor
from datetime import datetime, date, timedelta
from sqlalchemy import func, extract
# from collections import defaultdict # Tidak perlu lagi untuk fungsi dashboard()

routes = Blueprint('routes', __name__)

@routes.route('/')
@routes.route('/dashboard')
@login_required
def dashboard():
    # Inisialisasi variabel untuk filter
    selected_bulan = request.args.get('bulan', type=str)
    selected_tahun = request.args.get('tahun', type=str)

    # Dapatkan semua tahun unik dari transaksi pengguna untuk dropdown filter
    tahun_list_query = db.session.query(extract('year', Transaksi.tanggal))\
                                 .filter_by(user_id=current_user.id)\
                                 .distinct()\
                                 .order_by(extract('year', Transaksi.tanggal).desc())\
                                 .all()
    tahun_list = [str(t[0]) for t in tahun_list_query] # Ambil nilai tahun dan konversi ke string
    if not tahun_list: # Jika belum ada transaksi, tambahkan tahun saat ini sebagai pilihan default
        tahun_list = [str(datetime.now().year)]

    # Bulan dalam format angka (string) dan nama untuk dropdown filter
    bulan_num_list = [str(i) for i in range(1, 13)]
    bulan_list = [
        'Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni',
        'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'
    ]

    # Query dasar untuk transaksi pengguna yang login
    query_transaksi = Transaksi.query.filter_by(user_id=current_user.id)

    # Terapkan filter bulan dan tahun jika ada dari parameter URL (request.args)
    if selected_bulan:
        try:
            query_transaksi = query_transaksi.filter(extract('month', Transaksi.tanggal) == int(selected_bulan))
        except ValueError:
            flash('Pilihan bulan tidak valid.', 'danger')
            selected_bulan = None # Reset pilihan jika tidak valid
    if selected_tahun:
        try:
            query_transaksi = query_transaksi.filter(extract('year', Transaksi.tanggal) == int(selected_tahun))
        except ValueError:
            flash('Pilihan tahun tidak valid.', 'danger')
            selected_tahun = None # Reset pilihan jika tidak valid

    # Ambil transaksi yang difilter, diurutkan berdasarkan tanggal terbaru untuk ditampilkan di tabel
    transaksi = query_transaksi.order_by(Transaksi.tanggal.desc()).all()

    # --- Perhitungan Saldo Keseluruhan ---
    # Menghitung total pemasukan dan pengeluaran dari SEMUA transaksi pengguna (tanpa filter waktu)
    total_pemasukan_keseluruhan = db.session.query(func.sum(Transaksi.amount))\
                                            .filter_by(user_id=current_user.id, tipe='masuk')\
                                            .scalar() or 0
    total_pengeluaran_keseluruhan = db.session.query(func.sum(Transaksi.amount))\
                                              .filter_by(user_id=current_user.id, tipe='keluar')\
                                              .scalar() or 0
    saldo = total_pemasukan_keseluruhan - total_pengeluaran_keseluruhan

    # --- Metrik Ringkasan Hari Ini ---
    today = date.today() # Dapatkan tanggal hari ini (tanpa waktu)
    pemasukan_hari_ini = db.session.query(func.sum(Transaksi.amount))\
                                   .filter(Transaksi.user_id == current_user.id,
                                           Transaksi.tanggal == today,
                                           Transaksi.tipe == 'masuk')\
                                   .scalar() or 0

    pengeluaran_hari_ini = db.session.query(func.sum(Transaksi.amount))\
                                     .filter(Transaksi.user_id == current_user.id,
                                             Transaksi.tanggal == today,
                                             Transaksi.tipe == 'keluar')\
                                     .scalar() or 0

    transaksi_hari_ini_count = Transaksi.query.filter(Transaksi.user_id == current_user.id,
                                                      Transaksi.tanggal == today)\
                                              .count()

    # --- Metrik Ringkasan Bulan Ini ---
    # Dapatkan tanggal awal dan akhir bulan saat ini
    first_day_of_current_month = today.replace(day=1)
    # Cara lebih robust untuk mendapatkan hari terakhir bulan ini
    # Tambahkan 32 hari dari hari pertama bulan ini (akan melewati ke bulan depan)
    # Kemudian kurangi jumlah hari untuk kembali ke hari terakhir bulan sebelumnya
    last_day_of_current_month = (today.replace(day=1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)

    pemasukan_bulan_ini = db.session.query(func.sum(Transaksi.amount))\
                                    .filter(Transaksi.user_id == current_user.id,
                                            Transaksi.tanggal.between(first_day_of_current_month, last_day_of_current_month),
                                            Transaksi.tipe == 'masuk')\
                                    .scalar() or 0

    pengeluaran_bulan_ini = db.session.query(func.sum(Transaksi.amount))\
                                      .filter(Transaksi.user_id == current_user.id,
                                              Transaksi.tanggal.between(first_day_of_current_month, last_day_of_current_month),
                                              Transaksi.tipe == 'keluar')\
                                      .scalar() or 0

    transaksi_bulan_ini_count = Transaksi.query.filter(Transaksi.user_id == current_user.id,
                                                       Transaksi.tanggal.between(first_day_of_current_month, last_day_of_current_month))\
                                               .count()

    # --- Metrik Ringkasan Tahun Ini ---
    first_day_of_current_year = date(today.year, 1, 1)
    last_day_of_current_year = date(today.year, 12, 31)

    pemasukan_tahun_ini = db.session.query(func.sum(Transaksi.amount))\
                                    .filter(Transaksi.user_id == current_user.id,
                                            Transaksi.tanggal.between(first_day_of_current_year, last_day_of_current_year),
                                            Transaksi.tipe == 'masuk')\
                                    .scalar() or 0

    pengeluaran_tahun_ini = db.session.query(func.sum(Transaksi.amount))\
                                      .filter(Transaksi.user_id == current_user.id,
                                              Transaksi.tanggal.between(first_day_of_current_year, last_day_of_current_year),
                                              Transaksi.tipe == 'keluar')\
                                      .scalar() or 0

    transaksi_tahun_ini_count = Transaksi.query.filter(Transaksi.user_id == current_user.id,
                                                       Transaksi.tanggal.between(first_day_of_current_year, last_day_of_current_year))\
                                               .count()


    # Notifikasi (contoh sederhana: mencapai target saldo)
    notifikasi = False

    return render_template('dashboard.html',
                           user=current_user, # Objek pengguna yang sedang login
                           saldo=saldo,
                           pemasukan_hari_ini=pemasukan_hari_ini,
                           pengeluaran_hari_ini=pengeluaran_hari_ini,
                           transaksi_hari_ini_count=transaksi_hari_ini_count,
                           pemasukan_bulan_ini=pemasukan_bulan_ini,
                           pengeluaran_bulan_ini=pengeluaran_bulan_ini,
                           transaksi_bulan_ini_count=transaksi_bulan_ini_count,
                           pemasukan_tahun_ini=pemasukan_tahun_ini,
                           pengeluaran_tahun_ini=pengeluaran_tahun_ini,
                           transaksi_tahun_ini_count=transaksi_tahun_ini_count,
                           notifikasi=notifikasi,
                           transaksi=transaksi, # Daftar transaksi yang difilter untuk tabel di dashboard
                           bulan_list=bulan_list,
                           bulan_num_list=bulan_num_list,
                           tahun_list=tahun_list,
                           selected_bulan=selected_bulan,
                           selected_tahun=selected_tahun,
                           )

@routes.route('/tambah', methods=['GET', 'POST'])
@login_required
def tambah():
    # Daftar kategori yang dapat dipilih
    kategori_list = ['Gaji', 'Makanan', 'Transportasi', 'Belanja', 'Hiburan', 'Lainnya', 'Pendidikan', 'Kesehatan', 'Pakaian', 'Investasi', 'Hadiah', 'Tagihan']

    if request.method == 'POST':
        # Mengambil data dari form
        tanggal_str = request.form.get('tanggal')
        keterangan = request.form.get('keterangan')
        amount = request.form.get('amount') # Perhatikan nama input HTML harus 'amount'
        tipe = request.form.get('tipe')
        kategori = request.form.get('kategori')

        # Validasi input dasar
        if not all([tanggal_str, keterangan, amount, tipe, kategori]):
            flash('Semua kolom harus diisi!', 'danger')
            return redirect(request.url)

        try:
            tanggal = datetime.strptime(tanggal_str, '%Y-%m-%d').date() # Simpan hanya tanggal
            amount = float(amount)
            if amount <= 0:
                flash('Jumlah harus lebih besar dari nol.', 'danger')
                return redirect(request.url)
        except ValueError:
            flash('Format tanggal atau jumlah tidak valid!', 'danger')
            return redirect(request.url)

        # Validasi kategori
        if kategori not in kategori_list:
            flash('Kategori tidak valid.', 'danger')
            return redirect(request.url)

        # Buat objek Transaksi baru
        t = Transaksi(
            user_id=current_user.id,
            tanggal=tanggal,
            keterangan=keterangan,
            amount=amount,
            tipe=tipe,
            kategori=kategori
        )
        # Tambahkan ke session dan commit ke database
        db.session.add(t)
        db.session.commit()
        flash('Transaksi berhasil ditambahkan!', 'success')
        return redirect('/dashboard') # Redirect ke dashboard setelah berhasil
    
    today_str = date.today().strftime('%Y-%m-%d')

    # Render halaman tambah.html untuk metode GET
    return render_template('tambah.html', kategori_list=kategori_list)

@routes.route('/edit/<int:transaksi_id>', methods=['GET', 'POST'])
@login_required
def edit(transaksi_id):
    # Cari transaksi berdasarkan ID dan pastikan milik user yang sedang login
    transaksi = Transaksi.query.filter_by(id=transaksi_id, user_id=current_user.id).first_or_404()
    kategori_list = ['Gaji', 'Makanan', 'Transportasi', 'Belanja', 'Hiburan', 'Lainnya', 'Pendidikan', 'Kesehatan', 'Pakaian', 'Investasi', 'Hadiah', 'Tagihan']

    if request.method == 'POST':
        # Ambil data dari form
        tanggal_str = request.form.get('tanggal')
        keterangan = request.form.get('keterangan')
        amount = request.form.get('amount')
        tipe = request.form.get('tipe')
        kategori = request.form.get('kategori')

        # Validasi input
        if not all([tanggal_str, keterangan, amount, tipe, kategori]):
            flash('Semua kolom harus diisi!', 'danger')
            return redirect(request.url)

        try:
            transaksi.tanggal = datetime.strptime(tanggal_str, '%Y-%m-%d').date()
            transaksi.amount = float(amount)
            if transaksi.amount <= 0:
                flash('Jumlah harus lebih besar dari nol.', 'danger')
                return redirect(request.url)
        except ValueError:
            flash('Format tanggal atau jumlah tidak valid!', 'danger')
            return redirect(request.url)

        if kategori not in kategori_list:
            flash('Kategori tidak valid.', 'danger')
            return redirect(request.url)

        # Update objek transaksi
        transaksi.keterangan = keterangan
        transaksi.tipe = tipe
        transaksi.kategori = kategori
        db.session.commit()
        flash('Transaksi berhasil diperbarui!', 'success')
        return redirect('/dashboard')

    # Render halaman edit.html untuk metode GET
    return render_template('edit.html', transaksi=transaksi, kategori_list=kategori_list)

@routes.route('/hapus/<int:transaksi_id>', methods=['POST'])
@login_required
def hapus(transaksi_id):
    # Cari transaksi dan pastikan milik user yang sedang login
    transaksi = Transaksi.query.filter_by(id=transaksi_id, user_id=current_user.id).first_or_404()
    db.session.delete(transaksi)
    db.session.commit()
    flash('Transaksi berhasil dihapus!', 'success')
    return redirect('/dashboard')

# --- Rute untuk Halaman Grafik Terpisah (jika Anda ingin mempertahankannya) ---
# Jika Anda benar-benar tidak ingin ada fitur grafik sama sekali, Anda bisa menghapus semua rute di bawah ini
# beserta file template HTML terkait (grafik_bulanan.html, grafik_kategori.html).

@routes.route('/grafik_bulanan')
@login_required
def grafik_bulanan():
    from collections import defaultdict # Diperlukan untuk rute ini

    # Dapatkan semua transaksi untuk user saat ini
    all_transactions = Transaksi.query.filter_by(user_id=current_user.id).order_by(Transaksi.tanggal).all()

    if not all_transactions:
        flash('Belum ada data transaksi untuk membuat grafik bulanan.', 'info')
        return render_template('grafik_bulanan.html', labels_grafik=[], data_masuk_grafik=[], data_keluar_grafik=[], kosong=True)

    data_bulanan_grafik = defaultdict(lambda: {'masuk': 0, 'keluar': 0})
    for t in all_transactions:
        month_key = t.tanggal.strftime('%Y-%m') # Format YYYY-MM untuk pengelompokan
        data_bulanan_grafik[month_key][t.tipe] += t.amount # Menggunakan t.amount

    # Urutkan data berdasarkan bulan secara kronologis
    sorted_data_grafik = dict(sorted(data_bulanan_grafik.items()))

    # Siapkan labels dan data untuk Chart.js (untuk digunakan di grafik_bulanan.html)
    labels_grafik = [datetime.strptime(m, '%Y-%m').strftime('%b %Y') for m in sorted_data_grafik.keys()]
    data_masuk_grafik = [sorted_data_grafik[m]['masuk'] for m in sorted_data_grafik.keys()]
    data_keluar_grafik = [sorted_data_grafik[m]['keluar'] for m in sorted_data_grafik.keys()]

    return render_template('grafik_bulanan.html',
                           labels_grafik=labels_grafik,
                           data_masuk_grafik=data_masuk_grafik,
                           data_keluar_grafik=data_keluar_grafik,
                           kosong=False)

@routes.route('/grafik_kategori')
@login_required
def grafik_kategori():
    # Mengambil total pengeluaran per kategori untuk pengguna yang login
    data_per_kategori = db.session.query(
        Transaksi.kategori,
        func.sum(Transaksi.amount)
    ).filter(
        Transaksi.user_id == current_user.id,
        Transaksi.tipe == 'keluar' # Contoh: hanya fokus pada pengeluaran
    ).group_by(Transaksi.kategori).all()

    labels_kategori = [item[0] for item in data_per_kategori] # Nama kategori
    data_kategori = [item[1] for item in data_per_kategori] # Jumlah uang

    if not labels_kategori:
        flash('Belum ada data pengeluaran untuk membuat grafik kategori.', 'info')
        return render_template('grafik_kategori.html', labels_kategori=[], data_kategori=[], kosong=True)

    return render_template('grafik_kategori.html',
                           labels_kategori=labels_kategori,
                           data_kategori=data_kategori,
                           kosong=False)


# Rute untuk halaman utama yang akan mengarahkan ke login jika belum diautentikasi
@routes.route('/home')
def home():
    return redirect('/login')