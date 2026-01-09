from ckeditor_uploader.widgets import CKEditorUploadingWidget
from django import forms
from django.contrib import admin
from django.utils.safestring import mark_safe
from .models import Comment
from .models import Category, News

class NewsAdminForm(forms.ModelForm):
    """Подключаем ckeditor в админку"""
    content = forms.CharField(widget=CKEditorUploadingWidget())

    class Meta:
        model = News
        fields = '__all__'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('news', 'user', 'created_at', 'is_active')
    list_filter = ('is_active', 'created_at')
    search_fields = ('news__title', 'user__username', 'text')




class NewsAdmin(admin.ModelAdmin):
    """Статья в админке"""
    form = NewsAdminForm
    list_display = ('id', 'title', 'author', 'category', 'created_at', 'updated_at', 'is_published', 'get_photo')
    list_display_links = ('id', 'title')
    search_fields = ('title', 'content')
    list_editable = ('is_published',)
    list_filter = ('is_published', 'category', 'author')
    fields = (
        'title',
        'author',
        'category',
        'content',
        'photo',
        'get_photo',
        'is_published',
        'views',
        'created_at',
        'updated_at',
    )
    readonly_fields = ('get_photo', 'views', 'created_at', 'updated_at')
    save_on_top = True

    def save_model(self, request, obj, form, change):
        # если автор не указан — ставим текущего пользователя
        if not obj.author:
            obj.author = request.user
        super().save_model(request, obj, form, change)

    def get_photo(self, obj):
        if obj.photo:
            return mark_safe(f'<img src="{obj.photo.url}" width="50">')
        return '-'

    get_photo.short_description = 'Миниатюра'


class CategoryAdmin(admin.ModelAdmin):
    """Категории в админке"""
    list_display = ('id', 'title')
    list_display_links = ('id', 'title')
    search_fields = ('title',)


admin.site.register(News, NewsAdmin)
admin.site.register(Category, CategoryAdmin)


admin.site.site_title = 'Управление новостями'
admin.site.site_header = 'Управление новостями'
