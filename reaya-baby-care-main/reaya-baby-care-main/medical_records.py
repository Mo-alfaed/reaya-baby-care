import flet as ft

VACCINES_LIST = [
    {"id": "v1", "age": "عند الولادة", "name": "الدرن (BCG) + الكبد ب", "notes": "يُعطى خلال أول 24 ساعة."},
    {"id": "v2", "age": "عمر شهرين", "name": "الخماسي + شلل الأطفال + الروتا", "notes": "استخدمي كمادات باردة عند ارتفاع الحرارة."},
    {"id": "v3", "age": "عمر 4 أشهر", "name": "الجرعة الثانية", "notes": "أرضعي الطفل لتهدئته بعد الوخز."},
    {"id": "v4", "age": "عمر 6 أشهر", "name": "الجرعة الثالثة + فيتامين (أ)", "notes": "بداية إدخال الطعام الصلب."},
    {"id": "v5", "age": "عمر 9 أشهر", "name": "الحصبة المنفردة", "notes": "مهم لتعزيز المناعة."},
    {"id": "v6", "age": "عمر 12 شهراً", "name": "الثلاثي الفيروسي + الجديري", "notes": "إتمام تطعيمات السنة الأولى."},
]

MOTHER_NUTRITION = (
    "🥗 الدليل الطبي لتغذية الأم المرضع:\n\n"
    "• السوائل: 10-12 كوباً من الماء يومياً.\n"
    "• البروتين والحديد: البيض، اللحوم، العدس، والسبانخ.\n"
    "• أوميجا 3: الأسماك مرتين أسبوعياً.\n"
    "• مدرات الحليب: الشوفان، الحلبة، التمر.\n"
    "• تجنبي الإفراط في الكافيين."
)


def build_vaccines_view(page: ft.Page, completed_vaccines: dict, on_save=None):
    controls = []
    for vac in VACCINES_LIST:
        is_done = completed_vaccines.get(vac["id"], False)
        badge = ft.Container(
            bgcolor="#E0F2F1" if is_done else "#FFF3E0",
            padding=ft.Padding(10, 4, 10, 4),
            border_radius=12,
            content=ft.Text(
                "✅ تم التطعيم" if is_done else "⏳ قادم",
                color="teal" if is_done else "#E65100",
                weight="bold",
                size=11,
            ),
        )

        card_container = ft.Container(
            bgcolor="white",
            padding=14,
            border_radius=16,
            border=ft.Border.all(1.5, "#80CBC4" if is_done else "#FFE0B2"),
            shadow=ft.BoxShadow(blur_radius=8, color="#0A000000", offset=ft.Offset(0, 3)),
        )

        def toggle(e, v_id=vac["id"], b=badge, c=card_container):
            val = e.control.value
            completed_vaccines[v_id] = val
            b.bgcolor = "#E0F2F1" if val else "#FFF3E0"
            b.content.value = "✅ تم التطعيم" if val else "⏳ قادم"
            b.content.color = "teal" if val else "#E65100"
            c.border = ft.Border.all(1.5, "#80CBC4" if val else "#FFE0B2")
            if on_save:
                on_save()
            page.update()

        card_container.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.Checkbox(
                            value=is_done,
                            on_change=toggle,
                            active_color="teal",
                        ),
                        ft.Column(
                            [
                                ft.Text(vac["age"], weight="bold", color="teal", size=14),
                                ft.Text(vac["name"], weight="bold", color="#263238", size=13),
                            ],
                            expand=True,
                            spacing=2,
                        ),
                        badge,
                    ]
                ),
                ft.Divider(height=1, color="#F5F5F5"),
                ft.Text(f"💡 {vac['notes']}", size=12, color="grey"),
            ],
            spacing=8,
        )
        controls.append(card_container)
    return ft.Column(controls, spacing=10)
