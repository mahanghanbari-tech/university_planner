from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django import forms
from django.core.exceptions import ValidationError
from .models import AllowedStudent, CourseSection, User, Event, CorrectionReport


@admin.register(AllowedStudent)
class AllowedStudentAdmin(admin.ModelAdmin):
    list_display = ('student_id', 'cohort', 'note', 'created_at')
    search_fields = ('student_id', 'note', 'cohort')
    list_filter = ('cohort',)


class CourseSectionForm(forms.ModelForm):
    class Meta:
        model = CourseSection
        fields = '__all__'

    def clean_representatives(self):
        reps = self.cleaned_data.get('representatives')
        if reps and reps.count() > 5:
            raise ValidationError("برای هر کد درس حداکثر ۵ نماینده می‌توانید انتخاب کنید!")
        return reps


@admin.register(CourseSection)
class CourseSectionAdmin(admin.ModelAdmin):
    form = CourseSectionForm
    list_display = ('code', 'name', 'professor', 'rep_count')
    search_fields = ('code', 'name', 'professor')
    filter_horizontal = ('representatives',)

    @admin.display(description="تعداد نماینده")
    def rep_count(self, obj):
        return obj.representatives.count()


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'first_name', 'last_name', 'cohort', 'is_staff')
    search_fields = ('username', 'first_name', 'last_name')
    list_filter = ('cohort', 'is_staff')
    filter_horizontal = ('enrolled_courses', 'groups', 'user_permissions')
    fieldsets = UserAdmin.fieldsets + (
        ('اطلاعات دانشگاهی', {'fields': ('cohort', 'enrolled_courses')}),
    )


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'event_type', 'is_public', 'course', 'author', 'start_time')
    list_filter = ('is_public', 'event_type', 'course')
    search_fields = ('title', 'description', 'author__username')


@admin.register(CorrectionReport)
class CorrectionReportAdmin(admin.ModelAdmin):
    list_display = ('event', 'reporter', 'is_resolved', 'created_at')
    list_filter = ('is_resolved',)
    search_fields = ('message', 'event__title')