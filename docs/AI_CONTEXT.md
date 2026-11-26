# راهنمای تحویل و ادامه توسعه برای توسعه‌دهندگان و هوش مصنوعی (AI & Developer Handoff)

اگر شما (به عنوان برنامه‌نویس یا ایجنت هوش مصنوعی) قصد ادامه توسعه، دیباگ یا افزودن ویژگی جدید به این مخزن را دارید، این راهنما خلاصه سریع قوانین حیاتی و نقاط کلیدی کد را در اختیارتان قرار می‌دهد.

---

## ۱. قوانین غیرقابل نقض (Strict Invariants — DO NOT BREAK)

پیش از هرگونه تغییر در کد، مطمئن شوید هیچ‌یک از ۷ قانون زیر نقض نمی‌شود:

1. **خصوصی بودن کامل وب‌سایت:** هیچ صفحه یا داده‌ای نباید بدون لاگین نمایش داده شود (جز `/login/` و `/register/`). هر ویوی جدید در `schedule/views.py` باید `@login_required` داشته باشد.
2. **احراز هویت لیست سفید:** ثبت‌نام فقط با شماره دانشجویی موجود در `AllowedStudent` و عدم ثبت‌نام قبلی مجاز است. `User.username` همیشه برابر شماره دانشجویی است.
3. **معیار تفکیک = `CourseSection`:** هر رویداد عمومی (`is_public=True`) حتماً باید به یک `CourseSection` متصل باشد، نه صرفاً نام درس. تقویم دانشجو فقط رویدادهای عمومیِ `user.enrolled_courses` را نشان می‌دهد.
4. **سقف سخت ۵ نماینده:** هر `CourseSection` حداکثر ۵ نماینده دارد. این محدودیت هم در `CourseSectionForm.clean_representatives` (`schedule/admin.py`) و هم در سیگنال `enforce_max_five_representatives` (`schedule/models.py`) تضمین شده است.
5. **قفل مالکیت (Ownership Lock):** برای رویداد عمومی، فقط `event.author == request.user` یا `request.user.is_superuser` اجازه ویرایش/حذف دارد (حتی نماینده دیگرِ همان درس باید `403` بگیرد). از متد مرکزی `event.can_user_modify(request.user)` استفاده کنید.
6. **حریم خصوصی یادآور شخصی:** رویداد با `is_public=False` فقط متعلق به `author` است و نباید در نمای دیگران، نمای عادی ادمین (`EventAdmin.get_queryset`) یا خروجی API دیده شود.
7. **API فقط-خواندنی و بدون افشا:** در `schedule/api.py` هیچ اندپوینت نوشتنی (`POST/PUT/PATCH/DELETE`) اضافه نکنید و همیشه فیلتر `is_public=True, course__isnull=False` را حفظ نمایید.

---

## ۲. راهنمای سریع فایل‌ها برای ویرایش هدفمند

- **تغییر ساختار دیتابیس یا مدل‌ها:** `schedule/models.py` (و سپس اجرای `python manage.py makemigrations` و `migrate`)
- **منطق تقویم شمسی و تبدیل تاریخ:** `schedule/jalali_utils.py` (تمامی توابع pure و وابسته به `jdatetime` + `Asia/Tehran`)
- **فرم‌ها و اعتبارسنجی ورودی شمسی:** `schedule/forms.py`
- **ویوهای صفحات و کنترل دسترسی:** `schedule/views.py` و `schedule/urls.py`
- **لایه API بیرونی:** `schedule/api.py`
- **پنل مدیریت:** `schedule/admin.py`
- **قالب‌های RTL:** `schedule/templates/schedule/*.html`

---

## ۳. چک‌لیست تست پیش از کامیت

```bash
# اجرای تمام تست‌های خودکار پروژه
USE_SQLITE=1 python manage.py test schedule

# بررسی نبود مایگریشن فراموش‌شده
USE_SQLITE=1 python manage.py makemigrations --check --dry-run

# بررسی سلامت کلی تنظیمات جنگو
USE_SQLITE=1 python manage.py check
```

---

## ۴. ایده‌ها و نقشه راه برای توسعه آینده (Roadmap)

در صورت نیاز به گسترش پروژه در فازهای بعدی، موارد زیر بیشترین ارزش را دارند و با معماری فعلی کاملاً سازگارند:

- **ورود دسته‌جمعی لیست سفید (CSV/Excel Import):** افزودن اکشن در `AllowedStudentAdmin` برای ایمپورت سریع لیست شماره‌های دانشجویی هر ورودی در ابتدای ترم.
- **خروجی تقویم استاندارد (`.ics` / iCalendar):** تولید فید شخصی یا عمومی با لینک توکن‌دار برای همگام‌سازی با Google Calendar / Apple Calendar.
- **اعلان تلگرام یا ایمیل:** اتصال به اندپوینت `/api/events?days_ahead=3` از طریق یک ربات جداگانه برای یادآوری خودکار امتحانات و تکالیف ۷۲ ساعت قبل از موعد.
- **جدول ثابت برنامه کلاسی هفتگی (Class Timetable):** افزودن مدل `WeeklyClassSlot` متصل به `CourseSection` (روز هفته، ساعت شروع/پایان، شماره کلاس) برای نمایش کنار امتحانات و تکالیف.
- **استخراج خودکار رویداد از عکس برنامه امتحانات:** افزودن ویو و فرم آپلود تصویر برگه برنامه/تابلو کلاس و استفاده از مدل چندوجهی برای پر کردن خودکار فرم تاریخ شمسی.
- **پوشش تست‌های CI:** افزودن GitHub Actions برای اجرای خودکار `python manage.py test` در هر Push یا Pull Request.
