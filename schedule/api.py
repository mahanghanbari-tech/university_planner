import hmac
from datetime import datetime, timedelta
from typing import List, Optional
from django.utils import timezone
from ninja import NinjaAPI, Schema
from ninja.errors import HttpError
from ninja.security import APIKeyHeader, APIKeyQuery
from .models import APIKey, CourseSection, Event
from .jalali_utils import TEHRAN_TZ


def _verify_api_key(raw_key: Optional[str]) -> Optional[APIKey]:
    if not raw_key:
        return None
    for candidate in APIKey.objects.filter(is_active=True):
        if hmac.compare_digest(candidate.key, raw_key):
            APIKey.objects.filter(pk=candidate.pk).update(last_used_at=timezone.now())
            return candidate
    return None


class HeaderKeyAuth(APIKeyHeader):
    param_name = 'X-API-Key'

    def authenticate(self, request, key):
        return _verify_api_key(key)


class QueryKeyAuth(APIKeyQuery):
    param_name = 'api_key'

    def authenticate(self, request, key):
        return _verify_api_key(key)


api = NinjaAPI(
    title='University Planner Read-Only API',
    version='1.0.0',
    description='API فقط-خواندنی (GET) برای دریافت کدهای درس و رویدادهای عمومی دانشگاهی. هیچ یادآور خصوصی افشا نمی‌شود.',
    auth=[HeaderKeyAuth(), QueryKeyAuth()],
)


class CourseSectionOut(Schema):
    id: int
    code: str
    name: str
    professor: str
    representatives_count: int


class PublicEventOut(Schema):
    id: int
    title: str
    description: str
    event_type: str
    event_type_label: str
    course_code: str
    course_name: str
    professor: str
    author_name: str
    start_jalali: str
    start_jalali_date: str
    start_gregorian: str
    end_jalali: Optional[str] = None
    end_gregorian: Optional[str] = None


@api.get('/courses', response=List[CourseSectionOut], summary='لیست کدهای ارائه درس')
def list_courses(request):
    courses = CourseSection.objects.prefetch_related('representatives').order_by('name', 'code')
    return [
        CourseSectionOut(
            id=c.id,
            code=c.code,
            name=c.name,
            professor=c.professor,
            representatives_count=c.representatives.count(),
        )
        for c in courses
    ]


@api.get('/events', response=List[PublicEventOut], summary='لیست رویدادهای عمومی دروس')
def list_public_events(
    request,
    course_code: Optional[str] = None,
    event_type: Optional[str] = None,
    days_ahead: Optional[int] = None,
):
    # همیشه و بدون استثنا فقط رویدادهای عمومی (is_public=True)
    qs = Event.objects.filter(is_public=True, course__isnull=False).select_related('course', 'author')

    if course_code:
        qs = qs.filter(course__code=course_code.strip())

    if event_type:
        allowed_types = {'exam', 'assignment', 'announcement'}
        if event_type not in allowed_types:
            raise HttpError(400, 'نوع رویداد باید یکی از مقادیر exam، assignment یا announcement باشد.')
        qs = qs.filter(event_type=event_type)

    if days_ahead is not None:
        if days_ahead < 0 or days_ahead > 365:
            raise HttpError(400, 'مقدار days_ahead باید بین 0 تا 365 باشد.')
        now = datetime.now(TEHRAN_TZ)
        end_limit = now + timedelta(days=days_ahead)
        qs = qs.filter(start_time__gte=now, start_time__lte=end_limit)

    type_labels = dict(Event.EVENT_TYPES)
    results = []
    for ev in qs.order_by('start_time'):
        results.append(
            PublicEventOut(
                id=ev.id,
                title=ev.title,
                description=ev.description,
                event_type=ev.event_type,
                event_type_label=type_labels.get(ev.event_type, ev.event_type),
                course_code=ev.course.code,
                course_name=ev.course.name,
                professor=ev.course.professor,
                author_name=ev.author.display_name(),
                start_jalali=ev.start_jalali_str,
                start_jalali_date=ev.start_jalali_date,
                start_gregorian=ev.start_time.astimezone(TEHRAN_TZ).isoformat(),
                end_jalali=ev.end_jalali_str or None,
                end_gregorian=ev.end_time.astimezone(TEHRAN_TZ).isoformat() if ev.end_time else None,
            )
        )
    return results
