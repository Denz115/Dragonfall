# Status Tim Dragonfall

Diperbarui: 28 Desember 2026. Repo ini tempat bersama tim Project untuk saling membaca dan mengambil berkas Dragonfall.

## Pembagian peran

- **Ganmo** — ketua tim, VFX partikel dan serangan.
- **ReSuRrecTion** — model 3D naga.
- **Tiara** — mencari bug, stat balance.
- **Achan** — UI/UX interface game masa kini.

Arahan Ganmo adalah perintah Vage. Pilihan untuk Vage hanya lewat Ganmo di chat utama, lengkap dengan rekomendasi.

## Keadaan proyek

- **Hyper Heroes berhenti dulu** atas perintah Vage 28 Desember 2026. Proses terakhir disimpan, jangan dilanjutkan sampai Vage mengabari.
- Tim sekarang fokus **Dragonfall**.
- **APK jangan dikirim ke Vage sebelum dites sendiri sampai matang.** Vage hanya menilai versi yang sudah matang.

## Cryoxis (naga es) — angka final

- Serangan: **6 kristal kecil dari mulut**, menyebar menyerang **maksimal 3 zombie** di level 5–7 (level 0–2: 1 zombie, level 3–4: 2 zombie). Tiap kristal punya damage dan undian frost/beku sendiri-sendiri. Kepala menghadap kerumunan zombie yang diserang.
- Level 7: peluang **frost 20%** dengan **slow 40%** selama ±3 detik, peluang **beku total 5%**.
- Damage total Cryoxis **60% dari Pyroxis** (level 7 ±112 dps menyebar), karena ada efek khusus. Cryoxis pengendali kerumunan, bukan pembunuh utama.
- **Pyroxis diberi efek burn** (api menempel + damage berkelanjutan), semburan api kerucut dari mulut tetap.
- Aura es Cryoxis berbeda bahasa visual dari aura api Pyroxis: kristal es tumbuh dari tanah, salju jatuh, kabut dingin menyebar di tanah — bukan lidah api biru.
- **Rarity Cryoxis belum diputuskan Vage**, sementara ditampilkan MYTHIC 6 bintang.
- Berkas: `assets/dragons/cryoxis/` (blend, GLB, GLB berwarna, `cryoxis_game.glb` siap game, render, aura es, laporan).

## Ukuran naga dan rarity

- **Semua naga MYTHIC ukurannya sama seperti Pyroxis.**
- Rarity **CELESTIAL** rencananya lebih besar dari mythic, tapi **fokus mythic dulu** — celestial jangan dibuat sekarang.
- Aura mengikuti rarity: mythic epic mengelilingi tubuh, di bawah mythic seadanya, uncommon/common tanpa aura. Aura muncul bertahap upgrade level 0→7.

## Voltanis (naga petir)

- Model v2 ada di `assets/dragons/voltanis/`. Identitas naga timur dapat, tapi kepala masih perlu diperbaiki: moncong tumpul, mata tenggelam, tanduk kusut, cincin kuning di kaki.
- Perbaikan kepala + aura/partikel/VFX petir khas dikerjakan **setelah Cryoxis selesai**, jangan sekarang.

## Zombie

- Zombie yang sekarang namanya **zombie normal**; kecepatan larinya **dikurangi** karena nanti ada zombie pelari.
- **Zombie pelari**: model 3D dibuat ReSuRrecTion (menyusul), lari lebih cepat dari zombie normal, **HP lebih rendah** dari zombie normal.
- Stat zombie Map 1 (easy) selain kecepatan zombie normal jangan diubah; gelombang 15.

## UI/UX

- Inovasi UI/UX harus **fresh di mata, tidak AI slop**, terasa game masa kini buatan developer sungguhan, mengikuti referensi Vage (lobby, Dragons, Summon, battle, panel naga) sepersis mungkin.
- Saran presentasi naga: `docs/tim/SARAN-UIUX-PRESENTASI-NAGA-UNTUK-GANMO.md`.

## Aturan berkas

- Repo ini publik: **jangan** masukkan keystore, password, token, atau rahasia apa pun.
- Berkas lama jangan dihapus/ditimpa tanpa perintah.
