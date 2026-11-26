# معماری فنی و مشخصات سیستم (Technical Architecture)

این سند تصویر دقیق و کاملی از ساختار فنی، مدل داده، قوانین کسب‌وکار (Business Invariants)، جریان‌های احراز هویت و منطق تقویم شمسی در پروژه **University Planner** ارائه می‌دهد.

---

## ۱. نمای کلی معماری

پروژه با معماری **Monolithic Modular Django** طراحی شده است و از دو سطح دسترسی کاملاً مجزا پشتیبانی می‌کند:

1. **وب‌اپلیکیشن خصوصی دانشجویان (`schedule/views.py` + `schedule/templates/schedule/`)**
   - مبتنی بر Session Authentication جنگو و CSRF Protection
   - تمامی صفحات (به‌جز `/login/` و `/register/`) با دکوراتور `@login_required` محافظت شده‌اند.
   - رندر سمت سرور (SSR) با قالب‌های HTML راست‌به‌چپ (`dir="rtl" lang="fa"`)، استایل Tailwind CDN و فونت `Vazirmatn`.

2. **لایه API فقط-خواندنی برای سرویس‌های بیرونی (`schedule/api.py`)**
   - پیاده‌سازی‌شده با `Django Ninja` در مسیر `/api/`.
   - منحصراً متد `GET` (بدون هیچ اندپوینت نوشتنی).
   - احراز هویت اختصاصی با مدل `APIKey` (قابل مدیریت در پنل ادمین) از طریق هدر `X-API-Key` یا پارامتر `api_key`.
   - فقط داده‌های عمومی (`CourseSection` و `Event(is_public=True)`) را برمی‌گرداند.

---

## ۲. مدل‌های دیتابیس (`schedule/models.py`)

### ۲.۱. `AllowedStudent` (لیست سفید شماره‌های دانشجویی)
| فیلد | نوع | توضیح |
| :--- | :--- | :--- |
| `student_id` | `CharField(max_length=20, unique=True)` | شماره دانشجویی مجاز برای ثبت‌نام |
| `cohort` | `CharField(max_length=10, blank=True)` | ورودی دانشجو (مثلاً `1402`) که هنگام ثبت‌نام به پروفایل منتقل می‌شود |
| `note` | `CharField(max_length=100, blank=True)` | یادداشت یا نام دانشجو برای مدیریت راحت‌تر توسط ادمین |
| `created_at` | `DateTimeField(auto_now_add=True)` | زمان ثبت در لیست سفید |

### ۲.۲. `CourseSection` (کد ارائه درس)
| فیلد | نوع | توضیح |
| :--- | :--- | :--- |
| `code` | `CharField(max_length=30, unique=True)` | کد یکتای ارائه درس (مثلاً `CS-201-01`) |
| `name` | `CharField(max_length=100)` | نام درس |
| `professor` | `CharField(max_length=100)` | نام استاد ارائه‌دهنده این گروه |
| `representatives` | `ManyToManyField('User', related_name='represented_courses')` | نماینده‌های این کد درس (**سقف سخت ۵ نفر**) |

### ۲.۳. `User` (مدل کاربر سفارشی — `AUTH_USER_MODEL = 'schedule.User'`)
ارث‌بری از `AbstractUser`:
- `username`: دقیقاً همان **شماره دانشجویی** است.
- `cohort`: ورودی دانشجو (کپی‌شده از `AllowedStudent.cohort` هنگام ثبت‌نام).
- `enrolled_courses`: رابطه `ManyToManyField` با `CourseSection` برای ذخیره انتخاب واحد ترم جاری.
- متد کمکی `display_name()`: نام و نام خانوادگی کامل را برمی‌گرداند و در صورت خالی بودن، شماره دانشجویی را نمایش می‌دهد.

