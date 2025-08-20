from django.urls import path
from . import views

app_name = 'apps'

urlpatterns = [
    # 文章详情页
    path('apps/article/<uuid:article_id>/', views.ArticleDetailView.as_view(), name='article_detail'),
    
    # 文章统计数据API
    path('apps/article/<uuid:article_id>/statistics/', views.ArticleStatisticsView.as_view(), name='article_statistics'),
    
    # 缓存命中率统计API
    path('apps/cache/statistics/', views.CacheStatisticsView.as_view(), name='cache_statistics'),
    
    # 同步缓存与数据库API
    path('apps/cache/sync/', views.SyncCacheView.as_view(), name='sync_cache'),
]
