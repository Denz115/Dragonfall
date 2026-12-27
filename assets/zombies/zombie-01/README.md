# Zombie-01 — Dragonfall vertical slice

Zombie stylized fantasy (bukan gore realistis), dibuat full prosedural di Blender
(custom tapered tube / lathe cloth / deformed ellipsoid, bukan primitif mentah ditempel).

## File
- `build_zombie.py` — script pembangunan lengkap (mesh, material prosedural, animasi, render, ekspor). Jalankan:
  `blender -b --python build_zombie.py`
- `zombie-01.blend` — scene Blender (frame 61 = pose dasar; klip animasi di NLA track Walk/Attack/Die)
- `zombie-01.glb` — ekspor glTF untuk Godot, **dengan animasi terbawa**
- `render-depan.png`, `render-samping.png`, `render-34.png` — render Cycles 800×800, 12 sampel

## Spesifikasi
- Tinggi total **1,90 unit**, origin `ZombieRoot` di telapak kaki (y=0 di Godot).
- Menghadap **+Z di Godot** (di Blender menghadap −Y; ekspor glTF Y-up standar).
- Bounds GLB (x, y-up, z): min (−0,44, 0,00, −0,23), maks (0,44, 1,90, 1,13).
  Kedalaman besar karena lengan menjulur ke depan.
- Total **22.802 triangle**, 22 material. Wajar untuk HP kelas menengah.
- Badan manusiaoid bungkuk, kulit hijau pucat, baju cokelat robek (hem bergerigi +
  lubang sobek tembus ke kulit/iga), celana abu robek, ikat pinggang + gesper +
  ujung strap menjuntai, kepala besar mata menyala kuning (emissive), rahang
  terbuka gigi taring + gigi hilang + lidah menjulur, rambut acak, jahitan di
  dahi/pipi/leher/perut/lengan/kaki, duri tulang punggung, lumut + jamur kecil
  di bahu, lengan panjang menjulur dengan cakar (satu jari putus bertulang),
  kaki pincang menyeret, sepatu rusak jari kaki menyembul + tali lepas.

## Struktur node (pivot di sendi, siap digerakkan prosedural dari game)
`ZombieRoot` (0, 0, 0)
- `Torso` pivot pinggul (0, 0,95, 0) — 5.222 tri
- `Head` pivot leher (0, 1,50, 0,30) — 9.038 tri
- `ArmL` / `ArmR` pivot bahu (±0,30, 1,40, 0,20) — 2.082 / 1.920 tri
- `LegL` / `LegR` pivot pinggul (±0,13, 0,95, 0) — 2.266 / 2.274 tri

Koordinat pivot di atas dalam ruang Godot (y-up, hadap +Z).

## Animasi (terbawa di GLB, object-level, tanpa rig tulang)
- `Walk` — 1,667 dtk, loop (kaki melangkah, lengan ayun, badan goyang + bobbing, kepala miring)
- `Attack` — 1,25 dtk (angkat kedua lengan, lalu cakar menyapu turun + badan menerjang)
- `Die` — 2,083 dtk (terhuyung, jatuh telungkup ke depan, memantul kecil, diam)

Game tetap bisa menganimasikan prosedural per node (bobbing/ayun) sebagai
variasi, karena tiap bagian node terpisah dengan pivot sendi.

## Catatan material
- Di `.blend`, material memakai tekstur prosedural noise + bump (kulit, baju,
  celana, dsb.) — terlihat di render.
- glTF tidak bisa membawa node prosedural itu, jadi GLB memakai warna dasar
  datar tiap material + vertex color mottling (`COLOR_0`) yang sudah ter-ekspor.
  Di Godot, aktifkan *Vertex Color → Use as Albedo* pada material bila ingin
  variasi mottling-nya ikut tampil; tanpa itu warna datar tetap terbaca baik.
- Mata memakai emissive kuning, terbawa ke GLB.

## Catatan ekspor
Exporter glTF Blender menulis transform node identitas bila objek membawa NLA
track; `build_zombie.py` menyuntikkan translasi pivot yang benar ke GLB sesudah
ekspor, jadi pose statis GLB utuh dan rotasi node berputar di sendi yang benar.
