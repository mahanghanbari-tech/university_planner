from django.db import migrations, models
import schedule.models


class Migration(migrations.Migration):

    dependencies = [
        ('schedule', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='APIKey',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, verbose_name='نام سرویس یا سایت متصل')),
                ('key', models.CharField(default=schedule.models.generate_api_key, max_length=64, unique=True, verbose_name='کلید امنیتی (API Key)')),
                ('is_active', models.BooleanField(default=True, verbose_name='فعال است؟')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='تاریخ ایجاد')),
                ('last_used_at', models.DateTimeField(blank=True, null=True, verbose_name='آخرین استفاده')),
            ],
            options={
                'verbose_name': 'کلید API',
                'verbose_name_plural': '۶. کلیدهای دسترسی API فقط-خواندنی',
                'ordering': ['-created_at'],
            },
        ),
    ]
