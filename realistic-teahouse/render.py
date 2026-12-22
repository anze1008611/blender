"""渲染一张图：blender -b teahouse.blend -P render.py -- <镜头> <百分比> <采样> <输出.png> [x0 x1 y0 y1]
镜头是 main / close / wide；后四个数是 0..1 的裁切范围（从左下角算），用来放大检查局部。"""
import sys
import time

import bpy

cam, pct, spp, out, *crop = sys.argv[sys.argv.index('--') + 1:]
RES = {'main': (1080, 1920), 'close': (1080, 1350), 'wide': (1920, 1080)}
sc = bpy.context.scene
sc.camera = bpy.data.objects['cam_' + cam]
r = sc.render
r.resolution_x, r.resolution_y = RES[cam]
r.resolution_percentage, r.filepath = int(pct), out
r.image_settings.file_format = 'PNG'
sc.cycles.samples = int(spp)
if crop:
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = map(float, crop)
t = time.time()
bpy.ops.render.render(write_still=True)
print(f'RENDERED {out} {time.time() - t:.0f}s', flush=True)
