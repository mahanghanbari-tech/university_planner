from django import forms
from .models import User, AllowedStudent, CourseSection, Event, CorrectionReport
from .jalali_utils import parse_jalali_datetime, today_jalali


class StudentRegisterForm(forms.Form):
    student_id = forms.CharField(max_length=20, label='شماره دانشجویی')
    first_name = forms.CharField(max_length=50, label='نام')
    last_name = forms.CharField(max_length=50, label='نام خانوادگی')
    password1 = forms.CharField(min_length=6, widget=forms.PasswordInput, label='رمز عبور (حداقل ۶ کاراکتر)')
    password2 = forms.CharField(min_length=6, widget=forms.PasswordInput, label='تکرار رمز عبور')

    def clean_student_id(self):
        student_id = self.cleaned_data['student_id'].strip()
        if not AllowedStudent.objects.filter(student_id=student_id).exists():
            raise forms.ValidationError(
                'این شماره دانشجویی در لیست مجاز ثبت نشده است. لطفاً با مدیر سایت تماس بگیرید.'
            )
        if User.objects.filter(username=student_id).exists():
            raise forms.ValidationError(
                'این شماره دانشجویی قبلاً ثبت‌نام کرده است. از بخش «ورود» وارد شوید.'
            )
        return student_id

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError('رمز عبور و تکرار آن با هم یکسان نیستند.')
        return cleaned_data


class BaseJalaliEventForm(forms.Form):
    title = forms.CharField(max_length=200, label='عنوان رویداد')
    description = forms.CharField(required=False, widget=forms.Textarea, label='توضیحات')
    jalali_date = forms.CharField(max_length=15, label='تاریخ شمسی شروع (مثلاً 1404/09/15)')
    start_clock = forms.CharField(max_length=5, initial='08:00', label='ساعت شروع (مثلاً 10:30)')
    end_jalali_date = forms.CharField(max_length=15, required=False, label='تاریخ شمسی پایان (اختیاری)')
    end_clock = forms.CharField(max_length=5, required=False, label='ساعت پایان (اختیاری)')

    def clean(self):
        cleaned = super().clean()
        jdate_str = cleaned.get('jalali_date', '')
        sclock_str = cleaned.get('start_clock', '08:00')
        try:
            start_dt = parse_jalali_datetime(jdate_str, sclock_str)
        except ValueError as exc:
            raise forms.ValidationError(str(exc))

        cleaned['start_time'] = start_dt

        end_jdate = (cleaned.get('end_jalali_date') or '').strip()
        end_clock = (cleaned.get('end_clock') or '').strip()
        if end_jdate or end_clock:
            target_date = end_jdate or jdate_str
            target_clock = end_clock or sclock_str
            try:
                end_dt = parse_jalali_datetime(target_date, target_clock)
            except ValueError as exc:
                raise forms.ValidationError(f'زمان پایان نامعتبر است: {exc}')
            if end_dt < start_dt:
                raise forms.ValidationError('زمان پایان نمی‌تواند پیش از زمان شروع باشد.')
            cleaned['end_time'] = end_dt
        else:
            cleaned['end_time'] = None

        return cleaned


class PublicEventForm(BaseJalaliEventForm):
    course = forms.ModelChoiceField(queryset=CourseSection.objects.none(), label='کد ارائه درس')
    event_type = forms.ChoiceField(choices=Event.PUBLIC_EVENT_TYPES, label='نوع رویداد عمومی')

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            if user.is_superuser:
                self.fields['course'].queryset = CourseSection.objects.all().order_by('name', 'code')
            else:
                self.fields['course'].queryset = user.represented_courses.all().order_by('name', 'code')
        if not self.is_bound and not self.initial.get('jalali_date'):
            td = today_jalali()
            self.initial['jalali_date'] = f'{td.year:04d}/{td.month:02d}/{td.day:02d}'


class PersonalReminderForm(BaseJalaliEventForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound and not self.initial.get('jalali_date'):
            td = today_jalali()
            self.initial['jalali_date'] = f'{td.year:04d}/{td.month:02d}/{td.day:02d}'


class CorrectionReportForm(forms.ModelForm):
    class Meta:
        model = CorrectionReport
        fields = ['message']
        labels = {'message': 'متن تذکر یا اصلاحیه پیشنهادی'}
