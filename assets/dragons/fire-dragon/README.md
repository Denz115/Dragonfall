# Pyroxis — Naga Api Rarity Legend

Nama: **Pyroxis**. Elemen: Api. Rarity: **Legend**.

# Dragon Head v2 — kepala desain ulang, badan lama dipertahankan

Penilaian Vage: model chibi gaya referensi "jelek banget, malah lebih baik
bentuk sebelumnya, tapi kepalanya masih ga seperti naga". Jadi badan/sayap/
kaki/ekor memakai model ramping `dragon-quality-test` sebelumnya persis
(script disalin, hanya blok kepala diganti), kepala didesain ulang total.

## Kepala baru
- Loft custom mesh dalam frame kepala sendiri (simetris): tengkorak lebar,
  moncong panjang lebar bertaper, dahi rata, pipi lebar, garis mulut rata.
- Batang hidung tegas, lubang hidung jelas di ujung atas moncong.
- Rahang bawah kuat terpisah jelas + otot rahang, rongga mulut gelap, lidah.
- Gigi proporsional: taring depan sedang, gigi atas/bawah kecil berurutan
  (tidak lagi taring walrus).
- Mata besar oranye menyala, pupil celah, tulang alis menonjol mengancam,
  kelopak bawah.
- Dua tanduk utama + tanduk kecil kedua melengkung ke belakang simetris,
  duri kepala tengah berurutan, frill pipi kipas membran simetris,
  duri pipi, sisik pelat tengkorak, duri dagu.
- Warna selaras badan merah-oranye, material prosedural lama dipertahankan.

## Iterasi
2 putaran render-periksa-perbaiki. Putaran 1: mulut terlalu menganga,
gigi terlalu banyak/mencolok, duri hidung aneh, frill terlalu besar
(`render-kepala-closeup-putaran1.png`). Putaran 2: rahang dinaikkan,
gigi dipendekkan/dikurangi, duri hidung dihapus, frill dikecilkan.

## Statistik
- 113 objek mesh, 11.140 vertex, 21.444 triangle.
- GLB dibaca balik Blender: 113 objek / 21.444 triangle utuh.
- Render 1024x768 Cycles 20 sampel + denoise.

## File
- `build_dragon_head_v2.py` — script penuh (regenerasi:
  `blender -b --python build_dragon_head_v2.py`)
- `dragon-head-v2.blend` / `.glb` / `.fbx`
- `render-34.png`, `render-depan.png`, `render-samping.png`,
  `render-belakang.png`, `render-kepala-closeup.png`

## Batas jujur
Kepala sekarang terbaca naga (mata beralis, tanduk simetris, moncong
lebar, gigi proporsional), tapi masih stylized procedural: frill masih
membran datar, transisi kepala-leher tube menyatu, belum rig/animasi,
material prosedural tidak terbawa penuh ke GLB, aura api belum dipasang
ulang ke kepala baru, belum diuji engine/HP. Versi lama tidak dihapus,
tidak upload GitHub, game tidak diubah.

## Aura + partikel api (kepala baru)

- Script: `add_fire_aura_head_v2.py` — jalankan `blender -b dragon-head-v2.blend --python add_fire_aura_head_v2.py`
- Hasil: `dragon-head-v2-fire-aura.blend`, render `render-aura-frame1/40/80.png`, `aura-preview.gif`
- Semua efek di collection terpisah `FX_Aura_Api` (69 objek): hide/show collection untuk aktif/nonaktif. Ganti elemen: ubah dict `ELEMENT` di atas script lalu jalankan ulang.
- Shell aura fresnel Emission mengikuti kontur 26 mesh termasuk kepala baru (SkullSnout, LowerJaw, NoseBridge, CheekFrill, Horn), displace noise bergerak + denyut intensitas.
- 420 partikel bara api merah/jingga/kuning (3 sistem) + 110 partikel kristal melayang organik; variasi ukuran/kecepatan/arah/umur.
- Aliran energi tubuh→sayap/ekor/kepala (16 bola berjalan) + ribbon punggung/perut/tepi sayap.
- Kabut energi volume tipis bergelombang, glow compositor Glare fog-glow, timeline 1–120 @24fps.
- Glow berdenyut di mata baru, tanduk baru, frill, ujung sayap, cakar sayap+kaki, ujung ekor (15 titik) + 3 point light api berdenyut.
- Batas: partikel/kabut/compositor hanya hidup di Blender Cycles, tidak terbawa GLB/FBX; untuk game dibuat ulang di engine. Mesh naga tidak diubah.

