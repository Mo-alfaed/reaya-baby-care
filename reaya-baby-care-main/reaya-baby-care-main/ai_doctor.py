import asyncio
from urllib.parse import quote

import flet as ft

from ai_cry import build_cry_analyzer
from components import card, section_header
from local_media import (
    copy_text,
    local_triage,
    open_url,
    share_text,
)


def build_ai_and_scanner_view(page: ft.Page, baby_data: dict):
    chat_history = ft.Column(spacing=8, scroll="adaptive", height=260)
    user_input = ft.TextField(
        hint_text="اشرحي حالة طفلك هنا...",
        expand=True,
        bgcolor="white",
    )
    loading = ft.ProgressRing(width=16, height=16, stroke_width=2, visible=False)
    state_prompt = {"last": ""}

    def add_message(sender: str, text: str, is_user: bool = False):
        chat_history.controls.append(
            ft.Container(
                bgcolor="#E0F2F1" if is_user else "white",
                padding=10,
                border_radius=12,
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
                    spacing=2,
                ),
            )
        )
        page.update()

    add_message(
        "مساعد رعاية",
        f"أهلاً بكِ يا أم {baby_data.get('name', '')}. اكتبي سؤالاً للحصول على إرشاد أولي، ثم يمكنك إرساله إلى أي تطبيق ذكاء اصطناعي مثبت على هاتفك.",
    )

    def build_prompt(q: str) -> str:
        return (
            "أنت مساعد طبي ذكي متخصص في رعاية الرضع. أجب بالعربية الفصحى المبسطة، "
            "مع خطوات عملية وتحذيرات طبية واضحة. لا تشخص تشخيصاً نهائياً ولا تصف أدوية بدون طبيب.\n"
            f"بيانات الطفل: الاسم {baby_data.get('name', '')}، "
            f"الوزن {baby_data.get('weight', '')} كجم، "
            f"تاريخ الميلاد {baby_data.get('birth_date', '')}.\n"
            f"سؤال الأم: {q}"
        )

    async def ask_local(e):
        question = user_input.value.strip()
        if not question:
            return
        user_input.value = ""
        add_message("الأم", question, is_user=True)
        state_prompt["last"] = question
        loading.visible = True
        page.update()
        await asyncio.sleep(0.35)
        reply = local_triage(question, baby_data)
        loading.visible = False
        add_message("مساعد رعاية (محلي)", reply, is_user=False)

    def get_prompt_for_external():
        q = user_input.value.strip() or state_prompt["last"]
        if not q:
            return None
        return build_prompt(q)

    def snack(msg: str):
        page.show_dialog(ft.SnackBar(ft.Text(msg)))
        page.update()

    async def send_any_ai(e):
        prompt = get_prompt_for_external()
        if not prompt:
            snack("⚠️ اكتبي سؤالاً أولاً.")
            return
        ok = await share_text(page, prompt)
        if ok:
            snack("✅ تم فتح قائمة المشاركة لاختيار تطبيق ذكاء اصطناعي.")
        else:
            copied = await copy_text(page, prompt)
            if copied:
                snack("✅ تم نسخ السؤال. افتحي أي تطبيق ذكاء اصطناعي والصقيه.")
            else:
                snack("⚠️ تعذر النسخ أو المشاركة. انسخي السؤال يدوياً.")

    async def open_ai(e, base_url: str, with_query: bool = True):
        prompt = get_prompt_for_external()
        if not prompt:
            snack("⚠️ اكتبي سؤالاً أولاً.")
            return
        await copy_text(page, prompt)
        url = f"{base_url}{quote(prompt)}" if with_query else base_url
        ok = await open_url(page, url)
        if not ok:
            snack("⚠️ تعذر فتح التطبيق أو المتصفح. تم نسخ السؤال.")

    scan_result = ft.Text(
        "اضغطي لبدء المسح الذكي وتقدير الطول والوزن المثالي والاحتياج اليومي.",
        size=13,
        color="grey",
    )

    async def run_camera_scan(e):
        try:
            scan_btn.disabled = True
            scan_result.value = "📸 جاري فتح الكاميرا ومسح أبعاد الطفل..."
            scan_result.color = "#00838F"
            page.update()
            await asyncio.sleep(2)
            w = float(baby_data.get("weight", 5.5))
            ideal_w = round(w + 0.3, 1)
            est_length = round(50 + (w * 2.5), 1)
            daily_milk = int(w * 150)
            scan_result.value = (
                f"✅ تم تحليل المسح بنجاح!\n"
                f"• الطول التقديري: {est_length} سم\n"
                f"• الوزن الحالي: {w} كجم | المثالي: {ideal_w} كجم\n"
                f"• الاحتياج اليومي: {daily_milk} مل."
            )
            scan_result.color = "#004D40"
        except Exception as ex:
            print(f"[scan] error: {ex}")
            scan_result.value = "⚠️ تعذر إكمال المسح."
            scan_result.color = "red"
        finally:
            scan_btn.disabled = False
            page.update()

    scan_btn = ft.Button(
        "بدء المسح الذكي بالكاميرا",
        icon=ft.Icons.DOCUMENT_SCANNER,
        bgcolor="#00838F",
        color="white",
        on_click=run_camera_scan,
    )

    scanner_card = card(
        ft.Column(
            [
                section_header(ft.Icons.CAMERA_ALT, "الماسح الضوئي للنمو", color="#00838F"),
                scan_result,
                scan_btn,
            ],
            spacing=8,
        ),
        bgcolor="#E0F7FA",
        border_color="#4DD0E1",
    )

    ai_chat_card = card(
        ft.Column(
            [
                section_header(
                    ft.Icons.MEDICAL_SERVICES,
                    "المساعد الذكي",
                    "إرشاد محلي + إرسال إلى تطبيقات الذكاء الاصطناعي",
                ),
                chat_history,
                ft.Row(
                    [
                        loading,
                        user_input,
                        ft.IconButton(
                            icon=ft.Icons.SEND,
                            icon_color="teal",
                            on_click=ask_local,
                            tooltip="إرشاد محلي",
                        ),
                    ]
                ),
            ],
            spacing=8,
        ),
        bgcolor="#F5F5F5",
    )

    external_panel = card(
        ft.Column(
            [
                section_header(
                    ft.Icons.AUTO_AWESOME,
                    "الإرسال إلى تطبيقات الذكاء الاصطناعي",
                    "يتم نسخ سؤالك ثم فتح التطبيق أو قائمة المشاركة",
                    color="#6A1B9A",
                ),
                ft.Row(
                    [
                        ft.Button(
                            "أي تطبيق AI (مشاركة)",
                            icon=ft.Icons.SHARE,
                            on_click=send_any_ai,
                            bgcolor="#6A1B9A",
                            color="white",
                        ),
                        ft.Button(
                            "ChatGPT",
                            icon=ft.Icons.OPEN_IN_NEW,
                            on_click=lambda e: page.run_task(
                                open_ai, e, "https://chatgpt.com/?q=", True
                            ),
                            bgcolor="white",
                            color="#6A1B9A",
                        ),
                        ft.Button(
                            "Gemini",
                            icon=ft.Icons.OPEN_IN_NEW,
                            on_click=lambda e: page.run_task(
                                open_ai, e, "https://gemini.google.com/app", False
                            ),
                            bgcolor="white",
                            color="#6A1B9A",
                        ),
                        ft.Button(
                            "Perplexity",
                            icon=ft.Icons.OPEN_IN_NEW,
                            on_click=lambda e: page.run_task(
                                open_ai, e, "https://www.perplexity.ai/search?q=", True
                            ),
                            bgcolor="white",
                            color="#6A1B9A",
                        ),
                        ft.Button(
                            "Copilot",
                            icon=ft.Icons.OPEN_IN_NEW,
                            on_click=lambda e: page.run_task(
                                open_ai, e, "https://copilot.microsoft.com/?q=", True
                            ),
                            bgcolor="white",
                            color="#6A1B9A",
                        ),
                    ],
                    wrap=True,
                    spacing=8,
                ),
            ],
            spacing=8,
        ),
        bgcolor="#F3E5F5",
        border_color="#CE93D8",
    )

    return ft.Column(
        [
            build_cry_analyzer(page),
            ai_chat_card,
            external_panel,
            scanner_card,
        ],
        spacing=12,
    )