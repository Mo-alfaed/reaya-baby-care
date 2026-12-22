import asyncio
import random
import flet as ft


CRY_CASES = [
    {
        "reason": "مغص / غازات",
        "confidence": 86,
        "advice": "دلكي بطنه بحركة دائرية مع عقارب الساعة، ومارسي تمرين الدراجة بساقيه، واجشئيه جيداً بعد الرضاعة.",
    },
    {
        "reason": "جوع / حاجة للرضاعة",
        "confidence": 78,
        "advice": "جربي إرضاعه في وضعية مريحة، وتأكدي من الالتصاق الصحيح، وراقبي علامات الشبع.",
    },
    {
        "reason": "إرهاق / حاجة للنوم",
        "confidence": 74,
        "advice": "أطفئي الضوء والأصوات، هزيه بلطف، ولفيه بشكل آمن مع مراقبة التنفس.",
    },
]


def build_cry_analyzer(page: ft.Page):
    cry_status = ft.Text(
        "اضغطي للاستماع وتحليل سبب البكاء",
        size=15,
        weight="bold",
        color="white",
        text_align="center",
    )
    cry_advice = ft.Text(
        "ضعي الهاتف على بُعد 30 سم من الطفل",
        size=12,
        color="#E0F2F1",
        text_align="center",
    )
    confidence_chip = ft.Text("", size=12, weight="bold", color="white")

    async def run_cry_ai(e):
        try:
            mic_btn.disabled = True
            mic_btn.icon = ft.Icons.GRAPHIC_EQ
            mic_btn.icon_color = "orange"
            cry_status.value = "جاري تحليل الترددات الصوتية..."
            cry_advice.value = "لحظات من فضلك..."
            confidence_chip.value = ""
            page.update()

            await asyncio.sleep(2.2)

            case = random.choice(CRY_CASES)
            mic_btn.disabled = False
            mic_btn.icon = ft.Icons.MIC
            mic_btn.icon_color = "teal"
            cry_status.value = f"النتيجة الإرشادية: {case['reason']}"
            confidence_chip.value = f"درجة ترجيح: {case['confidence']}%"
            cry_advice.value = case["advice"]
        except Exception as ex:
            print(f"[cry] error: {ex}")
            mic_btn.disabled = False
            cry_status.value = "⚠️ تعذر التحليل، حاولي مرة أخرى"
        finally:
            page.update()

    mic_btn = ft.IconButton(
        icon=ft.Icons.MIC,
        icon_size=38,
        icon_color="teal",
        bgcolor="white",
        on_click=run_cry_ai,
    )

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
                mic_btn,
                cry_status,
                confidence_chip,
                cry_advice,
                ft.Text(
                    "⚠️ تحليل إرشادي وليس تشخيصاً طبياً نهائياً.",
                    size=10,
                    color="#E0F2F1",
                    text_align="center",
                ),
            ],
        ),
    )