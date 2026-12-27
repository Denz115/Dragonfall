# Dragonfall — Arena 01 (Map 3D Vertical Slice)

Map arena tower-defense full dibuat di Blender (prosedural, `build_map.py`,
seed tetap 20261227): tanah pulau berundak + tekstur noise/bump prosedural,
rumput instancing, pohon bercabang berdaun berlapis, portal, markas, petak
naga, jalur paving, sungai + jembatan kayu, pagar, obor, lentera, bunga,
jamur, kerikil, akar pohon, daun jatuh, lumut di batu, kristal, gunung salju.

## File

| File | Isi |
|---|---|
| `build_map.py` | Generator lengkap (deterministik) |
| `arena-01.blend` | Scene Blender (termasuk kamera, lampu, shader prosedural) |
| `arena-01.glb` | Ekspor glTF 2.0 untuk Godot (7.562.176 byte) |
| `render-iso.png` | Render Cycles 960×540, sampel 12, kamera mirip game |
| `render-top.png` | Render top-down ortografik (atas gambar = Godot -Z) |

Rebuild: `blender -b --python build_map.py -- full`
(mode `build` = tanpa render). Render Cycles CPU, bukan Eevee.

## Koordinat (Godot Y-up sesudah ekspor)

Konversi glTF standar: Blender `(x, y, z_up)` → Godot `(x, z_up, -y)`.
Di script, waypoint didefinisikan dari koordinat Godot lalu `y_blender = -z_godot`.

- Pulau tanah: 40 × 28 unit (x −20..20, z −14..14), permukaan atas ≈ y 0
  (undulasi halus ±0,2 di luar jalur/petak; tepi menurun berbatu, underside
  pulau melayang sampai y ≈ −6,1).
- Waypoint zombie persis: portal `(-18,0,-8)` → `(-8,0,-8)` → `(-8,0,4)` →
  `(6,0,4)` → `(6,0,-6)` → markas `(18,0,-6)`. Jalur paving lebar 2,7
  mengikuti polyline ini (sudut miter, pusat jalur tepat di waypoint);
  paving diperpanjang sedikit di bawah gerbang portal dan ke tangga markas.
- Petak naga (x,z): Pad1 `(-13,-3)`, Pad2 `(-3,-3)`, Pad3 `(-13,8)`,
  Pad4 `(1,9)`, Pad5 `(11,1)`, Pad6 `(11,-12)`. Lingkaran batu terang
  r=1,68, cincin rune teal menyala, permukaan atas ≈ y 0,26.
- Jembatan kayu melengkung di `(-0,6, ~0,52, 4)` menyeberangi sungai yang
  memotong jalur di segmen `(-8,4)→(6,4)`; lengkung visual maks +0,52,
  waypoint zombie tetap y=0 (selisih visual kecil, sadar).
- Marker kosong ikut tereksport sebagai node GLB untuk gameplay:
  `Marker_Portal`, `Marker_Base`, `Marker_Pad1..6`, `Marker_WP1..6`,
  `Marker_Bridge` — posisinya sudah koordinat Godot (terverifikasi dari GLB).

## Isi & jumlah

- 27 objek mesh bernama jelas (Ground, Path, PathCracks, BorderStones, Water,
  Bridge, Pad1..6, Portal, Base, Trees, Bushes, Grass, Flowers, Pebbles,
  FallenLeaves, Mushrooms, Rocks, Mountains, Crystals, Torches, Fence,
  Lanterns) + 15 marker. Kamera/lampu Blender tidak ikut GLB.
- **Total 117.109 triangle** (target <150k untuk HP), 80 material
  Principled warna datar stylized, roughness bervariasi, 11 material emissive
  (kristal ungu/biru/teal, portal, rune, api obor, lentera, jendela),
  foliage/bendera double-sided, air alpha blend.
- Detail scatter (semua menghindari jalur & petak): rumput 2.600 rumpun
  instancing = 13.000 bilah (39.000 tri, realized ke mesh agar terbawa GLB),
  26 pohon (7 pinus, 3 sakura, sisanya berdaun lebar bercabang + akar +
  buah), 40 semak, 300 bunga, 260 kerikil, 209 daun jatuh, 52 jamur,
  37 batu berlumut, 6 gunung/bukit salju, 6 klaster kristal, 9 obor menyala,
  8 lentera, pagar kayu 20 tiang, batu tepi jalur, retakan paving.
- Bounds keseluruhan (termasuk gunung tepi & underside): Godot
  min `(-20.95, -6.1, -14.85)`, maks `(21.13, 8.1, 15.13)` — tanahnya
  sendiri tepat 40×28; kelebihan dari gunung di rim dan puncak bendera.

## Catatan / batas

- Shader noise/bump prosedural hanya hidup di `.blend`/render; GLB membawa
  warna datar + variasi warna per-face (rumput 4 hijau + meadow, tanah,
  pasir, lumpur, batu) sehingga tampilan Godot tetap berwarna dan terbaca,
  tapi tidak ada tekstur gambar.
- Belum diuji diimpor ke Godot/HP; baru terverifikasi header GLB, jumlah
  node/mesh/triangle, posisi marker, emissive/double-sided/alpha.
- Satu petak (Pad3) sebagian tertutup pohon sakura dari sudut kamera iso
  selatan; dari top-down bersih. Geser pohon bila kamera game mengganggu.
- GLB 7,5 MB — sebagian besar geometri rumput/bunga. Bila perlu lebih
  ringan: kurangi `2600` rumpun rumput di `build_grass_and_ground_detail`.
