# grain-dryer-simulation
Synthetic data-driven IoT grain dryer simulator that mimics real-time moisture sensor telemetry sent to the REST API and Machine Learning server.

# Panduan menjalankan aplikasi dan simulasi Grain Dryer
 
28 Des 2026 · @Fachrul Pralienka BM
 
## Gambaran sistem dan empat repository
 
Sistem terdiri atas empat repository di akun GitHub fachrulpbm. Data sensor (disimulasikan oleh skrip Python) dikirim ke broker MQTT publik, diterima backend Laravel, diteruskan ke layanan prediksi Python, lalu hasilnya disimpan dan disiarkan ke aplikasi Flutter lewat WebSocket (Laravel Reverb).
 
| Repository | Isi | File utama | Dijalankan dengan |
| --- | --- | --- | --- |
| grain-dryer-api | Backend Laravel 11: REST API, penerima MQTT, notifikasi, Reverb | `.env`, `storage/app/import/Data_Sintetis_Pengeringan_Gabah_Interpolasi_Linear.xlsx` (data latih) | PHP 8.2, Composer, PostgreSQL |
| grain-dryer-linear-regression | Layanan prediksi Flask (port 5000), model regresi linear, dan generator dataset | `src/main.py`, `src/model.py`, `src/prediction_service.py`, `src/linear_interpolation_data_generator.py`, `src/non_linear_data_generator.py` | Python 3.12 |
| grain-dryer-mobile | Aplikasi Android (Flutter) | `config.yaml`, `lib/screens/dashboard_screen.dart`, `lib/screens/drying_screen.dart` | Flutter 3.41.6 |
| grain-dryer-simulation | Skrip pengirim data uji ke MQTT | `validasi_mqtt_grain_dryer.py`, `Data_Sintetis_Pengeringan_Gabah_Interpolasi_Linear.xlsx` | Python 3.12 |
 
Alur port yang dipakai: Laravel **3333**, Reverb **6001**, layanan prediksi **5000**, PostgreSQL **5432**, broker MQTT **broker.hivemq.com:1883**, topik **iot/mitra1/dryer1**.
 
## Prasyarat dan versi alat
 
Versi di bawah sudah terbukti jalan bersama. Cek versi yang terpasang dengan perintah di kolom terakhir.
 
| Alat | Versi | Cek versi |
| --- | --- | --- |
| Flutter | 3.41.6 | `flutter --version` |
| Python | 3.12.3 | `py --version` |
| PostgreSQL | 17.5 | `psql --version` |
| Composer | 2.7.9 | `composer --version` |
| PHP | 8.2.0 | `php --version` |
| NumPy | 2.5.5 | `py -m pip show numpy` |
 
Perangkat uji: POCO X6 Pro 5G (model 2311DRK48G), Android 16, HyperOS 3.0, terhubung ke Wi-Fi yang sama dengan laptop. Mode pengembang dan USB debugging harus aktif agar `flutter run` bisa memasang aplikasi.
 
## Persiapan pertama kali
 
Langkah ini cukup sekali per laptop. Jalankan terminal VS Code dari folder masing-masing repository.
 
1. Clone keempat repository ke satu folder, misalnya Documents/pyprojects:
 
   ```
   git clone https://github.com/fachrulpbm/grain-dryer-api.git
   git clone https://github.com/fachrulpbm/grain-dryer-linear-regression.git
   git clone https://github.com/fachrulpbm/grain-dryer-mobile.git
   git clone https://github.com/fachrulpbm/grain-dryer-simulation.git
   ```
2. Buat database PostgreSQL bernama `gabah` (nama ini dipakai di `.env` grain-dryer-api). Di terminal: `psql -U postgres`, lalu `CREATE DATABASE gabah;` sampai muncul `CREATE DATABASE`, lalu `\q`.
3. Siapkan backend Laravel (folder grain-dryer-api). Buka `.env`, isi `DB_PASSWORD` dengan kata sandi PostgreSQL, lalu jalankan:
 
   ```
   composer install
   php artisan key:generate
   php artisan migrate --seed
   git update-index --skip-worktree .env
   ```
 
   `composer install` membuat ulang folder `vendor/` dan bisa lama di baris “Generating optimized autoload files”; tunggu saja. `key:generate` mengisi `APP_KEY`. `migrate --seed` membuat tabel dan memuat data latih dari `storage/app/import/Data_Sintetis_Pengeringan_Gabah_Interpolasi_Linear.xlsx`. Perintah terakhir membuat git mengabaikan `.env` yang sudah berisi kata sandi, sehingga versi kosong di GitHub tidak tertimpa.
