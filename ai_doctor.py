import asyncio
from datetime import datetime
from urllib.parse import quote
import flet as ft

from ai_cry import build_cry_analyzer
from components import card, section_header
from local_media import copy_text, local_triage, open_url, share_text

def build_doctor_chat_only(page: ft.Page, baby_data: dict):
    chat_history = ft.Column(spacing=8, scroll="adaptive", height=250)
    user_input = ft.TextField(
        hint_text="اكتبي الأعراض (حرارة، مغص، سعال، رضاعة)...",
        expand=True,
        bgcolor="white",
        border=ft.OutlineInputBorder(border_radius=12),
    )
    loading = ft.ProgressRing(width=16, height=16, stroke_width=2, visible=False)
    chat_log = []

    def add_message(sender: str, text: str, is_user: bool = False):
        chat_log.append(f"{sender}: {text}")
        chat_history.controls.append(
            ft.Container(
                bgcolor="#E0F2F1" if is_user else "white",
                padding=12,
                border_radius=14,
                border=ft.Border.all(1, "#B2DFDB" if is_user else "#E0E0E0"),
                alignment=ft.Alignment.CENTER_RIGHT if is_user else ft.Alignment.CENTER_LEFT,
                content=ft.Column(
                    [
                        ft.Text(sender, weight="bold", size=11, color="teal" if is_user else "#004D40"),
                        ft.Text(text, size=13, color="black"),
                    ],
                    spacing=4,
                ),
            )
        )
        page.update()

    add_message(
        "مساعد رعاية المحلي",
        f"أهلاً بكِ يا أم {baby_data.get('name', '')}. أعمل محلياً بدون إنترنت، ويمكنكِ نقل الدردشة لتطبيق AI خارجي.",
    )

    async def ask_local(e, preset_q: str = None):
        question = preset_q or user_input.value.strip()
        if not question:
            return
        if not preset_q:
            user_input.value = ""
        add_message("الأم", question, is_user=True)
        loading.visible = True
        page.update()
        await asyncio.sleep(0.2)
        reply = local_triage(question, baby_data)
        loading.visible = False
        add_message("مساعد رعاية (محلي)", reply, is_user=False)

    def build_external_prompt():
        current_q = user_input.value.strip()
        history_text = "\n".join(chat_log[-6:]) if len(chat_log) > 1 else ""
        if not current_q and not history_text:
            return None
        prompt = (
            "أنت مساعد طبي ذكي متخصص في رعاية الرضع. أجب بالعربية المبسطة مع خطوات عملية.\n"
            f"بيانات الطفل: الاسم {baby_data.get('name', '')}، الوزن {baby_data.get('weight', '')} كجم.\n"
        )
        if history_text:
            prompt += f"\nسجل المحادثة:\n{history_text}\n"
        if current_q:
            prompt += f"\nسؤال الأم: {current_q}\n"
        return prompt
    def notify(msg: str):
        page.show_dialog(ft.SnackBar(ft.Text(msg)))
        page.update()

    async def send_via_share(e):
        prompt = build_external_prompt()
        if not prompt:
            notify("⚠️ اكتبي سؤالاً أو ابدئي الدردشة أولاً.")
            return
        if await share_text(page, prompt):
            notify("✅ تم فتح قائمة المشاركة لاختيار تطبيق AI.")
        elif await copy_text(page, prompt):
            notify("✅ تم نسخ المحادثة. الصقيها في أي تطبيق AI.")

    async def open_external_ai(e, base_url: str, with_query: bool = True):
        prompt = build_external_prompt()
        if not prompt:
            notify("⚠️ اكتبي سؤالاً أو ابدئي الدردشة أولاً.")
            return
        await copy_text(page, prompt)
        url = f"{base_url}{quote(prompt)}" if with_query else base_url
        if not await open_url(page, url):
            notify("✅ تم نسخ الدردشة؛ افتحي التطبيق والصقيها.")

    def topic_btn(label: str, query: str):
        return ft.Button(label, bgcolor="#E0F2F1", color="#004D40", on_click=lambda e: page.run_task(ask_local, e, query))

    quick_topics = ft.Row(
        [topic_btn("🌡️ حرارة", "حرارة"), topic_btn("👶 مغص", "مغص"), topic_btn("🍼 رضاعة", "رضاعة"), topic_btn("🤧 سعال", "سعال"), topic_btn("🧴 إسهال", "إسهال")],
        scroll="adaptive", spacing=6,
    )

    external_ai_card = card(
        ft.Column([
            section_header(ft.Icons.AUTO_AWESOME, "مواصلة الدردشة مع AI خارجي", "يتم نسخ بيانات الطفل وسجل الدردشة تلقائياً", color="#6A1B9A"),
            ft.Row([
                ft.Button("مشاركة مع AI", icon=ft.Icons.SHARE, bgcolor="#6A1B9A", color="white", on_click=send_via_share),
                ft.Button("ChatGPT", icon=ft.Icons.OPEN_IN_NEW, bgcolor="white", color="#6A1B9A", on_click=lambda e: page.run_task(open_external_ai, e, "https://chatgpt.com", True)),
                ft.Button("Gemini", icon=ft.Icons.OPEN_IN_NEW, bgcolor="white", color="#6A1B9A", on_click=lambda e: page.run_task(open_external_ai, e, "https://google.com", False)),
                ft.Button("Perplexity", icon=ft.Icons.OPEN_IN_NEW, bgcolor="white", color="#6A1B9A", on_click=lambda e: page.run_task(open_external_ai, e, "https://perplexity.ai", True)),
                ft.Button("Copilot", icon=ft.Icons.OPEN_IN_NEW, bgcolor="white", color="#6A1B9A", on_click=lambda e: page.run_task(open_external_ai, e, "https://microsoft.com", True)),
            ], wrap=True, spacing=8),
        ], spacing=8),
        bgcolor="#F3E5F5", border_color="#CE93D8",
    )

    scan_result = ft.Text("اضغطي للحصول على التقييم الطبي للنمو والاحتياج اليومي حسب العمر.", size=13, color="grey")

    def calc_growth(e):
        try:
            w = float(baby_data.get("weight", 5.5))
            b_date = datetime.strptime(baby_data.get("birth_date", "2026-12-01"), "%Y-%m-%d")
            days = max(1, (datetime.now() - b_date).days)
            months = round(days / 30.4375, 1)

            if months <= 6:
                ideal_len = 50.0 + (months * 2.5)
            elif months <= 12:
                ideal_len = 65.0 + ((months - 6) * 1.5)
            else:
                ideal_len = 74.0 + ((months - 12) * 1.0)

            if months <= 5:
                ideal_w = 3.3 + (months * 0.75)
            elif months <= 12:
                ideal_w = 7.05 + ((months - 5) * 0.42)
            else:
                ideal_w = 10.0 + ((months - 12) * 0.22)

            diff = w - ideal_w
            if abs(diff) <= 0.8:
                status_txt = "ممتاز (ضمن المعدل الطبيعي لعمره) ✅"
            elif diff < -0.8:
                status_txt = "أقل من المتوسط؛ يُنصح بزيادة الرضعات واستشارة الطبيب ⚠️"
            else:
                status_txt = "أعلى من المتوسط؛ راقبي نمط الرضاعة مع الطبيب ℹ️"

            daily_milk = int(w * 150) if months < 6 else int(w * 120)
            feeds_count = 8 if months < 3 else (6 if months < 6 else 5)

            scan_result.value = (
                f"📊 التقييم الطبي للنمو (عمر {months} شهر):\n"
                f"• الوزن الحالي: {w} كجم | المثالي لعمره: {round(ideal_w, 1)} كجم\n"
                f"• التقييم: {status_txt}\n"
                f"• الطول المتوقع لعمره: {round(ideal_len, 1)} سم\n"
                f"• الاحتياج اليومي من الحليب: ~{daily_milk} مل ({feeds_count} رضعات)."
            )
            scan_result.color = "#004D40"
        except Exception:
            scan_result.value = "⚠️ تأكدي من صحة الوزن وتاريخ الميلاد (YYYY-MM-DD)."
            scan_result.color = "red"
        page.update()

    return ft.Column([
        card(ft.Column([
            section_header(ft.Icons.MEDICAL_SERVICES, "المساعد الطبي الذكي (محلي)", "إرشاد فوري بدون إنترنت"),
            quick_topics, chat_history,
            ft.Row([loading, user_input, ft.IconButton(icon=ft.Icons.SEND, icon_color="teal", on_click=ask_local)]),
        ], spacing=8), bgcolor="#F5F9F9"),
        external_ai_card,
        card(ft.Column([
            section_header(ft.Icons.MONITOR_WEIGHT, "حاسبة النمو المتطورة (WHO)", color="#00838F"),
            scan_result,
            ft.Button("حساب وتقييم النمو", icon=ft.Icons.CALCULATE, bgcolor="#00838F", color="white", on_click=calc_growth),
        ], spacing=8), bgcolor="#E0F7FA", border_color="#4DD0E1"),
    ], spacing=12)

