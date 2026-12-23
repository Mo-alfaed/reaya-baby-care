import os
import shutil
from pathlib import Path
import flet as ft

from components import card, section_header
from local_media import (
    AUDIO_EXTS, IMAGE_EXTS, VIDEO_EXTS,
    copy_from_picker, get_audio_player, get_import_dir, open_url, scan_files,
)

def fmt_ms(ms: int) -> str:
    sec = max(0, int(ms or 0) // 1000)
    return f"{sec // 60:02d}:{sec % 60:02d}"

def build_audio_player_bar(page: ft.Page, player):
    track_title = ft.Text("لم يتم اختيار مقطع صوتي", size=13, weight="bold", color="#004D40")
    time_label = ft.Text("00:00 / 00:00", size=11, color="grey")
    state = {"duration": 0, "seeking": False, "paused": False}
    slider = ft.Slider(min=0, max=100, value=0, active_color="teal", expand=True)

    async def on_seek_end(e):
        state["seeking"] = False
        if state["duration"] > 0:
            try:
                await player.seek(int(slider.value))
            except Exception:
                pass

    slider.on_change_start = lambda e: state.update({"seeking": True})
    slider.on_change_end = on_seek_end

    def on_duration(e):
        try:
            dur = int(e.data or 0)
            if dur > 0:
                state["duration"] = dur
                slider.max = dur
                time_label.value = f"{fmt_ms(int(slider.value))} / {fmt_ms(dur)}"
                page.update()
        except Exception:
            pass

    def on_position(e):
        if state["seeking"]:
            return
        try:
            pos = int(e.data or 0)
            if state["duration"] > 0 and pos <= state["duration"]:
                slider.value = pos
            time_label.value = f"{fmt_ms(pos)} / {fmt_ms(state['duration'])}"
            page.update()
        except Exception:
            pass

    player.on_duration_change = on_duration
    player.on_position_change = on_position

    async def pause_resume(e):
        try:
            if state["paused"]:
                await player.resume()
                state["paused"] = False
                pause_btn.icon = ft.Icons.PAUSE_CIRCLE_FILLED
            else:
                await player.pause()
                state["paused"] = True
                pause_btn.icon = ft.Icons.PLAY_CIRCLE_FILLED
            page.update()
        except Exception:
            pass

    async def stop_audio(e):
        try:
            await player.release()
            state["paused"] = False
            slider.value = 0
            time_label.value = f"00:00 / {fmt_ms(state['duration'])}"
            pause_btn.icon = ft.Icons.PAUSE_CIRCLE_FILLED
            page.update()
        except Exception:
            pass

    pause_btn = ft.IconButton(icon=ft.Icons.PAUSE_CIRCLE_FILLED, icon_color="teal", icon_size=32, on_click=pause_resume)
    stop_btn = ft.IconButton(icon=ft.Icons.STOP_CIRCLE, icon_color="red", icon_size=30, on_click=stop_audio)

    box = card(
        ft.Column([
            ft.Row([ft.Icon(ft.Icons.GRAPHIC_EQ, color="teal"), track_title], spacing=6),
            ft.Row([slider, time_label], spacing=6),
            ft.Row([pause_btn, stop_btn], alignment=ft.MainAxisAlignment.CENTER, spacing=12),
        ], spacing=4),
        bgcolor="#E0F2F1", border_color="#80CBC4", padding=12,
    )
    return box, track_title, state, pause_btn
def build_category_section(page: ft.Page, category: str):
    player = get_audio_player(page, "media")
    status = ft.Text("يعمل من الذاكرة المحلية بدون إنترنت", size=12, color="grey")
    list_col = ft.Column(spacing=8)
    player_bar, track_title, p_state, pause_btn = build_audio_player_bar(page, player)
    player_bar.visible = (category == "audio")

    def export_to_downloads(src_path: str, filename: str):
        try:
            out_dir = "/storage/emulated/0/Download/ReayaExport" if os.name != "nt" else os.path.join(os.path.expanduser("~"), "Downloads", "ReayaExport")
            os.makedirs(out_dir, exist_ok=True)
            dest = os.path.join(out_dir, filename)
            shutil.copy2(src_path, dest)
            status.value = f"✅ تم التصدير إلى: {dest}"
        except Exception as ex:
            status.value = f"⚠️ تعذر التصدير: {ex}"
        page.update()

    def confirm_delete_file(file_path: str, filename: str):
        async def do_delete(e):
            try:
                if category == "audio":
                    await player.release()
                if os.path.exists(file_path):
                    os.remove(file_path)
                status.value = f"🗑️ تم حذف الملف: {filename}"
            except Exception as ex:
                status.value = f"⚠️ تعذر الحذف: {ex}"
            page.pop_dialog()
            refresh()
            page.update()

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("تأكيد الحذف", weight="bold", color="red"),
            content=ft.Text(f"هل تريدين حذف '{filename}' نهائياً؟"),
            actions=[
                ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                ft.Button("حذف", bgcolor="red", color="white", on_click=do_delete),
            ],
        ))

    def refresh():
        list_col.controls.clear()
        if category == "audio":
            items = scan_files(AUDIO_EXTS)
            if not items:
                list_col.controls.append(card(ft.Text("لا توجد ملفات صوتية. اضغطي 'إضافة ملفات' بالأسفل.", size=12, color="grey"), padding=12))
            for name, path in items:
                async def play_item(e, p=path, n=name):
                    try:
                        player.src = p
                        track_title.value = f"🔊 {n}"
                        p_state["paused"] = False
                        pause_btn.icon = ft.Icons.PAUSE_CIRCLE_FILLED
                        page.update()
                        await player.play()
                    except Exception as ex:
                        status.value = f"⚠️ تعذر التشغيل: {ex}"
                        page.update()

                list_col.controls.append(card(ft.Row([
                    ft.Icon(ft.Icons.AUDIOTRACK, color="teal"),
                    ft.Text(name, size=13, expand=True, weight="bold"),
                    ft.IconButton(icon=ft.Icons.PLAY_CIRCLE_FILL, icon_color="teal", icon_size=28, on_click=play_item, tooltip="تشغيل"),
                    ft.IconButton(icon=ft.Icons.DOWNLOAD, icon_color="#00695C", icon_size=22, on_click=lambda e, p=path, n=name: export_to_downloads(p, n), tooltip="تصدير"),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red", icon_size=22, on_click=lambda e, p=path, n=name: confirm_delete_file(p, n), tooltip="حذف"),
                ], spacing=2), padding=10, radius=12))

        elif category == "video":
            items = scan_files(VIDEO_EXTS)
            if not items:
                list_col.controls.append(card(ft.Text("لا توجد فيديوهات محلية. اضغطي 'إضافة ملفات' بالأسفل.", size=12, color="grey"), padding=12))
            for name, path in items:
                async def open_vid(e, p=path):
                    if not await open_url(page, Path(p).as_uri()):
                        status.value = f"📁 مسار الفيديو: {p}"
                        page.update()

                list_col.controls.append(card(ft.Row([
                    ft.Icon(ft.Icons.VIDEO_FILE, color="#C62828", size=26),
                    ft.Text(name, size=13, expand=True, weight="bold"),
                    ft.Button("تشغيل", icon=ft.Icons.PLAY_ARROW, bgcolor="#C62828", color="white", on_click=open_vid),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red", icon_size=22, on_click=lambda e, p=path, n=name: confirm_delete_file(p, n), tooltip="حذف"),
                ], spacing=4), padding=10, radius=12))

        elif category == "image":
            items = scan_files(IMAGE_EXTS)
            if not items:
                list_col.controls.append(card(ft.Text("لا توجد صور محلية. اضغطي 'إضافة ملفات' بالأسفل.", size=12, color="grey"), padding=12))
            for name, path in items:
                list_col.controls.append(card(ft.Column([
                    ft.Image(src=path, height=180, border_radius=12),
                    ft.Row([
                        ft.Text(name, size=12, weight="bold", color="#37474F", expand=True),
                        ft.IconButton(icon=ft.Icons.DOWNLOAD, icon_color="#6A1B9A", on_click=lambda e, p=path, n=name: export_to_downloads(p, n), tooltip="تصدير"),
                        ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red", on_click=lambda e, p=path, n=name: confirm_delete_file(p, n), tooltip="حذف"),
                    ]),
                ], spacing=6), padding=10, radius=14))

    async def import_files(e):
        exts = AUDIO_EXTS if category == "audio" else (VIDEO_EXTS if category == "video" else IMAGE_EXTS)
        copied, err = await copy_from_picker(page, exts, get_import_dir("media"))
        status.value = f"⚠️ {err}" if err else (f"✅ تم استيراد {copied} ملف" if copied else status.value)
        refresh()
        page.update()

    titles = {"audio": (ft.Icons.AUDIOTRACK, "مكتبة الصوتيات", "teal"), "video": (ft.Icons.VIDEO_LIBRARY, "مكتبة الفيديوهات", "#C62828"), "image": (ft.Icons.PHOTO_LIBRARY, "مكتبة الصور", "#6A1B9A")}
    ic, ttl, clr = titles[category]
    refresh()

    return ft.Column([
        section_header(ic, ttl, color=clr), status, player_bar,
        ft.Row([ft.Button("إضافة ملفات", icon=ft.Icons.ADD_CIRCLE_OUTLINE, bgcolor=clr, color="white", on_click=import_files), ft.Button("تحديث", icon=ft.Icons.REFRESH, bgcolor="#E0F2F1", color="#004D40", on_click=lambda e: (refresh(), page.update()))], spacing=8),
        list_col,
    ], spacing=10)

def build_library_tab(page: ft.Page):
    content = ft.Container()
    buttons = {}

    def select_cat(cat: str):
        for k, btn in buttons.items():
            active = (k == cat)
            btn.bgcolor = "teal" if active else "#E0F2F1"
            btn.color = "white" if active else "#004D40"
        content.content = build_category_section(page, cat)
        page.update()

    for k, label in [("audio", "🎵 الصوتيات"), ("video", "🎬 الفيديوهات"), ("image", "🖼️ الصور")]:
        buttons[k] = ft.Button(label, on_click=lambda e, c=k: select_cat(c))

    select_cat("audio")
    return ft.Column([section_header(ft.Icons.LIBRARY_MUSIC, "المكتبة الشاملة", "كل قسم في مكتبة مستقلة مع إمكانية التصدير والحذف"), ft.Row(list(buttons.values()), scroll="adaptive", spacing=8), content], spacing=10)
