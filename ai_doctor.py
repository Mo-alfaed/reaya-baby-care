    def calc_growth(e):
        try:
            from datetime import datetime
            w = float(baby_data.get("weight", 5.5))
            b_date = datetime.strptime(baby_data.get("birth_date", "2026-12-01"), "%Y-%m-%d")
            days = max(1, (datetime.now() - b_date).days)
            months = round(days / 30.4375, 1)

            # حساب الطول المثالي حسب العمر (WHO)
            if months <= 6:
                ideal_len = 50.0 + (months * 2.5)
            elif months <= 12:
                ideal_len = 65.0 + ((months - 6) * 1.5)
            else:
                ideal_len = 74.0 + ((months - 12) * 1.0)

            # حساب الوزن المثالي حسب العمر (WHO)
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
                f"• الاحتياج اليومي من الحليب: ~{daily_milk} مل (موزعة على {feeds_count} رضعات)."
            )
            scan_result.color = "#004D40"
        except Exception as ex:
            scan_result.value = f"⚠️ تأكدي من صحة الوزن وتاريخ الميلاد (YYYY-MM-DD)."
            scan_result.color = "red"
        page.update()
