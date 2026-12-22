import asyncio
import base64
from pathlib import Path
from urllib.parse import quote

import flet as ft
import httpx

from ai_cry import build_cry_analyzer
from components import card, section_header
from local_media import (
    copy_text,
    local_triage,
    open_url,
    share_text,
)


def build_ai_and_scanner_view(
    page: ft.Page,
    baby_data: dict,
    on_growth_click=None,
):
    ai_session = getattr(page, "_reaya_ai_session", None)
    if ai_session is None:
        ai_session = {"api_key": ""}
        page._reaya_ai_session = ai_session

    chat_history = ft.Column(spacing=8, scroll="adaptive", height=260)
    user_input = ft.TextField(
        hint_text="اشرحي حالة طفلك هنا...",
        expand=True,
        bgcolor="white",
    )
    api_key_input = ft.TextField(
        label="مفتاح OpenAI API",
        hint_text="يُستخدم لهذه الجلسة فقط",
        password=True,
        can_reveal_password=True,
        expand=True,
    )
    loading = ft.ProgressRing(width=16, height=16, stroke_width=2, visible=False)
    state_prompt = {"last": ""}
    system_message = (
        "أنت مساعد إرشادي لرعاية الرضع. أجب بالعربية المبسطة وبخطوات عملية. "
        "لا تدّعِ تشخيصاً نهائياً ولا تصف أدوية أو جرعات. اذكر علامات الخطر التي "
        "تستدعي رعاية عاجلة، ووضّح متى يلزم التواصل مع طبيب الأطفال. "
        f"بيانات الطفل التي قدمتها الأم: الاسم {baby_data.get('name', '')}، "
        f"الوزن {baby_data.get('weight', '')} كجم، "
        f"تاريخ الميلاد {baby_data.get('birth_date', '')}."
    )
    api_history = [{"role": "system", "content": system_message}]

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

    def save_api_key(e=None):
        key = (api_key_input.value or "").strip()
        if not key:
            snack("أدخلي مفتاح OpenAI API أولاً.")
            return
        ai_session["api_key"] = key
        api_key_input.value = ""
        snack("✅ تم تفعيل المفتاح في الذاكرة لهذه الجلسة فقط.")

    def clear_api_key(e=None):
        ai_session["api_key"] = ""
        api_key_input.value = ""
        snack("تم مسح مفتاح OpenAI من ذاكرة الجلسة.")

    async def openai_request(payload: dict) -> str:
        api_key = ai_session["api_key"]
        if not api_key:
            raise RuntimeError("أدخلي مفتاح OpenAI في قسم إعداد الدردشة المباشرة أولاً.")
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json=payload,
            )
        try:
            data = response.json()
        except ValueError as ex:
            raise RuntimeError("تعذر قراءة استجابة خدمة OpenAI.") from ex
        if response.is_error:
            api_error = data.get("error") or {}
            detail = api_error.get("message") if isinstance(api_error, dict) else None
            raise RuntimeError(
                f"رفضت خدمة OpenAI الطلب (HTTP {response.status_code})"
                + (f": {detail}" if detail else ".")
            )
        try:
            return data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, AttributeError) as ex:
            raise RuntimeError("لم تُرجع خدمة OpenAI إجابة نصية صالحة.") from ex

    async def send_openai_message(e):
        question = user_input.value.strip()
        if not question:
            snack("اكتبي سؤالاً أولاً.")
            return
        if not ai_session["api_key"]:
            snack("أدخلي مفتاح OpenAI API في إعداد الدردشة المباشرة.")
            return

        user_input.value = ""
        add_message("الأم", question, is_user=True)
        state_prompt["last"] = question
        direct_send_btn.disabled = True
        loading.visible = True
        page.update()
        try:
            reply = await openai_request(
                {
                    "model": "gpt-4o-mini",
                    "messages": (
                        api_history[:1]
                        + api_history[1:][-10:]
                        + [{"role": "user", "content": question}]
                    ),
                }
            )
            api_history.extend(
                [
                    {"role": "user", "content": question},
                    {"role": "assistant", "content": reply},
                ]
            )
            add_message("مساعد رعاية عبر OpenAI", reply, is_user=False)
        except (httpx.HTTPError, RuntimeError) as ex:
            print(f"[ai] OpenAI chat error: {ex}")
            add_message("تعذر الاتصال", str(ex), is_user=False)
        finally:
            direct_send_btn.disabled = False
            loading.visible = False
            page.update()

    async def analyze_cry_recording(path: str) -> str:
        if not ai_session["api_key"]:
            raise RuntimeError("أدخلي مفتاح OpenAI API في إعداد الدردشة المباشرة أولاً.")
        try:
            audio_data = await asyncio.to_thread(Path(path).read_bytes)
        except OSError as ex:
            raise RuntimeError("تعذر قراءة ملف التسجيل من الجهاز.") from ex

        encoded_audio = base64.b64encode(audio_data).decode("ascii")
        return await openai_request(
            {
                "model": "gpt-4o-audio-preview",
                "modalities": ["text"],
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "استمع إلى تسجيل بكاء رضيع مدته 30 ثانية. قدّم ملاحظات "
                            "إرشادية حذرة بالعربية عن خصائص الصوت، واذكر احتمالات عامة "
                            "مثل الجوع أو الانزعاج فقط عند وجود مؤشرات مسموعة واضحة. "
                            "لا تدّعِ دقة أو تشخيصاً طبياً، ولا تستنتج حالة صحية من "
                            "الصوت وحده. اذكر أن السبب قد لا يمكن تحديده من التسجيل، "
                            "وأضف علامات الخطر التي تستوجب تقييماً طبياً عاجلاً."
                        ),
                    },
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "input_audio",
                                "input_audio": {
                                    "data": encoded_audio,
                                    "format": "wav",
                                },
                            },
                        ],
                    },
                ],
            }
        )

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

    growth_card = card(
        ft.Column(
            [
                section_header(
                    ft.Icons.SHOW_CHART,
                    "قياسات النمو",
                    "لا يتوفر مسح كاميرا أو تقدير طبي آلي في التطبيق.",
                    color="#00838F",
                ),
                ft.Text(
                    "سجّلي الوزن أو الطول الذي قيس فعليًا في سجل الرعاية اليومي. "
                    "يُفسّر الطبيب القياسات حسب العمر ومسار النمو؛ لا تكفي قراءة واحدة "
                    "لتقييم صحة الطفل.",
                    size=12,
                    color="#37474F",
                ),
                ft.Button(
                    "الانتقال إلى سجل الرعاية",
                    icon=ft.Icons.EVENT_NOTE,
                    bgcolor="#00838F",
                    color="white",
                    on_click=on_growth_click,
                    disabled=on_growth_click is None,
                ),
            ],
            spacing=8,
        ),
        bgcolor="#E0F7FA",
        border_color="#4DD0E1",
    )

    api_key_panel = card(
        ft.Column(
            [
                section_header(
                    ft.Icons.LOCK_OUTLINE,
                    "إعداد الدردشة المباشرة",
                    "المفتاح يبقى في ذاكرة التطبيق لهذه الجلسة ولا يُحفظ في الملفات",
                    color="#6A1B9A",
                ),
                ft.Text(
                    "تُرسل الأسئلة وبيانات الطفل التي يتضمنها السياق، وكذلك تسجيل البكاء "
                    "بعد الموافقة، إلى OpenAI. قد تُطبق رسوم على حسابك.",
                    size=11,
                    color="#5E35B1",
                ),
                ft.Row(
                    [
                        api_key_input,
                        ft.Button(
                            "تفعيل",
                            icon=ft.Icons.LOCK,
                            on_click=save_api_key,
                            bgcolor="#6A1B9A",
                            color="white",
                        ),
                        ft.IconButton(
                            icon=ft.Icons.DELETE_OUTLINE,
                            tooltip="مسح المفتاح",
                            on_click=clear_api_key,
                        ),
                    ],
                    wrap=True,
                ),
            ],
            spacing=8,
        ),
        bgcolor="#F3E5F5",
        border_color="#CE93D8",
    )

    direct_send_btn = ft.IconButton(
        icon=ft.Icons.AUTO_AWESOME,
        icon_color="white",
        bgcolor="#6A1B9A",
        tooltip="إرسال إلى الدردشة المباشرة مع OpenAI",
        on_click=send_openai_message,
    )
    user_input.on_submit = send_openai_message

    ai_chat_card = card(
        ft.Column(
            [
                section_header(
                    ft.Icons.MEDICAL_SERVICES,
                    "المساعد الذكي",
                    "دردشة مباشرة مع OpenAI أو إرشاد محلي",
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
                            tooltip="إرشاد محلي دون اتصال",
                        ),
                        direct_send_btn,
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
            build_cry_analyzer(page, analyze_cry_recording),
            api_key_panel,
            ai_chat_card,
            external_panel,
            growth_card,
        ],
        spacing=12,
    )