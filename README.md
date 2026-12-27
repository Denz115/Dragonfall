# Dragonfall

Game tower defense 3D naga vs zombie. Semua aset visual utama dibuat 3D di Blender: naga, zombie, map/tempat, properti, dan VFX skill partikel.

## Aset pertama: Pyroxis — Naga Api Rarity Legend + Aura

`assets/dragons/fire-dragon/` berisi **Pyroxis**, naga api rarity **Legend** kepala v2 yang disetujui Vage. Tiap naga Dragonfall diberi nama sendiri-sendiri; elemen hanya jenisnya. Pyroxis: badan ramping, kepala naga redesain, aura api mengikuti kontur tubuh, 420 partikel bara, 110 kristal melayang, aliran energi, kabut tipis, glow mata/tanduk/frill/sayap/cakar/ekor, timeline 1-120.

- `blender/` — file .blend dan script pembangun
- `exports/` — GLB dan FBX untuk engine game
- `previews/` — render depan/samping/belakang/3-4, frame aura, GIF, video putar 360 derajat
- `assets/vfx/fire-aura/` — script sistem aura/partikel terpisah, bisa aktif/nonaktif dan ganti elemen

Catatan: partikel/kabut/compositor Blender tidak terbawa GLB/FBX; di game dibuat ulang dengan partikel/shader engine agar real-time di HP.

## Struktur repo

```text
assets/
  dragons/
  zombies/
  maps/
  props/
  vfx/
  ui/
  audio/
game/
docs/
```

## Rencana

1. Pyroxis, naga api Legend + aura (selesai, aset pertama)
2. Animasi idle di tempat: buntut, kaki 4 jari, kepala
3. Satu map 3D + satu zombie + skill api dipasang ke game, tes performa HP
4. Naga, zombie, map, dan elemen lain satu per satu, anatomi tiap naga berbeda
