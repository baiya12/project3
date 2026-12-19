from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BlogPostForm
from .models import BlogPost


def permission_denied(request, exception=None):
    """Friendly page for attempts to edit another author's post."""
    return render(request, 'blogs/403.html', status=403)


def home(request):
    """Public home page: every post, oldest first."""
    posts = BlogPost.objects.select_related('author').order_by('date_added')
    return render(request, 'blogs/home.html', {'posts': posts})


def post_detail(request, pk):
    """Public detail page for one post."""
    post = get_object_or_404(BlogPost.objects.select_related('author'), pk=pk)
    return render(request, 'blogs/post_detail.html', {'post': post})


@login_required
def post_create(request):
    """Signed-in users can publish; the author is always request.user."""
    if request.method == 'POST':
        form = BlogPostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            messages.success(request, 'Your post was published.')
            return redirect(post)
    else:
        form = BlogPostForm()
    return render(request, 'blogs/post_form.html', {
        'form': form,
        'page_title': 'New post',
        'submit_label': 'Publish post',
    })


@login_required
def post_edit(request, pk):
    """Edit a post, but only after proving the signed-in user owns it.

    Exercise 19-5 specifically requires the ownership check to happen before
    the form is processed. That is why this check sits above both the POST
    branch and the creation of BlogPostForm.
    """
    post = get_object_or_404(BlogPost, pk=pk)

    if post.author != request.user:
        raise PermissionDenied('You can only edit your own posts.')

    if request.method == 'POST':
        form = BlogPostForm(request.POST, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your changes were saved.')
            return redirect(post)
    else:
        form = BlogPostForm(instance=post)

    return render(request, 'blogs/post_form.html', {
        'form': form,
        'post': post,
        'page_title': 'Edit post',
        'submit_label': 'Save changes',
    })


def register(request):
    """Create an account, sign the new user in, and return to the home page."""
    if request.user.is_authenticated:
        return redirect('blogs:home')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Welcome! Your account is ready.')
            return redirect('blogs:home')
    else:
        form = UserCreationForm()

    return render(request, 'registration/register.html', {'form': form})
