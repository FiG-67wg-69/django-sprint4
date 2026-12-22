from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Count

from core.constants import POSTS_BY_PAGE
from .models import Category, Comment, Location, Post, User

admin.site.unregister(User)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('id', 'username', 'email', 'first_name',
                    'last_name', 'posts_count')
    search_fields = ('username', 'email')
    list_filter = ('is_staff', 'is_active')
    list_display_links = ('username', 'id')

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _posts_count=Count('posts')
        )

    @admin.display(
        description='Постов у пользователя', ordering='_posts_count',
    )
    def posts_count(self, obj):
        return obj._posts_count


class PublishableAdmin(admin.ModelAdmin):
    actions = ('publish', 'unpublish')
    list_filter = ('is_published', 'created_at')
    empty_value_display = '-пусто-'

    @admin.action(description='Опубликовать выбранные записи',
                  permissions=['change'])
    def publish(self, request, queryset):
        count = queryset.filter(is_published=False).update(is_published=True)
        self.message_user(request, f'Опубликовано записей: {count}.')

    @admin.action(description='Снять выбранные записи с публикации',
                  permissions=['change'])
    def unpublish(self, request, queryset):
        count = queryset.filter(is_published=True).update(is_published=False)
        self.message_user(request, f'Снято с публикации: {count}.')


@admin.register(Post)
class PostAdmin(PublishableAdmin):
    list_per_page = POSTS_BY_PAGE
    search_fields = ('text', )
    list_display = ('id', 'title', 'author', 'text', 'category',
                    'pub_date', 'location', 'is_published', 'created_at')
    list_display_links = ('title',)
    list_editable = ('category', 'is_published', 'location')


@admin.register(Category)
class CategoryAdmin(PublishableAdmin):
    search_fields = ('title', )
    list_display = ('pk', 'title', 'description', 'slug',
                    'is_published', 'created_at')
    list_editable = ('slug', 'is_published')


@admin.register(Location)
class LocationAdmin(PublishableAdmin):
    search_fields = ('name', )
    list_display = ('pk', 'name', 'is_published', 'created_at')
    list_editable = ('is_published', )


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'author', 'created_at')
    list_select_related = ('post', 'author')
    search_fields = ('text', 'author__username')
