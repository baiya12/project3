from django.contrib import admin

from .models import BlogPost

admin.site.site_header = 'Blog administration'
admin.site.site_title = 'Blog admin'
admin.site.index_title = 'Manage posts and accounts'


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    """Admin configuration for the exercise's BlogPost model."""

    list_display = ('title', 'author', 'date_added')
    list_filter = ('author', 'date_added')
    search_fields = ('title', 'text', 'author__username')
    ordering = ('date_added',)
