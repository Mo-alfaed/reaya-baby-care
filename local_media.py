import inspect
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import flet as ft
import flet_audio as fta

AUDIO_EXTS = (".mp3", ".wav", ".m4a", ".ogg", ".aac")
VIDEO_EXTS = (".mp4", ".mkv", ".avi", ".mov", ".webm")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp")


def get_app_data_dir() -> str:
    base = os.getenv("FLET_APP_STORAGE_DATA") or tempfile.gettempdir()
    os.makedirs(base, exist_ok=True)
    return base


def get_import_dir(kind: str = "audio") -> str:
    d = os.path.join(get_app_data_dir(), "reaya_media", kind)
    os.makedirs(d, exist_ok=True)
    return d


def get_media_dirs():
    dirs = [
        os.path.join(os.getcwd(), "assets", "audio"),
        os.path.join(os.getcwd(), "assets", "media"),
        os.path.join(os.getcwd(), "local_audio"),
        get_import_dir("audio"),
        get_import_dir("media"),
    ]
    if os.name != "nt":
        dirs += [
            "/storage/emulated/0/Download/ReayaAudio",
            "/storage/emulated/0/Download/ReayaMedia",
        ]
    for d in dirs:
        try:
            os.makedirs(d, exist_ok=True)
        except Exception:
            pass
    return dirs


def scan_files(exts):
    found = []
    seen = set()
    for d in get_media_dirs():
        if not os.path.isdir(d):
            continue
        try:
            for f in sorted(os.listdir(d)):
                if f.lower().endswith(exts):
                    full = os.path.join(d, f)
                    if os.path.isfile(full) and f.lower() not in seen:
                        seen.add(f.lower())
                        found.append((f, full))
        except Exception as ex:
            print(f"[media] scan error in {d}: {ex}")
    return found


def get_audio_player(page: ft.Page, key: str = "main"):
    attr = f"_reaya_audio_player_{key}"
    player = getattr(page, attr, None)
    if player is None:
        player = fta.Audio(autoplay=False)
        page.services.append(player)
        setattr(page, attr, player)
    return player


def get_launcher(page: ft.Page):
    launcher = getattr(page, "_reaya_launcher", None)
    if launcher is None and hasattr(ft, "UrlLauncher"):
        launcher = ft.UrlLauncher()
        page.services.append(launcher)
        page._reaya_launcher = launcher
    return launcher


def get_file_picker(page: ft.Page):
    fp = getattr(page, "_reaya_file_picker", None)
    if fp is None and hasattr(ft, "FilePicker"):
        fp = ft.FilePicker()
        page.services.append(fp)
        page._reaya_file_picker = fp
    return fp


async def _maybe_await(value):
    if inspect.isawaitable(value):
        return await value
    return value


async def copy_text(page: ft.Page, text: str) -> bool:
    if hasattr(ft, "Clipboard"):
        try:
            clip = getattr(page, "_reaya_clipboard", None)
            if clip is None:
                clip = ft.Clipboard()
                page.services.append(clip)
                page._reaya_clipboard = clip
                page.update()
            if hasattr(clip, "set"):
                await _maybe_await(clip.set(text))
                return True
        except Exception as ex:
            print(f"[clipboard] service error: {ex}")
    try:
        fn = getattr(page, "set_clipboard", None)
        if fn:
            await _maybe_await(fn(text))
            return True
    except Exception as ex:
        print(f"[clipboard] page error: {ex}")
    return False


async def open_url(page: ft.Page, url: str) -> bool:
    launcher = get_launcher(page)
    if launcher is None:
        return False
    try:
        await _maybe_await(launcher.launch_url(url))
        return True
    except Exception as ex:
        print(f"[url] launch error: {ex}")
        return False


async def share_text(page: ft.Page, text: str) -> bool:
    if hasattr(ft, "Share"):
        try:
            share = getattr(page, "_reaya_share", None)
            if share is None:
                share = ft.Share()
                page.services.append(share)
                page._reaya_share = share
                page.update()
            for meth in ("share_text", "share"):
                fn = getattr(share, meth, None)
                if not fn:
                    continue
                try:
                    await _maybe_await(fn(text))
                    return True
                except Exception:
                    try:
                        await _maybe_await(fn(text=text))
                        return True
                    except Exception as ex:
                        print(f"[share] {meth} error: {ex}")
        except Exception as ex:
            print(f"[share] service error: {ex}")

    intent = (
        "intent:#Intent;action=android.intent.action.SEND;type=text/plain;"
        f"S.android.intent.extra.TEXT={quote(text)};end"
    )
    if await open_url(page, intent):
        return True
    return False


