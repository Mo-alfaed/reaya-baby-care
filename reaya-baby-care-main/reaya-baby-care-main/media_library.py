import os
from pathlib import Path

import flet as ft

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
                    player.src = p
                    status.value = f"🔊 صوت: {n}"
                    page.update()
                    await player.play()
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