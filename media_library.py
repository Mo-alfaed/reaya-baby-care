import os
from pathlib import Path

import flet as ft
import flet_audio as fta

from components import card, section_header
from local_media import (
    AUDIO_EXTS,
    IMAGE_EXTS,
    VIDEO_EXTS,
    copy_from_picker,
    get_audio_player,
    get_import_dir,
    open_url,
    scan_files,
)
from ruqyah_audio import build_ruqyah_section


def build_media_library(page: ft.Page):
    player = get_audio_player(page, "media")
    status = ft.Text("المصادر تعمل من الذاكرة المحلية", size=12, color="grey")
    dynamic_col = ft.Column(spacing=8)
    playback = {
        "path": None,
        "name": "",
        "duration": 0,
        "position": 0,
        "playing": False,
        "completed": False,
        "seeking": False,
    }

    def format_time(milliseconds: int) -> str:
        seconds = max(0, milliseconds // 1000)
        return f"{seconds // 60:02}:{seconds % 60:02}"

    track_name = ft.Text("اختاري ملفاً صوتياً للتشغيل", size=12, color="grey")
    current_time = ft.Text("00:00", size=11, color="grey")
    total_time = ft.Text("00:00", size=11, color="grey")
    play_pause_btn = ft.IconButton(
        icon=ft.Icons.PLAY_CIRCLE_FILL,
        icon_color="teal",
        tooltip="تشغيل",
    )
    seek_slider = ft.Slider(
        min=0,
        max=1,
        value=0,
        on_change=lambda e: on_seek_preview(e),
        on_change_end=lambda e: page.run_task(seek_to, e.control.value),
    )

    def update_playback_ui():
        seek_slider.max = max(1, playback["duration"])
        if not playback["seeking"]:
            seek_slider.value = min(
                playback["position"], seek_slider.max
            )
        current_time.value = format_time(playback["position"])
        total_time.value = format_time(playback["duration"])
        play_pause_btn.icon = (
            ft.Icons.PAUSE_CIRCLE_FILLED
            if playback["playing"]
            else ft.Icons.PLAY_CIRCLE_FILL
        )
        play_pause_btn.tooltip = "إيقاف مؤقت" if playback["playing"] else "استئناف"

    def on_seek_preview(e):
        playback["seeking"] = True
        current_time.value = format_time(int(e.control.value))
        page.update()

    async def seek_to(position):
        try:
            target = max(0, min(int(position), playback["duration"]))
            await player.seek(target)
            playback["position"] = target
            playback["completed"] = False
        except Exception as ex:
            print(f"[media] seek error: {ex}")
            status.value = "⚠️ تعذر تغيير موضع التشغيل"
        finally:
            playback["seeking"] = False
            update_playback_ui()
            page.update()

    async def toggle_playback(e=None):
        try:
            if not playback["path"]:
                status.value = "اختاري ملفاً صوتياً أولاً."
            elif playback["playing"]:
                await player.pause()
                playback["playing"] = False
                status.value = f"⏸️ متوقف مؤقتاً: {playback['name']}"
            else:
                if playback["completed"]:
                    player.src = playback["path"]
                    await player.play()
                    playback["completed"] = False
                else:
                    await player.resume()
                playback["playing"] = True
                status.value = f"▶️ جارٍ التشغيل: {playback['name']}"
        except Exception as ex:
            print(f"[media] playback control error: {ex}")
            status.value = "⚠️ تعذر التحكم بالتشغيل"
        update_playback_ui()
        page.update()

    async def skip_by(milliseconds):
        if playback["duration"] <= 0:
            return
        await seek_to(playback["position"] + milliseconds)

    play_pause_btn.on_click = toggle_playback

    def on_position_change(e):
        playback["position"] = e.position
        if not playback["seeking"]:
            update_playback_ui()
            page.update()

    def on_duration_change(e):
        playback["duration"] = e.duration.in_milliseconds
        update_playback_ui()
        page.update()

    def on_state_change(e):
        playback["playing"] = e.state == fta.AudioState.PLAYING
        if e.state == fta.AudioState.COMPLETED:
            playback["position"] = 0
            playback["completed"] = True
            status.value = f"انتهى التشغيل: {playback['name']}"
        update_playback_ui()
        page.update()

    player.on_position_change = on_position_change
    player.on_duration_change = on_duration_change
    player.on_state_change = on_state_change

    playback_card = card(
        ft.Column(
            [
                track_name,
                ft.Row(
                    [current_time, seek_slider, total_time],
                    spacing=6,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
                ft.Row(
                    [
                        ft.IconButton(
                            icon=ft.Icons.REPLAY_10,
                            tooltip="تأخير 10 ثوانٍ",
                            on_click=lambda e: page.run_task(skip_by, -10_000),
                        ),
                        play_pause_btn,
                        ft.IconButton(
                            icon=ft.Icons.FORWARD_10,
                            tooltip="تقديم 10 ثوانٍ",
                            on_click=lambda e: page.run_task(skip_by, 10_000),
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
            ],
            spacing=4,
        ),
        bgcolor="white",
        padding=10,
        radius=12,
    )

    def add_empty(text: str):
        dynamic_col.controls.append(
            card(ft.Text(text, size=12, color="grey"), bgcolor="white", padding=10, radius=10)
        )

    def refresh_all():
        dynamic_col.controls.clear()

        # الصوتيات
        dynamic_col.controls.append(
            section_header(ft.Icons.AUDIOTRACK, "الصوتيات المحلية", color="teal")
        )
        audios = scan_files(AUDIO_EXTS)
        if not audios:
            add_empty("لا توجد ملفات صوتية محلية.")
        for name, path in audios:
            async def play_audio(e, p=path, n=name):
                try:
                    if playback["path"] == p:
                        if playback["playing"]:
                            await player.pause()
                            playback["playing"] = False
                        elif playback["completed"]:
                            player.src = p
                            await player.play()
                            playback["completed"] = False
                            playback["playing"] = True
                        else:
                            await player.resume()
                            playback["playing"] = True
                    else:
                        playback.update(
                            {
                                "path": p,
                                "name": n,
                                "duration": 0,
                                "position": 0,
                                "playing": True,
                                "completed": False,
                                "seeking": False,
                            }
                        )
                        player.src = p
                        await player.play()
                    track_name.value = n
                    status.value = f"🔊 صوت: {n}"
                    update_playback_ui()
                    page.update()
                except Exception as ex:
                    print(f"[media] audio error: {ex}")
                    status.value = f"⚠️ تعذر تشغيل {n}"
                    page.update()

            dynamic_col.controls.append(
                card(
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.AUDIOTRACK, color="teal"),
                            ft.Text(name, size=13, expand=True, weight="bold"),
                            ft.IconButton(
                                icon=ft.Icons.PLAY_CIRCLE_FILL,
                                icon_color="teal",
                                on_click=play_audio,
                            ),
                        ]
                    ),
                    bgcolor="white",
                    padding=8,
                    radius=10,
                )
            )

        # الفيديوهات
        dynamic_col.controls.append(
            section_header(ft.Icons.VIDEO_LIBRARY, "الفيديوهات المحلية", color="red")
        )
        videos = scan_files(VIDEO_EXTS)
        if not videos:
            add_empty("لا توجد ملفات فيديو محلية.")
        for name, path in videos:
            async def open_video(e, p=path, n=name):
                try:
                    uri = Path(p).as_uri()
                    ok = await open_url(page, uri)
                    if not ok:
                        status.value = f"📁 مسار الفيديو: {p}"
                        page.update()
                except Exception as ex:
                    print(f"[media] video error: {ex}")
                    status.value = f"📁 مسار الفيديو: {p}"
                    page.update()

            dynamic_col.controls.append(
                card(
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.PLAY_CIRCLE_FILL, color="red", size=26),
                            ft.Text(name, size=13, expand=True, weight="bold"),
                            ft.Button(
                                "تشغيل",
                                icon=ft.Icons.OPEN_IN_NEW,
                                bgcolor="teal",
                                color="white",
                                on_click=open_video,
                            ),
                        ]
                    ),
                    bgcolor="white",
                    padding=10,
                    radius=10,
                )
            )

        # الصور
        dynamic_col.controls.append(
            section_header(ft.Icons.IMAGE, "الصور المحلية", color="purple")
        )
        images = scan_files(IMAGE_EXTS)
        if not images:
            add_empty("لا توجد صور محلية.")
        for name, path in images:
            dynamic_col.controls.append(
                card(
                    ft.Row(
                        [
                            ft.Container(
                                width=72,
                                height=72,
                                border_radius=8,
                                content=ft.Image(src=path, width=72, height=72),
                            ),
                            ft.Text(name, size=12, expand=True),
                        ]
                    ),
                    bgcolor="white",
                    padding=8,
                    radius=10,
                )
            )

    async def import_media(e):
        copied, err = await copy_from_picker(
            page,
            AUDIO_EXTS + VIDEO_EXTS + IMAGE_EXTS,
            get_import_dir("media"),
        )
        if err:
            status.value = f"⚠️ {err}"
        elif copied:
            status.value = f"✅ تم استيراد {copied} ملف إلى الذاكرة المحلية"
        refresh_all()
        page.update()

    refresh_all()

    return card(
        ft.Column(
            [
                section_header(
                    ft.Icons.SCHOOL,
                    "مكتبة الوسائط المحلية",
                    "بدون إنترنت — من ذاكرة الهاتف",
                ),
                status,
                playback_card,
                ft.Row(
                    [
                        ft.Button(
                            "إضافة ملفات من ذاكرة الهاتف",
                            icon=ft.Icons.FOLDER_OPEN,
                            on_click=import_media,
                            bgcolor="teal",
                            color="white",
                        ),
                        ft.Button(
                            "تحديث القائمة",
                            icon=ft.Icons.REFRESH,
                            on_click=lambda e: (refresh_all(), page.update()),
                            bgcolor="#E0F2F1",
                            color="teal",
                        ),
                    ],
                    wrap=True,
                    spacing=8,
                ),
                dynamic_col,
            ],
            spacing=8,
        ),
        bgcolor="#F5F5F5",
    )


def build_library_tab(page: ft.Page):
    content = ft.Container()

    def show_ruqyah(e):
        content.content = build_ruqyah_section(page)
        page.update()

    def show_media(e):
        content.content = build_media_library(page)
        page.update()

    content.content = build_ruqyah_section(page)

    return ft.Column(
        [
            section_header(
                ft.Icons.LIBRARY_MUSIC,
                "المكتبة",
                "الرقية والأذكار + الوسائط المحلية",
            ),
            ft.Row(
                [
                    ft.Button(
                        "الرقية والأذكار",
                        icon=ft.Icons.SHIELD,
                        on_click=show_ruqyah,
                        bgcolor="teal",
                        color="white",
                    ),
                    ft.Button(
                        "مكتبة الوسائط",
                        icon=ft.Icons.VIDEO_LIBRARY,
                        on_click=show_media,
                        bgcolor="#E0F2F1",
                        color="teal",
                    ),
                ],
                wrap=True,
                spacing=8,
            ),
            content,
        ],
        spacing=10,
    )