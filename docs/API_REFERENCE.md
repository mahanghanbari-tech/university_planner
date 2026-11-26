# مستندات API فقط-خواندنی (Django Ninja Read-Only API)

لایه API پروژه با **Django Ninja** در مسیر `/api/` پیاده‌سازی شده و منحصراً **فقط-خواندنی (GET Only)** است.

- **مستندات تعاملی Swagger (پس از اجرای سرور):** `/api/docs`
- **قانون حریم خصوصی:** این API هیچ‌گاه یادآورهای خصوصی (`is_public=False`) یا اطلاعات محرمانه دانشجویان را برنمی‌گرداند.

---

## ۱. احراز هویت (API Key Authentication)

تمام اندپوینت‌های `/api/*` نیازمند یک کلید فعال از جدول `APIKey` هستند (قابل ساخت و مدیریت از مسیر `/admin/schedule/apikey/`). کلید را به یکی از دو روش زیر ارسال کنید:

1. **از طریق هدر HTTP (پیشنهادی):**
   ```http
   X-API-Key: upl_YOUR_GENERATED_KEY
   ```
2. **از طریق پارامتر کوئری (Query Parameter):**
   ```text
   GET /api/events?api_key=upl_YOUR_GENERATED_KEY
   ```

در صورت نبود کلید، اشتباه بودن یا غیرفعال بودن آن (`is_active=False`)، کد **HTTP `401 Unauthorized`** برگردانده می‌شود. ارسال هر متدی غیر از `GET` با کد **HTTP `405 Method Not Allowed`** رد می‌شود.

---

## ۲. اندپوینت‌ها

### ۲.۱. دریافت لیست کدهای ارائه درس
```http
GET /api/courses
```

#### نمونه پاسخ (`200 OK`)
```json
[
  {
    "id": 1,
    "code": "CS-201-01",
    "name": "ساختمان داده‌ها",
    "professor": "دکتر کریمی",
    "representatives_count": 2
  }
]
```

---

### ۲.۲. دریافت لیست رویدادهای عمومی
```http
GET /api/events
```

#### پارامترهای فیلتر (همگی اختیاری)
| پارامتر | نوع | مقادیر مجاز | توضیح |
| :--- | :--- | :--- | :--- |
| `course_code` | `string` | کد ارائه درس (مثلاً `CS-201-01`) | فیلتر دقیق بر اساس کد ارائه درس |
| `event_type` | `string` | `exam`, `assignment`, `announcement` | فیلتر نوع رویداد عمومی (مقدار `personal` خطای `400` می‌دهد) |
| `days_ahead` | `integer` | `0` تا `365` | فقط رویدادهای از لحظه حال (به وقت تهران) تا `N` روز آینده |

#### نمونه درخواست با `curl`
```bash
curl -H "X-API-Key: upl_YOUR_KEY"   "http://127.0.0.1:8000/api/events?course_code=CS-201-01&event_type=exam&days_ahead=30"
```

#### نمونه پاسخ (`200 OK`)
```json
[
  {
    "id": 12,
    "title": "امتحان میان‌ترم فصل ۱ تا ۳",
    "description": "تالار خوارزمی - همراه داشتن کارت دانشجویی الزامی است.",
    "event_type": "exam",
    "event_type_label": "امتحان / کوییز",
    "course_code": "CS-201-01",
    "course_name": "ساختمان داده‌ها",
    "professor": "دکتر کریمی",
    "author_name": "علی رضایی",
    "start_jalali": "1405/09/10 09:00",
    "start_jalali_date": "1405/09/10",
    "start_gregorian": "2026-12-01T09:00:00+03:30",
    "end_jalali": "1405/09/10 10:30",
    "end_gregorian": "2026-12-01T10:30:00+03:30"
  }
]
```

---

## ۳. کدهای وضعیت HTTP
- `200 OK`: درخواست موفق
- `400 Bad Request`: مقدار نامعتبر برای `event_type` یا خارج بودن `days_ahead` از بازه `0..365`
- `401 Unauthorized`: کلید API ارسال نشده، نامعتبر است یا غیرفعال شده است
- `405 Method Not Allowed`: تلاش برای استفاده از متدهای غیراز `GET` (مانند `POST`, `PUT`, `DELETE`)
