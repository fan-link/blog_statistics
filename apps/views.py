import json
import logging
import uuid
from django.http import JsonResponse, HttpResponse
from django.views import View
from django.utils import timezone
from django.shortcuts import get_object_or_404, render
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from .models import Article
from .statistics import StatisticsService
from .exceptions import StatisticsException

logger = logging.getLogger('blog_statistics')

class ArticleDetailView(View):
    """文章详情页视图"""
    
    def get(self, request, article_id):
        """
        获取文章详情和统计数据
        
        Args:
            request: HTTP请求对象
            article_id: 文章ID
            
        Returns:
            HttpResponse: 渲染的文章详情页
        """
        try:
            # 获取文章
            article = get_object_or_404(Article, pk=article_id)
            
            # 获取用户ID，如果用户未登录，使用session ID作为临时用户ID
            if request.user.is_authenticated:
                user_id = request.user.id
            else:
                if "session_uuid" not in request.session:
                    request.session['session_uuid'] = str(uuid.uuid4())
                user_id = request.session['session_uuid']
            
            # 记录阅读行为
            statistics = StatisticsService.record_reading(article_id, user_id)
            
            # 渲染模板
            return render(request, 'blog_statistics_details.html', {
                'article': article,
                'statistics': statistics
            })
        except StatisticsException as e:
            logger.error(f"获取文章详情失败: {str(e)}")
            return render(request, 'error.html', {
                'error_message': f"获取统计数据失败: {str(e)}"
            })

class ArticleStatisticsView(View):
    """文章统计数据API视图"""
    
    def get(self, request, article_id):
        """
        获取文章统计数据
        
        Args:
            request: HTTP请求对象
            article_id: 文章ID
            
        Returns:
            JsonResponse: 包含统计数据的JSON响应
        """
        try:
            # 获取统计数据
            statistics = StatisticsService.get_statistics(article_id)
            
            # 返回JSON响应
            return JsonResponse(statistics, safe=False)
        except StatisticsException as e:
            logger.error(f"获取文章统计数据失败: {str(e)}")
            return JsonResponse({
                'error': f"获取统计数据失败: {str(e)}"
            }, status=500)

class CacheStatisticsView(View):
    """缓存命中率统计视图"""
    
    def get(self, request):
        """
        获取缓存命中率统计数据
        
        Args:
            request: HTTP请求对象
            
        Returns:
            JsonResponse: 包含缓存命中率统计数据的JSON响应
        """
        try:
            # 获取各种操作的缓存命中率
            operations = ['update_statistics', 'get_statistics']
            hit_rates = {}
            
            for op in operations:
                hit_rates[op] = StatisticsService.get_cache_hit_rate(op)
            
            # 返回JSON响应
            return JsonResponse({
                'cache_hit_rates': hit_rates,
                'timestamp': timezone.now().isoformat()
            })
        except StatisticsException as e:
            logger.error(f"获取缓存命中率统计数据失败: {str(e)}")
            return JsonResponse({
                'error': f"获取缓存命中率统计数据失败: {str(e)}"
            }, status=500)

@method_decorator(csrf_exempt, name='dispatch')
class SyncCacheView(View):
    """同步缓存与数据库视图"""
    
    def post(self, request):
        """
        同步缓存与数据库
        
        Args:
            request: HTTP请求对象
            
        Returns:
            JsonResponse: 包含同步结果的JSON响应
        """
        try:
            # 获取请求参数
            data = json.loads(request.body)
            print(data)
            article_id = data.get('article_id', None)
            
            # 执行同步
            count = StatisticsService.sync_cache_with_database(article_id)
            
            # 返回结果
            return JsonResponse({
                'success': True,
                'message': f"成功同步 {count} 篇文章的统计数据",
                'synced_articles_count': count
            })
        except StatisticsException as e:
            logger.error(f"同步缓存与数据库失败: {str(e)}")
            return JsonResponse({
                'success': False,
                'error': f"同步缓存与数据库失败: {str(e)}"
            }, status=500)
        except json.JSONDecodeError:
            return JsonResponse({
                'success': False,
                'error': "无效的JSON数据"
            }, status=400)
