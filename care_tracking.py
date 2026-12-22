from datetime import datetime
from uuid import uuid4

import flet as ft

from components import card, section_header

CARE_TYPES = {
    "feeding": ("رضعة", ft.Icons.RESTAURANT_MENU, "teal"),
    "diaper": ("حفاض", ft.Icons.CHILD_FRIENDLY, "#EF6C00"),
    "sleep": ("نوم", ft.Icons.BEDTIME, "#5E35B1"),
    "growth": ("قياس نمو", ft.Icons.SHOW_CHART, "#00838F"),
}


def build_care_tracking_view(page: ft.Page, baby: dict, on_save=None):
    log = baby.get("care_log")
    if not isinstance(log, list):
        log = []
        baby["care_log"] = log

    details_input = ft.TextField(
        label="تفاصيل اختيارية",
        hint_text="مثال: رضاعة طبيعية، حفاض مبلل، نوم 45 دقيقة، وزن 5.2 كجم",
        multiline=True,
        min_lines=1,
        max_lines=3,
    )
    status = ft.Text("", size=12, color="teal")
    summary = ft.Row(wrap=True, spacing=8, run_spacing=8)
    history = ft.Column(spacing=8)

    def timestamp_for(entry: dict):
        try:
            return datetime.fromisoformat(entry["timestamp"]).astimezone()
        except (KeyError, TypeError, ValueError):
            return None

    def refresh():
        today = datetime.now().astimezone().date()
        daily_counts = {kind: 0 for kind in CARE_TYPES}
        valid_entries = []
        for entry in log:
            if not isinstance(entry, dict) or entry.get("kind") not in CARE_TYPES:
                continue
            timestamp = timestamp_for(entry)
            if timestamp is None:
                continue
            valid_entries.append((entry, timestamp))
            if timestamp.date() == today:
                daily_counts[entry["kind"]] += 1

        summary.controls = [
            card(
                ft.Row(
                    [
                        ft.Icon(icon, color=color),
                        ft.Text(f"{label}: {daily_counts[kind]}", weight="bold", size=12),
                    ],
                    spacing=6,
                ),
                padding=10,
                radius=12,
            )
            for kind, (label, icon, color) in CARE_TYPES.items()
        ]

        history.controls.clear()
        if not valid_entries:
            history.controls.append(
                ft.Text("لا توجد سجلات بعد. أضيفي أول نشاط من الأزرار أعلاه.", color="grey")
            )
            return

        for entry, timestamp in sorted(
            valid_entries, key=lambda item: item[1], reverse=True
        )[:30]:
            label, icon, color = CARE_TYPES[entry["kind"]]

            def delete_entry(e, target=entry):
                if target in log:
                    log.remove(target)
                    if on_save:
                        on_save()
                    status.value = "تم حذف السجل."
                    refresh()
                    page.update()

            history.controls.append(
                card(
                    ft.Row(
                        [
                            ft.Icon(icon, color=color),
                            ft.Column(
                                [
                                    ft.Text(
                                        f"{label} • {timestamp.strftime('%Y-%m-%d %H:%M')}",
                                        weight="bold",
                                        size=12,
                                    ),
                                    ft.Text(
                                        entry.get("details") or "دون تفاصيل إضافية",
                                        size=12,
                                        color="grey",
                                    ),
                                ],
                                expand=True,
                                spacing=3,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color="red",
                                tooltip="حذف السجل",
                                on_click=delete_entry,
                            ),
                        ]
                    ),
                    padding=10,
                    radius=12,
                )
            )

    def add_entry(kind: str):
        details = (details_input.value or "").strip()
        log.append(
            {
                "id": uuid4().hex,
                "kind": kind,
                "timestamp": datetime.now().astimezone().isoformat(timespec="minutes"),
                "details": details,
            }
        )
        details_input.value = ""
        status.value = f"تم تسجيل: {CARE_TYPES[kind][0]}."
        if on_save:
            on_save()
        refresh()
        page.update()

    actions = ft.Row(
        [
            ft.Button(
                content=label,
                icon=icon,
                bgcolor=color,
                color="white",
                on_click=lambda e, k=kind: add_entry(k),
            )
            for kind, (label, icon, color) in CARE_TYPES.items()
        ],
        wrap=True,
        spacing=8,
        run_spacing=8,
    )

    refresh()
    return ft.Column(
        [
            section_header(
                ft.Icons.EVENT_NOTE,
                f"سجل الرعاية اليومي — {baby.get('name', 'الطفل')}",
                "سجلات محلية على هذا الجهاز؛ لا تُرسل إلى خدمات الذكاء الاصطناعي.",
            ),
            ft.Text(
                "أضيفي رضعة أو حفاضًا أو نومًا أو قياسًا فعليًا. لا يحوّل التطبيق "
                "هذه السجلات إلى تشخيص أو تقييم طبي.",
                size=12,
                color="grey",
            ),
            details_input,
            actions,
            status,
            summary,
            section_header(ft.Icons.HISTORY, "آخر الأنشطة"),
            history,
        ],
        spacing=10,
    )
