import logging
import threading
from django.db import transaction
from django.utils import timezone
from .models import ReadingStatistics
from .managers import ReadingStatisticsManager
from .utils import CacheUtils
from .exceptions import CacheException, DatabaseException, StatisticsException

logger = logging.getLogger('blog_statistics')

class StatisticsService:
    """统计服务，处理阅读统计相关业务逻辑"""
    
    # 异步更新数据库的锁，防止并发问题
    _db_update_lock = threading.Lock()
    
    @classmethod
    def record_reading(cls, article_id, user_id):
        """
        记录用户阅读文章的行为
        
        Args:
            article_id: 文章ID
            user_id: 用户ID
            
        Returns:
            dict: 包含更新后的统计数据的字典
            
        Raises:
            StatisticsException: 统计操作异常
        """
        try:
            # 1. 更新缓存中的统计数据
            cls._update_cache_statistics(article_id, user_id)
            
            # 2. 异步更新数据库
            cls._async_update_database(article_id, user_id)
            
            # 3. 返回更新后的统计数据
            return cls._get_statistics(article_id)
        except (CacheException, DatabaseException) as e:
            logger.error(f"记录阅读行为失败: {str(e)}")
            raise StatisticsException(f"记录阅读行为失败: {str(e)}")
    
    @classmethod
    def get_statistics(cls, article_id):
        """
        获取文章的统计数据
        
        Args:
            article_id: 文章ID
            
        Returns:
            dict: 包含统计数据的字典
            
        Raises:
            StatisticsException: 统计操作异常
        """
        try:
            return cls._get_statistics(article_id)
        except (CacheException, DatabaseException) as e:
            logger.error(f"获取统计数据失败: {str(e)}")
            raise StatisticsException(f"获取统计数据失败: {str(e)}")
    
    @classmethod
    def get_cache_hit_rate(cls, operation):
        """
        获取缓存命中率
        
        Args:
            operation: 操作名称
            
        Returns:
            float: 缓存命中率（0-1之间的小数）
            
        Raises:
            StatisticsException: 统计操作异常
        """
        try:
            return CacheUtils.get_cache_hit_rate(operation)
        except CacheException as e:
            logger.error(f"获取缓存命中率失败: {str(e)}")
            raise StatisticsException(f"获取缓存命中率失败: {str(e)}")
    
    @classmethod
    def _update_cache_statistics(cls, article_id, user_id):
        """
        更新缓存中的统计数据
        
        Args:
            article_id: 文章ID
            user_id: 用户ID
            
        Raises:
            CacheException: 缓存操作异常
        """
        # 1. 获取用户当前阅读次数
        user_read_count = CacheUtils.get_user_read_count(article_id, user_id)
        is_first_read = user_read_count is None or user_read_count == 0
        
        # 2. 更新用户阅读次数
        CacheUtils.increment_user_read_count(article_id, user_id)
        
        # 3. 更新文章总阅读次数
        CacheUtils.increment_article_read_count(article_id)
        
        # 4. 如果是首次阅读，增加独立阅读人数
        if is_first_read:
            CacheUtils.increment_unique_readers(article_id)
        
        # 5. 记录缓存命中情况
        CacheUtils.record_cache_hit('update_statistics')
    
    @classmethod
    def _async_update_database(cls, article_id, user_id):
        """
        异步更新数据库
        
        Args:
            article_id: 文章ID
            user_id: 用户ID
        """
        # 使用线程异步更新数据库
        def update_db():
            try:
                # 使用锁防止并发问题
                with cls._db_update_lock:
                    # 使用事务确保数据一致性
                    with transaction.atomic():
                        # 创建或更新用户阅读统计
                        ReadingStatistics.objects.create_or_increment(
                            article_id=article_id,
                            user_id=user_id
                        )
            except Exception as e:
                logger.error(f"异步更新数据库失败: {str(e)}")
        
        # 启动线程执行数据库更新
        thread = threading.Thread(target=update_db)
        thread.daemon = True
        thread.start()
    
    @classmethod
    def _get_statistics(cls, article_id):
        """
        获取文章的统计数据
        
        Args:
            article_id: 文章ID
            
        Returns:
            dict: 包含统计数据的字典
            
        Raises:
            CacheException: 缓存操作异常
            DatabaseException: 数据库操作异常
        """
        # 1. 尝试从缓存获取统计数据
        total_readings = CacheUtils.get_article_read_count(article_id)
        unique_readers = CacheUtils.get_unique_readers(article_id)
        
        # 2. 如果缓存中没有数据，从数据库加载
        if total_readings is None or unique_readers is None:
            # 记录缓存未命中
            CacheUtils.record_cache_miss('get_statistics')
            
            # 从数据库获取数据
            total_readings = ReadingStatistics.objects.get_total_readings(article_id)
            unique_readers = ReadingStatistics.objects.get_unique_readers(article_id)
            
            # 更新缓存
            CacheUtils.set_article_read_count(article_id, total_readings)
            CacheUtils.set_unique_readers(article_id, unique_readers)
        else:
            # 记录缓存命中
            CacheUtils.record_cache_hit('get_statistics')
        
        # 3. 返回统计数据
        return {
            'article_id': article_id,
            'total_readings': total_readings or 0,
            'unique_readers': unique_readers or 0,
            'timestamp': timezone.now().isoformat()
        }
    
    @classmethod
    def sync_cache_with_database(cls, article_id=None):
        """
        同步缓存与数据库中的统计数据
        
        Args:
            article_id: 文章ID，如果为None则同步所有文章
            
        Returns:
            int: 同步的文章数量
            
        Raises:
            StatisticsException: 统计操作异常
        """
        try:
            from django.db.models import Count
            
            count = 0
            if article_id:
                # 同步指定文章
                articles = [ReadingStatistics.objects.filter(article_id=article_id).first()]
            else:
                # 同步所有文章
                articles = ReadingStatistics.objects.values('article_id').distinct()
            
            for article in articles:
                if article_id:
                    article_id_value = article_id
                else:
                    article_id_value = article['article_id']
                
                # 获取数据库中的统计数据
                total_readings = ReadingStatistics.objects.get_total_readings(article_id_value)
                unique_readers = ReadingStatistics.objects.get_unique_readers(article_id_value)
                
                # 更新缓存
                CacheUtils.set_article_read_count(article_id_value, total_readings)
                CacheUtils.set_unique_readers(article_id_value, unique_readers)
                
                # 获取所有用户阅读次数并更新缓存
                user_stats = ReadingStatistics.objects.filter(article_id=article_id_value)
                for stat in user_stats:
                    CacheUtils.set_user_read_count(
                        article_id_value, 
                        stat.user_id, 
                        stat.reading_count
                    )
                
                count += 1
            
            return count
        except (CacheException, DatabaseException) as e:
            logger.error(f"同步缓存与数据库失败: {str(e)}")
            raise StatisticsException(f"同步缓存与数据库失败: {str(e)}")