async def copy_from_picker(page: ft.Page, allowed_exts, target_dir: str):
    fp = get_file_picker(page)
    if fp is None:
        return 0, "أداة اختيار الملفات غير متاحة في هذه النسخة."
    page.update()
    exts = [e.lstrip(".").lower() for e in allowed_exts]
    try:
        picked = fp.pick_files(
            dialog_title="اختاري الملفات",
            allowed_extensions=exts,
            allow_multiple=True,
        )
        picked = await _maybe_await(picked)
    except Exception as ex:
        print(f"[picker] error: {ex}")
        return 0, "تعذر فتح ذاكرة الهاتف."
    if not picked:
        return 0, None
    copied = 0
    os.makedirs(target_dir, exist_ok=True)
    for item in picked:
        src = getattr(item, "path", None)
        if not src and isinstance(item, str):
            src = item
        if not src or not os.path.exists(src):
            continue
        try:
            shutil.copy2(src, os.path.join(target_dir, os.path.basename(src)))
            copied += 1
        except Exception as ex:
            print(f"[picker] copy error: {ex}")
    return copied, None


def local_triage(question: str, baby: dict) -> str:
    q = question.strip().lower()
    name = baby.get("name", "الطفل")
    weight = baby.get("weight", "؟")
    header = f"إرشاد أولي لـ {name} (الوزن {weight} كجم):\n"
    disclaimer = (
        "\n⚠️ هذا إرشاد أولي ولا يغني عن استشارة طبيب الأطفال، "
        "خاصة عند وجود أعراض خطرة."
    )
    if any(k in q for k in ["حرارة", "سخونة", "سخونه", "حمى"]):
        try:
            birth_date = datetime.strptime(baby.get("birth_date", ""), "%Y-%m-%d").date()
            age_days = max(0, (datetime.now().date() - birth_date).days)
        except (TypeError, ValueError):
            age_days = None
        if age_days is not None and age_days < 90:
            fever_guidance = (
                "عمر الطفل أقل من 3 أشهر: إذا بلغت الحرارة 38°م أو أكثر، "
                "اطلبي تقييماً طبياً عاجلاً الآن."
            )
        elif age_days is None:
            fever_guidance = (
                "إذا كان العمر غير معروف وبلغت الحرارة 38°م أو أكثر، "
                "تواصلي فوراً مع خدمة طبية لتحديد درجة الاستعجال."
            )
        else:
            fever_guidance = (
                "إذا بدا الطفل مريضاً أو استمرت الحمى أو أقلقتك حالته، تواصلي مع طبيب الأطفال."
            )
        body = (
            "قيسي الحرارة بميزان رقمي بالطريقة المناسبة لعمر الطفل وسجلي القراءة. "
            f"{fever_guidance}\n"
            "اطلبي المساعدة العاجلة عند صعوبة التنفس أو الخمول الشديد أو التشنج أو "
            "صعوبة إيقاظه. لا تستخدمي الكحول أو الكمادات الباردة، ولا تعطي دواءً أو "
            "جرعة دون توجيه طبي."
        )
    elif any(k in q for k in ["بكاء", "مغص", "غازات", "بطن"]):
        body = (
            "1) تحققي من الجوع/الحفاض/الحرارة/النوم.\n"
            "2) دلكي البطن بلطف مع عقارب الساعة وتمرين الدراجة للساقين.\n"
            "3) تجشئة جيدة بعد الرضاعة.\n"
            "4) إذا استمر البكاء أكثر من ساعتين أو مع قيء/دم/انتفاخ شديد: راجعي الطبيب."
        )
    elif any(k in q for k in ["رضاعة", "حليب", "جوع", "يرضع"]):
        body = (
            "1) تأكدي من وضعية الإرضاع والالتصاق الصحيح.\n"
            "2) راقبي الرضاعة والحفاضات المبللة، واطلبي المشورة إذا قلّ التبول.\n"
            "3) الرضاعة عند الطلب وليس بجدول صارم.\n"
            "4) إذا قلّت الرضعات أو ظهر جفاف (قلة تبول، بكاء بلا دموع): راجعي الطبيب."
        )
    elif any(k in q for k in ["سعال", "كحة", "تنفس", "صفير"]):
        body = (
            "1) راقبي سرعة التنفس والصفير.\n"
            "2) أبقي الطفل في وضعية نصف جالسة وقدمي رضعات قليلة متكررة.\n"
            "3) تجنبي الأدوية بدون وصفة.\n"
            "4) علامات الخطر: صعوبة تنفس، ازرقاق الشفاه، خمول: طوارئ فوراً."
        )
    elif any(k in q for k in ["إسهال", "اسهال", "قيء", "ترجيع"]):
        body = (
            "1) راقبي علامات الجفاف (فم جاف، قلة تبول، خمول).\n"
            "2) استمري في الرضاعة/محلول معالجة الجفاف حسب العمر.\n"
            "3) لا تعطي أدوية موقفة للإسهال بدون طبيب.\n"
            "4) إذا ظهر دم في البراز أو قيء أخضر أو استمر القيء: راجعي الطبيب."
        )
    else:
        body = (
            "1) سجلي الأعراض: متى بدأت؟ كم مرة؟ هل معها حرارة/قيء/إسهال؟\n"
            "2) تأكدي من الرضاعة والحفاض والنوم.\n"
            "3) إذا كانت الأعراض شديدة أو مستمرة، استشيري طبيب الأطفال."
        )
    return header + body + disclaimer