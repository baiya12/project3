from datetime import datetime

from django.contrib.auth import get_user_model
from django.contrib.auth.models import User
from django.contrib import admin
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BlogPost


def aware(year, month, day, hour=9):
    return timezone.make_aware(
        datetime(year, month, day, hour, 0),
        timezone.get_current_timezone(),
    )


class BlogPostModelTests(TestCase):
    def test_str_returns_title(self):
        author = User.objects.create_user('alice', password='testpass123')
        post = BlogPost.objects.create(author=author, title='Hello', text='Body')
        self.assertEqual(str(post), 'Hello')

    def test_blogpost_is_registered_in_admin(self):
        self.assertTrue(admin.site.is_registered(BlogPost))


class PublicPagesTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user('alice', password='testpass123')
        self.bob = User.objects.create_user('bob', password='testpass123')
        self.older = BlogPost.objects.create(
            author=self.alice, title='Older post', text='Old text',
        )
        self.newer = BlogPost.objects.create(
            author=self.bob, title='Newer post', text='New text',
        )
        BlogPost.objects.filter(pk=self.older.pk).update(date_added=aware(2026, 12, 1))
        BlogPost.objects.filter(pk=self.newer.pk).update(date_added=aware(2026, 12, 2))
        self.older.refresh_from_db()
        self.newer.refresh_from_db()

    def test_home_is_public_and_chronological(self):
        response = self.client.get(reverse('blogs:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Older post')
        self.assertContains(response, 'Newer post')
        self.assertContains(response, 'alice')
        self.assertContains(response, 'bob')
        content = response.content.decode()
        self.assertLess(content.index('Older post'), content.index('Newer post'))

    def test_detail_is_public(self):
        response = self.client.get(
            reverse('blogs:post_detail', args=[self.older.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Old text')

    def test_edit_link_only_visible_to_owner(self):
        self.client.login(username='alice', password='testpass123')
        own = self.client.get(reverse('blogs:post_detail', args=[self.older.pk]))
        other = self.client.get(reverse('blogs:post_detail', args=[self.newer.pk]))
        self.assertContains(own, 'Edit this post')
        self.assertNotContains(other, 'Edit this post')


class AuthenticationRequiredTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user('alice', password='testpass123')

    def test_anonymous_cannot_open_create_page(self):
        response = self.client.get(reverse('blogs:post_create'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])

    def test_anonymous_post_does_not_create_blogpost(self):
        response = self.client.post(reverse('blogs:post_create'), {
            'title': 'Anonymous attempt', 'text': 'Should not exist',
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(BlogPost.objects.filter(title='Anonymous attempt').exists())

    def test_anonymous_cannot_edit(self):
        post = BlogPost.objects.create(author=self.alice, title='One', text='Text')
        response = self.client.post(
            reverse('blogs:post_edit', args=[post.pk]),
            {'title': 'Changed', 'text': 'Changed'},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response['Location'])
        post.refresh_from_db()
        self.assertEqual(post.title, 'One')


class LoggedInAuthorTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user('alice', password='testpass123')
        self.bob = User.objects.create_user('bob', password='testpass123')
        self.client.login(username='alice', password='testpass123')

    def test_user_can_create_post_and_author_is_forced_to_current_user(self):
        response = self.client.post(reverse('blogs:post_create'), {
            'title': 'A new post',
            'text': 'A short body.',
            'author': self.bob.pk,
        })
        post = BlogPost.objects.get(title='A new post')
        self.assertRedirects(response, reverse('blogs:post_detail', args=[post.pk]))
        self.assertEqual(post.author, self.alice)
        self.assertEqual(post.text, 'A short body.')

    def test_invalid_form_shows_errors_and_does_not_save(self):
        response = self.client.post(reverse('blogs:post_create'), {
            'title': '', 'text': 'Body without a title',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'This field is required.')
        self.assertEqual(BlogPost.objects.count(), 0)

    def test_owner_can_edit_post(self):
        post = BlogPost.objects.create(author=self.alice, title='Before', text='Old')
        response = self.client.post(
            reverse('blogs:post_edit', args=[post.pk]),
            {'title': 'After', 'text': 'New text', 'author': self.bob.pk},
        )
        self.assertRedirects(response, reverse('blogs:post_detail', args=[post.pk]))
        post.refresh_from_db()
        self.assertEqual(post.title, 'After')
        self.assertEqual(post.text, 'New text')
        self.assertEqual(post.author, self.alice)

    def test_non_owner_gets_403_before_form_processing(self):
        post = BlogPost.objects.create(author=self.bob, title='Bob post', text='Bob text')
        response = self.client.post(
            reverse('blogs:post_edit', args=[post.pk]),
            # Invalid form data on purpose: ownership must still be checked first.
            {'title': '', 'text': ''},
        )
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, 'belongs to another author', status_code=403)
        post.refresh_from_db()
        self.assertEqual(post.title, 'Bob post')
        self.assertEqual(post.text, 'Bob text')

    def test_non_owner_get_is_also_denied(self):
        post = BlogPost.objects.create(author=self.bob, title='Bob post', text='Bob text')
        response = self.client.get(reverse('blogs:post_edit', args=[post.pk]))
        self.assertEqual(response.status_code, 403)


class RegistrationTests(TestCase):
    def test_register_creates_user_and_signs_them_in(self):
        response = self.client.post(reverse('register'), {
            'username': 'new_author',
            'password1': 'StrongPass123!',
            'password2': 'StrongPass123!',
        })
        self.assertRedirects(response, reverse('blogs:home'))
        self.assertTrue(get_user_model().objects.filter(username='new_author').exists())
        self.assertIn('_auth_user_id', self.client.session)

    def test_mismatched_passwords_do_not_create_user(self):
        response = self.client.post(reverse('register'), {
            'username': 'broken_author',
            'password1': 'StrongPass123!',
            'password2': 'DifferentPass123!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username='broken_author').exists())

    def test_login_and_logout_flow(self):
        User.objects.create_user('reader', password='testpass123')
        response = self.client.post(reverse('login'), {
            'username': 'reader', 'password': 'testpass123',
        })
        self.assertRedirects(response, reverse('blogs:home'))
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('blogs:home'))
        self.assertNotIn('_auth_user_id', self.client.session)
