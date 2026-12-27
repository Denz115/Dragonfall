"""Render video animasi v1: kamera 3/4 mengelilingi pelan 55 derajat.

  blender -b animation-v1/dragon-head-v2-animation-v1.blend \
      --python animation-v1/render_animation.py
Env: ANIM_FRAMES=1,30,60,90  render frame cek saja (check_XXXX.png)
     ANIM_CLOSEUP=1          close-up kaki depan dekat (4 jari), tanpa FX
Default: 60 frame (tiap 2 frame timeline) ke frames/ untuk ffmpeg
12fps -> interpolasi 24fps, durasi 5 detik loop.
"""
import math
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(bpy.data.filepath))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(os.environ.get("ANIM_SAMPLES", "4"))
scene.cycles.adaptive_threshold = float(os.environ.get("ANIM_THRESHOLD", "0.08"))
scene.cycles.max_bounces = 6
scene.cycles.transparent_max_bounces = 4
scene.cycles.use_denoising = True
scene.cycles.device = "CPU"
scene.render.resolution_x = 960
scene.render.resolution_y = 540
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"

TARGET = Vector((0.0, -0.3, 1.55))
RADIUS = 12.8
CAM_Z = 4.4
START = math.radians(215.0)
SWEEP = math.radians(55.0)
cam = scene.camera
cam.data.lens = 40.0


def place_cam(frame):
    angle = START + (frame - 1) / 119.0 * SWEEP
    cam.location = (TARGET.x + RADIUS * math.cos(angle),
                    TARGET.y + RADIUS * math.sin(angle), CAM_Z)
    cam.rotation_euler = (TARGET - cam.location).to_track_quat("-Z", "Y").to_euler()


if os.environ.get("ANIM_CLOSEUP"):
    # close-up kaki depan dekat + kaki belakang dekat: 4 jari harus terbaca
    fx = bpy.data.collections.get("FX_Aura_Api")
    if fx:
        fx.hide_render = True
    for name, target, loc in [
            ("closeup-kaki-depan.png", Vector((-1.85, -0.78, 0.12)),
             Vector((-3.6, -2.6, 1.15))),
            ("closeup-kaki-belakang.png", Vector((0.45, -0.76, 0.12)),
             Vector((-1.15, -2.75, 1.15))),
            ("closeup-kaki-depan-samping.png", Vector((-1.85, -0.78, 0.12)),
             Vector((-1.95, -3.4, 0.75)))]:
        scene.frame_set(30)
        cam.location = loc
        cam.data.lens = 50.0
        cam.rotation_euler = (target - loc).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(HERE, name)
        bpy.ops.render.render(write_still=True)
        print("ANIMRENDER", name, flush=True)
elif os.environ.get("ANIM_FRAMES"):
    for frame in [int(f) for f in os.environ["ANIM_FRAMES"].split(",")]:
        scene.frame_set(frame)
        place_cam(frame)
        scene.render.filepath = os.path.join(HERE, f"check_{frame:04d}.png")
        bpy.ops.render.render(write_still=True)
        print("ANIMRENDER check", frame, flush=True)
else:
    out = os.path.join(HERE, "frames")
    os.makedirs(out, exist_ok=True)
    for frame in range(1, 121, 2):
        path = os.path.join(out, f"frame_{frame:04d}.png")
        if os.path.exists(path):
            print("ANIMRENDER lewati", frame, flush=True)
            continue
        scene.frame_set(frame)
        place_cam(frame)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("ANIMRENDER frame", frame, flush=True)
print("ANIMRENDER SELESAI")
