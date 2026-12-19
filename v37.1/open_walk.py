"""打开 Yungu_Walk.blend 时切换为场景光照的 EEVEE RENDERED 视口（只改当前会话，不保存）。"""
import bpy
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.type = 'RENDERED'
print('V37.1 Walk: viewport set to EEVEE RENDERED; press Shift+` to walk.')

