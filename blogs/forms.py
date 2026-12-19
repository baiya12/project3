from django import forms

from .models import BlogPost


class BlogPostForm(forms.ModelForm):
    """Shared form for creating and editing a post.

    The author field is intentionally excluded: the view attaches the
    signed-in user, so a malicious form post cannot choose another author.
    """

    class Meta:
        model = BlogPost
        fields = ['title', 'text']
        labels = {
            'title': 'Title',
            'text': 'Post',
        }
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'A clear, specific title',
                'autocomplete': 'off',
                'maxlength': 200,
            }),
            'text': forms.Textarea(attrs={
                'placeholder': 'Write your post here...',
                'rows': 12,
            }),
        }
