from datetime import timedelta

from django.contrib import admin
from django.contrib.auth.models import Group
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Comment, Location, Post, User


class ModerationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_superuser(username='moderator')
        cls.author = User.objects.create_user(username='writer')
        cls.reader = User.objects.create_user(username='reader')
        cls.category = Category.objects.create(title='Книги', slug='books')
        cls.post = Post.objects.create(
            author=cls.author, title='Обзор', text='Текст',
            category=cls.category, pub_date=timezone.now(),
        )

    def test_user_counts_in_one_query(self):
        user_admin = admin.site.get_model_admin(User)
        request = RequestFactory().get(reverse('admin:auth_user_changelist'))
        request.user = self.staff
        with self.assertNumQueries(1):
            counts = {
                user.username: user_admin.posts_count(user)
                for user in user_admin.get_queryset(request)
            }
        self.assertEqual(counts, {'moderator': 0, 'writer': 1, 'reader': 0})
        self.client.force_login(self.staff)
        column = user_admin.list_display.index('posts_count') + 1
        response = self.client.get(request.path, {'o': f'-{column}'})
        self.assertEqual(response.context['cl'].result_list[0], self.author)

    def test_group_and_permission_controls(self):
        self.client.force_login(self.staff)
        self.assertTrue(admin.site.is_registered(Group))
        url = reverse('admin:auth_user_change', args=[self.reader.pk])
        response = self.client.get(url)
        for field in ('is_staff', 'is_active', 'is_superuser', 'groups'):
            self.assertContains(response, f'name="{field}"')

    def test_publication_actions(self):
        self.client.force_login(self.staff)
        location = Location.objects.create(name='Саратов')
        for model, obj in [('category', self.category), ('post', self.post),
                           ('location', location)]:
            url = reverse(f'admin:blog_{model}_changelist')
            for action, expected in [('unpublish', False), ('publish', True)]:
                with self.subTest(model=model, action=action):
                    response = self.client.post(url, {
                        'action': action, '_selected_action': [obj.pk],
                    })
                    self.assertRedirects(response, url)
                    obj.refresh_from_db()
                    self.assertEqual(obj.is_published, expected)

    def test_admin_pagination(self):
        self.client.force_login(self.staff)
        Post.objects.bulk_create([
            Post(author=self.author, category=self.category, title=str(i),
                 text='Текст', pub_date=self.post.pub_date)
            for i in range(10)
        ])
        url = reverse('admin:blog_post_changelist')
        first = self.client.get(url).context['cl']
        second = self.client.get(url, {'p': 2}).context['cl']
        self.assertEqual(len(first.result_list), 10)
        self.assertEqual(list(second.result_list), [self.post])

    def test_other_users_post(self):
        self.client.force_login(self.reader)
        args = [self.post.pk]
        edit = reverse('blog:edit_post', args=args)
        delete = reverse('blog:delete_post', args=args)
        detail = reverse('blog:post_detail', args=args)
        for send in (self.client.get, self.client.post):
            self.assertRedirects(send(edit), detail)
            self.assertEqual(send(delete).status_code, 404)
        self.post.refresh_from_db()

    def test_comment_on_inaccessible_post(self):
        comment = Comment.objects.create(
            post=self.post, author=self.reader, text='Исходный текст',
        )
        self.client.force_login(self.reader)
        for reason in ('post', 'category', 'scheduled'):
            self.category.is_published = reason != 'category'
            self.category.save()
            self.post.is_published = reason != 'post'
            if reason == 'scheduled':
                self.post.pub_date = timezone.now() + timedelta(days=1)
            self.post.save()
            for view in ('blog:edit_comment', 'blog:delete_comment'):
                with self.subTest(reason=reason, view=view):
                    url = reverse(view, args=[self.post.pk, comment.pk])
                    self.assertEqual(self.client.get(url).status_code, 404)
                    result = self.client.post(url, {'text': 'Изменён'})
                    self.assertEqual(result.status_code, 404)
                    comment.refresh_from_db()
                    self.assertEqual(comment.text, 'Исходный текст')