4. Siapkan layanan prediksi (folder grain-dryer-linear-regression):
 
   ```
   py -m pip install -r requirements.txt
   ```
 
   numpy, flask, dan requests dipakai layanan prediksi; pandas, xlsxwriter, dan openpyxl dipakai kedua generator dataset. Jika muncul “Access denied” ke `C:\Python312`, buka terminal sebagai Administrator lalu ulangi.
5. Siapkan aplikasi (folder grain-dryer-mobile): `flutter pub get`.
6. Siapkan skrip uji (folder grain-dryer-simulation): `py -m pip install paho-mqtt pandas openpyxl`. Skrip dan datasetnya sudah ada di folder ini.
 
## Konfigurasi IP dan port
 
Setiap kali laptop pindah jaringan Wi-Fi, IP laptop bisa berubah dan **lima tempat** di bawah harus diganti. Cek IP dengan `ipconfig` (lihat IPv4 Address pada adaptor Wi-Fi). IP yang sekarang tersimpan di repo: **10.0.141.17**.
 
| No. | File | Yang diubah | Nilai saat uji |
| --- | --- | --- | --- |
| 1 | grain-dryer-mobile/`config.yaml` | `base_url` | `http://10.0.141.17:3333` |
| 2 | grain-dryer-mobile/`lib/screens/dashboard_screen.dart` (sekitar baris 109) | `host` dan `wsPort`/`wssPort` | `"10.0.141.17"`, `6001` |
| 3 | grain-dryer-mobile/`lib/screens/drying_screen.dart` (sekitar baris 286) | `host` dan `wsPort`/`wssPort` | `"10.0.141.17"`, `6001` |
| 4 | grain-dryer-mobile/`android/app/src/main/res/xml/network_security_config.xml` | isi `<domain>` | `10.0.141.17` |
| 5 | grain-dryer-api/`.env` | `REVERB_PORT` | `6001` (sekali saja, tidak ikut IP) |
 
Setelah IP diatur, periksa tiga isian di `grain-dryer-api/.env` sebelum Laravel dijalankan: `DB_PASSWORD` harus berisi kata sandi PostgreSQL, `APP_KEY` tidak boleh kosong (jika kosong, jalankan `php artisan key:generate`), dan harus ada baris `REVERB_MAX_REQUEST_SIZE=100000` (tambahkan jika belum ada). Tanpa baris terakhir, Reverb menolak siaran yang lebih besar dari 10.000 byte, dan prediksi berhenti di tengah sesi (log: `Pusher error: Payload too large`). Versi di GitHub sengaja mengosongkan `DB_PASSWORD` dan `APP_KEY`, jadi isinya hilang setiap kali repository di-clone ulang atau `.env` dikembalikan ke versi GitHub. Setiap kali `.env` diubah, jalankan `php artisan config:clear`, lalu mulai ulang serve, reverb, dan listener MQTT.
 
Yang **tidak** perlu diubah karena memakai alamat lokal laptop: `ML_API=http://127.0.0.1:5000` di `.env`, dan alamat Laravel `http://127.0.0.1:3333` di `src/main.py`, `src/model.py`, `src/prediction_service.py`.
 
Penting untuk nomor 4: file ini menentukan alamat mana yang boleh diakses tanpa HTTPS. Jika IP di sini tidak sama, halaman pengeringan tidak akan diperbarui otomatis (galat `Cleartext HTTP traffic ... not permitted` di log Flutter). Atribut `usesCleartextTraffic` di `AndroidManifest.xml` tidak berpengaruh selama file ini dipakai.
 
Setelah mengubah file Flutter atau Android, hentikan `flutter run` (tekan `q`) lalu jalankan ulang; *hot reload* tidak cukup.
 
## Urutan menjalankan semua layanan
 
