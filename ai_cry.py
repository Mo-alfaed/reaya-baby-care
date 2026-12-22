import asyncio
import os
import tempfile
import wave

import flet as ft
import numpy as np

try:
    import flet_audio_recorder as far
except Exception:
    far = None


def analyze_wav_locally(file_path: str) -> dict:
    try:
        with wave.open(file_path, "rb") as wf:
            n_channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
            framerate = wf.getframerate()
            n_frames = wf.getnframes()
            raw_data = wf.readframes(n_frames)
    except Exception:
        return {
            "reason": "تعذر قراءة صيغة الصوت المسجل",
            "confidence": 65,
            "advice": "تأكدي من تقريب الهاتف بهدوء لمدة 5 ثوانٍ أثناء البكاء.",
        }

    if sampwidth != 2 or n_frames == 0:
        return {
            "reason": "تعذر قراءة التردد بدقة",
            "confidence": 65,
            "advice": "تأكدي من تقريب الهاتف بهدوء لمدة 5 ثوانٍ أثناء البكاء.",
        }

    samples = np.frombuffer(raw_data, dtype=np.int16)
    if n_channels > 1:
        samples = samples[::n_channels]

    samples_float = samples.astype(np.float32) / 32768.0
    rms = float(np.sqrt(np.mean(samples_float**2)))

    if rms < 0.015:
        return {
            "reason": "الصوت منخفض جداً / هدوء",
            "confidence": 92,
            "advice": "لم يتم التقاط صوت بكاء واضح. قربي الهاتف لمسافة 30 سم وأعيدي المحاولة.",
        }

    fft_spectrum = np.abs(np.fft.rfft(samples_float))
    freqs = np.fft.rfftfreq(len(samples_float), d=1.0 / framerate)
    valid_mask = (freqs >= 250) & (freqs <= 1200)
    dominant_freq = float(freqs[valid_mask][np.argmax(fft_spectrum[valid_mask])])

    if dominant_freq > 580 and rms > 0.08:
        return {
            "reason": "مغص / غازات أو انزعاج حاد",
            "confidence": 85,
            "advice": "التردد مرتفع وحاد؛ دلكي بطنه بحركة دائرية مع عقارب الساعة، ومارسي تمرين الدراجة بساقيه.",
        }
    elif dominant_freq >= 420:
        return {
            "reason": "جوع / حاجة للرضاعة",
            "confidence": 82,
            "advice": "النبرة متوسطة ومنتظمة؛ جربي إرضاعه في وضعية مريحة وراقبي علامات الشبع.",
        }
    else:
        return {
            "reason": "إرهاق / حاجة للنوم",
            "confidence": 79,
            "advice": "النبرة منخفضة ورتيبة؛ خففي الإضاءة والضوضاء وهزيه بلطف ليساعده ذلك على النوم.",
        }


def build_cry_analyzer(page: ft.Page):
    recorder = getattr(page, "_reaya_recorder", None)
    if recorder is None and far is not None:
        try:
            recorder = far.AudioRecorder()
            page.services.append(recorder)
            page._reaya_recorder = recorder
        except Exception as ex:
            print(f"[cry] recorder init error: {ex}")
            recorder = None

    cry_status = ft.Text(
        "اضغطي للاستماع وتحليل صوت البكاء (5 ثوانٍ)",
        size=15,
        weight="bold",
        color="white",
        text_align="center",
    )
    cry_advice = ft.Text(
        "ضعي الهاتف على بُعد 30 سم من الطفل في مكان هادئ",
        size=12,
        color="#E0F2F1",
        text_align="center",
    )
    confidence_chip = ft.Text("", size=12, weight="bold", color="#FFD54F")

    async def run_cry_ai(e):
        if recorder is None:
            cry_status.value = "⚠️ ميزة التسجيل الصوتي متاحة على تطبيق الأندرويد"
            cry_advice.value = "تأكدي من تشغيل التطبيق على هاتف أندرويد ومنح إذن الميكروفون."
            page.update()
            return

        temp_wav = os.path.join(tempfile.gettempdir(), "baby_cry_sample.wav")
        try:
            has_perm = await recorder.has_permission()
            if not has_perm:
                cry_status.value = "⚠️ يرجى السماح بصلاحية الميكروفون أولاً"
                page.update()
                return

            mic_btn.disabled = True
            mic_btn.icon = ft.Icons.GRAPHIC_EQ
            mic_btn.icon_color = "orange"
            cry_status.value = "🎙️ جاري تسجيل صوت الطفل (5 ثوانٍ)..."
            cry_advice.value = "حافظي على هدوء المكان..."
            confidence_chip.value = ""
            page.update()

            await recorder.start_recording(output_path=temp_wav)
            await asyncio.sleep(5)
            await recorder.stop_recording()

            cry_status.value = "⚙️ جاري تحليل الترددات الصوتية محلياً..."
            page.update()
            await asyncio.sleep(0.2)

            if os.path.exists(temp_wav):
                result = analyze_wav_locally(temp_wav)
                cry_status.value = f"النتيجة الإرشادية: {result['reason']}"
                confidence_chip.value = f"درجة الترجيح الصوتي: {result['confidence']}%"
                cry_advice.value = result["advice"]
            else:
                cry_status.value = "⚠️ لم يتم حفظ ملف الصوت، تأكدي من الميكروفون."

        except Exception as ex:
            print(f"[cry] error: {ex}")
            cry_status.value = "⚠️ تعذر التسجيل، تأكدي من منح إذن الميكروفون"
        finally:
            mic_btn.disabled = False
            mic_btn.icon = ft.Icons.MIC
            mic_btn.icon_color = "teal"
            if os.path.exists(temp_wav):
                try:
                    os.remove(temp_wav)
                except Exception:
                    pass
            page.update()

    mic_btn = ft.IconButton(
        icon=ft.Icons.MIC,
        icon_size=38,
        icon_color="teal",
        bgcolor="white",
        on_click=run_cry_ai,
    )

    return ft.Container(
        gradient=ft.LinearGradient(colors=["#00695C", "#26A69A"]),
        padding=18,
        border_radius=20,
        content=ft.Column(
            horizontal_alignment="center",
            spacing=8,
            controls=[
                ft.Row(
                    [
                        ft.Icon(ft.Icons.MIC, color="white"),
                        ft.Text("تشخيص بكاء المولود (محلي)", size=18, weight="bold", color="white"),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                mic_btn,
                cry_status,
                confidence_chip,
                cry_advice,
                ft.Text(
                    "⚠️ تحليل صوتي إرشادي محلي ولا يُعد تشخيصاً طبياً نهائياً.",
                    size=10,
                    color="#E0F2F1",
                    text_align="center",
                ),
            ],
        ),
    )
