from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo
import jdatetime

TEHRAN_TZ = ZoneInfo('Asia/Tehran')

PERSIAN_WEEKDAYS = [
    'شنبه',
    'یکشنبه',
    'دوشنبه',
    'سه‌شنبه',
    'چهارشنبه',
    'پنج‌شنبه',
    'جمعه',
]

PERSIAN_MONTHS = [
    '',
    'فروردین',
    'اردیبهشت',
    'خرداد',
    'تیر',
    'مرداد',
    'شهریور',
    'مهر',
    'آبان',
    'آذر',
    'دی',
    'بهمن',
    'اسفند',
]

_PERSIAN_DIGIT_MAP = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
_LATIN_TO_PERSIAN = str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')


def normalize_digits(text: str) -> str:
    return (text or '').translate(_PERSIAN_DIGIT_MAP).strip()


def to_persian_digits(value) -> str:
    return str(value).translate(_LATIN_TO_PERSIAN)


def today_jalali() -> jdatetime.date:
    now_tehran = datetime.now(TEHRAN_TZ)
    return jdatetime.date.fromgregorian(date=now_tehran.date())


def get_saturday_of_week(jdate: jdatetime.date) -> jdatetime.date:
    # در jdatetime، شنبه weekday()==0 و جمعه weekday()==6 است
    return jdate - jdatetime.timedelta(days=jdate.weekday())


def parse_jalali_date(date_str: str) -> jdatetime.date:
    cleaned = normalize_digits(date_str).replace('-', '/').replace('.', '/')
    parts = [p for p in cleaned.split('/') if p]
    if len(parts) != 3:
        raise ValueError('فرمت تاریخ شمسی باید به صورت YYYY/MM/DD باشد (مثلاً 1404/09/15).')
    year, month, day = (int(parts[0]), int(parts[1]), int(parts[2]))
    return jdatetime.date(year, month, day)


def parse_jalali_datetime(date_str: str, time_str: str = '08:00') -> datetime:
    jdate = parse_jalali_date(date_str)
    cleaned_time = normalize_digits(time_str or '08:00')
    tparts = cleaned_time.split(':')
    if len(tparts) != 2:
        raise ValueError('فرمت ساعت باید به صورت HH:MM باشد (مثلاً 14:30).')
    hour, minute = int(tparts[0]), int(tparts[1])
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError('ساعت واردشده معتبر نیست.')
    gdate = jdate.togregorian()
    return datetime(gdate.year, gdate.month, gdate.day, hour, minute, tzinfo=TEHRAN_TZ)


def to_tehran_datetime(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=TEHRAN_TZ)
    return dt.astimezone(TEHRAN_TZ)


def format_jalali_date(dt: datetime) -> str:
    local_dt = to_tehran_datetime(dt)
    jd = jdatetime.date.fromgregorian(date=local_dt.date())
    return f'{jd.year:04d}/{jd.month:02d}/{jd.day:02d}'


def format_jalali_datetime(dt: datetime) -> str:
    local_dt = to_tehran_datetime(dt)
    jd = jdatetime.date.fromgregorian(date=local_dt.date())
    return f'{jd.year:04d}/{jd.month:02d}/{jd.day:02d} {local_dt.hour:02d}:{local_dt.minute:02d}'


def build_jalali_week(saturday_jdate: jdatetime.date) -> list[dict]:
    today_j = today_jalali()
    days = []
    for i in range(7):
        jd = saturday_jdate + jdatetime.timedelta(days=i)
        gd = jd.togregorian()
        days.append({
            'index': i,
            'weekday_name': PERSIAN_WEEKDAYS[i],
            'jdate': jd,
            'jdate_str': f'{jd.year:04d}/{jd.month:02d}/{jd.day:02d}',
            'jdate_query': f'{jd.year:04d}-{jd.month:02d}-{jd.day:02d}',
            'day_num': jd.day,
            'month_name': PERSIAN_MONTHS[jd.month],
            'gdate': gd,
            'is_today': jd == today_j,
            'events': [],
        })
    return days


def week_bounds_aware(saturday_jdate: jdatetime.date) -> tuple[datetime, datetime]:
    start_g = saturday_jdate.togregorian()
    end_g = (saturday_jdate + jdatetime.timedelta(days=6)).togregorian()
    start_dt = datetime.combine(start_g, time.min, tzinfo=TEHRAN_TZ)
    end_dt = datetime.combine(end_g + timedelta(days=1), time.min, tzinfo=TEHRAN_TZ)
    return start_dt, end_dt
