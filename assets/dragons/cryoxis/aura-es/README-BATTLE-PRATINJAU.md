# Pratinjau battle Cryoxis + Pyroxis Lv7 (2026-12-28)

Video: `~/workspace/your_files/cryoxis-battle-pratinjau.mp4`
18,0 dtk, 1280×720, 30fps, H.264, 16,0 MB. Scene terpisah di folder
ini; sistem game v0.12/APK TIDAK diubah, bukan integrasi final,
render mesin llvmpipe, bukan bukti HP.

## Yang tampil

- Map 1 Hutan Damai asli, kamera mulai persis battle game
  (target 0,-1 dist 29 fov 46) lalu mendekat pelan.
- Cryoxis berwarna biru + aura es Lv7 di petak (-13,-3),
  Pyroxis Lv7 aura api penuh di petak (-3,-3), 13 zombie di jalur asli.
- Gaya serangan beda (aturan Vage): Pyroxis semburan api kerucut
  terus-menerus dari mulut; Cryoxis kibasan sayap menembakkan
  6 pecahan kristal es beruntun dari kedua sayap, shard meluncur
  ke zombie target dan pecah jadi frost. Napas dingin Cryoxis
  hanya aura idle.
- Peluang per hit kristal Lv7 (koreksi final Vage): frost/slow
  berpenanda 20% (slow 45%, 3,2 dtk), beku total berhenti
  berlapis balok es 5% (2,2 dtk), 75% tanpa status. Satu undian.
- Burn Pyroxis: zombie dalam kerucut terbakar, lidah api menempel
  di badan + cincin oranye, damage berkelanjutan 3 dtk.
- Log render: 42 hit kristal = 14 frost, 3 beku total, 25 tanpa
  status (sampel kecil seed tetap, bukan bukti rate; aturannya
  persis 20%/5%).
- Keramaian: epic tapi terbaca. Penyesuaian battle: salju aura
  Cryoxis 60→30 dan kepingan diperkecil, burst frost diperkecil.
  Partikel terhitung t=5: 14 node, total amount 173.
  Surface terlihat 1.181 karena pratinjau memakai map/Cryoxis/
  zombie mentah belum digabung seperti game (game ±305); angka
  ini BUKAN perkiraan FPS HP. Integrasi final wajib gabung mesh
  Cryoxis ±200 mesh kecil dulu.

## Data zombie Map 1 v0.12 (tidak diubah)

HP = 45 + 18w + 1,2w², jumlah = 4 + 2w, speed = 1,35 + 0,07w.
Zombie tidak punya stat armor di kode. Gelombang 1: 6 zombie
HP 64 speed 1,42. Gelombang 8: 20 zombie HP 266 speed 1,91.
Gelombang 15: 34 zombie HP 585 speed 2,40.

## Usulan stat Cryoxis Lv0-7 (damage ±65% Pyroxis)

Pyroxis dps Lv0-7: 26/35/47/62/83/109/143/187, range 9,5→12,7,
HP 900→2160, armor 12→33, pasang 100, upgrade 80/120/180/260/
380/540/760, Meteor 380 radius 4,5 cd 12.

| Lv | DPS kristal | dmg/kristal* | range | HP | armor | crit | frost | beku |
|---|---|---|---|---|---|---|---|---|
| 0 | 17 | 7 | 10,0 | 800 | 10 | 5% | 4% | 0% |
| 1 | 23 | 9 | 10,3 | 960 | 13 | 6% | 6% | 0,5% |
| 2 | 31 | 12 | 10,6 | 1120 | 16 | 7% | 8% | 1% |
| 3 | 40 | 16 | 11,0 | 1280 | 19 | 8% | 11% | 1,5% |
| 4 | 54 | 22 | 11,4 | 1440 | 22 | 9% | 14% | 2,5% |
| 5 | 71 | 28 | 11,9 | 1600 | 25 | 10% | 16% | 3,5% |
| 6 | 93 | 37 | 12,5 | 1760 | 28 | 11% | 18% | 4% |
| 7 | 122 | 49 | 13,0 | 1920 | 31 | 12% | 20% | 5% |

\* laju 2,5 kristal/dtk (kibasan 6 kristal tiap 2,4 dtk seperti
pratinjau, menyebar ke zombie berbeda). Biaya pasang 100 dan
upgrade sama Pyroxis. Slow frost 45% 3,2 dtk, beku total 2,2 dtk.
Range sedikit lebih jauh dari Pyroxis karena shard proyektil,
HP/armor/crit di bawah Pyroxis karena punya kontrol frost/beku.

