import secrets
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from .jalali_utils import format_jalali_date, format_jalali_datetime, to_tehran_datetime


def generate_api_key() -> str:
    return f'upl_{secrets.token_urlsafe(32)}'


class AllowedStudent(models.Model):
    student_id = models.CharField(max_length=20, unique=True, verbose_name='شماره دانشجویی مجاز')
    cohort = models.CharField(max_length=10, blank=True, verbose_name='ورودی (مثلاً 1402)')
    note = models.CharField(max_length=100, blank=True, verbose_name='نام یا توضیح (اختیاری)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ثبت')

    class Meta:
        verbose_name = 'شماره دانشجویی مجاز'
        verbose_name_plural = '۱. لیست سفید شماره‌های دانشجویی'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student_id} ({self.cohort or "بدون ورودی"})'


class CourseSection(models.Model):
    code = models.CharField(max_length=30, unique=True, verbose_name='کد ارائه درس')
    name = models.CharField(max_length=100, verbose_name='نام درس')
    professor = models.CharField(max_length=100, verbose_name='نام استاد')
    representatives = models.ManyToManyField(
        'User',
        blank=True,
        related_name='represented_courses',
        verbose_name='نماینده‌های این درس (حداکثر ۵ نفر)',
    )

    class Meta:
        verbose_name = 'کد درس'
        verbose_name_plural = '۲. کدهای درس و نماینده‌ها'
        ordering = ['name', 'code']

    def __str__(self):
        return f'{self.name} - استاد {self.professor} (کد: {self.code})'


class User(AbstractUser):
    cohort = models.CharField(max_length=10, blank=True, verbose_name='ورودی (مثلاً 1402)')
    enrolled_courses = models.ManyToManyField(
        CourseSection,
        blank=True,
        related_name='students',
        verbose_name='دروس انتخاب‌شده',
    )

    class Meta:
        verbose_name = 'کاربر / دانشجو'
        verbose_name_plural = '۳. کاربران و دانشجویان'

    def display_name(self) -> str:
        full_name = self.get_full_name().strip()
        return full_name or self.username

    def __str__(self):
        full_name = self.get_full_name().strip()
        if full_name:
            return f'{full_name} ({self.username})'
        return self.username


class Event(models.Model):
    EVENT_TYPES = [
        ('exam', 'امتحان / کوییز'),
        ('assignment', 'تکلیف / پروژه'),
        ('announcement', 'اطلاعیه / لاگ درسی'),
        ('personal', 'یادآور شخصی'),
    ]

    PUBLIC_EVENT_TYPES = [
        ('exam', 'امتحان / کوییز'),
        ('assignment', 'تکلیف / پروژه'),
        ('announcement', 'اطلاعیه / لاگ درسی'),
    ]

    title = models.CharField(max_length=200, verbose_name='عنوان')
    description = models.TextField(blank=True, verbose_name='توضیحات')
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, default='assignment', verbose_name='نوع رویداد')
    is_public = models.BooleanField(default=False, verbose_name='عمومی برای کد درس؟')
    course = models.ForeignKey(
        CourseSection,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='events',
        verbose_name='کد درس مربوطه',
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='events',
        verbose_name='ثبت‌کننده',
    )
    start_time = models.DateTimeField(verbose_name='تاریخ و ساعت شروع')
    end_time = models.DateTimeField(null=True, blank=True, verbose_name='تاریخ و ساعت پایان (اختیاری)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='زمان ایجاد')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='آخرین ویرایش')

    class Meta:
        verbose_name = 'رویداد / تسک'
        verbose_name_plural = '۴. رویدادها و امتحان‌ها'
        ordering = ['start_time']

    def clean(self):
        if self.is_public:
            if not self.course:
                raise ValidationError('رویداد عمومی حتماً باید به یک «کد درس» متصل باشد.')
            if self.event_type == 'personal':
                raise ValidationError('رویداد عمومی نمی‌تواند از نوع «یادآور شخصی» باشد.')
        else:
            self.event_type = 'personal'
        if self.end_time and self.start_time and self.end_time < self.start_time:
            raise ValidationError('زمان پایان نمی‌تواند پیش از زمان شروع باشد.')

    def can_user_modify(self, user: User) -> bool:
        if not user or not user.is_authenticated:
            return False
        if not self.is_public:
            # یادآور شخصی فقط توسط خود دانشجو قابل مشاهده/ویرایش/حذف است
            return self.author_id == user.id
        # قفل مالکیت رویداد عمومی: فقط نویسنده اصلی یا ادمین کل (superuser)
        return self.author_id == user.id or user.is_superuser

    @property
    def start_jalali_date(self) -> str:
        return format_jalali_date(self.start_time)

    @property
    def start_jalali_str(self) -> str:
        return format_jalali_datetime(self.start_time)

    @property
    def start_clock(self) -> str:
        local_dt = to_tehran_datetime(self.start_time)
        return f'{local_dt.hour:02d}:{local_dt.minute:02d}'

    @property
    def end_jalali_date(self) -> str:
        return format_jalali_date(self.end_time) if self.end_time else ''

    @property
    def end_jalali_str(self) -> str:
        return format_jalali_datetime(self.end_time) if self.end_time else ''

    @property
    def end_clock(self) -> str:
        if not self.end_time:
            return ''
        local_dt = to_tehran_datetime(self.end_time)
        return f'{local_dt.hour:02d}:{local_dt.minute:02d}'

    def __str__(self):
        scope = 'عمومی' if self.is_public else 'خصوصی'
        return f'[{scope}] {self.title} - توسط {self.author}'


class CorrectionReport(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name='رویداد مربوطه',
    )
    reporter = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name='گزارش‌دهنده',
    )
    message = models.TextField(verbose_name='متن تذکر / اصلاحیه')
    is_resolved = models.BooleanField(default=False, verbose_name='بررسی و اصلاح شد؟')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='زمان ثبت')

    class Meta:
        verbose_name = 'گزارش اشتباه'
        verbose_name_plural = '۵. گزارش‌های تاریخ اشتباه'
        ordering = ['-created_at']

    def __str__(self):
        return f'تذکر روی «{self.event.title}» از {self.reporter}'


class APIKey(models.Model):
    name = models.CharField(max_length=100, verbose_name='نام سرویس یا سایت متصل')
    key = models.CharField(
        max_length=64,
        unique=True,
        default=generate_api_key,
        verbose_name='کلید امنیتی (API Key)',
    )
    is_active = models.BooleanField(default=True, verbose_name='فعال است؟')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')
    last_used_at = models.DateTimeField(null=True, blank=True, verbose_name='آخرین استفاده')

    class Meta:
        verbose_name = 'کلید API'
        verbose_name_plural = '۶. کلیدهای دسترسی API فقط-خواندنی'
        ordering = ['-created_at']

    def __str__(self):
        status = 'فعال' if self.is_active else 'غیرفعال'
        return f'{self.name} ({status})'


@receiver(m2m_changed, sender=CourseSection.representatives.through)
def enforce_max_five_representatives(sender, instance, action, pk_set, **kwargs):
    if action == 'pre_add' and pk_set:
        existing_ids = set(instance.representatives.values_list('pk', flat=True))
        if len(existing_ids | set(pk_set)) > 5:
            raise ValidationError('برای هر کد درس حداکثر ۵ نماینده می‌توانید انتخاب کنید.')