Nyalakan dengan urutan ini, masing-masing di terminal sendiri dan biarkan tetap terbuka. Urutannya penting: layanan prediksi mengambil data latih dari Laravel saat dinyalakan, jadi Laravel harus sudah jalan lebih dulu.
 
1. **PostgreSQL** harus menyala (biasanya otomatis sebagai Windows service).
2. **Terminal 1, Laravel API** (folder grain-dryer-api):
 
   ```
   php artisan serve --host=0.0.0.0 --port=3333
   ```
 
   Cek dari browser HP: `http://10.0.141.17:3333/api/grain-types` harus menampilkan JSON.
3. **Terminal 2, Laravel Reverb** (folder grain-dryer-api):
 
   ```
   php artisan reverb:start --host=0.0.0.0 --port=6001
   ```
4. **Terminal 3, penerima MQTT** (folder grain-dryer-api):
 
   ```
   php artisan mqtt
   ```
5. **Terminal 4, layanan prediksi** (folder grain-dryer-linear-regression):
 
   ```
   cd src
   py main.py
   ```
 
   Tunggu sampai muncul `Running on http://0.0.0.0:5000`. Log prediksi (`INFO:model:Input ...`, `Prediction: ... minutes`) muncul di terminal ini.
6. **Terminal 5, aplikasi** (folder grain-dryer-mobile, HP tersambung kabel USB):
 
   ```
   flutter run
   ```
 
   Lalu login di HP. Log Flutter (termasuk `[ON_EVENT] ... realtime.updated`) muncul di terminal ini.
7. **Terminal 6, skrip uji** (folder grain-dryer-simulation, boleh Git Bash): lihat bagian berikutnya.
 
Untuk mematikan semuanya: tekan `Ctrl+C` di setiap terminal, dan `q` di terminal Flutter.
 
## Uji koneksi sebelum simulasi
 
Setelah semua proses menyala, pastikan HP dan laptop sudah saling terhubung sebelum mengirim data uji. Jika satu langkah gagal, perbaiki dulu sebelum lanjut.
 
1. Dari browser HP, buka `http://<IP laptop>:3333/api/grain-types`. Hasilnya harus berupa data JSON jenis gabah; jika gagal, cek IP di `config.yaml` dan pastikan HP serta laptop memakai Wi-Fi yang sama.
2. Di terminal grain-dryer-api, jalankan `php artisan route:list --path=broadcasting`. Daftarnya harus memuat `api/broadcasting/auth`.
3. Login di aplikasi dan buka dashboard. Log `flutter run` harus memuat `[CONNECTED]` tanpa `AuthorizationFailureException` atau `FileNotFoundException ... /api/broadcasting/auth`; jika error itu muncul, halaman tidak akan diperbarui otomatis.
4. Saat kiriman pertama sesi 1, halaman pengeringan harus berubah sendiri tanpa ditekan. Jika tidak berubah, hentikan uji dan ulangi langkah 3.
 
## Menjalankan uji simulasi
 
Skrip `validasi_mqtt_grain_dryer.py` (folder grain-dryer-simulation) mengirim baris tertentu dari dataset linier ke topik MQTT `iot/mitra1/dryer1`. Setiap baris yang terkirim langsung dicatat ke file CSV yang namanya ditentukan opsi `--keluaran`, di folder tempat perintah dijalankan (folder grain-dryer-simulation).
 
File CSV itu berisi kolom `waktu_kirim`, `baris`, `kadar_air`, `suhu_gabah`, `suhu_ruangan`, `suhu_pembakaran`, `acuan_menit`, dan `estimasi_aplikasi_menit`. Kolom terakhir, `estimasi_aplikasi_menit`, sengaja dibiarkan kosong oleh skrip dan diisi sendiri setelah skrip selesai, dengan nilai yang tampil di aplikasi.
 
### Cek tanpa mengirim (opsional)
 
1. Di terminal folder grain-dryer-simulation, jalankan perintah di bawah. Skrip hanya menampilkan baris yang akan dikirim; tidak ada data yang terkirim dan tidak ada sesi yang dibuat.
 
```
py validasi_mqtt_grain_dryer.py Data_Sintetis_Pengeringan_Gabah_Interpolasi_Linear.xlsx --baris 0,3600,7200,10800 --uji
```
 
### Sesi 1: estimasi panjang dan tombol STOP
 
