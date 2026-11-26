from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError


class AllowedStudent(models.Model):
    student_id = models.CharField(max_length=20, unique=True, verbose_name="شماره دانشجویی مجاز")
    cohort = models.CharField(max_length=10, blank=True, verbose_name="ورودی (مثلاً 1402)")
    note = models.CharField(max_length=100, blank=True, verbose_name="نام یا توضیح (اختیاری)")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاریخ ثبت")

    class Meta:
        verbose_name = "شماره دانشجویی مجاز"
        verbose_name_plural = "۱. لیست سفید شماره‌های دانشجویی"

    def __str__(self):
        return f"{self.student_id} ({self.cohort or 'بدون ورودی'})"


class CourseSection(models.Model):
    code = models.CharField(max_length=30, unique=True, verbose_name="کد ارائه درس")
    name = models.CharField(max_length=100, verbose_name="نام درس")
    professor = models.CharField(max_length=100, verbose_name="نام استاد")
    representatives = models.ManyToManyField(
        'User',
        blank=True,
        related_name='represented_courses',
        verbose_name="نماینده‌های این درس (حداکثر ۵ نفر)"
    )

    class Meta:
        verbose_name = "کد درس"
        verbose_name_plural = "۲. کدهای درس و نماینده‌ها"

    def __str__(self):
        return f"{self.name} - استاد {self.professor} (کد: {self.code})"


class User(AbstractUser):
    # نام کاربری (username) همان شماره دانشجویی خواهد بود
    cohort = models.CharField(max_length=10, blank=True, verbose_name="ورودی (مثلاً 1402)")
    enrolled_courses = models.ManyToManyField(
        CourseSection,
        blank=True,
        related_name='students',
        verbose_name="دروس انتخاب‌شده"
    )

    class Meta:
        verbose_name = "کاربر / دانشجو"
        verbose_name_plural = "۳. کاربران و دانشجویان"

    def __str__(self):
        full_name = self.get_full_name()
        if full_name:
            return f"{full_name} ({self.username})"
        return self.username


class Event(models.Model):
    EVENT_TYPES = [
        ('exam', 'امتحان / کوییز'),
        ('assignment', 'تکلیف / پروژه'),
        ('announcement', 'اطلاعیه / لاگ درسی'),
        ('personal', 'یادآور شخصی'),
    ]

    title = models.CharField(max_length=200, verbose_name="عنوان")
    description = models.TextField(blank=True, verbose_name="توضیحات")
    event_type = models.CharField(max_length=20, choices=EVENT_TYPES, default='assignment', verbose_name="نوع رویداد")
    is_public = models.BooleanField(default=False, verbose_name="عمومی برای کد درس؟")

    course = models.ForeignKey(
        CourseSection,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='events',
        verbose_name="کد درس مربوطه"
    )
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='events',
        verbose_name="ثبت‌کننده"
    )

    start_time = models.DateTimeField(verbose_name="تاریخ و ساعت شروع")
    end_time = models.DateTimeField(null=True, blank=True, verbose_name="تاریخ و ساعت پایان (اختیاری)")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان ایجاد")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="آخرین ویرایش")

    class Meta:
        verbose_name = "رویداد / تسک"
        verbose_name_plural = "۴. رویدادها و امتحان‌ها"
        ordering = ['start_time']

    def clean(self):
        if self.is_public and not self.course:
            raise ValidationError("رویداد عمومی حتماً باید به یک «کد درس» متصل باشد.")

    def __str__(self):
        scope = "عمومی" if self.is_public else "خصوصی"
        return f"[{scope}] {self.title} - توسط {self.author}"


class CorrectionReport(models.Model):
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name="رویداد مربوطه"
    )
    reporter = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='reports',
        verbose_name="گزارش‌دهنده"
    )
    message = models.TextField(verbose_name="متن تذکر / اصلاحیه")
    is_resolved = models.BooleanField(default=False, verbose_name="بررسی و اصلاح شد؟")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="زمان ثبت")

    class Meta:
        verbose_name = "گزارش اشتباه"
        verbose_name_plural = "۵. گزارش‌های تاریخ اشتباه"
        ordering = ['-created_at']

    def __str__(self):
        return f"تذکر روی «{self.event.title}» از {self.reporter}"