def build_ai_and_scanner_view(page: ft.Page, baby_data: dict, initial_mode: str = "cry"):
    body = ft.Container()
    btn_cry = ft.Button("🎙️ تشخيص البكاء", icon=ft.Icons.MIC)
    btn_chat = ft.Button("🩺 المساعد الذكي", icon=ft.Icons.MEDICAL_SERVICES)

    def switch_mode(new_mode: str):
        is_cry = new_mode == "cry"
        btn_cry.bgcolor, btn_cry.color = ("#E65100", "white") if is_cry else ("#FFF3E0", "#E65100")
        btn_chat.bgcolor, btn_chat.color = ("#6A1B9A", "white") if not is_cry else ("#F3E5F5", "#6A1B9A")
        body.content = build_cry_analyzer(page) if is_cry else build_doctor_chat_only(page, baby_data)
        page.update()

    btn_cry.on_click = lambda e: switch_mode("cry")
    btn_chat.on_click = lambda e: switch_mode("chat")
    is_cry = initial_mode == "cry"
    btn_cry.bgcolor, btn_cry.color = ("#E65100", "white") if is_cry else ("#FFF3E0", "#E65100")
    btn_chat.bgcolor, btn_chat.color = ("#6A1B9A", "white") if not is_cry else ("#F3E5F5", "#6A1B9A")
    body.content = build_cry_analyzer(page) if is_cry else build_doctor_chat_only(page, baby_data)

    return ft.Column([ft.Row([btn_cry, btn_chat], alignment=ft.MainAxisAlignment.CENTER, spacing=10), body], spacing=12)
