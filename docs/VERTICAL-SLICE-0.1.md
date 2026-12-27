# Dragonfall 3D — Vertical Slice Pyroxis

Satu potong game tower defense 3D yang benar-benar bisa dimainkan sampai
menang/kalah: **1 map Blender + Pyroxis (naga api rarity LEGEND) + 1 zombie
Blender + skill api**.

Semua aset visual dibuat di Blender sesuai perintah Vage: tempat, tanah,
rumput, pohon, detail kecil kompleks, zombie, dan Pyroxis. Engine (Godot 4.3,
renderer Compatibility/OpenGL) hanya mengurus gameplay dan partikel
real-time (aura, semburan, Meteor Api) mengikuti patokan aura Blender.

## Cara main

1. Ketuk kartu **Pyroxis LEGEND** (100 emas), lalu ketuk petak batu lingkaran
   untuk menempatkannya. Ketuk petak kosong langsung juga bisa.
2. Ketuk **Gelombang** untuk memulai. Zombie keluar dari portal ungu,
   berjalan di jalur paving menuju markas menara.
3. Pyroxis otomatis menarget zombie terdepan dalam jangkauan dan menyembur
   bola api. Zombie mati memberi emas; zombie yang masuk markas mengurangi
   nyawa (20).
4. **Meteor Api**: ketuk tombolnya, lalu ketuk titik di arena — meteor jatuh
   dan meledak area. Cooldown 12 detik.
5. Geser satu jari untuk menggerakkan kamera, cubit untuk zoom.
   Tombol jeda dan kecepatan 1x/2x di kanan bawah.
6. Bersihkan 5 gelombang untuk menang. Nyawa habis = markas jatuh.

## Isi folder

```text
assets/maps/arena-01/       map Blender: .blend, .glb, script, render iso/top
assets/zombies/zombie-01/   zombie Blender: .blend, .glb (animasi Walk/Attack/Die), render
assets/dragons/pyroxis/     Pyroxis LEGEND (salinan GLB statis; animasi idle di game)
game/                       proyek Godot 4.3 (main.gd, aset GLB, export preset)
previews/                   render map, zombie, screenshot gameplay
Dragonfall-3D-Pyroxis-signed.apk   APK Android arm64 siap pasang
```

## Bukti uji

- Uji otomatis headless (`game/tests/autotest.gd`): 2 Pyroxis ditempatkan,
  5 gelombang dijalankan, skill dipakai berulang, naga ditambah sampai 6,
  permainan selesai **menang dengan nyawa tersisa 13** — tanpa error script.
- Screenshot gameplay nyata dari engine (`previews/gameplay-01.png`, llvmpipe):
  map, 2 Pyroxis merah-oranye di petak, portal, markas, UI terbaca.
- APK: `id.aiko.dragonfall3d` versi 0.1-vertical-slice, minSdk 21,
  targetSdk 34, arm64-v8a, ±30 MB, tanda tangan v1+v2+v3 terverifikasi
  apksigner. Jauh di bawah batas 500 MB.

## Kenapa Godot, bukan Unity

Unity tidak layak di VM ini (installer + lisensi + RAM 7,8 GB ketat tanpa
GPU). Godot 4.3 resmi jalan headless, ekspor Android memakai SDK/JDK yang
sudah ada, renderer Compatibility ringan untuk Redmi Note 9/11.

## Batas jujur / belum teruji

- Belum teruji di HP nyata Vage: sentuh, performa, dan rasa mainnya.
  Titik uji: pasang APK, tempatkan Pyroxis, jalankan gelombang 1, pakai
  Meteor Api, geser/cubit kamera.
- Shader prosedural Blender (noise/bump tanah, warna badan Pyroxis) tidak
  terbawa GLB; game memasang warna dasar sesuai patokan Blender.
- Animasi Pyroxis idle berdiri di tempat terbawa GLB dan diputar di game;
  animasi serang/skill naga belum ada (semburan partikel yang bergerak).
- Zombie memakai animasi Walk Blender; Attack/Die ada di GLB belum dipakai.
- Belum ada suara/musik, lobby, gacha, upgrade/jual naga.
- Keystore penandatangan ada di `game/keystore/` lokal — jangan upload ke
  repo publik.
