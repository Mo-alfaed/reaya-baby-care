import asyncio
import os
from datetime import datetime
from typing import Awaitable, Callable

import flet as ft
import flet_audio_recorder as far

from local_media import get_import_dir

RECORDING_SECONDS = 30


def build_cry_analyzer(
    page: ft.Page,
    analyze_recording: Callable[[str], Awaitable[str]],
):
    recorder = getattr(page, "_reaya_cry_recorder", None)
    if recorder is None:
        recorder = far.AudioRecorder()
        page.services.append(recorder)
        page._reaya_cry_recorder = recorder

    state = {"recording": False, "path": None, "cancelled": False}
    status = ft.Text(
        "سجّلي بكاء الطفل لمدة 30 ثانية للحصول على تحليل إرشادي.",
        size=14,
        weight="bold",
        color="white",
        text_align="center",
    )
    countdown = ft.Text("", size=13, color="#E0F2F1", text_align="center")
    progress = ft.ProgressBar(value=0, color="white", bgcolor="#33FFFFFF")
    result = ft.Text(
        "قرّبي الهاتف من الطفل بمسافة آمنة وهادئة.",
        size=12,
        color="#E0F2F1",
        text_align="center",
    )
    consent = ft.Checkbox(
        label="أوافق على إرسال التسجيل إلى OpenAI لتحليله.",
        value=False,
        label_style=ft.TextStyle(color="white", size=11),
    )
    analyze_btn = ft.Button(
        "تحليل التسجيل بالذكاء الاصطناعي",
        icon=ft.Icons.AUTO_AWESOME,
        visible=False,
        bgcolor="white",
        color="#00695C",
    )
    new_recording_btn = ft.Button(
        "تسجيل جديد",
        icon=ft.Icons.MIC,
        visible=False,
        bgcolor="white",
        color="#00695C",
    )
    cancel_btn = ft.TextButton(
        "إلغاء التسجيل",
        visible=False,
        style=ft.ButtonStyle(color="white"),
    )

    async def cancel_recording(e):
        if not state["recording"]:
            return
        state["cancelled"] = True
        try:
            await recorder.cancel_recording()
        except Exception as ex:
            print(f"[cry] cancel recording error: {ex}")
            status.value = "⚠️ تعذر إلغاء التسجيل."
            state["cancelled"] = False
            page.update()
            return
        state["recording"] = False
        state["path"] = None
        mic_btn.disabled = False
        cancel_btn.visible = False
        countdown.value = ""
        progress.value = 0
        if "إلغاء" not in status.value:
            status.value = "تم إلغاء التسجيل. يمكنك البدء من جديد."
        page.update()

    async def start_recording(e):
        if state["recording"]:
            return
        state["cancelled"] = False
        state["path"] = None
        result.value = "ضعي الهاتف على بُعد نحو 30 سم، في مكان هادئ."
        consent.value = False
        analyze_btn.visible = False
        new_recording_btn.visible = False
        mic_btn.disabled = True
        status.value = "جارٍ طلب إذن الميكروفون..."
        countdown.value = ""
        progress.value = 0
        page.update()

        try:
            if not await recorder.has_permission():
                status.value = "لم يُمنح إذن الميكروفون. تحققي من إعدادات التطبيق."
                return

            recording_dir = get_import_dir("recordings")
            output_path = os.path.join(
                recording_dir,
                f"cry_{datetime.now().strftime('%Y%m%d_%H%M%S')}.wav",
            )
            started = await recorder.start_recording(
                output_path=output_path,
                configuration=far.AudioRecorderConfiguration(
                    encoder=far.AudioEncoder.WAV,
                    channels=1,
                    sample_rate=16000,
                ),
            )
            if not started:
                status.value = "تعذر بدء التسجيل. حاولي مرة أخرى."
                return

            state["recording"] = True
            cancel_btn.visible = True
            status.value = "جارٍ تسجيل صوت الطفل..."
            for remaining in range(RECORDING_SECONDS, 0, -1):
                if state["cancelled"]:
                    return
                countdown.value = f"الوقت المتبقي: {remaining} ثانية"
                progress.value = (RECORDING_SECONDS - remaining) / RECORDING_SECONDS
                page.update()
                await asyncio.sleep(1)

            if state["cancelled"]:
                return
            saved_path = await recorder.stop_recording()
            state["recording"] = False
            state["path"] = saved_path or output_path
            if not os.path.isfile(state["path"]):
                state["path"] = None
                status.value = "اكتمل التسجيل، لكن تعذر العثور على الملف الصوتي."
                result.value = "تحققي من مساحة التخزين وأذونات التطبيق ثم حاولي مجدداً."
                return

            status.value = "اكتمل تسجيل 30 ثانية."
            countdown.value = "يمكنكِ طلب التحليل بعد الموافقة."
            progress.value = 1
            result.value = (
                "التحليل إرشادي فقط ولا يحدد سبب البكاء بدقة طبية. "
                "سيُرسل الملف الصوتي إلى OpenAI فقط بعد موافقتك واختيار التحليل."
            )
            analyze_btn.visible = True
            new_recording_btn.visible = True
        except Exception as ex:
            print(f"[cry] recording error: {ex}")
            state["recording"] = False
            status.value = "⚠️ تعذر التسجيل. تحققي من إذن الميكروفون ثم حاولي مجدداً."
        finally:
            if not state["recording"]:
                mic_btn.disabled = False
                cancel_btn.visible = False
                page.update()

    async def analyze_saved_recording(e):
        if not state["path"]:
            status.value = "لا يوجد تسجيل جاهز للتحليل."
        elif not consent.value:
            status.value = "وافقي على إرسال التسجيل إلى OpenAI قبل التحليل."
        else:
            analyze_btn.disabled = True
            new_recording_btn.disabled = True
            status.value = "جارٍ تحليل التسجيل..."
            page.update()
            try:
                result.value = await analyze_recording(state["path"])
                status.value = "النتيجة الإرشادية للتسجيل:"
            except Exception as ex:
                print(f"[cry] AI analysis error: {ex}")
                status.value = f"⚠️ تعذر تحليل التسجيل: {ex}"
            finally:
                analyze_btn.disabled = False
                new_recording_btn.disabled = False
        page.update()

    def reset_recording(e):
        state["path"] = None
        consent.value = False
        status.value = "سجّلي بكاء الطفل لمدة 30 ثانية للحصول على تحليل إرشادي."
        countdown.value = ""
        progress.value = 0
        result.value = "قرّبي الهاتف من الطفل بمسافة آمنة وهادئة."
        analyze_btn.visible = False
        new_recording_btn.visible = False
        page.update()

    mic_btn = ft.Button(
        "بدء تسجيل 30 ثانية",
        icon=ft.Icons.MIC,
        bgcolor="white",
        color="#00695C",
        on_click=start_recording,
    )
    cancel_btn.on_click = cancel_recording
    analyze_btn.on_click = analyze_saved_recording
    new_recording_btn.on_click = reset_recording

    return ft.Container(
        gradient=ft.LinearGradient(colors=["#00796B", "#26A69A"]),
        padding=18,
        border_radius=18,
        content=ft.Column(
            horizontal_alignment="center",
            spacing=8,
            controls=[
                ft.Row(
                    [
                        ft.Icon(ft.Icons.MIC, color="white"),
                        ft.Text("تشخيص بكاء المولود", size=19, weight="bold", color="white"),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                status,
                mic_btn,
                cancel_btn,
                countdown,
                progress,
                result,
                consent,
                analyze_btn,
                new_recording_btn,
                ft.Text(
                    "⚠️ التحليل إرشادي وليس تشخيصاً طبياً. عند صعوبة التنفس أو الخمول أو "
                    "تغيّر اللون، اطلبي رعاية طبية عاجلة.",
                    size=10,
                    color="#E0F2F1",
                    text_align="center",
                ),
            ],
        ),
    )
