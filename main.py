import os
from datetime import datetime
import flet as ft
from components import card, quick_action, section_header
from daily_tips import get_daily_tip
from local_media import get_media_dirs
from medical_records import MOTHER_NUTRITION, VACCINES_LIST, build_vaccines_view
from media_library import build_library_tab
from ai_doctor import build_ai_and_scanner_view
from storage import get_data_file_path, load_babies, save_babies

APP_VERSION = "3.4.0"

def calculate_age_str(birth_str: str) -> str:
    try:
        b_date = datetime.strptime(birth_str, "%Y-%m-%d")
        days = max(0, (datetime.now() - b_date).days)
        m, d = days // 30, days % 30
        return f"{m} شهر و {d} يوم" if m > 0 else f"{days} يوم"
    except Exception:
        return "تاريخ غير محدد"

def main(page: ft.Page):
    page.title = "رعاية - مساعد الأم وطبيب الأطفال"
    page.rtl = True
    page.bgcolor = "#F4F9F9"
    page.padding = 0
    page.theme = ft.Theme(color_scheme_seed="teal", use_material3=True)
    page.theme_mode = ft.ThemeMode.LIGHT
    state = {"babies": [], "active_index": 0, "current_tab_index": 0, "doc_mode": "cry"}
    body_container = ft.Container(padding=14, expand=True)

    def active_baby() -> dict:
        return state["babies"][state["active_index"]]

    def persist():
        page.run_task(save_babies, page, state["babies"])

    def open_baby_form(is_edit: bool = False, idx=None):
        t_idx = state["active_index"] if idx is None else idx
        cur = state["babies"][t_idx] if is_edit else {"name": "", "birth_date": datetime.now().strftime("%Y-%m-%d"), "weight": "3.5"}
        name_in = ft.TextField(label="اسم المولود/ـة", value=cur["name"], border=ft.OutlineInputBorder(border_radius=12))
        date_in = ft.TextField(label="تاريخ الميلاد", value=cur["birth_date"], read_only=True, expand=True, border=ft.OutlineInputBorder(border_radius=12))
        weight_in = ft.TextField(label="الوزن بالكيلوجرام", value=str(cur["weight"]), border=ft.OutlineInputBorder(border_radius=12))

        def on_date_picked(e):
            if date_picker.value:
                date_in.value = date_picker.value.strftime("%Y-%m-%d")
                page.update()

        date_picker = ft.DatePicker(on_change=on_date_picked)
        page.overlay.append(date_picker)

        def open_cal(e):
            date_picker.open = True
            page.update()

        date_row = ft.Row([
            date_in,
            ft.IconButton(icon=ft.Icons.CALENDAR_MONTH, icon_color="teal", icon_size=30, on_click=open_cal, tooltip="اختيار من التقويم"),
        ])

        def save_action(e):
            if not name_in.value.strip():
                return
            if is_edit:
                state["babies"][t_idx].update({"name": name_in.value.strip(), "birth_date": date_in.value.strip(), "weight": weight_in.value.strip()})
            else:
                state["babies"].append({"id": f"b_{len(state['babies'])+1}_{int(datetime.now().timestamp())}", "name": name_in.value.strip(), "birth_date": date_in.value.strip(), "weight": weight_in.value.strip(), "vaccines": {"v1": True}})
                state["active_index"] = len(state["babies"]) - 1
            persist()
            page.pop_dialog()
            render_tab(state["current_tab_index"])

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("تعديل بيانات المولود/ــة" if is_edit else "إضافة مولود/ــة جديد 👶", weight="bold", color="teal"),
            content=ft.Column([name_in, date_row, weight_in], tight=True, spacing=12),
            actions=[ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()), ft.Button("حفظ البيانات", bgcolor="teal", color="white", on_click=save_action)],
        ))

    def delete_baby(idx: int):
        if len(state["babies"]) <= 1:
            page.show_dialog(ft.SnackBar(ft.Text("⚠️ لا يمكن حذف الطفل الوحيد.")))
            page.update()
            return

        def confirm(e):
            state["babies"].pop(idx)
            state["active_index"] = min(state["active_index"], len(state["babies"]) - 1)
            persist()
            page.pop_dialog()
            render_tab(4)

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("تأكيد الحذف", weight="bold", color="red"),
            content=ft.Text("هل تريدين حذف بيانات هذا الطفل نهائياً؟"),
            actions=[ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()), ft.Button("حذف", bgcolor="red", color="white", on_click=confirm)],
        ))

    def confirm_exit(e):
        page.show_dialog(ft.AlertDialog(
            title=ft.Row([ft.Icon(ft.Icons.EXIT_TO_APP, color="red"), ft.Text("إغلاق التطبيق", weight="bold")]),
            content=ft.Text("هل أنتِ متأكدة من رغبتك في الخروج؟"),
            actions=[ft.TextButton("إلغاء", on_click=lambda e: page.pop_dialog()), ft.Button("نعم، خروج", bgcolor="red", color="white", on_click=lambda e: page.window.close())],
        ))

    def show_about_dialog(e=None):
        st = ft.Text(f"الإصدار الحالي: {APP_VERSION}", size=13, color="grey")

        def chk(e):
            st.value, st.color = "🎉 أنتِ تستخدمين أحدث إصدار!", "teal"
            page.update()

        page.show_dialog(ft.AlertDialog(
            title=ft.Row([ft.Icon(ft.Icons.VERIFIED, color="teal"), ft.Text("حول التطبيق", weight="bold")]),
            content=ft.Column([ft.Text("تطبيق رعاية (Reaya Baby Care)", size=17, weight="bold", color="teal"), ft.Text("منصة طبية وتطويرية متكاملة للأم.", size=13), ft.Divider(), ft.Text("تطوير وبرمجة: م. محمد الفائد", size=14, weight="bold", color="#004D40"), ft.Divider(), st, ft.Button("التحقق من التحديثات", icon=ft.Icons.SYSTEM_UPDATE, on_click=chk, bgcolor="teal", color="white")], tight=True, spacing=8),
            actions=[ft.TextButton("إغلاق", on_click=lambda e: page.pop_dialog())],
        ))
    def go_to_tab(index: int, doc_mode: str = "cry"):
        state["current_tab_index"] = index
        state["doc_mode"] = doc_mode
        nav_bar.selected_index = index
        render_tab(index)

    def build_baby_switcher():
        row = ft.Row(scroll="adaptive", spacing=8)
        for idx, b in enumerate(state["babies"]):
            sel = idx == state["active_index"]
            row.controls.append(ft.Button(f"👶 {b['name']}", bgcolor="teal" if sel else "white", color="white" if sel else "teal", on_click=lambda e, i=idx: (state.update({"active_index": i}), render_tab(state["current_tab_index"]))))
        row.controls.append(ft.Button("+ إضافة مولود/ـة", icon=ft.Icons.PERSON_ADD, bgcolor="#E0F2F1", color="#004D40", on_click=lambda e: open_baby_form(False)))
        return row

    def build_home_tab(baby: dict):
        done = sum(1 for v in VACCINES_LIST if baby.get("vaccines", {}).get(v["id"], False))
        today_key = datetime.now().strftime("%Y-%m-%d")
        daily = baby.setdefault("daily_log", {}).setdefault(today_key, {"feeds": 0, "diapers": 0})

        def inc_stat(key: str, delta: int):
            daily[key] = max(0, daily.get(key, 0) + delta)
            persist()
            render_tab(0)

        hero = ft.Container(
            gradient=ft.LinearGradient(begin=ft.Alignment.TOP_RIGHT, end=ft.Alignment.BOTTOM_LEFT, colors=["#00695C", "#00897B", "#26A69A"]),
            padding=18, border_radius=22,
            content=ft.Column([
                ft.Row([
                    ft.Container(padding=12, bgcolor="white", border_radius=20, content=ft.Icon(ft.Icons.CHILD_CARE, size=34, color="#00695C")),
                    ft.Column([ft.Text(f"الطفل/ــة: {baby['name']}", size=19, weight="bold", color="white"), ft.Text(f"العمر: {calculate_age_str(baby['birth_date'])}", color="#E0F2F1", size=13), ft.Text(f"الوزن: {baby['weight']} كجم • الحالة: ممتازة ✨", color="#B2DFDB", size=13, weight="bold")], expand=True, spacing=3),
                    ft.IconButton(icon=ft.Icons.EDIT_NOTE, icon_color="white", bgcolor="#26FFFFFF", on_click=lambda e: open_baby_form(True)),
                ]),
                ft.Divider(color="#33FFFFFF", height=12),
                ft.Row([ft.Text("إنجاز التطعيمات", size=12, color="#E0F2F1"), ft.Text(f"{done} من {len(VACCINES_LIST)}", size=12, weight="bold", color="white")], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.ProgressBar(value=done / len(VACCINES_LIST), color="#FFD54F", bgcolor="#33FFFFFF", height=6, border_radius=6),
            ], spacing=8),
        )

        tracker_card = card(
            ft.Column([
                section_header(ft.Icons.TRACK_CHANGES, "المتابعة اليومية السريعة", f"سجل اليوم ({today_key})", color="#00695C"),
                ft.Row([
                    ft.Container(
                        expand=True, bgcolor="#E0F2F1", padding=10, border_radius=14,
                        content=ft.Column([
                            ft.Text(f"🍼 الرضعات: {daily['feeds']}", weight="bold", size=14, color="#004D40"),
                            ft.Row([
                                ft.IconButton(icon=ft.Icons.REMOVE_CIRCLE_OUTLINE, icon_color="red", on_click=lambda e: inc_stat("feeds", -1)),
                                ft.IconButton(icon=ft.Icons.ADD_CIRCLE, icon_color="teal", on_click=lambda e: inc_stat("feeds", 1)),
                            ], alignment=ft.MainAxisAlignment.CENTER),
                        ], horizontal_alignment="center", spacing=2),
                    ),
                    ft.Container(
                        expand=True, bgcolor="#FFF3E0", padding=10, border_radius=14,
                        content=ft.Column([
                            ft.Text(f"🧷 الحفاضات: {daily['diapers']}", weight="bold", size=14, color="#E65100"),
                            ft.Row([
                                ft.IconButton(icon=ft.Icons.REMOVE_CIRCLE_OUTLINE, icon_color="red", on_click=lambda e: inc_stat("diapers", -1)),
                                ft.IconButton(icon=ft.Icons.ADD_CIRCLE, icon_color="#E65100", on_click=lambda e: inc_stat("diapers", 1)),
                            ], alignment=ft.MainAxisAlignment.CENTER),
                        ], horizontal_alignment="center", spacing=2),
                    ),
                ], spacing=10),
            ], spacing=8),
            bgcolor="white", border_color="#B2DFDB",
        )

        return ft.Column([
            build_baby_switcher(), hero, tracker_card,
            ft.Row([
                quick_action(ft.Icons.MIC, "تشخيص البكاء", "تحليل صوتي محلي", "#E65100", "#FFF3E0", lambda e: go_to_tab(1, "cry")),
                quick_action(ft.Icons.AUTO_AWESOME, "المساعد الذكي", "حاسبة النمو ومشاركة AI", "#6A1B9A", "#F3E5F5", lambda e: go_to_tab(1, "chat")),
            ], spacing=12),
            ft.Row([
                quick_action(ft.Icons.VACCINES, "التطعيمات", "متابعة السجل الطبي", "#C62828", "#FFEBEE", lambda e: go_to_tab(2)),
                quick_action(ft.Icons.LIBRARY_MUSIC, "المكتبة", "صوتيات وفيديو وصور", "#00695C", "#E0F2F1", lambda e: go_to_tab(3)),
            ], spacing=12),
            card(ft.Column([section_header(ft.Icons.LIGHTBULB_OUTLINE, "نصيحة اليوم", color="#EF6C00"), ft.Text(get_daily_tip(), size=13, color="#37474F")], spacing=8), bgcolor="#FFFDF7", border_color="#FFE082"),
            card(ft.Column([section_header(ft.Icons.RESTAURANT_MENU, "تغذية الأم المرضع", color="#2E7D32"), ft.Text(MOTHER_NUTRITION, size=13, color="#37474F")], spacing=8), bgcolor="#F9FBE7", border_color="#C5E1A5"),
        ], scroll="adaptive", spacing=14)

    def build_settings_tab():
        rows = [card(ft.Row([ft.Icon(ft.Icons.CHILD_CARE, color="teal"), ft.Column([ft.Text(b["name"], weight="bold"), ft.Text(f"{calculate_age_str(b['birth_date'])} • {b['weight']} كجم", size=12, color="grey")], expand=True), ft.IconButton(icon=ft.Icons.EDIT, icon_color="teal", on_click=lambda e, i=idx: open_baby_form(True, i)), ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_color="red", on_click=lambda e, i=idx: delete_baby(i))]), padding=10, radius=14) for idx, b in enumerate(state["babies"])]
        return ft.Column([
            card(ft.Column([section_header(ft.Icons.CHILD_CARE, "إدارة الأطفال"), *rows, ft.Button("+ إضافة مولود/ـة", icon=ft.Icons.PERSON_ADD, bgcolor="teal", color="white", on_click=lambda e: open_baby_form(False))], spacing=10)),
            card(ft.Column([section_header(ft.Icons.FOLDER, "التخزين المحلي"), ft.Text(f"ملف البيانات:\n{get_data_file_path()}", size=12, color="grey"), ft.Divider(), ft.Text("مجلدات الوسائط:\n" + "\n".join(get_media_dirs()[:4]), size=12, color="grey")], spacing=8)),
            card(ft.Column([section_header(ft.Icons.INFO_OUTLINE, "حول التطبيق", f"الإصدار {APP_VERSION}"), ft.Row([ft.Button("معلومات التطبيق", icon=ft.Icons.VERIFIED, bgcolor="#E0F2F1", color="teal", on_click=show_about_dialog), ft.Button("خروج", icon=ft.Icons.POWER_SETTINGS_NEW, bgcolor="#FFEBEE", color="red", on_click=confirm_exit)], wrap=True, spacing=8)], spacing=10)),
        ], scroll="adaptive", spacing=14)

    def render_tab(index: int):
        try:
            persist()
            baby = active_baby()
            if index == 0:
                body_container.content = build_home_tab(baby)
            elif index == 1:
                body_container.content = ft.Column([build_baby_switcher(), build_ai_and_scanner_view(page, baby, state.get("doc_mode", "cry"))], scroll="adaptive", spacing=12)
            elif index == 2:
                body_container.content = ft.Column([build_baby_switcher(), section_header(ft.Icons.VACCINES, f"سجل التطعيمات — {baby['name']}"), build_vaccines_view(page, baby["vaccines"], on_save=persist)], scroll="adaptive", spacing=12)
            elif index == 3:
                body_container.content = ft.Column([build_library_tab(page)], scroll="adaptive")
            elif index == 4:
                body_container.content = build_settings_tab()
        except Exception as err:
            body_container.content = ft.Container(alignment=ft.Alignment.CENTER, padding=20, content=ft.Column([ft.Icon(ft.Icons.ERROR_OUTLINE, color="red", size=50), ft.Text("حدث خطأ غير متوقع.", weight="bold"), ft.Text(str(err), size=12, color="grey"), ft.Button("الرئيسية", icon=ft.Icons.HOME, bgcolor="teal", color="white", on_click=lambda e: go_to_tab(0))], horizontal_alignment="center", spacing=10))
        page.update()

    nav_bar = ft.NavigationBar(selected_index=0, bgcolor="white", indicator_color="#B2DFDB", elevation=8, on_change=lambda e: go_to_tab(e.control.selected_index), destinations=[
        ft.NavigationBarDestination(icon=ft.Icons.HOME_OUTLINED, selected_icon=ft.Icons.HOME, label="الرئيسية"),
        ft.NavigationBarDestination(icon=ft.Icons.MEDICAL_SERVICES_OUTLINED, selected_icon=ft.Icons.MEDICAL_SERVICES, label="الطبيب"),
        ft.NavigationBarDestination(icon=ft.Icons.VACCINES_OUTLINED, selected_icon=ft.Icons.VACCINES, label="التطعيمات"),
        ft.NavigationBarDestination(icon=ft.Icons.LIBRARY_MUSIC_OUTLINED, selected_icon=ft.Icons.LIBRARY_MUSIC, label="المكتبة"),
        ft.NavigationBarDestination(icon=ft.Icons.SETTINGS_OUTLINED, selected_icon=ft.Icons.SETTINGS, label="الإعدادات"),
    ])
    page.appbar = ft.AppBar(title=ft.Row([ft.Icon(ft.Icons.FAVORITE, color="#FFCDD2", size=22), ft.Text("رعاية - مساعد الأم الذكي", weight="bold", color="white", size=18)], spacing=8), bgcolor="#00695C", actions=[ft.IconButton(icon=ft.Icons.INFO_OUTLINE, icon_color="white", on_click=show_about_dialog), ft.IconButton(icon=ft.Icons.POWER_SETTINGS_NEW, icon_color="#FFCDD2", on_click=confirm_exit)])
    page.navigation_bar = nav_bar
    page.add(body_container)

    async def initialize():
        state["babies"] = await load_babies(page)
        render_tab(0)

    page.run_task(initialize)

if __name__ == "__main__":
    ft.run(main, assets_dir="assets" if os.path.isdir("assets") else None)
