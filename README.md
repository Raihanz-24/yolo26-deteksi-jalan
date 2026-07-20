# Deteksi Kerusakan Jalan YOLO26

Aplikasi Flask satu halaman untuk inferensi gambar menggunakan Ultralytics YOLO. Model opsional diletakkan di `models/best.pt`; tanpa model, halaman dan endpoint status tetap berjalan.

## Instalasi Windows
```bat
cd C:\laragon\www\road_damage_flask
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```
PowerShell: `.\.venv\Scripts\Activate.ps1`. Salin `.env.example` menjadi `.env`, lalu letakkan model di `models\best.pt`.

Jalankan development: `python run.py`. Waitress: `waitress-serve --host=127.0.0.1 --port=5000 run:app`. Buka http://127.0.0.1:5000. Test: `pytest -v`; kunci dependency: `python -m pip freeze > requirements-lock.txt`. PyTorch CUDA dapat memerlukan perintah khusus; CPU tetap didukung.

Kamera membutuhkan localhost atau HTTPS. Development server bukan untuk produksi. Untuk deployment publik tambahkan CSRF token, autentikasi, dan rate limiting.

## Deploy ke GitHub dan server

Jangan commit `.env`, `models/best.pt`, atau file hasil upload. Keduanya sudah dikecualikan oleh `.gitignore`. Commit project dengan:

```bat
git add .
git commit -m "Prepare YOLO26 Flask app for deployment"
git push origin main
```

Di server:

```bash
git clone https://github.com/USERNAME/REPOSITORY.git
cd REPOSITORY
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` di server dan isi `SECRET_KEY` acak. Salin model secara terpisah ke `models/best.pt`, karena file `.pt` tidak disimpan di GitHub. Jalankan production WSGI dengan:

```bash
.venv/bin/waitress-serve --host=127.0.0.1 --port=5000 wsgi:app
```

HTTPS dikonfigurasi di sisi server/reverse proxy (IIS, Nginx, Caddy, atau layanan cloud), bukan dengan menyimpan sertifikat di project Flask. Proxy meneruskan HTTPS publik ke Waitress pada `127.0.0.1:5000`. Untuk Windows + IIS, gunakan IIS sebagai reverse proxy dan pasang sertifikat pada IIS. Untuk Linux, gunakan Nginx/Caddy dengan Let's Encrypt. Kamera dan geolocation browser memerlukan HTTPS saat diakses dari domain atau perangkat lain.

Contoh Nginx minimal:

```nginx
server {
    listen 443 ssl;
    server_name example.com;
    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```
