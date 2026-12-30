# Faster Folder!



Aplikasi launcher desktop berbasis Windows untuk mengakses **folder, file, dan group shortcut** favorit secara cepat dengan tampilan modern, ringan, dan *local-first*.



Dibuat oleh **yosa.builds** sebagai solusi akses kerja harian tanpa perlu membuka banyak jendela File Explorer.



---



## Fitur Utama



* **Tampilan Bersih & Colorful:** Desain putih cerah dengan animasi **RGB breathing border** dan strip aksen warna pastel untuk membedakan tipe item:

  * **Ungu:** `GROUP`

  * **Biru:** `FOLDER`

  * **Hijau Mint:** `FILE`

  * **Merah:** Indikator otomatis jika lokasi/path tidak ditemukan

* **Group Bertingkat & Breadcrumb:** Kelola shortcut dalam group dan berpindah antar level dengan mudah melalui breadcrumb atau tombol `← Kembali`.

* **Drag & Drop Internal:** Tarik dan lepaskan item langsung ke kartu `GROUP` untuk memasukkannya, atau tarik ke tombol `← Kembali` untuk mengeluarkannya ke level atas.

* **Dialog Tengah Otomatis:** Semua popup tambah/edit selalu muncul tepat di tengah jendela aplikasi.

* **Catatan & Pengurutan Cepat:** Tambahkan catatan singkat pada setiap item dan atur posisinya dengan tombol `↑` / `↓`.

* **Windows Autostart:** Opsi untuk menjalankan aplikasi otomatis saat Windows menyala.

* **Penyimpanan Lokal (Local-First):** Seluruh daftar shortcut tersimpan rapi di file `folders_config.json` di folder aplikasi tanpa memerlukan koneksi internet.



---



## Cara Penggunaan



### 1. Menggunakan File `.exe` (Rekomendasi)

1. Unduh file **`FasterFolder.exe`** dari halaman [Releases](../../releases).

2. Letakkan di folder pilihan kamu.

3. Klik dua kali untuk menjalankan aplikasi. File `folders_config.json` akan dibuat otomatis di sebelah file `.exe`.



### 2. Menjalankan dari Source Code (Python)

Pastikan Python sudah terinstal, lalu jalankan perintah berikut di CMD/Terminal:



```cmd

pip install pillow

python faster_folder-v4.py

```



### 3. Build Ulang ke `.exe`

Pastikan file `logo.ico` berada di folder yang sama dengan script Python, lalu jalankan:



```cmd

pip install pyinstaller

pyinstaller --noconfirm --onefile --windowed --icon=logo.ico --add-data "logo.ico;." --name "FasterFolder" faster_folder-v4.py

```



---



## Struktur File Penting



| File | Fungsi |

| :--- | :--- |

| `faster_folder-v4.py` | Source code utama aplikasi |

| `logo.ico` | Ikon aplikasi (window, taskbar, header, dan `.exe`) |

| `folders_config.json` | Data shortcut (otomatis dibuat saat aplikasi dijalankan) |



---



## Lisensi & Kredit



© 2026 **yosa.builds**
