# Django Blog：公开阅读与受保护写作

一个使用 Django 5.2 完成的小型博客网站，对应 Python Crash Course 第 19 章的练习 **19-1 Blog** 和 **19-5 Protected Blog**。网站允许所有人阅读博文，注册用户可以发文，但只有作者本人可以编辑自己的博文。

代码仓库：https://github.com/baiya12/project3

![Blog 首页](docs/screenshots/home.png)

## 完成情况

### 19-1 Blog

- Django 项目名为 `Blog`，应用名为 `blogs`；
- 定义了 `BlogPost` 模型，字段为 `title`、`text`、`date_added`、`author`；
- 创建了 `admin` 超级用户，并在 `/admin/` 中注册了 `BlogPost`；
- 首页 `/` 公开显示所有博文，按 `date_added` 升序排列；
- 新建博文页面 `/post/new/` 和编辑页面 `/post/<id>/edit/` 均可填写并提交；
- 通过表单测试验证了创建和修改功能。

### 19-5 Protected Blog

- 每篇 `BlogPost` 通过外键关联到一个具体用户；
- 首页和详情页对所有人公开；
- 只有登录用户才能发布新博文；
- 只有作者本人可以编辑自己的博文；
- 编辑视图中，所有权检查发生在读取 POST 表单之前；非作者访问会得到 403，即使提交的是无效表单也不会进入表单处理流程。

![Django admin](docs/screenshots/admin_posts.png)

### 新建、编辑与权限检查

| 新建文章 | 编辑自己的文章 | 非作者访问编辑页 |
| --- | --- | --- |
| ![新建文章](docs/screenshots/create_form.png) | ![编辑文章](docs/screenshots/edit_form.png) | ![403 页面](docs/screenshots/forbidden.png) |

## 权限矩阵

| 操作 | 未登录用户 | 已登录用户 | 文章作者 | 其他已登录用户 |
| --- | --- | --- | --- | --- |
| 阅读首页和详情 | 允许 | 允许 | 允许 | 允许 |
| 新建博文 | 重定向到登录页 | 允许 | 允许 | 允许 |
| 编辑某篇博文 | 重定向到登录页 | 仅当是作者 | 允许 | 403 Permission denied |
| 在 admin 后台管理博文 | 重定向到登录页 | 无权限 | 无权限 | 仅 staff/superuser |

## 快速开始

环境：Windows、Python 3.12、Django 5.2.9、SQLite。

在 PowerShell 中执行：

```powershell
cd django-blog
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

然后访问 <http://127.0.0.1:8000/>。

### 演示账号

| 用户名 | 密码 | 身份 |
| --- | --- | --- |
| `admin` | `admin12345` | 超级用户，可进入 `/admin/` |
| `alice` | `alice12345` | 普通注册用户 |
| `bob` | `bob12345` | 普通注册用户 |

`seed_demo` 会创建这三个账号和 7 篇示例博文，其中 2 篇短文也通过 `/admin/` 的博文管理页面录入过。该命令可以重复执行，不会重复创建同一标题的博文。

> 这些账号仅用于本地课程演示。实际部署前应修改密码、关闭 `DEBUG`，并使用环境变量提供 `DJANGO_SECRET_KEY`。

## 主要 URL

| 路径 | 说明 |
| --- | --- |
| `/` | 公开首页，显示全部博文 |
| `/post/<id>/` | 公开博文详情 |
| `/post/new/` | 登录用户新建博文 |
| `/post/<id>/edit/` | 作者编辑自己的博文 |
| `/accounts/login/` | 登录 |
| `/accounts/register/` | 注册 |
| `/accounts/logout/` | 退出（POST） |
| `/admin/` | Django 管理后台 |

## 项目结构

```text
django-blog/
├── manage.py
├── requirements.txt
├── Blog/                         # 项目配置
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── blogs/                        # 博客应用
│   ├── models.py                 # BlogPost 模型
│   ├── forms.py                  # BlogPostForm
│   ├── views.py                  # 首页、详情、创建、编辑、注册
│   ├── urls.py
│   ├── admin.py
│   ├── tests.py                  # 16 个自动化测试
│   ├── migrations/
│   ├── management/commands/
│   │   └── seed_demo.py          # 创建演示账号和博文
│   ├── templates/
│   │   ├── blogs/                # 首页、详情、表单、403
│   │   └── registration/         # 登录、注册、退出
│   └── static/blogs/css/
│       └── blog.css
├── docs/screenshots/             # 运行界面截图
└── db.sqlite3                    # 本地数据库，不进入 Git
```

## 实现要点

### 1. 模型和文章归属

```python
class BlogPost(models.Model):
    title = models.CharField(max_length=200)
    text = models.TextField()
    date_added = models.DateTimeField(auto_now_add=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
```

`author` 使用外键关联 `User`，因此每篇文章都有明确作者；`date_added` 使用 `auto_now_add=True`，不需要用户手动填写。

### 2. 新建文章时由服务器绑定作者

`BlogPostForm` 只暴露 `title` 和 `text`，不包含 `author`。在创建视图中：

```python
post = form.save(commit=False)
post.author = request.user
post.save()
```

即使有人在请求中伪造 `author` 字段，也不会被表单接受。

### 3. 编辑前先检查所有权

这是 19-5 的核心要求。`post_edit` 取得文章后，先检查作者，再构造或验证表单：

```python
post = get_object_or_404(BlogPost, pk=pk)

if post.author != request.user:
    raise PermissionDenied('You can only edit your own posts.')

if request.method == 'POST':
    form = BlogPostForm(request.POST, instance=post)
    ...
```

因此“不是作者”的请求会在表单处理之前直接得到 403。页面不显示“编辑”按钮只是用户体验，真正的权限控制发生在服务器端。

### 4. 公开阅读和登录限制

- `home`、`post_detail` 没有登录装饰器；
- `post_create`、`post_edit` 使用 `@login_required`；
- 退出登录使用 POST 表单，避免普通链接触发退出；
- 表单均带有 Django 的 CSRF token。

## 测试

运行：

```powershell
python manage.py test
```

当前 16 个测试全部通过，覆盖：

- 公开首页、详情页；
- 首页按时间升序显示；
- 未登录用户重定向；
- 登录用户新建文章且作者被正确设置；
- 表单验证；
- 作者编辑自己的文章；
- 非作者编辑时在表单处理前返回 403；
- 注册、登录、退出；
- admin 中的 `BlogPost` 注册。

## 演示数据

`python manage.py seed_demo` 负责创建：

- 超级用户 `admin`；
- 普通用户 `alice`、`bob`；
- 7 篇具有不同日期的示例博文。

时间固定为 2026 年 12 月，方便在首页观察“早到晚”的时间顺序。
