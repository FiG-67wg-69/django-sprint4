from datetime import timedelta
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from .models import Category, Comment, Post, User


class BlogWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.author = User.objects.create_user(
            username='author', email='author@example.org',
        )
        cls.reader = User.objects.create_user(username='reader')
        cls.category = Category.objects.create(title='Книги', slug='books')
        cls.post = Post.objects.create(
            title='История', text='Начало', category=cls.category,
            author=cls.author, pub_date=timezone.now(),
        )

    def test_scheduled_post_visibility(self):
        self.post.pub_date = timezone.now() + timedelta(days=1)
        self.post.save()
        url = reverse('blog:post_detail', args=[self.post.pk])
        profile = reverse('blog:profile', args=[self.author.username])
        self.client.force_login(self.reader)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertNotContains(self.client.get(profile), self.post.title)
        self.client.force_login(self.author)
        self.assertContains(self.client.get(url), self.post.title)
        self.assertContains(self.client.get(profile), self.post.title)
        self.assertNotContains(self.client.get('/'), self.post.title)

    def test_comment_must_match_post_and_author(self):
        comment = Comment.objects.create(
            post=self.post, author=self.reader, text='Первый',
        )
        other = Post.objects.create(
            author=self.author, title='Новый', text='Текст',
            category=self.category, pub_date=timezone.now(),
        )
        for user, post in [(self.author, self.post), (self.reader, other)]:
            self.client.force_login(user)
            for view in ('blog:edit_comment', 'blog:delete_comment'):
                url = reverse(view, args=[post.pk, comment.pk])
                response = self.client.post(url, {'text': 'Изменён'})
                self.assertEqual(response.status_code, 404)
        comment.refresh_from_db()
        self.assertEqual(comment.text, 'Первый')

    def test_image_visible_on_all_pages(self):
        self.client.force_login(self.author)
        image = BytesIO()
        Image.new('RGB', (4, 4), 'blue').save(image, 'PNG')
        with TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            response = self.client.post(reverse('blog:create_post'), {
                'title': 'Фото', 'text': 'Подпись',
                'pub_date': '2020-05-01T10:00',
                'category': self.category.pk,
                'image': SimpleUploadedFile(
                    'example.png', image.getvalue(), content_type='image/png',
                ),
            })
            profile = reverse('blog:profile', args=[self.author.username])
            self.assertRedirects(response, profile)
            post = Post.objects.get(title='Фото')
            self.assertTrue(Path(post.image.path).is_file())
            category = reverse(
                'blog:category_posts', args=[self.category.slug],
            )
            detail = reverse('blog:post_detail', args=[post.pk])
            for url in ('/', profile, category, detail):
                self.assertContains(self.client.get(url), post.image.url)

    def test_password_reset_writes_email(self):
        self.author.set_password('temporary-test-password')
        self.author.save()
        backend = 'django.core.mail.backends.filebased.EmailBackend'
        with TemporaryDirectory() as folder, self.settings(
            EMAIL_FILE_PATH=folder, EMAIL_BACKEND=backend,
        ):
            response = self.client.post(
                reverse('password_reset'), {'email': self.author.email},
            )
            self.assertRedirects(response, reverse('password_reset_done'))
            message, = Path(folder).glob('*.log')
            content = message.read_text(encoding='utf8')
            self.assertIn(self.author.email, content)
