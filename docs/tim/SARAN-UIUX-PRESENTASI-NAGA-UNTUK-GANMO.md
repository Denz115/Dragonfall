# Saran UI/UX presentasi naga Dragonfall — dari sudut model 3D

Prinsip anti AI-slop: satu aksen elemen per layar, ruang kosong
disengaja, tipografi tegas, tidak ada gradasi pelangi + glow di semua
elemen + kartu kaca bertumpuk. Naga adalah gambarnya; UI mundur.

## Lobby podium
- Naga 3D idle di podium, kamera sedikit di bawah mata naga (heroik),
  bukan sejajar datar. Napas/sayap/ekor idle yang sudah ada cukup;
  jangan tambah partikel layar penuh.
- Latar satu warna dalam (biru malam untuk Cryoxis, arang untuk
  Pyroxis) dengan vignette halus, bukan pemandangan ramai hasil
  generate. Satu sumber cahaya rim dari belakang atas agar siluet
  sayap terbaca.
- Nama naga besar di kiri bawah, elemen + rarity kecil di atasnya,
  tombol BATTLE satu-satunya elemen jenuh di layar. Menu lain ikon
  garis tipis tanpa latar kartu.
- Sentuh naga: reaksi kecil (kepala menoleh / embusan elemen sekali),
  bukan popup. Itu yang terasa hidup, bukan banner berkedip.

## Kartu Dragons (koleksi)
- Grid 3 kolom, kartu = potret kepala-bahu naga di atas latar elemen
  polos, nama di bawah, bintang sebagai deret kecil satu warna.
- Rarity dibaca dari warna bingkai tipis + label teks, bukan seluruh
  kartu menyala. MYTHIC boleh bingkai emas tipis + sudut terpotong.
- Naga belum punya: siluet gelap model yang sama + tanda tanya kecil,
  bukan gambar abu-abu generik. Pemain mengincar bentuknya.
- Filter elemen berupa ikon kecil satu baris; tanpa tab berlapis.

## Summon
- Satu naga tampil besar, bukan ledakan efek menutupi model. Urutan:
  gelap 0,4 detik, siluet + mata menyala, cahaya elemen dari bawah
  podium, nama muncul terakhir. Rarity menentukan warna cahaya saja.
- Lewati animasi selalu terlihat; hasil 10x langsung grid kartu.
- Tidak ada teks "LEGENDARY!!!" berputar; nama + bintang cukup, biarkan
  model yang menjual.

## Detail naga
- Model bisa diputar satu jari, zoom cubit terbatas. Stat sebagai
  batang tipis satu aksen, angka di kanan; skill sebagai baris teks
  dengan ikon elemen, bukan kartu berkilau per skill.
- Tombol naik level/upgrade satu aksen; sisanya teks biasa.

## Yang dihindari (ciri AI slop)
Gradasi ungu-biru di semua tombol, glow neon tiap ikon, kartu kaca
transparan bertumpuk, font fantasi sulit dibaca, ornamen naga
generik di tiap sudut, badge merah berkedip di semua menu, dan
latar pemandangan AI yang bersaing dengan model.

## Dukungan integrasi Cryoxis v0.13
Model siap game: 2 mesh, 10 primitif, rig 27 tulang, animasi `idle`,
podium node terpisah. Bila builder menemukan masalah GLB (skala,
transparansi membran, urutan render), kirim tangkapan + gejalanya,
kuperbaiki langsung dari sisi model. Voltanis kepala + VFX petir
menunggu Cryoxis selesai sesuai perintah Vage, tidak kukerjakan
sekarang.