Acuan sisa durasi: 1200, 900, 600, dan 300 menit.
 
1. Di aplikasi, buka halaman Pengeringan dan tekan INPUT DATA AWAL.
2. Isi form: jenis gabah, massa 20.000 kg, dan target 14%, lalu tekan Simpan dan Mulai.
3. Pastikan tombol berubah menjadi MULAI berwarna abu-abu dengan pesan “Menunggu prediksi data...”.
4. Di terminal folder grain-dryer-simulation, jalankan:
 
```
py validasi_mqtt_grain_dryer.py Data_Sintetis_Pengeringan_Gabah_Interpolasi_Linear.xlsx --baris 0,3600,7200,10800 --jeda 90 --keluaran hasil_uji_sesi1.csv
```
 
5. Setiap kali terminal menampilkan baris baru (`baris 0: ...`, `baris 3600: ...`, dan seterusnya), catat di kertas atau catatan HP: nomor baris, sisa durasi yang tampil di aplikasi, dan notifikasi yang muncul (jika ada). Jangan buka file CSV selama skrip masih berjalan.
6. Pada kiriman pertama, pastikan halaman Pengeringan berubah sendiri tanpa ditekan.
7. Setelah “5 Jam” tampil (baris 10800), tekan STOP lalu konfirmasi. Keempat baris sudah terkirim dan tercatat di CSV.
8. Di terminal, tunggu “Selesai. Catatan tersimpan di hasil\_uji\_sesi1.csv” (sekitar 90 detik setelah kiriman terakhir), atau tekan `Ctrl+C`.
9. Buka Riwayat dan pastikan sesi 1 ada. Jika belum muncul, pindah ke menu lain lalu kembali ke Riwayat.
10. Buka `hasil_uji_sesi1.csv` di folder grain-dryer-simulation dengan Notepad (bukan Excel, agar pemisah koma tidak berubah). Setiap baris data diakhiri koma; ketik nilai yang tampil di aplikasi setelah koma terakhir itu, misalnya `20 Jam`, lalu simpan.
 
### Sesi 2: notifikasi, pesan ganda, dan target
 
Acuan sisa durasi: 20, 14,17, 14,17, 4,17, dan 0 menit.
 
1. Pastikan skrip sesi 1 sudah berhenti (langkah 8 sesi 1).
2. Di halaman Pengeringan, tekan INPUT DATA AWAL, isi data yang sama seperti sesi 1, lalu tekan Simpan dan Mulai.
3. Pastikan tombol berubah menjadi MULAI berwarna abu-abu dengan pesan “Menunggu prediksi data...”.
4. Di terminal folder grain-dryer-simulation, jalankan:
 
```
py validasi_mqtt_grain_dryer.py Data_Sintetis_Pengeringan_Gabah_Interpolasi_Linear.xlsx --baris 14160,14230,14230,14350,14400 --jeda 30 --keluaran hasil_uji_sesi2.csv
```
 
5. Setiap kali terminal menampilkan baris baru, catat seperti langkah 5 sesi 1: nomor baris, sisa durasi yang tampil, dan notifikasi yang muncul setelah kiriman itu. Setelah kiriman pertama, estimasi harus menampilkan 20 Menit dan status berubah menjadi ongoing; jika tetap “Data tidak tersedia”, hentikan skrip dengan Ctrl+C dan periksa laravel.log (lihat Masalah umum).
6. Baris 14230 dikirim dua kali untuk menguji pesan ganda tepat di ambang notifikasi 15 menit. Catat apakah kiriman 14230 yang kedua memunculkan notifikasi 15 menit lagi.
7. Setelah baris 14400, sesi tertutup sendiri dan notifikasi target tercapai muncul. Tombol STOP tidak perlu ditekan.
8. Di terminal, tunggu “Selesai. Catatan tersimpan di hasil\_uji\_sesi2.csv”, atau tekan `Ctrl+C`.
9. Buka daftar Notifikasi di aplikasi. Hitung, untuk sesi ini, berapa notifikasi 15 menit, 5 menit, dan target tercapai. Yang diharapkan: masing-masing satu.
10. Isi kolom `estimasi_aplikasi_menit` di `hasil_uji_sesi2.csv` seperti langkah 10 sesi 1.
11. (Opsional) Untuk bukti dari basis data, buka `psql -U postgres -d gabah`, cari nomor sesi terbaru dengan `SELECT process_id, status FROM drying_process ORDER BY process_id DESC LIMIT 1;`, lalu jalankan `SELECT process_id, estimasi_durasi, timestamp FROM prediction_estimations WHERE process_id = <nomor tadi> ORDER BY timestamp;`.
 