## Burn Pyroxis (usulan)

Tetap pakai kolom `bakar` LEVEL_STATS yang sudah ada:
5/7/9/11/13/15/17/19 damage/dtk Lv0-7 (±10% dps), durasi
diperpanjang 2→3 dtk, menempel 100% ke zombie dalam kerucut
tiap semburan (cd 0,85 dtk), refresh durasi, TIDAK stack.
Zombie keluar kerucut tetap terbakar sisa maks 15→57 damage.
Tidak terlalu kuat: burn hanya ±10% dps, nilai utamanya
menghabisi zombie yang lolos dari kerucut.

## Waktu bunuh 1 zombie (fokus tunggal, perkiraan)

| Situasi | HP zombie | Pyroxis (dps+burn) | Cryoxis (dps) |
|---|---|---|---|
| Gel.1, naga Lv0 | 64 | 64/(26+5)=2,1 dtk | 64/17=3,8 dtk |
| Gel.8, naga Lv4 | 266 | 266/(83+13)=2,8 dtk | 266/54=4,9 dtk |
| Gel.15, naga Lv7 | 585 | 585/(187+19)=2,8 dtk | 585/122=4,8 dtk |

Cryoxis lebih lambat membunuh, ditukar kontrol: frost slow
memperpanjang waktu zombie di jangkauan, beku menghentikan.
Pyroxis unggul kerucut banyak zombie sekaligus; Cryoxis shard
menyebar 6 target. Map easy tetap sanggup, tidak terlalu gampang
karena Cryoxis sendirian butuh ±1,7× waktu Pyroxis.

## Usulan skill aktif Cryoxis (beda dari Meteor)

**Badai Es Cryoxis** cd 14 dtk radius 5: hujan kristal 3 dtk,
damage total 260 di Lv7 (di bawah Meteor 380 sekali ledak),
semua zombie di area kena frost slow 45% 3 dtk, peluang beku
total 5% per zombie. Meteor = ledakan burst; Badai Es =
area kontrol berkelanjutan. Belum diimplementasikan di video.

## NOT-RUN

HP Redmi Note 11, APK, integrasi naga kedua, rarity Cryoxis,
gabung mesh Cryoxis, balance playtest nyata.

## V2 head-tracking kepala Cryoxis (2026-12-28, perintah Vage)

Video: `~/workspace/your_files/cryoxis-battle-pratinjau-v2.mp4`
18,0 dtk, 1280x720, 30fps, H.264 faststart, 18 MB,
SHA-256 `f6e511e2a12edf1ccd20f117f7b221ae145700a8bd48709a7f954cbe20066b9e`.
Frame bukti t=14 dtk: `~/workspace/your_files/cryoxis-battle-frame-v2.png`.

Akar masalah v1: model Cryoxis menghadap +X lokal (hips x=-1,25 ->
head x=+1,95), rumus yaw badan lama meleset 90 derajat, dan 6 kristal
menyebar ke zombie berbeda sehingga kepala tidak mungkin menghadap
semua target sekaligus.

Cara v2, siap dipakai integrasi final:
- Satu zombie target terkunci per kibasan; 6 kristal semua meluncur ke
  zombie yang sama (sebaran titik kena kecil saja). Kibasan berikutnya
  pindah target di antara zombie terdekat, kepala menoleh mengikutinya.
- Yaw badan benar `atan2(-aim.z, aim.x)`, badan hanya berputar 35%
  dari arah target terhadap hadap dasar; sisa arah ditanggung tulang
  chest 18% / neck 32% / head 50%.
- Koreksi tulang: putaran sumbu Y dunia diubah ke sumbu lokal tiap
  tulang lewat basis global tulang induk
  (`q_lokal = B_induk^-1 * R_y * B_induk`), diterapkan segar di atas
  pose idle AnimationPlayer tiap frame (process_priority sesudah
  animasi), dihaluskan eksponensial, dijepit +-66 derajat. Sayap/ekor
  idle tidak disentuh.
- Arah hadap kepala diukur dari sumbu Y tulang `head` ke dunia.
  Kristal mulai meluncur 0,35 dtk sesudah target dipilih, memberi
  waktu kepala menoleh dulu.