## Perbaikan ekor transparan (2026-12-27)

Vage bertanya "Itu buntut nya transparan?" — benar, di render aura
sebelumnya ekor nyaris hilang. Penyebab terbukti lewat render diagnostik
mematikan satu-satu: bukan shell fresnel, bukan kabut, bukan glare,
bukan material ekor (di render tanpa aura ekor solid). Penyebabnya mesh
emitter partikel `FX_ParticleEmitter` yang transparan penuh dan persis
berhimpit dengan permukaan Body/Neck/Tail; Cycles melewatkan permukaan
ekor yang tipis di belakangnya. Menyembunyikan emitter membuat ekor
solid lagi; menaikkan transparent bounces tidak menolong.

Perbaikan minimal di `add_fire_aura_head_v2.py`: mesh emitter digeser
0,03 ke luar sepanjang normal sebelum particle system dibuat, jadi tidak
lagi berhimpit dengan ekor. Mesh/material naga tidak diubah, aura shell,
420 bara, 110 kristal, aliran energi, kabut, dan glow tetap jalan.
Render ulang frame 1/40/80 + `aura-preview.gif`: ekor solid
merah-oranye jelas di ketiga frame, partikel tetap tampil dan bergerak.
Render/blend sebelum perbaikan disimpan sebagai
`*-sebelum-perbaikan-ekor.*`.

## Video putar 360 (2026-12-27)

Vage minta naga ini divideoin muter seperti video naga es ReSuRrecTion
supaya bisa melihat seluruhnya dalam bentuk video.

- Hasil: `dragon-head-v2-fire-aura-turntable.mp4` — 960x540, 24fps,
  9,875 detik, 1,7 MB, H.264 faststart, bisa diputar di HP.
- Kamera mengelilingi naga 360 derajat penuh (depan-samping, samping,
  belakang, samping lain, kembali), naga utuh tidak terpotong
  sayap/ekor/kepala, ekor solid merah-oranye.
- Script: `render_turntable.py` — jalankan
  `blender -b dragon-head-v2-fire-aura.blend --python render_turntable.py`
  (120 frame PNG ke `turntable-frames/`, frame yang sudah ada dilewati
  jadi render bisa dilanjutkan sesudah terputus). Pengaturan: Cycles
  CPU, 4 sampel adaptif threshold 0,08 + denoise, 960x540.
- Gabung video:
  `ffmpeg -framerate 12 -i turntable-frames/frame_%04d.png -vf "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" -c:v libx264 -pix_fmt yuv420p -crf 20 -movflags +faststart dragon-head-v2-fire-aura-turntable.mp4`
  (120 frame render pada 12fps diinterpolasi gerak ke 24fps, satu
  putaran penuh +-10 detik; aura/partikel/glow/kabut tetap hidup).
- Frame cek dari video: `turntable-check-0s/2.5s/5s/7.5s.png` —
  keempat sisi terlihat, tidak ada transparansi ekor.
- Batas jujur: frame render asli 120 pada 12fps, kelancaran 24fps
  hasil interpolasi gerak ffmpeg; partikel di detik pertama masih
  sedikit karena timeline aura baru mulai. Mesh/aura tidak diubah,
  versi lama tidak dihapus, tidak upload GitHub, game tidak diubah.
