from datetime import datetime

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from blogs.models import BlogPost


class Command(BaseCommand):
    help = 'Create the demo accounts and sample blog posts.'

    def handle(self, *args, **options):
        User = get_user_model()
        accounts = [
            ('admin', 'admin12345', True),
            ('alice', 'alice12345', False),
            ('bob', 'bob12345', False),
        ]

        users = {}
        for username, password, is_superuser in accounts:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={'email': f'{username}@example.com'},
            )
            user.is_staff = is_superuser
            user.is_superuser = is_superuser
            if created:
                user.set_password(password)
            user.save()
            users[username] = user

        posts = [
            (
                'Welcome to the Blog',
                'A small public notebook built with Django. Anyone can read; '
                'signing in lets you add a post or edit your own writing.',
                'admin',
                datetime(2026, 12, 1, 9, 0),
            ),
            (
                'Why I Started Writing Here',
                'I wanted a simple place to collect short ideas. The best part '
                'is that publishing is deliberate: an account, a title, and a '
                'little care before pressing submit.',
                'alice',
                datetime(2026, 12, 5, 18, 30),
            ),
            (
                'Public Reading, Accountable Writing',
                'Readers should never need an account just to read. Writers do '
                'need one, because a public post should have a name attached to it.',
                'bob',
                datetime(2026, 12, 9, 11, 15),
            ),
            (
                'Three Things I Learned About Permissions',
                'First, authentication and ownership are different checks. Second, '
                'the edit view must verify ownership before reading the submitted form. '
                'Third, hiding an edit link is a convenience, not a security control.',
                'alice',
                datetime(2026, 12, 13, 15, 45),
            ),
            (
                'A Short Note on Editing',
                'Editing is part of writing. You should be able to fix a typo or '
                'change your mind about a sentence without losing the post\'s place '
                'in the archive.',
                'admin',
                datetime(2026, 12, 17, 10, 0),
            ),
            (
                'Reading Notes: A Public Archive',
                'A public archive should be simple to read and honest about who '
                'wrote each entry.',
                'admin',
                datetime(2026, 12, 19, 16, 0),
            ),
            (
                'A Small Update',
                'Some posts are short. That is fine. What matters is that the '
                'writing belongs to its author.',
                'admin',
                datetime(2026, 12, 19, 16, 3),
            ),
        ]

        current_timezone = timezone.get_current_timezone()
        for title, text, username, date in posts:
            post, _ = BlogPost.objects.update_or_create(
                title=title,
                defaults={'text': text, 'author': users[username]},
            )
            # date_added uses auto_now_add, so set the demo timestamp explicitly.
            BlogPost.objects.filter(pk=post.pk).update(
                date_added=timezone.make_aware(date, current_timezone),
            )

        self.stdout.write(self.style.SUCCESS(
            'Demo data ready. Accounts: admin/admin12345, '
            'alice/alice12345, bob/bob12345.'
        ))
