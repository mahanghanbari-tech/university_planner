from django.test import TestCase, Client
from django.urls import reverse
from django.core.exceptions import ValidationError
from .models import AllowedStudent, CourseSection, User, Event, CorrectionReport, APIKey
from .jalali_utils import parse_jalali_datetime


class UniversityPlannerTests(TestCase):
    def setUp(self):
        self.client = Client()
        AllowedStudent.objects.create(student_id='40210001', cohort='1402')
        AllowedStudent.objects.create(student_id='40210002', cohort='1402')

        self.rep1 = User.objects.create_user(username='40210001', password='password123', first_name='علی', last_name='رضایی', cohort='1402')
        self.rep2 = User.objects.create_user(username='40210002', password='password123', first_name='سارا', last_name='محمدی', cohort='1402')
        self.admin_user = User.objects.create_superuser(username='admin', password='adminpassword', email='admin@example.com')

        self.course = CourseSection.objects.create(code='CS-201-01', name='ساختمان داده‌ها', professor='دکتر کریمی')
        self.course.representatives.add(self.rep1, self.rep2)
        self.rep1.enrolled_courses.add(self.course)
        self.rep2.enrolled_courses.add(self.course)

    def test_private_site_requires_login(self):
        res = self.client.get(reverse('home'))
        self.assertEqual(res.status_code, 302)
        self.assertIn('/login/', res['Location'])

    def test_whitelist_registration_rejects_unknown_student(self):
        res = self.client.post(reverse('register'), {
            'student_id': '99999999',
            'first_name': 'تست',
            'last_name': 'کاربر',
            'password1': 'secret123',
            'password2': 'secret123',
        })
        self.assertEqual(res.status_code, 200)
        self.assertFalse(User.objects.filter(username='99999999').exists())

    def test_max_five_representatives_enforced(self):
        extra_users = [
            User.objects.create_user(username=f'4021001{i}', password='password123')
            for i in range(4)
        ]
        # 2 reps already exist -> adding 3 more reaches 5 (OK)
        self.course.representatives.add(*extra_users[:3])
        self.assertEqual(self.course.representatives.count(), 5)
        # Adding a 6th must fail
        with self.assertRaises(ValidationError):
            self.course.representatives.add(extra_users[3])

    def test_ownership_lock_prevents_other_rep_from_editing(self):
        ev = Event.objects.create(
            title='امتحان میان‌ترم',
            event_type='exam',
            is_public=True,
            course=self.course,
            author=self.rep1,
            start_time=parse_jalali_datetime('1405/09/05', '10:00'),
        )
        self.client.force_login(self.rep2)
        res = self.client.get(reverse('edit_event', args=[ev.id]))
        self.assertEqual(res.status_code, 403)
        res_del = self.client.post(reverse('delete_event', args=[ev.id]))
        self.assertEqual(res_del.status_code, 403)

    def test_readonly_api_requires_key_and_hides_personal_reminders(self):
        Event.objects.create(
            title='امتحان پایان ترم',
            event_type='exam',
            is_public=True,
            course=self.course,
            author=self.rep1,
            start_time=parse_jalali_datetime('1405/09/10', '09:00'),
        )
        Event.objects.create(
            title='یادآور کاملاً خصوصی من',
            event_type='personal',
            is_public=False,
            author=self.rep1,
            start_time=parse_jalali_datetime('1405/09/10', '14:00'),
        )
        # Without key -> 401
        res_unauth = self.client.get('/api/events')
        self.assertEqual(res_unauth.status_code, 401)

        api_key = APIKey.objects.create(name='Portal Integration')
        res = self.client.get('/api/events', HTTP_X_API_KEY=api_key.key)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]['title'], 'امتحان پایان ترم')
        self.assertEqual(data[0]['course_code'], 'CS-201-01')
        self.assertEqual(data[0]['author_name'], 'علی رضایی')