- Bukti log render (err = sudut arah kepala vs arah zombie target):
  t=0 0,0 derajat, t=2 0,9, t=5 0,3, t=9 1,2, t=12 0,0, t=14 1,5,
  t=17 0,2. Saat target baru dipilih err sesaat membesar (t=11 15,8
  dan t=13 47 derajat tepat di detik pergantian) lalu tertutup
  sebelum kristal kena. Frame t=2/5/9/12/14/17 diperiksa visual:
  kepala utara -> timur laut -> tenggara -> timur -> tenggara,
  mengikuti zombie yang kena kristal; warna biru, aura es, burn
  oranye, frost/beku biru tetap terbaca.
- Aturan lain tidak berubah: frost 20% / beku 5% Lv7 (log 42 hit =
  14 frost, 3 beku, 25 tanpa status, sampel seed), damage Cryoxis
  +-65% Pyroxis, burn Pyroxis, stat zombie Map 1 tidak diubah,
  sistem game v0.12/APK tidak disentuh. NOT-RUN HP/FPS.

## V3 kristal dari mulut Cryoxis (2026-12-28, koreksi Vage)

Video: `~/workspace/your_files/cryoxis-battle-pratinjau-v3.mp4`
18,0 dtk, 1280x720, 30fps, H.264 faststart, 18,2 MB,
SHA-256 `31c584b2d650df0f9982bb812b7b51df456c8bac3c63a25b0578636762a850e9`.
Frame bukti t=8,6 dtk (kristal baru keluar dari mulut + kilau frost
di moncong): `~/workspace/your_files/cryoxis-battle-frame-v3.png`.

Koreksi Vage: v2 kristal terlihat keluar dari badan/sayap; harus
dari mulut. Yang berubah di v3, siap dipakai integrasi final:
- Titik asal kristal = posisi dunia tulang `head`
  (`skeleton.global_transform * get_bone_global_pose(head).origin`)
  + arah hadap kepala x 1,05 + turun 0,18 ke garis rahang
  (`_cryo_mouth_world()` di battle_preview.gd). Enam kristal per
  serangan semua berangkat dari titik mulut itu ke satu zombie
  target terkunci yang dihadapi kepala; bukan lagi dari kedua sayap.
- Sayap tidak lagi dikibaskan untuk menyerang, hanya animasi idle.
  Gaya serangan tetap beda Pyroxis: Cryoxis tembakan pecahan
  kristal beruntun dari mulut, Pyroxis semburan api kerucut terus.
- Tulang `jaw` membuka secukupnya selama serangan (envelope 1,35
  dtk, denyut mengikuti kristal), diterapkan segar di atas pose
  idle sesudah head-tracking, sumbu dunia diubah ke sumbu lokal
  tulang. Animasi idle sayap/ekor tidak disentuh.
- Kilau frost di mulut tiap kristal keluar: bola emisi biru pucat
  memudar 0,22 dtk + burst 12 kepingan salju searah tembakan,
  mengikuti titik mulut, agar asal serangan terbaca dari moncong.
- Aura napas dingin Cryoxis kini juga memakai titik mulut yang sama.

Bukti pemeriksaan frame sendiri t=4,0/8,6/13,6/15,2 dtk: t=8,6
kilau + kristal tepat di moncong menghadap zombie target; t=13,6
jejak salju kristal berangkat dari mulut ke zombie frost/beku di
jalur; warna biru, aura es, burn oranye Pyroxis, frost/beku biru
terbaca. Log render: 42 tembakan kristal dari mulut (CRYO-MUZZLE),
42 hit = 14 frost, 3 beku total, 25 tanpa status (aturan persis
frost 20% / beku 5% Lv7, sampel seed). Head-track err t=2 1,3
derajat, t=5 0,3, t=8 0,4, t=12 0,1, t=14 1,4, t=17 0,1; sesaat
membesar tepat saat target berganti lalu tertutup sebelum kristal
kena. Surface terlihat 1.169, partikel 13 node total amount 169
(pratinjau mentah, bukan perkiraan FPS HP).

Aturan lain tidak berubah: damage Cryoxis +-65% Pyroxis, burn
Pyroxis, stat zombie Map 1 tidak diubah, sistem game v0.12/APK
tidak disentuh. NOT-RUN HP/FPS, integrasi naga kedua, rarity.

## V4 kristal kecil menyebar maks 3 zombie + angka final (2026-12-28)