### Yang dikumpulkan setelah kedua sesi
 
- `hasil_uji_sesi1.csv` dan `hasil_uji_sesi2.csv` yang kolom `estimasi_aplikasi_menit`-nya sudah diisi
- Catatan notifikasi per kiriman dan jumlah akhir tiap jenis notifikasi (langkah 9 sesi 2)
- Tanggal uji, merek dan tipe HP, serta versi Android
- Untuk satu kiriman di tiap sesi: jam kirim (kolom `waktu_kirim` di CSV) dan jam selesai yang tampil di panel detail
- Hasil query langkah 11 sesi 2, jika dijalankan
 
Opsi `--jeda` dalam **detik**. Opsi lain: `--broker`, `--port`, `--topik` (bawaan `broker.hivemq.com`, `1883`, `iot/mitra1/dryer1`).
 
Hasil uji ulang 28 Desember 2026, yang dipakai di artikel (simpan `hasil_uji_sesi1.csv` dan `hasil_uji_sesi2.csv` sebagai buktinya). Sesi 1 dikirim dengan jeda 90 detik, sesi 2 dengan jeda 30 detik:
 
| Sesi | Baris | Acuan (menit) | Prediksi (menit) | Tampil di aplikasi | Notifikasi |
| --- | --- | --- | --- | --- | --- |
| 1 | 0 | 1200,00 | 1200,00 | 20 Jam | – |
| 1 | 3600 | 900,00 | 900,00 | 15 Jam | – |
| 1 | 7200 | 600,00 | 600,00 | 10 Jam | – |
| 1 | 10800 | 300,00 | 300,00 | 5 Jam | – |
| 2 | 14160 | 20,00 | 19,71 | 20 Menit | – |
| 2 | 14230 | 14,17 | 14,58 | 15 Menit | 15 menit |
| 2 | 14230 (kiriman ulang) | 14,17 | 14,58 | 15 Menit | – (tidak muncul lagi) |
| 2 | 14350 | 4,17 | 4,28 | 4 Menit | 5 menit |
| 2 | 14400 | 0,00 | 0,00 | sesi ditutup otomatis (Nonaktif) | target tercapai |
 
Di database, sesi 2 harus berisi tepat tiga notifikasi (`eta_15`, `eta_5`, `target_moisture_reached`), ketiga penanda `notif_15m_sent`, `notif_5m_sent`, dan `notif_target_sent` bernilai `t`, serta lima baris `prediction_estimations`, termasuk dua baris 14,5755 dari kiriman ganda.
 
Daftar Riwayat tidak memuat ulang sendiri. Pindah ke menu lain lalu kembali ke Riwayat untuk melihat sesi terbaru.
 
## Masalah umum saat menjalankan
 
Gejala yang masih mungkin muncul saat menyiapkan atau menjalankan proyek, beserta cara mengatasinya.
 
