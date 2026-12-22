import asyncio
import flet as ft

from ai_cry import build_cry_analyzer
from components import card, section_header
from local_media import copy_text, local_triage, share_text


def build_ai_and_scanner_view(page: ft.Page, baby_data: dict):
    chat_history = ft.Column(spacing=8, scroll="adaptive", height=260)
    user_input = ft.TextField(
        hint_text="اكتبي الأعراض (مثل: حرارة، مغص، سعال، طفح، إمساك)...",
        expand=True,
        bgcolor="white",
        border_radius=12,
    )
    loading = ft.ProgressRing(width=16, height=16, stroke_width=2, visible=False)
    state_prompt = {"last": ""}

    def add_message(sender: str, text: str, is_user: bool = False):
        chat_history.controls.append(
            ft.Container(
                bgcolor="#E0F2F1" if is_user else "white",
                padding=12,
                border_radius=14,
                border=ft.Border.all(1, "#B2DFDB" if is_user else "#E0E0E0"),
                alignment=ft.Alignment.CENTER_RIGHT if is_user else ft.Alignment.CENTER_LEFT,
                content=ft.Column(
                    [
                        ft.Text(
                            sender,
                            weight="bold",
                            size=11,
                            color="teal" if is_user else "#004D40",
                        ),
                        ft.Text(text, size=13, color="black"),
                    ],
                    spacing=4,
                ),
            )
        )
        page.update()

    add_message(
        "مساعد رعاية المحلي",
        f"أهلاً بكِ يا أم {baby_data.get('name', '')}. أعمل محلياً بالكامل بدون إنترنت ومجاناً. اكتبي سؤالك أو اختاري من المواضيع السريعة بالأسفل.",
    )

    async def ask_local(e, preset_q: str = None):
        question = preset_q or user_input.value.strip()
        if not question:
            return
        if not preset_q:
            user_input.value = ""
        add_message("الأم", question, is_user=True)
        state_prompt["last"] = question
        loading.visible = True
        page.update()
        await asyncio.sleep(0.25)
        reply = local_triage(question, baby_data)
        loading.visible = False
        add_message("مساعد رعاية (محلي)", reply, is_user=False)

    async def share_consultation(e):
        q = user_input.value.strip() or state_prompt["last"]
        if not q:
            page.show_dialog(ft.SnackBar(ft.Text("⚠️ اكتبي سؤالاً أولاً للمشاركة.")))
            page.update()
            return
        summary = (
            f"استشارة رعاية طفل:\nالاسم: {baby_data.get('name', '')} | "
            f"الوزن: {baby_data.get('weight', '')} كجم\nالسؤال: {q}"
        )
        ok = await share_text(page, summary)
        if not ok:
            await copy_text(page, summary)
            page.show_dialog(ft.SnackBar(ft.Text("✅ تم نسخ ملخص الحالة.")))
            page.update()

    quick_topics = ft.Row(
        [
            ft.ActionChip(label=ft.Text("🌡️ حرارة"), on_click=lambda e: page.run_task(ask_local, e, "حرارة")),
            ft.ActionChip(label=ft.Text("👶 مغص وغازات"), on_click=lambda e: page.run_task(ask_local, e, "مغص")),
            ft.ActionChip(label=ft.Text("🍼 رضاعة"), on_click=lambda e: page.run_task(ask_local, e, "رضاعة")),
            ft.ActionChip(label=ft.Text("🤧 سعال وزكام"), on_click=lambda e: page.run_task(ask_local, e, "سعال")),
            ft.ActionChip(label=ft.Text("🧴 طفح جلدي"), on_click=lambda e: page.run_task(ask_local, e, "طفح")),
        ],
        scroll="adaptive",
        spacing=6,
    )

    ai_chat_card = card(
        ft.Column(
            [
                section_header(
                    ft.Icons.MEDICAL_SERVICES,
                    "الطبيب الذكي المحلي (بدون إنترنت)",
                    "إرشادات طبية فورية ومجانية 100%",
                ),
                quick_topics,
                chat_history,
                ft.Row(
                    [
                        loading,
                        user_input,
                        ft.IconButton(
                            icon=ft.Icons.SEND,
                            icon_color="teal",
                            on_click=ask_local,
                            tooltip="إرسال",
                        ),
                        ft.IconButton(
                            icon=ft.Icons.SHARE,
                            icon_color="#00695C",
                            on_click=share_consultation,
                            tooltip="مشاركة الحالة مع الطبيب",
                        ),
                    ]
                ),
            ],
            spacing=8,
        ),
        bgcolor="#F5F9F9",
    )

    scan_result = ft.Text(
        "اضغطي لحساب الطول المثالي والاحتياج اليومي من الحليب بناءً على وزن الطفل.",
        size=13,
        color="grey",
    )

    def calc_growth(e):
        try:
            w = float(baby_data.get("weight", 5.5))
            ideal_w = round(w + 0.3, 1)
            est_length = round(50 + (w * 2.5), 1)
            daily_milk = int(w * 150)
            scan_result.value = (
                f"✅ التقدير المحلي للنمو:\n"
                f"• الطول التقديري: {est_length} سم\n"
                f"• الوزن الحالي: {w} كجم | المستهدف للشهر القادم: {ideal_w} كجم\n"
                f"• الاحتياج اليومي التقديري من الحليب: {daily_milk} مل."
            )
            scan_result.color = "#004D40"
        except Exception:
            scan_result.value = "⚠️ يرجى التأكد من إدخال الوزن كرقم صحيح في بيانات الطفل."
            scan_result.color = "red"
        page.update()

    growth_card = card(
        ft.Column(
            [
                section_header(ft.Icons.MONITOR_WEIGHT, "حاسبة النمو والاحتياج اليومي", color="#00838F"),
                scan_result,
                ft.Button(
                    "حساب النمو والاحتياج",
                    icon=ft.Icons.CALCULATE,
                    bgcolor="#00838F",
                    color="white",
                    on_click=calc_growth,
                ),
            ],
            spacing=8,
        ),
        bgcolor="#E0F7FA",
        border_color="#4DD0E1",
    )

    return ft.Column(
        [
            build_cry_analyzer(page),
            ai_chat_card,
            growth_card,
        ],
        spacing=12,
    )
