from datetime import datetime, time, timedelta
from decimal import Decimal
import zoneinfo

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser, Profile
from sleep_tracking.models import SleepGoal, SleepLog, Tag


class Command(BaseCommand):
    help = 'Seed idempotent demo accounts (member & admin) and sample sleep logs for PD4 demonstration.'

    @transaction.atomic
    def handle(self, *args, **options):
        tz = zoneinfo.ZoneInfo('Asia/Manila')
        today = timezone.now().astimezone(tz).date()

        # 1. Demo Student Member Account
        member, member_created = CustomUser.objects.get_or_create(
            username='student_demo',
            defaults={
                'email': 'student@snoozr.app',
                'first_name': 'Selwyn',
                'last_name': 'Student',
                'role': 'member',
            },
        )
        if member_created:
            member.set_password('SnoozrDemo2026!')
            member.save()
            Profile.objects.update_or_create(
                user=member,
                defaults={'full_name': 'Selwyn Student', 'timezone': 'Asia/Manila'},
            )
            self.stdout.write(self.style.SUCCESS('Created demo member account: student_demo'))
        else:
            self.stdout.write('Demo member account already exists: student_demo')

        # 2. Demo Admin Account
        admin_user, admin_created = CustomUser.objects.get_or_create(
            username='admin_demo',
            defaults={
                'email': 'admin@snoozr.app',
                'first_name': 'System',
                'last_name': 'Admin',
                'role': 'admin',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if admin_created:
            admin_user.set_password('SnoozrAdmin2026!')
            admin_user.save()
            Profile.objects.update_or_create(
                user=admin_user,
                defaults={'full_name': 'System Admin', 'timezone': 'Asia/Manila'},
            )
            self.stdout.write(self.style.SUCCESS('Created demo admin account: admin_demo'))
        else:
            self.stdout.write('Demo admin account already exists: admin_demo')

        # 3. Versioned Sleep Goals for student_demo (BR-14, BR-15)
        SleepGoal.objects.get_or_create(
            user=member,
            effective_from=today - timedelta(days=20),
            defaults={'target_hours': Decimal('7.5')},
        )
        SleepGoal.objects.get_or_create(
            user=member,
            effective_from=today - timedelta(days=7),
            defaults={'target_hours': Decimal('8.0')},
        )

        # 4. Personal Tags for student_demo (F-12, BR-20)
        tag_names = ['Exam Week', 'Late Gaming', 'Workout', 'Chamomile Tea', 'Group Project']
        tags = {}
        for name in tag_names:
            tag, _ = Tag.objects.get_or_create(user=member, name=name)
            tags[name] = tag

        # 5. Sample Sleep Logs (only if student_demo has no logs yet)
        if SleepLog.objects.filter(user=member).exists():
            self.stdout.write('Sample sleep logs already exist for student_demo; skipping log seeding.')
            return

        # (days_ago_wake, bed_hour, bed_min, wake_hour, wake_min, note, tag_list)
        # Skips days_ago=4 and days_ago=9 to demonstrate BR-18 trend chart gaps
        sample_entries = [
            (13, 23, 15, 7, 15, 'Solid 8 hours before Monday lectures', ['Chamomile Tea']),
            (12, 0, 30, 6, 45, 'Reviewed database normalization slides late', ['Exam Week']),
            (11, 23, 0, 7, 30, 'Evening gym session helped me fall asleep fast', ['Workout']),
            (10, 1, 20, 7, 10, 'Ranked match ran longer than planned', ['Late Gaming']),
            (8, 22, 45, 7, 0, 'Caught up on rest after a busy week', ['Chamomile Tea', 'Workout']),
            (7, 0, 45, 6, 30, 'Finalized ERD and sprint slides with teammates', ['Group Project']),
            (6, 23, 0, 7, 15, 'Back on track with new 8-hour goal', ['Chamomile Tea']),
            (5, 1, 0, 6, 45, 'Crammed for Information Management quiz', ['Exam Week', 'Group Project']),
            (3, 22, 30, 7, 0, 'Great recovery sleep after evening run', ['Workout', 'Chamomile Tea']),
            (2, 23, 30, 7, 45, 'Consistent bedtime paid off', ['Workout']),
            (1, 0, 15, 7, 0, 'Late night debugging session before deploy', ['Group Project']),
        ]

        now_local = timezone.now().astimezone(tz)
        created_count = 0
        for days_ago, bed_h, bed_m, wake_h, wake_m, note, entry_tags in sample_entries:
            wake_date = today - timedelta(days=days_ago)
            bed_date = wake_date - timedelta(days=1) if bed_h >= 18 else wake_date
            bedtime = datetime.combine(bed_date, time(bed_h, bed_m), tzinfo=tz)
            wake_time = datetime.combine(wake_date, time(wake_h, wake_m), tzinfo=tz)

            if wake_time >= now_local:
                continue

            log = SleepLog.objects.create(
                user=member,
                bedtime=bedtime,
                wake_time=wake_time,
                note=note,
            )
            log.tags.set([tags[t] for t in entry_tags])
            created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f'Seeded {created_count} sample sleep logs, {len(tags)} tags, and 2 goals for student_demo.')
        )
