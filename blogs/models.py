from django.conf import settings
from django.db import models
from django.urls import reverse


class BlogPost(models.Model):
    """One public blog post, owned by one registered user."""

    title = models.CharField(max_length=200)
    text = models.TextField()
    date_added = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='blog_posts',
    )

    class Meta:
        # Exercise 19-1 asks for posts in chronological order (oldest first).
        ordering = ['date_added']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('blogs:post_detail', args=[self.pk])
