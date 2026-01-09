from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.mail import send_mail
from django.db.models import F, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DetailView,
    ListView,
    UpdateView,
    DeleteView,
)

from .forms import (
    CommentForm,
    ContactForm,
    NewsForm,
    UserLoginForm,
    UserRegisterForm,
)
from .models import Category, Comment, Like, News
from .utils import MyMixin


# ------------ ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ -------------

def user_is_author(user) -> bool:
    """Проверяем, что пользователь состоит в группе 'Authors'."""
    return user.is_authenticated and user.groups.filter(name='Authors').exists()


# ------------ ПОИСК -------------

class SearchResults(ListView):
    model = News
    template_name = 'news/search_results.html'
    context_object_name = 'news'
    paginate_by = 5

    def get_queryset(self):
        q = self.request.GET.get('q', '').strip()
        if not q:
            return News.objects.none()

        return (
            News.objects
            .filter(
                Q(title__icontains=q) | Q(content__icontains=q),
                is_published=True,
            )
            .select_related('category')
        )

    def get_context_data(self, *, object_list=None, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('q', '')
        context['title'] = f'Поиск: {query}'
        context['query'] = query
        return context


# ------------ ЛАЙКИ -------------

@login_required
def toggle_like(request, pk):
    """Поставить / убрать лайк к новости."""
    if request.method != 'POST':
        return HttpResponseForbidden('Method not allowed')

    news_item = get_object_or_404(News, pk=pk)

    like, created = Like.objects.get_or_create(news=news_item, user=request.user)
    if not created:
        # лайк уже был — убираем
        like.delete()

    return redirect(reverse('view_news', kwargs={'pk': pk}))


# ------------ ДЕТАЛЬНАЯ НОВОСТЬ (ПРОСМОТРЫ + КОММЕНТЫ + ЛАЙКИ) -------------

class ViewNews(DetailView):
    """Страница отдельной статьи: просмотры, комментарии, лайки."""
    model = News
    context_object_name = 'news_item'
    template_name = 'news/view_news.html'

    def get_context_data(self, *, object_list=None, **kwargs):
        context = super().get_context_data(**kwargs)

        # Счётчик просмотров (через F-выражение)
        self.object.views = F('views') + 1
        self.object.save(update_fields=['views'])
        self.object.refresh_from_db(fields=['views'])

        # Комментарии и форма комментария
        context['comments'] = self.object.comments.filter(is_active=True)
        context['comment_form'] = CommentForm()

        # Лайки: сколько и поставил ли текущий пользователь
        user = self.request.user
        context['likes_count'] = self.object.likes.count()
        context['is_liked'] = (
            user.is_authenticated
            and self.object.likes.filter(user=user).exists()
        )

        return context

    def post(self, request, *args, **kwargs):
        """Обработка отправки комментария."""
        self.object = self.get_object()
        form = CommentForm(request.POST)

        if request.user.is_authenticated and form.is_valid():
            comment = form.save(commit=False)
            comment.news = self.object
            comment.user = request.user
            comment.save()

        return redirect(reverse('view_news', kwargs={'pk': self.object.pk}))


# ------------ АУТЕНТИФИКАЦИЯ -------------

def register(request):
    """Регистрация пользователя."""
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Вы успешно зарегистрировались')
            return redirect('home')
        messages.error(request, 'Ошибка регистрации')
    else:
        form = UserRegisterForm()
    return render(request, 'news/register.html', {'form': form})


def user_login(request):
    """Вход пользователя."""
    if request.method == 'POST':
        form = UserLoginForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('home')
    else:
        form = UserLoginForm()
    return render(request, 'news/login.html', {'form': form})


def user_logout(request):
    """Выход пользователя."""
    logout(request)
    return redirect('login')


# ------------ КОНТАКТЫ -------------

def contact(request):
    """Страница контактов / форма обратной связи."""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            mail = send_mail(
                form.cleaned_data['subject'],
                form.cleaned_data['content'],
                'extra-kent@mail.ru',
                ['intfloatwork@yandex.ru'],
                fail_silently=True,
            )
            if mail:
                messages.success(request, 'Отправлено')
                return redirect('contact')
            messages.error(request, 'Ошибка отправки')
        else:
            messages.error(request, 'Ошибка валидации')
    else:
        form = ContactForm()
    return render(request, 'news/test.html', {"form": form})


# ------------ СПИСКИ НОВОСТЕЙ -------------

class HomeNews(MyMixin, ListView):
    """Главная страница — список всех опубликованных новостей."""
    model = News
    template_name = 'news/home_news_list.html'
    context_object_name = 'news'
    paginate_by = 5

    def get_context_data(self, *, object_list=None, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = self.get_upper('Главная страница')
        return context

    def get_queryset(self):
        return News.objects.filter(is_published=True).select_related('category')


class NewsByCategory(MyMixin, ListView):
    """Список новостей по категории."""
    model = News
    template_name = 'news/home_news_list.html'
    context_object_name = 'news'
    allow_empty = False
    paginate_by = 5

    def get_queryset(self):
        return (
            News.objects
            .filter(
                category_id=self.kwargs['category_id'],
                is_published=True,
            )
            .select_related('category')
        )

    def get_context_data(self, *, object_list=None, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = Category.objects.get(pk=self.kwargs['category_id'])
        return context


# ------------ СОЗДАНИЕ / РЕДАКТИРОВАНИЕ / УДАЛЕНИЕ НОВОСТЕЙ -------------

class CreateNews(LoginRequiredMixin, CreateView):
    """Создание своей статьи."""
    form_class = NewsForm
    template_name = 'news/add_news.html'
    raise_exception = True  # при отсутствии прав — 403

    def dispatch(self, request, *args, **kwargs):
        # пускаем только авторов и админов
        if not (request.user.is_superuser or user_is_author(request.user)):
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        news = form.save(commit=False)
        news.author = self.request.user
        news.save()
        return redirect(news.get_absolute_url())


class EditNews(LoginRequiredMixin, UpdateView):
    """Редактирование своей статьи."""
    model = News
    form_class = NewsForm
    template_name = 'news/add_news.html'

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        # редактировать может только автор новости или админ
        if not (request.user.is_superuser or obj.author == request.user):
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        news = form.save(commit=False)
        # автор не меняется, только страхуемся, если вдруг пустой
        if news.author is None:
            news.author = self.request.user
        news.save()
        return redirect(news.get_absolute_url())


class DeleteNews(LoginRequiredMixin, DeleteView):
    """Удаление своей статьи."""
    model = News
    template_name = 'news/confirm_delete.html'
    success_url = reverse_lazy('home')

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        # удалять может только автор новости или админ
        if not (request.user.is_superuser or obj.author == request.user):
            return redirect('home')
        return super().dispatch(request, *args, **kwargs)