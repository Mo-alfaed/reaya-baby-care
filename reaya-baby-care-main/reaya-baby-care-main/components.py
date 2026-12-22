import flet as ft


def section_header(icon, title: str, subtitle: str = None, color: str = "teal"):
    controls = [
        ft.Row(
            [
                ft.Container(
                    padding=6,
                    bgcolor=f"{color}1A",
                    border_radius=8,
                    content=ft.Icon(icon, color=color, size=20),
                ),
                ft.Text(title, weight="bold", size=16, color="#004D40"),
            ],
            spacing=8,
        )
    ]
    if subtitle:
        controls.append(ft.Text(subtitle, size=12, color="grey"))
    return ft.Column(controls, spacing=4)


def card(content, bgcolor="white", border_color=None, padding=16, radius=20):
    return ft.Container(
        bgcolor=bgcolor,
        padding=padding,
        border_radius=radius,
        border=ft.Border.all(1, border_color or "#E0F2F1"),
        shadow=ft.BoxShadow(
            spread_radius=1,
            blur_radius=12,
            color="#0D004D40",
            offset=ft.Offset(0, 4),
        ),
        content=content,
    )


def quick_action(icon, title: str, subtitle: str, color: str, bgcolor: str, on_click):
    return ft.Container(
        expand=True,
        bgcolor=bgcolor,
        padding=14,
        border_radius=18,
        ink=True,
        on_click=on_click,
        border=ft.Border.all(1, f"{color}22"),
        shadow=ft.BoxShadow(
            spread_radius=0,
            blur_radius=8,
            color="#0A000000",
            offset=ft.Offset(0, 3),
        ),
        content=ft.Column(
            [
                ft.Container(
                    padding=10,
                    bgcolor="white",
                    border_radius=14,
                    content=ft.Icon(icon, color=color, size=26),
                ),
                ft.Text(title, weight="bold", size=14, color="#004D40", text_align="center"),
                ft.Text(subtitle, size=11, color="grey", text_align="center"),
            ],
            horizontal_alignment="center",
            spacing=6,
        ),
    )


def pill(text: str, color: str = "teal", bg: str = None):
    return ft.Container(
        bgcolor=bg or "#E0F2F1",
        padding=ft.Padding(12, 6, 12, 6),
        border_radius=20,
        content=ft.Text(text, size=11, weight="bold", color=color),
    )
