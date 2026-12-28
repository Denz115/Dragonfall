# Cryoxis siap game — laporan untuk Ganmo

Sumber: cryoxis_v3.glb (paket Cryoxis v3 yang sudah diterima Ganmo).
Hasil: `cryoxis_game.glb`, siap diimpor Godot 4.3.

## Angka sebelum → sesudah

| Ukuran | v3 | siap game |
|---|---|---|
| Mesh | 304 | 2 (Cryoxis + PodiumCryoxis) |
| Primitif / draw call | 304 | 10 |
| Triangle | 74.996 | 37.512 |
| Node | 333 | 31 |
| Ukuran berkas | 3.270.468 byte | 2.398.628 byte |

Triangle turun karena 90 objek dibuang: partikel salju/kristal, kabut
kaki, napas es, aura badan/kepala, tanah es raksasa + kristal tanah.
Itu wilayah VFX Ganmo, bukan mesh naga. Geometri naga + podium utuh,
tidak ada decimation, jadi siluet dan 4 jari berkuku tiap kaki sama
persis dengan v3.

## Yang dipertahankan

- Rig 27 tulang, skin dan inverse bind matrix apa adanya.
- Animasi idle (RigCryoxisAction diganti nama `idle`, 81 channel ke
  tulang, napas/kepala/rahang/sayap/ekor). 79 animasi objek partikel/
  kabut dibuang bersama objeknya.
- Membran sayap transparan alpha 0,42, double-sided.
- Warna biru es dipasang di baseColorFactor material (v3 aslinya
  putih tanpa tekstur): sisik biru tua, pelat perut putih es, kristal
  dan tulang sayap cyan, mata cyan menyala, rune podium cyan.
- Podium node terpisah `PodiumCryoxis` agar lobby bisa menampilkannya
  dan battle bisa menyembunyikannya tanpa menyentuh naga.
- Batas model keseluruhan x -5,18..4,01, y 0..6,03, z -4,19..4,19
  (sayap terbentang). Kaki menapak y≈0,38 di atas podium; untuk petak
  battle sembunyikan podium dan geser naga turun ±0,38, atau skala
  node Cryoxis mengikuti petak seperti Pyroxis.

## Belum teruji

- Impor Godot dan FPS di HP belum diuji dari sini; angka draw call
  adalah hitungan primitif GLB.
- Animasi serangan belum ada; kepala menghadap target dan kristal es
  dari mulut adalah tugas VFX/animasi berikutnya.
- Render pendamping adalah render perangkat lunak dari GLB hasil
  (bukan Blender), cukup untuk cek warna/siluet/transparansi.

Berkas: cryoxis_game.glb, cryoxis_game_render.png, gabung_cryoxis.py
(skrip penggabung, bisa dijalankan ulang dari cryoxis_v3.glb).
