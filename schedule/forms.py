from django import forms
from .models import User, AllowedStudent


class StudentRegisterForm(forms.Form):
    student_id = forms.CharField(max_length=20, label="شماره دانشجویی")
    first_name = forms.CharField(max_length=50, label="نام")
    last_name = forms.CharField(max_length=50, label="نام خانوادگی")
    password1 = forms.CharField(min_length=6, widget=forms.PasswordInput, label="رمز عبور (حداقل ۶ کاراکتر)")
    password2 = forms.CharField(min_length=6, widget=forms.PasswordInput, label="تکرار رمز عبور")

    def clean_student_id(self):
        student_id = self.cleaned_data['student_id'].strip()

        # ۱. بررسی وجود شماره در لیست سفید
        if not AllowedStudent.objects.filter(student_id=student_id).exists():
            raise forms.ValidationError(
                "این شماره دانشجویی در لیست مجاز ثبت نشده است. لطفاً با مدیر سایت تماس بگیرید."
            )

        # ۲. بررسی تکراری نبودن ثبت‌نام
        if User.objects.filter(username=student_id).exists():
            raise forms.ValidationError(
                "این شماره دانشجویی قبلاً ثبت‌نام کرده است. از بخش «ورود» وارد شوید."
            )

        return student_id

    def clean(self):
        cleaned_data = super().clean()
        p1 = cleaned_data.get('password1')
        p2 = cleaned_data.get('password2')
        if p1 and p2 and p1 != p2:
            raise forms.ValidationError("رمز عبور و تکرار آن با هم یکسان نیستند.")
        return cleaned_data