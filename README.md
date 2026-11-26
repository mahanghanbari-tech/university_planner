# برنامه‌ریز و تقویم هفتگی دانشگاهی (University Planner)

وب‌اپلیکیشن اختصاصی مدیریت برنامه هفتگی دانشگاهی با تقویم تمام‌شمسی (شنبه تا جمعه)، احراز هویت لیست سفید با شماره دانشجویی، مدیریت کدهای ارائه درس، محدودیت حداکثر ۵ نماینده برای هر درس، قفل مالکیت، سیستم گزارش خطا و API فقط-خواندنی با Django Ninja.

## نصب و راه‌اندازی (Python 3.13 + PostgreSQL)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# اطلاعات دیتابیس PostgreSQL و کلید امنیتی را در فایل .env تنظیم کنید
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## لایه API فقط-خواندنی (Django Ninja)

کلید API را از پنل مدیریت (`/admin/schedule/apikey/`) بسازید و از طریق هدر `X-API-Key` یا پارامتر `api_key` ارسال کنید:

- `GET /api/courses` — دریافت لیست کدهای ارائه درس
- `GET /api/events?course_code=CS-201&event_type=exam&days_ahead=30` — دریافت رویدادهای عمومی (همراه با تاریخ شمسی، میلادی، کد درس، استاد و نام ثبت‌کننده؛ بدون افشای یادآورهای خصوصی)