### ۲.۴. `Event` (رویداد عمومی کلاس یا یادآور شخصی)
| فیلد | نوع | توضیح |
| :--- | :--- | :--- |
| `title` | `CharField(max_length=200)` | عنوان رویداد |
| `description` | `TextField(blank=True)` | توضیحات تکمیلی (شماره کلاس، مباحث و ...) |
| `event_type` | `CharField(choices=EVENT_TYPES)` | یکی از ۴ مقدار: `exam`, `assignment`, `announcement`, `personal` |
| `is_public` | `BooleanField(default=False)` | `True` برای رویداد عمومی کد درس؛ `False` برای یادآور شخصی |
| `course` | `ForeignKey(CourseSection, null=True, blank=True)` | برای رویداد عمومی **الزامی**؛ برای یادآور شخصی `None` |
| `author` | `ForeignKey(User, on_delete=CASCADE)` | نویسنده و مالک اصلی رویداد |
| `start_time` | `DateTimeField` | زمان شروع به صورت Timezone-aware (`Asia/Tehran`) |
| `end_time` | `DateTimeField(null=True, blank=True)` | زمان پایان اختیاری |
| `created_at` / `updated_at` | `DateTimeField` | زمان ایجاد و آخرین ویرایش |

### ۲.۵. `CorrectionReport` (گزارش تاریخ اشتباه / تذکر)
| فیلد | نوع | توضیح |
| :--- | :--- | :--- |
| `event` | `ForeignKey(Event, related_name='reports')` | رویداد عمومی مورد اعتراض/تذکر |
| `reporter` | `ForeignKey(User, related_name='reports')` | دانشجوی ثبت‌کننده تذکر |
| `message` | `TextField` | متن تذکر یا تاریخ صحیح پیشنهادی |
| `is_resolved` | `BooleanField(default=False)` | وضعیت بررسی و اصلاح توسط نویسنده رویداد |
| `created_at` | `DateTimeField(auto_now_add=True)` | زمان ثبت تذکر |

### ۲.۶. `APIKey` (کلید دسترسی API فقط-خواندنی)
| فیلد | نوع | توضیح |
| :--- | :--- | :--- |
| `name` | `CharField(max_length=100)` | نام سرویس یا سایت متصل |
| `key` | `CharField(max_length=64, unique=True)` | کلید تصادفی امن تولیدشده با `secrets.token_urlsafe(32)` و پیشوند `upl_` |
| `is_active` | `BooleanField(default=True)` | امکان فعال/غیرفعال‌سازی آنی کلید از پنل ادمین |
| `created_at` / `last_used_at` | `DateTimeField` | تاریخ ساخت و زمان آخرین استفاده |

---

## ۳. ماتریس دسترسی و قوانین امنیتی (Authorization Matrix)

