# Aura Es Cryoxis — berbeda dari aura api Pyroxis

Perintah Vage 2026-12-28: aura elemen partikel Cryoxis harus berbeda
dari naga sebelumnya. Ini BUKAN lidah api biru / bara ganti warna.

| Unsur | Pyroxis (api) | Cryoxis (es) |
|---|---|---|
| Siluet utama | 3 lapis shell lidah api mengelilingi tubuh | kristal es tajam TUMBUH dari tanah mengelilingi kaki (1 mesh) |
| Partikel | bara spiral NAIK (gravity +) | salju JATUH lambat bergoyang (gravity −) |
| Kabut | asap naik dari punggung | kabut dingin TURUN menyebar mendatar di tanah |
| Tanah | cincin rune bara BERPUTAR + disc oranye | retakan frost STATIS menyebar, denyut lambat, tidak berputar |
| Napas | burst bara naik dari mulut | hembusan kabut dingin ke depan-BAWAH |
| Cahaya | oranye berkedip cepat | biru pucat stabil, napas lambat |
| Blend | additive menyala | kabut blend normal lembut, salju additive tipis |

## Berkas
- `cryoxis_aura.gd` — node aura siap tempel (Godot 4.3), `set_level(0..7)`,
  `set_rarity(...)`, `quality` high/auto/medium, `mouth_offset`/`facing`.
- `textures/` — snowflake.png, frost_fog.png, frost_ground.png.
- `cryoxis-aura-lv3.png`, `cryoxis-aura-lv7.png` — pratinjau Godot
  llvmpipe (xvfb), BUKAN bukti HP. Badan Cryoxis tampil pucat karena
  shader prosedural Blender tidak terbawa GLB (catatan README-v3).
- `perbandingan-aura-pyroxis-vs-cryoxis.jpg` — berdampingan Lv7.
- `preview/` — proyek pratinjau (GLB disalin, podium/partikel bawaan
  GLB disembunyikan agar aura baru yang dinilai).

## Aturan bertahap + rarity (ikut aturan Vage/Pyroxis)
Skala level sama: [0.05, 0.20, 0.36, 0.53, 0.70, 0.84, 0.93, 1.0].
Lv0 percik frost tipis (salju sedikit, retakan samar, tanpa kristal/
kabut/cahaya) → Lv7 beku epic penuh. Rarity: MYTHIC skala 1.0 cincin
kristal maks 3, LEGEND 0.45/1, EPIC 0.32/1, RARE 0.18/0,
UNCOMMON/COMMON 0 (tanpa aura). Rarity Cryoxis belum diputuskan Vage;
pratinjau memakai MYTHIC agar epic penuh terlihat.

## Biaya render
Maks 5 draw call aura (disc, kristal, salju, kabut, napas) + 1
OmniLight tanpa bayangan (mati di medium, Lv<2 mati). Partikel Lv7
mode auto: salju 60 + kabut 14 + napas burst 12 = 86 maks.
Pratinjau total draw call 205 termasuk model Cryoxis ±200 mesh kecil
(GLB belum dioptimasi untuk game; itu pekerjaan integrasi terpisah).

## Belum / NOT-RUN
- Belum terintegrasi ke game/APK (menunggu penilaian v0.12 + rarity).
- FPS/tampilan Redmi Note 11 NOT-RUN.
- Skill semburan napas es + slow penanda es di zombie belum dibuat;
  aura ini hanya aura idle/level. Arah napas dingin aura sudah
  depan-bawah sesuai konsep membekukan.

## Warna badan diperbaiki (2026-12-28, pertanyaan Vage "warnanya emg putih?")
Tidak, warna asli Cryoxis biru es. GLB asal kehilangan warna karena
material Blender prosedural (noise/voronoi -> color ramp) tidak
terbawa ekspor: baseColorFactor kosong = putih, ditambah shell
AuraBadan/AuraKepala (AuraFresnel) menutupi badan jadi putih polos.
Perbaikan: `../cryoxis_v3_berwarna.glb` — tekstur tileable 512px per
material ditanam ke GLB (baseColorTexture, wrap repeat) memakai ramp
warna asli .blend: SisikEs biru tua->biru cerah (badan/kepala/kaki),
TulangSayap biru lebih tua, MembranSayapEs biru muda transparan
alpha 0,42 retakan kaca terang, KristalEs cyan pucat->putih es
(tanduk/duri/surai), KukuEs putih es (kuku/gigi/taring),
PelatPerutEs biru sangat pucat, MataCyan cyan menyala. Ini tekstur
prosedural pendekatan dari ramp asli, bukan bake persis shader
Blender; pola sisik mengikuti UV bawaan. Bentuk/rig/animasi/aura es
tidak diubah. Pratinjau memakai GLB berwarna + menyembunyikan shell
Aura lama. Bukti: cryoxis-aura-lv7-berwarna.png,
preview/cryoxis-aura-animasi-berwarna.mp4 (22 dtk 720p Lv0->3->7).
Siap dipakai game sebagai pengganti cryoxis_v3.glb; HP NOT-RUN.
