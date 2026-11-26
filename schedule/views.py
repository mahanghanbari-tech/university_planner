from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Q, Count
import jdatetime

from .forms import (
    StudentRegisterForm,
    PublicEventForm,
    PersonalReminderForm,
    CorrectionReportForm,
)
from .models import User, AllowedStudent, CourseSection, Event, CorrectionReport
from .jalali_utils import (
    today_jalali,
    get_saturday_of_week,
    parse_jalali_date,
    build_jalali_week,
    week_bounds_aware,
    to_tehran_datetime,
    PERSIAN_MONTHS,
)


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = StudentRegisterForm(request.POST)
        if form.is_valid():
            student_id = form.cleaned_data['student_id']
            allowed = AllowedStudent.objects.get(student_id=student_id)
            user = User.objects.create_user(
                username=student_id,
                password=form.cleaned_data['password1'],
                first_name=form.cleaned_data['first_name'].strip(),
                last_name=form.cleaned_data['last_name'].strip(),
                cohort=allowed.cohort,
            )
            login(request, user)
            messages.success(request, 'ثبت‌نام با موفقیت انجام شد! حالا کدهای درس این ترم خود را انتخاب کنید.')
            return redirect('select_courses')
    else:
        form = StudentRegisterForm()
    return render(request, 'schedule/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    error = None
    if request.method == 'POST':
        student_id = request.POST.get('student_id', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=student_id, password=password)
        if user is not None:
            login(request, user)
            return redirect('home')
        error = 'شماره دانشجویی یا رمز عبور اشتباه است.'
    return render(request, 'schedule/login.html', {'error': error})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect('login')


@login_required
def select_courses_view(request):
    all_courses = CourseSection.objects.all().order_by('name', 'code')
    enrolled_ids = set(request.user.enrolled_courses.values_list('id', flat=True))
    represented_ids = set(request.user.represented_courses.values_list('id', flat=True))

    if request.method == 'POST':
        selected_ids = request.POST.getlist('courses')
        courses_to_save = CourseSection.objects.filter(id__in=selected_ids)
        request.user.enrolled_courses.set(courses_to_save)
        messages.success(request, 'لیست کدهای درس انتخابی شما با موفقیت ذخیره شد.')
        return redirect('home')

    return render(request, 'schedule/select_courses.html', {
        'all_courses': all_courses,
        'enrolled_ids': enrolled_ids,
        'represented_ids': represented_ids,
    })


@login_required
def home_view(request):
    week_param = request.GET.get('week', '').strip()
    filter_mode = request.GET.get('filter', 'all').strip()
    if filter_mode not in ('all', 'public', 'personal'):
        filter_mode = 'all'

    today_j = today_jalali()
    if week_param:
        try:
            ref_jdate = parse_jalali_date(week_param)
        except ValueError:
            ref_jdate = today_j
    else:
        ref_jdate = today_j

    saturday_j = get_saturday_of_week(ref_jdate)
    prev_week_j = saturday_j - jdatetime.timedelta(days=7)
    next_week_j = saturday_j + jdatetime.timedelta(days=7)
    friday_j = saturday_j + jdatetime.timedelta(days=6)

    days = build_jalali_week(saturday_j)
    week_start_dt, week_end_dt = week_bounds_aware(saturday_j)

    enrolled_courses = list(request.user.enrolled_courses.all().order_by('name', 'code'))
    enrolled_ids = [c.id for c in enrolled_courses]
    represented_courses = list(request.user.represented_courses.all().order_by('name', 'code'))
    can_add_public = bool(represented_courses) or request.user.is_superuser

    # فیلتر رویدادها بر اساس دروس انتخابی دانشجو + یادآورهای خصوصی خودش
    if filter_mode == 'public':
        events_qs = Event.objects.filter(is_public=True, course_id__in=enrolled_ids)
    elif filter_mode == 'personal':
        events_qs = Event.objects.filter(is_public=False, author=request.user)
    else:
        events_qs = Event.objects.filter(
            Q(is_public=True, course_id__in=enrolled_ids) |
            Q(is_public=False, author=request.user)
        )

    events = (
        events_qs.filter(start_time__gte=week_start_dt, start_time__lt=week_end_dt)
        .select_related('course', 'author')
        .annotate(open_reports_count=Count('reports', filter=Q(reports__is_resolved=False)))
        .order_by('start_time')
    )

    days_by_gdate = {d['gdate']: d for d in days}
    for ev in events:
        local_dt = to_tehran_datetime(ev.start_time)
        ev.can_modify = ev.can_user_modify(request.user)
        day_bucket = days_by_gdate.get(local_dt.date())
        if day_bucket is not None:
            day_bucket['events'].append(ev)

    unresolved_for_me = CorrectionReport.objects.filter(
        event__author=request.user,
        is_resolved=False,
    ).count()

    week_range_label = (
        f'{saturday_j.day} {PERSIAN_MONTHS[saturday_j.month]} {saturday_j.year}'
        f' تا {friday_j.day} {PERSIAN_MONTHS[friday_j.month]} {friday_j.year}'
    )

    return render(request, 'schedule/home.html', {
        'days': days,
        'week_range_label': week_range_label,
        'prev_week_query': f'{prev_week_j.year:04d}-{prev_week_j.month:02d}-{prev_week_j.day:02d}',
        'next_week_query': f'{next_week_j.year:04d}-{next_week_j.month:02d}-{next_week_j.day:02d}',
        'current_week_query': f'{saturday_j.year:04d}-{saturday_j.month:02d}-{saturday_j.day:02d}',
        'filter_mode': filter_mode,
        'enrolled_courses': enrolled_courses,
        'represented_courses': represented_courses,
        'can_add_public': can_add_public,
        'unresolved_for_me': unresolved_for_me,
    })


@login_required
def create_public_event_view(request):
    if not request.user.is_superuser and not request.user.represented_courses.exists():
        raise PermissionDenied('فقط نماینده‌های کدهای درس اجازه ثبت رویداد عمومی را دارند.')

    initial = {}
    if request.GET.get('date'):
        initial['jalali_date'] = request.GET.get('date')

    if request.method == 'POST':
        form = PublicEventForm(request.POST, user=request.user)
        if form.is_valid():
            course = form.cleaned_data['course']
            if not request.user.is_superuser and not course.representatives.filter(pk=request.user.pk).exists():
                raise PermissionDenied('شما نماینده این کد درس نیستید.')
            Event.objects.create(
                title=form.cleaned_data['title'].strip(),
                description=form.cleaned_data['description'].strip(),
                event_type=form.cleaned_data['event_type'],
                is_public=True,
                course=course,
                author=request.user,
                start_time=form.cleaned_data['start_time'],
                end_time=form.cleaned_data['end_time'],
            )
            messages.success(request, 'رویداد عمومی با موفقیت برای کلاس ثبت شد.')
            return redirect('home')
    else:
        form = PublicEventForm(user=request.user, initial=initial)

    return render(request, 'schedule/event_form.html', {
        'form': form,
        'mode': 'public',
        'page_title': 'ثبت رویداد عمومی برای کد درس',
        'is_edit': False,
    })


@login_required
def create_personal_event_view(request):
    initial = {}
    if request.GET.get('date'):
        initial['jalali_date'] = request.GET.get('date')

    if request.method == 'POST':
        form = PersonalReminderForm(request.POST)
        if form.is_valid():
            Event.objects.create(
                title=form.cleaned_data['title'].strip(),
                description=form.cleaned_data['description'].strip(),
                event_type='personal',
                is_public=False,
                course=None,
                author=request.user,
                start_time=form.cleaned_data['start_time'],
                end_time=form.cleaned_data['end_time'],
            )
            messages.success(request, 'یادآور شخصی شما با موفقیت ثبت شد.')
            return redirect('home')
    else:
        form = PersonalReminderForm(initial=initial)

    return render(request, 'schedule/event_form.html', {
        'form': form,
        'mode': 'personal',
        'page_title': 'ثبت یادآور شخصی (خصوصی)',
        'is_edit': False,
    })


@login_required
def edit_event_view(request, event_id: int):
    event = get_object_or_404(Event, pk=event_id)
    if not event.can_user_modify(request.user):
        raise PermissionDenied('قفل مالکیت: فقط نویسنده اصلی رویداد یا مدیر کل اجازه ویرایش آن را دارد.')

    initial = {
        'title': event.title,
        'description': event.description,
        'jalali_date': event.start_jalali_date,
        'start_clock': event.start_clock,
        'end_jalali_date': event.end_jalali_date,
        'end_clock': event.end_clock,
    }

    if event.is_public:
        initial['course'] = event.course
        initial['event_type'] = event.event_type
        if request.method == 'POST':
            form = PublicEventForm(request.POST, user=request.user)
            if form.is_valid():
                course = form.cleaned_data['course']
                if not request.user.is_superuser and not course.representatives.filter(pk=request.user.pk).exists():
                    raise PermissionDenied('شما نماینده این کد درس نیستید.')
                event.title = form.cleaned_data['title'].strip()
                event.description = form.cleaned_data['description'].strip()
                event.event_type = form.cleaned_data['event_type']
                event.course = course
                event.start_time = form.cleaned_data['start_time']
                event.end_time = form.cleaned_data['end_time']
                event.save()
                messages.success(request, 'رویداد عمومی با موفقیت ویرایش شد.')
                return redirect('home')
        else:
            form = PublicEventForm(user=request.user, initial=initial)
        mode = 'public'
        page_title = 'ویرایش رویداد عمومی'
    else:
        if request.method == 'POST':
            form = PersonalReminderForm(request.POST)
            if form.is_valid():
                event.title = form.cleaned_data['title'].strip()
                event.description = form.cleaned_data['description'].strip()
                event.start_time = form.cleaned_data['start_time']
                event.end_time = form.cleaned_data['end_time']
                event.save()
                messages.success(request, 'یادآور شخصی با موفقیت ویرایش شد.')
                return redirect('home')
        else:
            form = PersonalReminderForm(initial=initial)
        mode = 'personal'
        page_title = 'ویرایش یادآور شخصی'

    return render(request, 'schedule/event_form.html', {
        'form': form,
        'mode': mode,
        'page_title': page_title,
        'is_edit': True,
        'event': event,
    })


@login_required
def delete_event_view(request, event_id: int):
    event = get_object_or_404(Event, pk=event_id)
    if not event.can_user_modify(request.user):
        raise PermissionDenied('قفل مالکیت: فقط نویسنده اصلی رویداد یا مدیر کل اجازه حذف آن را دارد.')
    if request.method == 'POST':
        event.delete()
        messages.success(request, 'رویداد با موفقیت حذف شد.')
    return redirect('home')


@login_required
def report_event_view(request, event_id: int):
    event = get_object_or_404(Event, pk=event_id, is_public=True)
    # فقط دانشجویان همان کد درس (یا نماینده/ادمین) می‌توانند گزارش ثبت کنند
    is_enrolled = request.user.enrolled_courses.filter(pk=event.course_id).exists()
    is_rep = event.course and event.course.representatives.filter(pk=request.user.pk).exists()
    if not (is_enrolled or is_rep or request.user.is_superuser):
        raise PermissionDenied('شما در این کد درس عضو نیستید.')

    if request.method == 'POST':
        form = CorrectionReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.event = event
            report.reporter = request.user
            report.save()
            messages.success(request, 'تذکر شما برای نویسنده رویداد ارسال شد.')
        else:
            messages.error(request, 'متن تذکر نمی‌تواند خالی باشد.')
    return redirect(request.POST.get('next') or 'home')


@login_required
def reports_list_view(request):
    if request.user.is_superuser:
        incoming_reports = CorrectionReport.objects.select_related('event', 'event__course', 'event__author', 'reporter')
    else:
        incoming_reports = CorrectionReport.objects.filter(
            event__author=request.user
        ).select_related('event', 'event__course', 'reporter')

    my_submitted_reports = CorrectionReport.objects.filter(
        reporter=request.user
    ).select_related('event', 'event__course', 'event__author')

    return render(request, 'schedule/reports.html', {
        'incoming_reports': incoming_reports,
        'my_submitted_reports': my_submitted_reports,
    })


@login_required
def resolve_report_view(request, report_id: int):
    report = get_object_or_404(CorrectionReport.objects.select_related('event'), pk=report_id)
    if not (report.event.author_id == request.user.id or request.user.is_superuser):
        raise PermissionDenied('فقط نویسنده رویداد یا مدیر کل می‌تواند وضعیت تذکر را به «حل شد» تغییر دهد.')
    if request.method == 'POST':
        report.is_resolved = True
        report.save(update_fields=['is_resolved'])
        messages.success(request, 'وضعیت تذکر به «حل شد» تغییر یافت.')
    return redirect('reports_list')