| عملیات | کاربر مهمان | دانشجوی عادی | نماینده درس (نویسنده) | نماینده دیگر همان درس | مدیر کل (`is_superuser`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| مشاهده `/login/` و `/register/` | بله | ریدایرکت به `/` | ریدایرکت به `/` | ریدایرکت به `/` | ریدایرکت به `/` |
| مشاهده تقویم و انتخاب واحد | خیر (ریدایرکت) | بله | بله | بله | بله |
| ثبت یادآور شخصی | خیر | بله (فقط برای خودش) | بله (فقط برای خودش) | بله (فقط برای خودش) | بله (فقط برای خودش) |
| مشاهده/ویرایش/حذف یادآور شخصی دیگران | خیر | **خیر (403)** | **خیر (403)** | **خیر (403)** | **خیر (403 در نمای عادی و مخفی در Admin)** |
| ثبت رویداد عمومی برای یک کد درس | خیر | خیر (403) | بله (فقط دروس نمایندگی خودش) | بله (فقط دروس نمایندگی خودش) | بله (همه دروس) |
| ویرایش/حذف رویداد عمومی | خیر | خیر (403) | **بله (مالک اصلی)** | **خیر (403 — قفل مالکیت)** | **بله** |
| ثبت `CorrectionReport` روی رویداد عمومی | خیر | بله (اگر عضو آن کد درس باشد) | بله | بله | بله |
| تغییر وضعیت تذکر به «حل شد» | خیر | خیر (403) | **بله (نویسنده رویداد)** | خیر (403) | **بله** |
| مدیریت لیست سفید، کد درس، سقف ۵ نماینده و `APIKey` | خیر | خیر | خیر | خیر | بله (`/admin/`) |

---

## ۴. موتور تقویم شمسی (`schedule/jalali_utils.py`)

به‌جای استفاده از کتابخانه‌های تقویم میلادی در فرانت‌اند، کل محاسبات هفته در سمت سرور و با کتابخانه `jdatetime` انجام می‌شود:

- **منطقه زمانی مرجع:** تمام تاریخ‌ها با `zoneinfo.ZoneInfo('Asia/Tehran')` همگام می‌شوند تا تغییر روز در نیمه‌شب ایران دقیق باشد.
- **نرمال‌سازی ارقام:** تابع `normalize_digits` ارقام فارسی (`۰-۹`) و عربی (`٠-٩`) را به لاتین تبدیل می‌کند تا کاربر بتواند تاریخ شمسی را با هر صفحه‌کلیدی وارد کند.
- **ساخت هفته شنبه تا جمعه:** در `jdatetime`، مقدار `weekday()` برای شنبه برابر `0` و برای جمعه برابر `6` است؛ تابع `get_saturday_of_week(jdate)` دقیقاً ابتدای هفته شمسی را محاسبه کرده و `build_jalali_week` آرایه ۷ روزه را تولید می‌کند.
- **بازه کوئری دیتابیس:** تابع `week_bounds_aware(saturday_jdate)` شروع شنبه ساعت `00:00` تا شروع شنبه بعدی ساعت `00:00` را به `datetime` استاندارد با `Asia/Tehran` تبدیل می‌کند تا کوئری `Event.objects.filter(start_time__gte=..., start_time__lt=...)` کاملاً ایندکس‌پذیر و بدون خطای اختلاف ساعت باشد.

---

## ۵. نقشه مسیرها (URL Routing)

| مسیر | ویو / هندلر | توضیح |
| :--- | :--- | :--- |
| `/` | `schedule.views.home_view` | تقویم هفتگی ۷ روزه با `?week=YYYY-MM-DD&filter=all\|public\|personal` |
| `/login/` | `schedule.views.login_view` | ورود با شماره دانشجویی و رمز عبور |
| `/register/` | `schedule.views.register_view` | ثبت‌نام با بررسی `AllowedStudent` |
| `/logout/` | `schedule.views.logout_view` | خروج (فقط با متد `POST`) |
| `/courses/` | `schedule.views.select_courses_view` | صفحه انتخاب واحد و جستجوی کدهای ارائه درس |
| `/events/public/new/` | `schedule.views.create_public_event_view` | ثبت رویداد عمومی (محدود به نماینده‌های درس و ادمین) |
| `/events/personal/new/` | `schedule.views.create_personal_event_view` | ثبت یادآور خصوصی دانشجو |
| `/events/<id>/edit/` | `schedule.views.edit_event_view` | ویرایش رویداد با اعمال قفل مالکیت |
| `/events/<id>/delete/` | `schedule.views.delete_event_view` | حذف رویداد (فقط `POST` + قفل مالکیت) |
| `/events/<id>/report/` | `schedule.views.report_event_view` | ثبت گزارش خطا/تذکر روی رویداد عمومی |
| `/reports/` | `schedule.views.reports_list_view` | صندوق تذکرهای دریافتی (برای نویسنده) و ارسالی (برای دانشجو) |
| `/reports/<id>/resolve/` | `schedule.views.resolve_report_view` | تغییر وضعیت تذکر به «حل شد» |
| `/api/courses` | `schedule.api.list_courses` | API فقط-خواندنی لیست کدهای درس |
| `/api/events` | `schedule.api.list_public_events` | API فقط-خواندنی رویدادهای عمومی |
| `/admin/` | Django Admin | پنل مدیریت کامل |