| No. | Gejala | Penyebab | Solusi |
| --- | --- | --- | --- |
| 1 | `composer install` lama berhenti di “Generating optimized autoload files” | Proses normal, hanya lambat | Tunggu sampai selesai |
| 2 | `php artisan migrate` gagal tersambung ke database | `DB_PASSWORD` di `.env` belum diisi, atau database `gabah` belum dibuat | Isi kata sandi PostgreSQL di `.env`; buat database (Persiapan langkah 2) |
| 3 | Laravel menampilkan “No application encryption key has been specified” | `APP_KEY` di `.env` masih kosong | Jalankan `php artisan key:generate` |
| 4 | `pip install` gagal “Access denied” ke `C:\Python312` | Python terpasang untuk semua pengguna | Buka terminal sebagai Administrator, lalu ulangi |
| 5 | `No module named ...` saat `py main.py` | Paket belum terpasang atau instalasi terhenti | Ulangi `py -m pip install -r requirements.txt` sebagai Administrator |
| 6 | Layanan prediksi tidak mendapat data latih | Laravel (terminal 1) belum jalan saat `py main.py` dimulai | Jalankan sesuai urutan; mulai ulang `py main.py` setelah Laravel menyala |
| 7 | Tombol MULAI abu-abu | Sesi masih *pending*, menunggu data pertama | Normal; tombol aktif setelah data masuk |
| 8 | Halaman pengeringan tidak diperbarui otomatis; log Flutter: `Cleartext HTTP traffic to ... not permitted` | IP di `network_security_config.xml` berbeda dengan IP laptop | Samakan kelima tempat di bagian Konfigurasi IP dan port, lalu jalankan ulang `flutter run` |
| 9 | Aplikasi tidak bisa login atau memuat data | IP di `config.yaml` salah, atau HP dan laptop beda jaringan Wi-Fi | Cek `http://<IP laptop>:3333/api/grain-types` dari browser HP |
| 10 | Riwayat belum menampilkan sesi terbaru | Daftar tidak memuat ulang sendiri | Pindah menu lalu kembali ke Riwayat |
| 11 | Membuka detail Riwayat (“Lengkapi”) menampilkan pesan “200” | Bug kecil di halaman detail | Abaikan; tidak memengaruhi fitur estimasi |
| 12 | Log `Already subscribed to a channel` atau `setState() called after dispose()` | Aplikasi berlangganan kanal dua kali; pindah halaman sebelum data selesai dimuat | Tidak mengganggu, boleh diabaikan |
| 13 | Terminal `php artisan serve` tampak kosong | Hanya menampilkan sebagian permintaan | Normal; periksa log Flutter dan log Python |
| 14 | Log `flutter run` berakhir `Lost connection to device` | Koneksi debug USB terputus | Aplikasi di HP tetap jalan; jalankan ulang `flutter run` jika perlu log |
| 15 | Estimasi tidak berubah atau tetap “Data tidak tersedia”; laravel.log: `Pusher error: Payload too large` | Siaran ke dasbor web melebihi batas ukuran Reverb (bawaan 10.000 byte), sehingga batch tidak terkirim ke layanan prediksi | Tambahkan `REVERB_MAX_REQUEST_SIZE=100000` di `.env`, jalankan `php artisan config:clear`, lalu mulai ulang serve, reverb, dan listener MQTT |
| 16 | Aplikasi kembali ke INPUT DATA AWAL tanpa tombol STOP, tetapi sesi lama masih `pending` di database | Sesi gagal ditinggalkan tanpa prediksi; form berikutnya memakai ulang sesi itu beserta data sensornya | Tutup di psql: `UPDATE drying_process SET status = 'completed', timestamp_selesai = now() WHERE process_id = <nomor>;` |
| 17 | Skrip simulasi terlanjur dijalankan sebelum Simpan dan Mulai; laravel.log: `DryingProcess missing required fields` | Data pertama membuat sesi pending tanpa jenis gabah, massa, dan target | Hentikan skrip, tutup sesi itu seperti nomor 16, lalu ulangi dari INPUT DATA AWAL |
 
Log `FileNotFoundException ... /api/broadcasting/auth` berarti aplikasi tidak mendapat izin kanal realtime, sehingga halaman tidak diperbarui otomatis. Pada uji 28 Desember 2026 error ini hilang setelah IP di kelima tempat disamakan, `APP_KEY` diisi dengan `php artisan key:generate`, dan semua proses Laravel dijalankan ulang. Tanda kanal sudah berhasil: log memuat `[PRIVATE] Subscribed: private-dryer.1` dan `pusher:subscription_succeeded`.
 
## Jika mengubah kode
 
Sebelum commit, jalankan `git status` dan pastikan hanya file yang memang diubah yang ikut. `.env` berisi kata sandi tidak boleh ikut ter-push; perintah `git update-index --skip-worktree .env` di langkah Persiapan sudah mencegahnya. `hasil_uji_sesi1.csv` dan `hasil_uji_sesi2.csv` adalah bukti uji artikel, jadi simpan dan commit jika ingin disimpan di repo. `hasil_sesi1.csv` dan `hasil_sesi2.csv` (uji 23 Desember) jangan ditimpa.