Video: `~/workspace/your_files/cryoxis-battle-pratinjau-v4.mp4`
18,0 dtk, 1280x720, 30fps, H.264 faststart, 18,2 MB,
SHA-256 `4ce5e99a6b51556927979923d52b64b69d856cc67d29a11d8e5bed5588f871a9`.
Frame bukti t=8,6: `~/workspace/your_files/cryoxis-battle-frame-v4.png`.

Koreksi Vage: kristal tetap KECIL dari mulut, tetapi menyebar
menyerang BEBERAPA zombie, tidak fokus 1 zombie, bukan bongkahan
besar. Balance final Vage: Lv7 maksimal 3 zombie sekaligus.
Penargetan: sampai 3 zombie berbeda terdepan di jalur dalam
jangkauan 13, 6 kristal kecil dibagi bergilir (2 per zombie bila
3 target), kepala menghadap tengah kerumunan 3 target itu
(cryo_aim_point). Log render: 7 serangan, targets=3 pada
t=1/3,4/5,8/8,2/10,6/13 dan targets=2 pada t=15,4/17,8 (zombie
dalam jangkauan tinggal 2); 42 kristal dari mulut, 42 hit =
14 frost, 3 beku total, 25 tanpa status (aturan frost 20% /
beku 5% Lv7, sampel seed). Head-track err terhadap tengah
kerumunan 0-2 derajat. Frame t=4,0/8,6/13,6 diperiksa visual:
jejak kristal berangkat dari mulut menyebar ke zombie di jembatan,
kepala menghadap kerumunan itu, burn oranye Pyroxis dan
frost/beku biru terbaca.

### Tabel stat final Cryoxis (damage total 60% dps Pyroxis)

Pyroxis dps 26/35/47/62/83/109/143/187 + burn 5/7/9/11/13/15/17/19
(total Lv7 206). Cryoxis total = 60% dps Pyroxis (Lv7 112,
±54% dari total Pyroxis+burn), dibagi ke maks target per level
sehingga tidak terlalu kuat. Skala target: Lv0-2: 1 zombie,
Lv3-4: 2, Lv5-7: 3. Frost slow skala 20%->40%, durasi 3 dtk;
pratinjau v4 menerapkan slow 40% durasi 3,0 dtk (turun dari 45%/3,2).

| Lv | dps total | maks zombie | dps/zombie | frost | slow | beku |
|---|---|---|---|---|---|---|
| 0 | 16 | 1 | 16 | 4% | 20% | 0% |
| 1 | 21 | 1 | 21 | 6% | 23% | 0,5% |
| 2 | 28 | 1 | 28 | 8% | 26% | 1% |
| 3 | 37 | 2 | 19 | 11% | 29% | 1,5% |
| 4 | 50 | 2 | 25 | 14% | 31% | 2,5% |
| 5 | 65 | 3 | 22 | 16% | 34% | 3,5% |
| 6 | 86 | 3 | 29 | 18% | 37% | 4% |
| 7 | 112 | 3 | 37 | 20% | 40% | 5% |

Range/HP/armor/crit/biaya mengikuti usulan sebelumnya
(range 10,0->13,0, HP 800->1920, armor 10->31, crit 5->12%,
pasang 100, upgrade 80/120/180/260/380/540/760).

### Waktu bunuh (stat zombie Map 1 tidak diubah)

HP zombie gel.1=64, gel.8=266, gel.15=585.

| Situasi | Pyroxis dps+burn | Cryoxis fokus 1 zombie | Cryoxis menyebar penuh |
|---|---|---|---|
| Gel.1, Lv0 | 64/31=2,1 dtk | 64/16=4,0 dtk | sama (1 target) |
| Gel.8, Lv4 | 266/96=2,8 dtk | 266/50=5,3 dtk | 266/25=10,6 dtk/zombie, 2 zombie sekaligus |
| Gel.15, Lv7 | 585/206=2,8 dtk | 585/112=5,2 dtk | 585/37=15,7 dtk/zombie, 3 zombie sekaligus |

Cryoxis jelas bukan pembunuh utama: nilai jualnya frost slow
40% + beku 5% ke 3 zombie, memperpanjang waktu zombie di
jangkauan Pyroxis. Map easy tidak jadi terlalu gampang.

Sistem game v0.12/APK/stat zombie tidak diubah. NOT-RUN HP/FPS,
integrasi naga kedua, rarity Cryoxis.
