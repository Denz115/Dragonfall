# Voltanis v2 — Naga Petir Dragonfall (MODEL SAJA, aset game)

Versi bersih untuk aset game atas koreksi Vage: "Model nya aja, nanti
ganmo yang kasih efek vfx visual partikel elemen nya".

## Yang dibuang dari v1
- Awan badai dan kabut badai (objek + material + animasinya).
- Kilat latar jauh.
- Arc listrik antar duri/tanduk/sayap/bola petir.
- Partikel percikan/kristal melayang.
- Aura fresnel (shell AuraBadan/AuraKepala + materialnya).
- Glow compositor (Glare) dan bloom Eevee; render latar gelap netral.
- Animasi efek (kedip arc, denyut emission, denyut bola petir).

**VFX partikel elemen akan ditambah Ganmo di game** — model ini sengaja
tanpa efek visual sama sekali.

## Yang dipertahankan (tidak diubah dari v1)
- Geometri naga timur serpentine melayang melingkar S: badan tebal ungu
  tua, kepala angular sangar, tanduk petir zigzag emas, surai listrik,
  kumis panjang, duri punggung, sayap bilah kristal petir (geometri),
  ekor berujung bola petir + cincin emas (geometri).
- Material dasar: sisik dengan retakan energi kuning sebagai
  warna/emission ringan bawaan material, pelat perut, kristal, emas,
  kuku, mata kuning.
- Rig armature 29 tulang, 200 mesh ter-skin, weights procedural.
- 4 kaki x tepat 4 jari berkuku (16 objek Jari + 16 objek Kuku).
- Animasi tubuh loop 120 frame @24fps: undulasi kepala->ekor, kepala
  menoleh, rahang membuka, kaki mendayung diagonal, sayap mengepak,
  kumis bergoyang. Keyframe frame 120 = pose frame 1.

## File
- `voltanis_v2.py` — script pembangun (Blender 4.0.2 headless;
  mode: quick / stills / save / video / orbit / all / finish / loopfix)
- `voltanis_v2.blend` (~5,4 MB), `voltanis_v2.glb` (~2,2 MB)
- `verify_glb_v2.py` — verifikasi GLB + blend dibuka ulang
- `render-v2/` — perspektif, depan, samping, belakang, closeup-kepala,
  closeup-kaki, anim-frame001/030/060/090/120,
  preview-animasi.mp4 (5 dtk), preview-orbit.mp4 (360°, 5 dtk)
- v1 (`voltanis.py/.blend/.glb`, `render/`) tidak ditimpa.

## Verifikasi (dibuka ulang di Blender)
- GLB: 203 objek, 201 mesh, armature `RigVoltanis` 29 tulang,
  200 mesh ter-skin, 16 Jari + 16 Kuku.
- GLB dan blend: **nol objek** `AwanBadai*`/`KabutBadai*`/`KilatLatar*`/
  `Arc*`/`Partikel*`/`AuraBadan`/`AuraKepala`.
- Material tersisa hanya 7 material naga: EmasPetir, KristalPetir,
  KukuEmas, MataKuning, PelatPerutEmas, SisikPetir, TulangGelap.
- Action GLB `RigVoltanisAction_RigVoltanis`: 290 fcurve, 29 tulang,
  frame 1-120.

## Kekurangan jujur / tidak terbawa GLB
- Shader node procedural (retakan energi voronoi) tidak terbawa persis
  ke GLB; di GLB material jadi PBR standar (warna/emission dasar).
  Retakan kuning tetap terlihat sebagai emission, tapi pola halusnya
  bisa berbeda dari render Blender.
- Tanpa bloom/glow, tampilan render v2 memang lebih datar dari v1 —
  itu disengaja; VFX dan glow urusan Ganmo di game.
- Preview video 12fps (step 2), kurang mulus dibanding 24fps asli.
