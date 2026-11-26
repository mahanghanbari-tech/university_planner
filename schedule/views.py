from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .forms import StudentRegisterForm
from .models import User, AllowedStudent, CourseSection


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
            messages.success(request, "ثبت‌نام با موفقیت انجام شد! حالا درس‌های این ترم خود را انتخاب کنید.")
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
        else:
            error = "شماره دانشجویی یا رمز عبور اشتباه است."

    return render(request, 'schedule/login.html', {'error': error})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
    return redirect('login')


@login_required
def select_courses_view(request):
    all_courses = CourseSection.objects.all().order_by('name', 'code')
    enrolled_ids = set(request.user.enrolled_courses.values_list('id', flat=True))

    if request.method == 'POST':
        selected_ids = request.POST.getlist('courses')
        courses_to_save = CourseSection.objects.filter(id__in=selected_ids)
        request.user.enrolled_courses.set(courses_to_save)
        messages.success(request, "لیست دروس شما با موفقیت ذخیره شد.")
        return redirect('home')

    return render(request, 'schedule/select_courses.html', {
        'all_courses': all_courses,
        'enrolled_ids': enrolled_ids,
    })


@login_required
def home_view(request):
    # صفحه موقت داشبورد (در قدم ۴ این صفحه تبدیل به تقویم هفتگی کامل می‌شود)
    enrolled_courses = request.user.enrolled_courses.all().order_by('name')
    represented_ids = set(request.user.represented_courses.values_list('id', flat=True))

    return render(request, 'schedule/home.html', {
        'enrolled_courses': enrolled_courses,
        'represented_ids': represented_ids,
    })