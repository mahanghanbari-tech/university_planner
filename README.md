# برنامه‌ریز و تقویم هفتگی دانشگاهی (University Planner)

وب‌اپلیکیشن اختصاصی و خصوصی مدیریت برنامه هفتگی دانشگاهی با **تقویم تمام‌شمسی (شنبه تا جمعه)**، احراز هویت مبتنی بر **لیست سفید شماره دانشجویی**، تفکیک دقیق دروس بر اساس **کد ارائه درس (CourseSection)**، سیستم **نماینده‌های کلاس (حداکثر ۵ نفر)** با **قفل مالکیت**، **گزارش خطا و تذکر**، **یادآورهای کاملاً خصوصی** و **API فقط-خواندنی (Django Ninja)** با کلید امنیتی.

---

## مستندات کامل پروژه

برای آشنایی کامل با معماری، چالش‌ها، تصمیمات فنی و نحوه ادامه توسعه (چه برای برنامه‌نویسان و چه برای ابزارها و ایجنت‌های هوش مصنوعی)، مستندات زیر را مطالعه کنید:

| سند | توضیح |
| :--- | :--- |
| [معماری فنی و ساختار سیستم (`docs/ARCHITECTURE.md`)](docs/ARCHITECTURE.md) | استک فنی، نقشه فایل‌ها، مدل‌های دیتابیس، ماتریس دسترسی‌ها و موتور تقویم شمسی |
| [چالش‌ها، مشکلات و تصمیمات فنی (`docs/CHALLENGES_AND_DECISIONS.md`)](docs/CHALLENGES_AND_DECISIONS.md) | شرح دقیق چالش‌های واقعی پروژه، علت هر تصمیم معماری و راهکار پیاده‌سازی‌شده |
| [مستند کامل API فقط-خواندنی (`docs/API_REFERENCE.md`)](docs/API_REFERENCE.md) | راهنمای احراز هویت با `X-API-Key` / `api_key`، اندپوینت‌ها، فیلترها و نمونه کدها |
| [راهنمای تحویل پروژه برای هوش مصنوعی و توسعه‌دهندگان (`docs/AI_CONTEXT.md`)](docs/AI_CONTEXT.md) | قوانین غیرقابل نقض (Invariants)، چک‌لیست تست و نقشه راه توسعه آینده |

---

## استک فنی (Tech Stack)

- **زبان و فریمورک بک‌اند:** Python 3.13 و Django
- **لایه API:** Django Ninja (فقط-خواندنی / `GET` تنها)
- **دیتابیس:** PostgreSQL با درایور `psycopg[binary]` (همراه با گزینه اختیاری `USE_SQLITE=1` برای تست سریع محلی)
- **تقویم و تاریخ شمسی:** `jdatetime` + منطقه زمانی `Asia/Tehran`
- **فرانت‌اند:** Django Templates (HTML) + Tailwind CSS (CDN) + JavaScript خالص، کاملاً راست‌به‌چپ (RTL) با فونت فارسی `Vazirmatn`

---

## نصب و راه‌اندازی سریع (Local Development)

### ۱. ایجاد محیط مجازی و نصب وابستگی‌ها
```bash
python3.13 -m venv .venv
source .venv/bin/activate   # در ویندوز: .venv\Scripts\activate
pip install -r requirements.txt
```

### ۲. تنظیم متغیرهای محیطی (`.env`)
```bash
cp .env.example .env
```
سپس مقادیر دیتابیس PostgreSQL (`POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT`) و `DJANGO_SECRET_KEY` را در فایل `.env` تنظیم کنید.
> **نکته:** برای تست سریع بدون نصب PostgreSQL می‌توانید در فایل `.env` مقدار `USE_SQLITE=1` قرار دهید.

### ۳. اجرای مایگریشن‌ها و ساخت مدیر کل (Superuser)
```bash
python manage.py migrate
python manage.py createsuperuser
```

### ۴. اجرای سرور و تست‌ها
```bash
python manage.py test schedule
python manage.py runserver
```

سپس وارد `/admin/` شوید و موارد اولیه زیر را تعریف کنید:
1. **لیست سفید شماره‌های دانشجویی (`AllowedStudent`)** به همراه ورودی (Cohort)
2. **کدهای ارائه درس (`CourseSection`)** شامل کد درس، نام درس، نام استاد و حداکثر ۵ نماینده
3. **کلیدهای API (`APIKey`)** برای اتصال سایت‌ها یا ربات‌های بیرونی به `/api/courses` و `/api/events`

---

## ساختار کلی مخزن

```text
university_planner/
├── config/
│   ├── settings.py          # تنظیمات Django، PostgreSQL، فارسی‌سازی و Asia/Tehran
│   ├── urls.py              # مسیریابی /admin/، /api/ (Django Ninja) و / (schedule)
│   ├── asgi.py / wsgi.py
├── schedule/
│   ├── models.py            # AllowedStudent, CourseSection, User, Event, CorrectionReport, APIKey + سیگنال سقف ۵ نماینده
│   ├── admin.py             # پنل ادمین فارسی با اعتبارسنجی ۵ نماینده و مخفی‌سازی یادآورهای خصوصی
│   ├── forms.py             # فرم‌های ثبت‌نام لیست سفید، رویداد عمومی/خصوصی با تاریخ شمسی و تذکر
│   ├── views.py             # منطق تقویم هفتگی، انتخاب واحد، قفل مالکیت و مدیریت تذکرها
│   ├── urls.py              # آدرس‌های وب‌اپلیکیشن
│   ├── api.py               # لایه API فقط-خواندنی با Django Ninja و احراز هویت کلید امنیتی
│   ├── jalali_utils.py      # ابزارهای محاسبه هفته شنبه تا جمعه و تبدیل تاریخ شمسی/میلادی
│   ├── tests.py             # تست‌های خودکار واحد و یکپارچه
│   ├── migrations/          # مایگریشن‌های دیتابیس (0001 و 0002)
│   └── templates/schedule/  # قالب‌های HTML راست‌به‌چپ با Tailwind و فونت Vazirmatn
├── docs/                    # مستندات کامل معماری، چالش‌ها، API و راهنمای هوش مصنوعی
├── requirements.txt
├── .env.example
└── manage.py
```
