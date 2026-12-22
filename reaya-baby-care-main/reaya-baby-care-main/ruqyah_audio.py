import flet as ft

from components import card, section_header
from local_media import (
    AUDIO_EXTS,
    copy_from_picker,
    get_audio_player,
    get_import_dir,
    get_media_dirs,
    scan_files,
)


def build_ruqyah_section(page: ft.Page):
    player = get_audio_player(page, "ruqyah")
    status = ft.Text("جاهز للتشغيل من الذاكرة المحلية", size=12, color="#1B5E20")
    files_col = ft.Column(spacing=6)

    def refresh_list():
        files_col.controls.clear()
        files = scan_files(AUDIO_EXTS)
        if not files:
            sample_dirs = "\n".join(get_media_dirs()[:3])
            files_col.controls.append(
                card(
                    ft.Text(
                        "لا توجد ملفات صوتية محلية بعد.\n"
                        "ضعي ملفات MP3 في مجلد assets/audio أو Download/ReayaAudio، "
                        "أو اضغطي زر (إضافة من ذاكرة الهاتف).\n\n"
                        f"مجلدات البحث:\n{sample_dirs}",
                        size=12,
                        color="grey",
                    ),
                    bgcolor="white",
                    padding=10,
                    radius=10,
                )
            )
            return

        for name, path in files:
            async def play_file(e, p=path, n=name):
                try:
                    player.src = p
                    status.value = f"🔊 يعمل الآن: {n}"
                    status.color = "#1B5E20"
                    page.update()
                    await player.play()
                except Exception as ex:
                    print(f"[ruqyah] play error: {ex}")
                    status.value = f"⚠️ تعذر تشغيل: {n}"
                    page.update()

            files_col.controls.append(
                card(
                    ft.Row(
                        [
                            ft.Icon(ft.Icons.AUDIOTRACK, color="#2E7D32"),
                            ft.Text(name, size=13, expand=True, weight="bold"),
                            ft.IconButton(
                                icon=ft.Icons.PLAY_CIRCLE_FILL,
                                icon_color="#2E7D32",
                                tooltip="تشغيل",
                                on_click=play_file,
                            ),
                        ]
                    ),
                    bgcolor="white",
                    padding=8,
                    radius=10,
                )
            )

    async def import_audio(e):
        copied, err = await copy_from_picker(page, AUDIO_EXTS, get_import_dir("audio"))
        if err:
            status.value = f"⚠️ {err}"
        elif copied:
            status.value = f"✅ تم استيراد {copied} ملف صوتي"
        refresh_list()
        page.update()

    async def pause_audio(e):
        try:
            await player.pause()
            status.value = "⏸️ إيقاف مؤقت"
            page.update()
        except Exception as ex:
            print(f"[ruqyah] pause error: {ex}")

    async def stop_audio(e):
        try:
            await player.stop()
            status.value = "⏹️ تم الإيقاف"
            page.update()
        except Exception as ex:
            print(f"[ruqyah] stop error: {ex}")

    refresh_list()

    return card(
        ft.Column(
            [
                section_header(
                    ft.Icons.SHIELD,
                    "حصن الطفل والرقية الشرعية",
                    "تشغيل من الذاكرة المحلية + إضافة ملفات من الهاتف",
                    color="#2E7D32",
                ),
                status,
                ft.Row(
                    [
                        ft.Button(
                            "إضافة من ذاكرة الهاتف",
                            icon=ft.Icons.FOLDER_OPEN,
                            on_click=import_audio,
                            bgcolor="#2E7D32",
                            color="white",
                        ),
                        ft.Button(
                            "تحديث القائمة",
                            icon=ft.Icons.REFRESH,
                            on_click=lambda e: (refresh_list(), page.update()),
                            bgcolor="white",
                            color="#2E7D32",
                        ),
                        ft.IconButton(
                            icon=ft.Icons.PAUSE_CIRCLE,
                            icon_color="#2E7D32",
                            on_click=pause_audio,
                            tooltip="إيقاف مؤقت",
                        ),
                        ft.IconButton(
                            icon=ft.Icons.STOP_CIRCLE,
                            icon_color="#2E7D32",
                            on_click=stop_audio,
                            tooltip="إيقاف",
                        ),
                    ],
                    wrap=True,
                    spacing=8,
                ),
                files_col,
            ],
            spacing=8,
        ),
        bgcolor="#E8F5E9",
        border_color="#81C784",
    )