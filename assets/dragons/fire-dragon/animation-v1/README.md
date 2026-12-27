# Animasi v1 — Pyroxis berdiri di tempat, buntut/kaki/kepala bergerak

Permintaan Vage: "sekarang buatkan bergerak buntut, kaki dan kepala, oh ya
untuk kaki mempunyai 4 jari seperti naga aslinya", dikoreksi: "Bukan
melangkah bergantian gerakan kaki nya, tapi seperti berdiri di tempat tapi
sambil bergerak kaki nya". Jadi ini idle hidup di tempat, BUKAN siklus jalan.

## Kaki 4 jari
- Sebelumnya tiap kaki hanya 3 cakar tanpa jari. Cakar lama (12 objek)
  dihapus, tiap kaki dibuatkan tepat 4 jari x 2 ruas bercakar ivory,
  menyatu ke telapak, simetris kiri-kanan.
- Bukti: `closeup-kaki-depan.png`, `closeup-kaki-belakang.png`,
  `closeup-kaki-depan-samping.png` (render tanpa FX, frame 30) dan
  hitungan objek Toe0-3 di keempat kaki pada log build.

## Rig + animasi (timeline 1-120 @24fps, loop 5 detik)
- Armature `DragonRig` 38 tulang: spine, neck, head, tail1-5,
  wing_near/far, tiap kaki upper/lower/foot + 4 tulang jari.
- Bobot vertex dari proyeksi ke rantai sendi, blend halus antar tulang;
  180 objek mesh ter-rig (naga + shell aura + emitter partikel + ribbon).
- Buntut: melambai bergelombang pangkal->ujung, fase tertinggal per ruas,
  amplitudo membesar ke ujung + angkat halus.
- Kaki di tempat: angkat-turun telapak kecil bergantian halus, menekan
  tumpuan, lutut/persendian ikut, jari menekuk-mengais berurutan.
  Badan geser tumpuan berat (sway + roll kecil + bob), tidak maju/mundur.
- Kepala: menoleh + mengangguk/mengendus halus, leher mengikuti.
  Sayap napas/idle sangat halus.
- Aura mengikuti: shell/emitter/ribbon armature modifier yang sama
  (emitter sebelum particle system, 420 bara + 110 kristal tetap),
  glow/flow/lampu api parent ke tulang. Ekor tetap solid.
- Verifikasi numerik frame 1/15/30/45/60/75/90/105/120: kepala bergeser
  menoleh (bbox y -0,96..-0,32 -> -1,46..-0,50), ujung buntut berayun
  (y -3,19..-2,43 -> -2,58..-1,83), telapak naik-turun kecil di tempat,
  tembus lantai maks 0,026 satuan.

## Video
- `dragon-head-v2-animation-v1.mp4` — 960x540, 24fps, 4,875 detik,
  845 KB, H.264 faststart. Kamera 3/4 mengelilingi pelan 55 derajat,
  naga utuh, kaki 4 jari dan gerakan di tempat terlihat.
- 60 frame render Cycles (tiap 2 frame, 3 sampel adaptif threshold 0,1
  + denoise) pada 12fps diinterpolasi gerak ffmpeg ke 24fps.
- Frame cek: `check_0001/0030/0060/0090.png`, `video-check-*.png`.

## File
- `build_animation_v1.py` — dari `../dragon-head-v2-fire-aura.blend`:
  `blender -b ../dragon-head-v2-fire-aura.blend --python build_animation_v1.py`
  (jalankan dari folder head-v2, path script animation-v1/...)
- `render_animation.py` — frame video / ANIM_FRAMES cek / ANIM_CLOSEUP kaki.
- `dragon-head-v2-animation-v1.blend` — naga + aura + rig + animasi.
- `dragon-head-v2-animation-v1.glb` — naga + rig + animasi saja (tanpa FX),
  dibaca balik Blender: 151 objek, armature 38 tulang, 1 action
  frame 1-121, 48 objek jari/cakar. Animasi tulang terbawa GLB.

## Batas jujur
- Idle di tempat saja: belum animasi jalan/serang/skill/mati, belum
  diuji di engine/HP; GLB belum tentu langsung mulus di game (banyak
  objek mesh terpisah, material prosedural tidak terbawa penuh).
- Aura/partikel/kabut/glow hanya Blender, tidak ikut GLB; di game
  dibuat ulang partikel/shader engine.
- Jari masih ruas cone sederhana, cakar panjang; tembus lantai sangat
  kecil (maks 0,026) pada sebagian frame.
- Versi lama tidak dihapus, tidak upload GitHub dari pekerjaan ini,
  game tidak diubah.
