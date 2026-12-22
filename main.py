import math
import os
from datetime import datetime

import flet as ft

from components import card, quick_action, section_header
from daily_tips import get_daily_tip
from local_media import get_media_dirs, open_url
from care_tracking import build_care_tracking_view
from medical_records import MOTHER_NUTRITION, VACCINES_LIST, build_vaccines_view
from media_library import build_library_tab
from ai_doctor import build_ai_and_scanner_view
from storage import get_data_file_path, load_babies, save_babies

APP_VERSION = "3.2.0"


def calculate_age_str(birth_str: str) -> str:
    try:
        b_date = datetime.strptime(birth_str, "%Y-%m-%d")
        days = max(0, (datetime.now() - b_date).days)
        months = days // 30
        rem_days = days % 30
        return f"{months} شهر و {rem_days} يوم" if months > 0 else f"{days} يوم"
    except Exception:
        return "تاريخ غير محدد"


def main(page: ft.Page):
    page.title = "رعاية - مساعد الأم وطبيب الأطفال"
    page.rtl = True
    page.bgcolor = "#F4F9F9"
    page.padding = 0
    page.theme = ft.Theme(
        color_scheme_seed="teal",
        use_material3=True,
    )
    page.theme_mode = ft.ThemeMode.LIGHT

    state = {"babies": [], "active_index": 0, "current_tab_index": 0}

    def active_baby() -> dict:
        return state["babies"][state["active_index"]]

    def persist():
        page.run_task(save_babies, page, state["babies"])

    def open_baby_form(is_edit: bool = False, idx=None):
        target_idx = state["active_index"] if idx is None else idx
        today = datetime.now().strftime("%Y-%m-%d")
        current = (
            state["babies"][target_idx]
            if is_edit
            else {"name": "", "birth_date": today, "weight": ""}
        )
        name_in = ft.TextField(label="اسم المولود/ـة", value=current["name"], border_radius=12)
        date_in = ft.TextField(
            label="تاريخ الميلاد (YYYY-MM-DD)", value=current["birth_date"], border_radius=12
        )
        weight_in = ft.TextField(
            label="الوزن بالكيلوجرام", value=str(current["weight"]), border_radius=12
        )

        def save_action(e):
            name = (name_in.value or "").strip()
            birth_date = (date_in.value or "").strip()
            weight = (weight_in.value or "").strip()
            if not name:
                page.show_dialog(ft.SnackBar(ft.Text("أدخلي اسم الطفل أولاً.")))
                return
            try:
                parsed_birth_date = datetime.strptime(birth_date, "%Y-%m-%d").date()
            except ValueError:
                page.show_dialog(
                    ft.SnackBar(ft.Text("أدخلي تاريخ الميلاد بصيغة YYYY-MM-DD."))
                )
                return
            if parsed_birth_date > datetime.now().date():
                page.show_dialog(
                    ft.SnackBar(ft.Text("تاريخ الميلاد لا يمكن أن يكون في المستقبل."))
                )
                return
            try:
                weight_value = float(weight)
                if not math.isfinite(weight_value) or weight_value <= 0:
                    raise ValueError
            except ValueError:
                page.show_dialog(
                    ft.SnackBar(ft.Text("أدخلي وزنًا صحيحًا أكبر من صفر بالكيلوجرام."))
                )
                return
            if is_edit:
                state["babies"][target_idx].update(
                    {
                        "name": name,
                        "birth_date": birth_date,
                        "weight": str(weight_value),
                    }
                )
            else:
                new_baby = {
                    "id": f"b_{len(state['babies']) + 1}_{int(datetime.now().timestamp())}",
                    "name": name,
                    "birth_date": birth_date,
                    "weight": str(weight_value),
                    "vaccines": {},
                    "care_log": [],
                }
                state["babies"].append(new_baby)
                state["active_index"] = len(state["babies"]) - 1
            persist()
            page.pop_dialog()
            render_tab(state["current_tab_index"])

        dialog = ft.AlertDialog(
            title=ft.Text(
                "تعديل بيانات المولود/ــة" if is_edit else "إضافة مولود/ــة جديد 👶",
                weight="bold",
                color="teal",
            ),
            content=ft.Column([name_in, date_in, weight_in], tight=True, spacing=12),
            actions=[
                ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                ft.Button(
                    "حفظ البيانات",
                    bgcolor="teal",
                    color="white",
                    on_click=save_action,
                ),
            ],
        )
        page.show_dialog(dialog)

    def delete_baby(idx: int):
        if len(state["babies"]) <= 1:
            page.show_dialog(
                ft.SnackBar(ft.Text("⚠️ لا يمكن حذف الطفل الوحيد. أضيفي طفلاً آخر أولاً."))
            )
            page.update()
            return

        def confirm(e):
            state["babies"].pop(idx)
            if state["active_index"] >= len(state["babies"]):
                state["active_index"] = len(state["babies"]) - 1
            persist()
            page.pop_dialog()
            render_tab(4)

        dialog = ft.AlertDialog(
            title=ft.Text("تأكيد الحذف", weight="bold", color="red"),
            content=ft.Text("هل تريدين حذف بيانات هذا الطفل نهائياً؟"),
            actions=[
                ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                ft.Button("حذف", bgcolor="red", color="white", on_click=confirm),
            ],
        )
        page.show_dialog(dialog)
    def confirm_exit(e):
        dialog = ft.AlertDialog(
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.EXIT_TO_APP, color="red"),
                    ft.Text("إغلاق التطبيق", weight="bold"),
                ]
            ),
            content=ft.Text("هل أنتِ متأكدة من رغبتك في الخروج من تطبيق رعاية؟"),
            actions=[
                ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()),
                ft.Button(
                    "نعم، خروج",
                    bgcolor="red",
                    color="white",
                    on_click=lambda e: page.window.close(),
                ),
            ],
        )
        page.show_dialog(dialog)

    def show_about_dialog(e=None):
        update_status = ft.Text(
            "نزّلي APK من أحدث تشغيل ناجح لسير عمل GitHub Actions، "
            "ثم ثبّتيه من مجلد التنزيلات.",
            size=12,
            color="grey",
        )

        async def open_builds(e):
            ok = await open_url(
                page,
                "https://github.com/Mo-alfaed/reaya-baby-care/actions/workflows/build-apk.yml",
            )
            if not ok:
                update_status.value = (
                    "تعذر فتح صفحة التنزيل. افتحي مستودع reaya-baby-care "
                    "على GitHub ثم Actions > Build Reaya Android APK."
                )
                page.update()

        dialog = ft.AlertDialog(
            title=ft.Row(
                [
                    ft.Icon(ft.Icons.VERIFIED, color="teal"),
                    ft.Text("حول التطبيق", weight="bold"),
                ]
            ),
            content=ft.Column(
                [
                    ft.Text(
                        "تطبيق رعاية (Reaya Baby Care)",
                        size=17,
                        weight="bold",
                        color="teal",
                    ),
                    ft.Text(
                        "مساعد محلي لتسجيل رعاية الطفل والوصول إلى الإرشادات "
                        "والتطبيقات الخارجية. لا يغني عن الطبيب.",
                        size=13,
                        color="black",
                    ),
                    ft.Divider(),
                    ft.Text(
                        "تطوير وبرمجة: م. محمد الفائد",
                        size=14,
                        weight="bold",
                        color="#004D40",
                    ),
                    ft.Divider(),
                    update_status,
                    ft.Button(
                        "فتح صفحة تنزيل APK",
                        icon=ft.Icons.DOWNLOAD,
                        on_click=open_builds,
                        bgcolor="teal",
                        color="white",
                    ),
                ],
                tight=True,
                spacing=8,
            ),
            actions=[ft.TextButton("إغلاق", on_click=lambda e: page.pop_dialog())],
        )
        page.show_dialog(dialog)

    body_container = ft.Container(padding=14, expand=True)

    def select_baby(idx: int):
        state["active_index"] = idx
        render_tab(state["current_tab_index"])

    def go_to_tab(index: int):
        state["current_tab_index"] = index
        nav_bar.selected_index = index
        render_tab(index)

    def build_baby_switcher():
        row = ft.Row(scroll="adaptive", spacing=8)
        for idx, b in enumerate(state["babies"]):
            is_selected = idx == state["active_index"]
            row.controls.append(
                ft.Button(
                    f"👶 {b['name']}",
                    bgcolor="teal" if is_selected else "white",
                    color="white" if is_selected else "teal",
                    on_click=lambda e, i=idx: select_baby(i),
                )
            )
        row.controls.append(
            ft.Button(
                "+ إضافة مولود/ـة",
                icon=ft.Icons.PERSON_ADD,
                bgcolor="#E0F2F1",
                color="#004D40",
                on_click=lambda e: open_baby_form(is_edit=False),
            )
        )
        return row
    def build_home_tab(baby: dict):
        age_str = calculate_age_str(baby["birth_date"])
        total_vac = len(VACCINES_LIST)
        done_vac = sum(
            1 for v in VACCINES_LIST if baby.get("vaccines", {}).get(v["id"], False)
        )
        vac_progress = done_vac / total_vac if total_vac > 0 else 0

        hero_baby_card = ft.Container(
            gradient=ft.LinearGradient(
                begin=ft.Alignment.TOP_RIGHT,
                end=ft.Alignment.BOTTOM_LEFT,
                colors=["#00695C", "#00897B", "#26A69A"],
            ),
            padding=18,
            border_radius=22,
            shadow=ft.BoxShadow(
                spread_radius=1,
                blur_radius=14,
                color="#3300695C",
                offset=ft.Offset(0, 6),
            ),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(
                                padding=12,
                                bgcolor="white",
                                border_radius=20,
                                content=ft.Icon(
                                    ft.Icons.CHILD_CARE, size=34, color="#00695C"
                                ),
                            ),
                            ft.Column(
                                [
                                    ft.Text(
                                        f"الطفل/ــة: {baby['name']}",
                                        size=19,
                                        weight="bold",
                                        color="white",
                                    ),
                                    ft.Text(
                                        f"العمر: {age_str}", color="#E0F2F1", size=13
                                    ),
                                    ft.Text(
                                        f"الوزن المسجّل: {baby['weight']} كجم",
                                        color="#B2DFDB",
                                        size=13,
                                        weight="bold",
                                    ),
                                ],
                                expand=True,
                                spacing=3,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.EDIT_NOTE,
                                icon_color="white",
                                bgcolor="#26FFFFFF",
                                on_click=lambda e: open_baby_form(is_edit=True),
                                tooltip="تعديل البيانات",
                            ),
                        ]
                    ),
                    ft.Divider(color="#33FFFFFF", height=12),
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Text(
                                        "إنجاز التطعيمات الأساسية",
                                        size=12,
                                        color="#E0F2F1",
                                    ),
                                    ft.Text(
                                        f"{done_vac} من {total_vac}",
                                        size=12,
                                        weight="bold",
                                        color="white",
                                    ),
                                ],
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            ),
                            ft.ProgressBar(
                                value=vac_progress,
                                color="#FFD54F",
                                bgcolor="#33FFFFFF",
                                height=6,
                                border_radius=6,
                            ),
                        ],
                        spacing=4,
                    ),
                ],
                spacing=10,
            ),
        )

        return ft.Column(
            [
                build_baby_switcher(),
                hero_baby_card,
                ft.Row(
                    [
                        quick_action(
                            ft.Icons.MIC,
                            "تشخيص البكاء",
                            "تحليل إرشادي فوري",
                            "#E65100",
                            "#FFF3E0",
                            lambda e: go_to_tab(1),
                        ),
                        quick_action(
                            ft.Icons.AUTO_AWESOME,
                            "المساعد الذكي",
                            "ربط تطبيقات AI",
                            "#6A1B9A",
                            "#F3E5F5",
                            lambda e: go_to_tab(1),
                        ),
                    ],
                    spacing=12,
                ),
                build_care_tracking_view(page, baby, on_save=persist),
                ft.Row(
                    [
                        quick_action(
                            ft.Icons.VACCINES,
                            "التطعيمات",
                            "متابعة السجل الطبي",
                            "#C62828",
                            "#FFEBEE",
                            lambda e: go_to_tab(2),
                        ),
                        quick_action(
                            ft.Icons.LIBRARY_MUSIC,
                            "المكتبة",
                            "رقية ووسائط محلية",
                            "#00695C",
                            "#E0F2F1",
                            lambda e: go_to_tab(3),
                        ),
                    ],
                    spacing=12,
                ),
                card(
                    ft.Column(
                        [
                            section_header(
                                ft.Icons.LIGHTBULB_OUTLINE, "نصيحة اليوم", color="#EF6C00"
                            ),
                            ft.Text(get_daily_tip(), size=13, color="#37474F"),
                        ],
                        spacing=8,
                    ),
                    bgcolor="#FFFDF7",
                    border_color="#FFE082",
                ),
                card(
                    ft.Column(
                        [
                            section_header(
                                ft.Icons.RESTAURANT_MENU,
                                "تغذية وإرشادات الأم المرضع",
                                color="#2E7D32",
                            ),
                            ft.Text(MOTHER_NUTRITION, size=13, color="#37474F"),
                        ],
                        spacing=8,
                    ),
                    bgcolor="#F9FBE7",
                    border_color="#C5E1A5",
                ),
            ],
            scroll="adaptive",
            spacing=14,
        )
    def build_settings_tab():
        baby_rows = []
        for idx, b in enumerate(state["babies"]):
            age = calculate_age_str(b["birth_date"])
            baby_rows.append(
                card(
                    ft.Row(
                        [
                            ft.Container(
                                padding=8,
                                bgcolor="#E0F2F1",
                                border_radius=12,
                                content=ft.Icon(ft.Icons.CHILD_CARE, color="teal"),
                            ),
                            ft.Column(
                                [
                                    ft.Text(b["name"], weight="bold", size=14),
                                    ft.Text(
                                        f"{age} • {b['weight']} كجم",
                                        size=12,
                                        color="grey",
                                    ),
                                ],
                                expand=True,
                                spacing=2,
                            ),
                            ft.IconButton(
                                icon=ft.Icons.EDIT,
                                icon_color="teal",
                                on_click=lambda e, i=idx: open_baby_form(True, i),
                            ),
                            ft.IconButton(
                                icon=ft.Icons.DELETE_OUTLINE,
                                icon_color="red",
                                on_click=lambda e, i=idx: delete_baby(i),
                            ),
                        ]
                    ),
                    padding=10,
                    radius=14,
                )
            )

        data_path = get_data_file_path()
        media_dirs = "\n".join(get_media_dirs()[:4])

        return ft.Column(
            [
                card(
                    ft.Column(
                        [
                            section_header(
                                ft.Icons.CHILD_CARE,
                                "إدارة الأطفال",
                                "إضافة / تعديل / حذف",
                            ),
                            *baby_rows,
                            ft.Button(
                                "+ إضافة مولود/ـة جديد",
                                icon=ft.Icons.PERSON_ADD,
                                bgcolor="teal",
                                color="white",
                                on_click=lambda e: open_baby_form(is_edit=False),
                            ),
                        ],
                        spacing=10,
                    )
                ),
                card(
                    ft.Column(
                        [
                            section_header(
                                ft.Icons.FOLDER,
                                "مواقع التخزين المحلي",
                                "أين تُحفظ البيانات والوسائط",
                            ),
                            ft.Text(f"ملف بيانات الأطفال:\n{data_path}", size=12, color="grey"),
                            ft.Divider(),
                            ft.Text(f"مجلدات الوسائط:\n{media_dirs}", size=12, color="grey"),
                        ],
                        spacing=8,
                    )
                ),
                card(
                    ft.Column(
                        [
                            section_header(
                                ft.Icons.INFO_OUTLINE,
                                "حول التطبيق",
                                f"الإصدار {APP_VERSION}",
                            ),
                            ft.Row(
                                [
                                    ft.Button(
                                        "معلومات التطبيق",
                                        icon=ft.Icons.VERIFIED,
                                        bgcolor="#E0F2F1",
                                        color="teal",
                                        on_click=show_about_dialog,
                                    ),
                                    ft.Button(
                                        "إغلاق التطبيق",
                                        icon=ft.Icons.POWER_SETTINGS_NEW,
                                        bgcolor="#FFEBEE",
                                        color="red",
                                        on_click=confirm_exit,
                                    ),
                                ],
                                wrap=True,
                                spacing=8,
                            ),
                        ],
                        spacing=10,
                    )
                ),
            ],
            scroll="adaptive",
            spacing=14,
        )

    def render_tab(index: int):
        try:
            persist()
            baby = active_baby()

            if index == 0:
                body_container.content = build_home_tab(baby)
            elif index == 1:
                body_container.content = ft.Column(
                    [
                        build_baby_switcher(),
                        build_ai_and_scanner_view(
                            page,
                            baby,
                            on_growth_click=lambda e: go_to_tab(0),
                        ),
                    ],
                    scroll="adaptive",
                    spacing=12,
                )
            elif index == 2:
                body_container.content = ft.Column(
                    [
                        build_baby_switcher(),
                        section_header(
                            ft.Icons.VACCINES,
                            f"سجل التطعيمات التفاعلي — {baby['name']}",
                            "جدول إرشادي قد يختلف حسب الدولة؛ اعتمدي بطاقة التطعيمات الوطنية وطبيب الأطفال.",
                        ),
                        build_vaccines_view(
                            page,
                            baby.setdefault("vaccines", {}),
                            on_save=persist,
                        ),
                    ],
                    scroll="adaptive",
                    spacing=12,
                )
            elif index == 3:
                body_container.content = ft.Column(
                    [build_library_tab(page)],
                    scroll="adaptive",
                )
            elif index == 4:
                body_container.content = build_settings_tab()

        except Exception as err:
            body_container.content = ft.Center(
                content=ft.Column(
                    [
                        ft.Icon(ft.Icons.ERROR_OUTLINE, color="red", size=50),
                        ft.Text("عذراً، حدث خطأ غير متوقع.", weight="bold", size=16),
                        ft.Text(str(err), size=12, color="grey"),
                        ft.Button(
                            "الرجوع للشاشة الرئيسية",
                            icon=ft.Icons.HOME,
                            bgcolor="teal",
                            color="white",
                            on_click=lambda e: go_to_tab(0),
                        ),
                    ],
                    horizontal_alignment="center",
                    spacing=10,
                )
            )
        page.update()

    nav_bar = ft.NavigationBar(
        selected_index=0,
        bgcolor="white",
        indicator_color="#B2DFDB",
        elevation=8,
        on_change=lambda e: go_to_tab(e.control.selected_index),
        destinations=[
            ft.NavigationBarDestination(
                icon=ft.Icons.HOME_OUTLINED,
                selected_icon=ft.Icons.HOME,
                label="الرئيسية",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.MEDICAL_SERVICES_OUTLINED,
                selected_icon=ft.Icons.MEDICAL_SERVICES,
                label="الطبيب",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.VACCINES_OUTLINED,
                selected_icon=ft.Icons.VACCINES,
                label="التطعيمات",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.LIBRARY_MUSIC_OUTLINED,
                selected_icon=ft.Icons.LIBRARY_MUSIC,
                label="المكتبة",
            ),
            ft.NavigationBarDestination(
                icon=ft.Icons.SETTINGS_OUTLINED,
                selected_icon=ft.Icons.SETTINGS,
                label="الإعدادات",
            ),
        ],
    )

    page.appbar = ft.AppBar(
        title=ft.Row(
            [
                ft.Icon(ft.Icons.FAVORITE, color="#FFCDD2", size=22),
                ft.Text("رعاية - مساعد الأم الذكي", weight="bold", color="white", size=18),
            ],
            spacing=8,
        ),
        bgcolor="#00695C",
        actions=[
            ft.IconButton(
                icon=ft.Icons.INFO_OUTLINE,
                icon_color="white",
                on_click=show_about_dialog,
                tooltip="حول التطبيق",
            ),
            ft.IconButton(
                icon=ft.Icons.POWER_SETTINGS_NEW,
                icon_color="#FFCDD2",
                on_click=confirm_exit,
                tooltip="خروج",
            ),
        ],
    )
    page.navigation_bar = nav_bar
    page.add(body_container)

    async def initialize():
        state["babies"] = await load_babies(page)
        render_tab(0)

    page.run_task(initialize)


if os.path.isdir("assets"):
    ft.run(main, assets_dir="assets")
else:
    ft.run(main)
