import json
import logging
import time
import pytz
from django.core.cache import cache
from django.conf import settings
from .exceptions import CacheException

logger = logging.getLogger('blog_statistics')

class CacheUtils:
    """缓存操作工具类"""
    
    # 缓存键前缀
    ARTICLE_READ_COUNT_PREFIX = "article_read_count:"
    USER_READ_COUNT_PREFIX = "user_read_count:"
    UNIQUE_READERS_PREFIX = "unique_readers:"
    CACHE_HIT_RATE_PREFIX = "cache_hit_rate:"
    
    @classmethod
    def get_article_read_count(cls, article_id):
        """
        获取文章阅读次数（从缓存）
        
        Args:
            article_id: 文章ID
            
        Returns:
            int: 阅读次数
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.ARTICLE_READ_COUNT_PREFIX}{article_id}"
        return cls._get_cache_value(key)
    
    @classmethod
    def set_article_read_count(cls, article_id, count, timeout=None):
        """
        设置文章阅读次数到缓存
        
        Args:
            article_id: 文章ID
            count: 阅读次数
            timeout: 缓存超时时间
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.ARTICLE_READ_COUNT_PREFIX}{article_id}"
        timeout = timeout or settings.CACHE_TIMEOUT
        cls._set_cache_value(key, count, timeout)
    
    @classmethod
    def increment_article_read_count(cls, article_id, delta=1):
        """
        增加文章阅读次数
        
        Args:
            article_id: 文章ID
            delta: 增加量，默认为1
            
        Returns:
            int: 增加后的阅读次数
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.ARTICLE_READ_COUNT_PREFIX}{article_id}"
        try:
            # 尝试使用原子操作增加计数
            new_value = cls.safe_incr(key, delta)
            if new_value is None:
                # 如果键不存在，incr返回None，需要设置初始值
                new_value = delta
                cls.set_article_read_count(article_id, new_value)
            return new_value
        except Exception as e:
            logger.error(f"增加文章阅读次数失败: {str(e)}")
            raise CacheException(f"增加文章阅读次数失败: {str(e)}")
    
    @classmethod
    def get_user_read_count(cls, article_id, user_id):
        """
        获取用户阅读某文章的次数（从缓存）
        
        Args:
            article_id: 文章ID
            user_id: 用户ID
            
        Returns:
            int: 阅读次数
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.USER_READ_COUNT_PREFIX}{article_id}:{user_id}"
        return cls._get_cache_value(key)
    
    @classmethod
    def set_user_read_count(cls, article_id, user_id, count, timeout=None):
        """
        设置用户阅读某文章的次数到缓存
        
        Args:
            article_id: 文章ID
            user_id: 用户ID
            count: 阅读次数
            timeout: 缓存超时时间
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.USER_READ_COUNT_PREFIX}{article_id}:{user_id}"
        timeout = timeout or settings.CACHE_TIMEOUT
        cls._set_cache_value(key, count, timeout)
    
    @classmethod
    def increment_user_read_count(cls, article_id, user_id, delta=1):
        """
        增加用户阅读某文章的次数
        
        Args:
            article_id: 文章ID
            user_id: 用户ID
            delta: 增加量，默认为1
            
        Returns:
            int: 增加后的阅读次数
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.USER_READ_COUNT_PREFIX}{article_id}:{user_id}"
        try:
            # 尝试使用原子操作增加计数
            new_value = cls.safe_incr(key, delta)
            if new_value is None:
                # 如果键不存在，incr返回None，需要设置初始值
                new_value = delta
                cls.set_user_read_count(article_id, user_id, new_value)
            return new_value
        except Exception as e:
            logger.error(f"增加用户阅读次数失败: {str(e)}")
            raise CacheException(f"增加用户阅读次数失败: {str(e)}")
    
    @classmethod
    def get_unique_readers(cls, article_id):
        """
        获取文章独立阅读人数（从缓存）
        
        Args:
            article_id: 文章ID
            
        Returns:
            int: 独立阅读人数
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.UNIQUE_READERS_PREFIX}{article_id}"
        return cls._get_cache_value(key)
    
    @classmethod
    def set_unique_readers(cls, article_id, count, timeout=None):
        """
        设置文章独立阅读人数到缓存
        
        Args:
            article_id: 文章ID
            count: 独立阅读人数
            timeout: 缓存超时时间
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.UNIQUE_READERS_PREFIX}{article_id}"
        timeout = timeout or settings.CACHE_TIMEOUT
        cls._set_cache_value(key, count, timeout)
    
    @classmethod
    def increment_unique_readers(cls, article_id, delta=1):
        """
        增加文章独立阅读人数
        
        Args:
            article_id: 文章ID
            delta: 增加量，默认为1
            
        Returns:
            int: 增加后的独立阅读人数
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.UNIQUE_READERS_PREFIX}{article_id}"
        try:
            # 尝试使用原子操作增加计数
            new_value = cls.safe_incr(key, delta)
            if new_value is None:
                # 如果键不存在，incr返回None，需要设置初始值
                new_value = delta
                cls.set_unique_readers(article_id, new_value)
            return new_value
        except Exception as e:
            logger.error(f"增加独立阅读人数失败: {str(e)}")
            raise CacheException(f"增加独立阅读人数失败: {str(e)}")
    
    @classmethod
    def record_cache_hit(cls, operation):
        """
        记录缓存命中情况
        
        Args:
            operation: 操作名称
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.CACHE_HIT_RATE_PREFIX}{operation}"
        try:
            # 获取当前统计数据
            stats = cls._get_cache_value(key, default={'hits': 0, 'misses': 0, 'total': 0})
            
            # 更新命中次数
            stats['hits'] += 1
            stats['total'] += 1
            
            # 保存回缓存
            cls._set_cache_value(key, stats, timeout=settings.CACHE_TIMEOUT)
        except Exception as e:
            logger.error(f"记录缓存命中情况失败: {str(e)}")
            raise CacheException(f"记录缓存命中情况失败: {str(e)}")
    
    @classmethod
    def record_cache_miss(cls, operation):
        """
        记录缓存未命中情况
        
        Args:
            operation: 操作名称
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.CACHE_HIT_RATE_PREFIX}{operation}"
        try:
            # 获取当前统计数据
            stats = cls._get_cache_value(key, default={'hits': 0, 'misses': 0, 'total': 0})
            
            # 更新未命中次数
            stats['misses'] += 1
            stats['total'] += 1
            
            # 保存回缓存
            cls._set_cache_value(key, stats, timeout=settings.CACHE_TIMEOUT)
        except Exception as e:
            logger.error(f"记录缓存未命中情况失败: {str(e)}")
            raise CacheException(f"记录缓存未命中情况失败: {str(e)}")
    
    @classmethod
    def get_cache_hit_rate(cls, operation):
        """
        获取缓存命中率
        
        Args:
            operation: 操作名称
            
        Returns:
            float: 缓存命中率（0-1之间的小数）
            
        Raises:
            CacheException: 缓存操作异常
        """
        key = f"{cls.CACHE_HIT_RATE_PREFIX}{operation}"
        try:
            # 获取当前统计数据
            stats = cls._get_cache_value(key, default={'hits': 0, 'misses': 0, 'total': 0})
            
            # 计算命中率
            if stats['total'] == 0:
                return 0.0
            return stats['hits'] / stats['total']
        except Exception as e:
            logger.error(f"获取缓存命中率失败: {str(e)}")
            raise CacheException(f"获取缓存命中率失败: {str(e)}")
    
    @classmethod
    def _get_cache_value(cls, key, default=None):
        """
        从缓存获取值
        
        Args:
            key: 缓存键
            default: 默认值，如果键不存在则返回此值
            
        Returns:
            缓存中的值或默认值
            
        Raises:
            CacheException: 缓存操作异常
        """
        try:
            value = cache.get(key)
            if value is None:
                return default
            return value
        except Exception as e:
            logger.error(f"从缓存获取值失败: {str(e)}")
            raise CacheException(f"从缓存获取值失败: {str(e)}")
    
    @classmethod
    def _set_cache_value(cls, key, value, timeout=None):
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 要设置的值
            timeout: 超时时间（秒）
            
        Raises:
            CacheException: 缓存操作异常
        """
        try:
            cache.set(key, value, timeout=timeout)
        except Exception as e:
            logger.error(f"设置缓存值失败: {str(e)}")
            raise CacheException(f"设置缓存值失败: {str(e)}")
        

    @classmethod
    def safe_incr(cls, key, delta=1, timeout=None):
        """
        安全地增加计数器，如果键不存在则创建
        
        Args:
            key: 缓存键
            delta: 增加量
            timeout: 超时时间
            
        Returns:
            int: 增加后的值
            
        Raises:
            CacheException: 缓存操作异常
        """
        try:
            # 获取原始Redis连接
            from django_redis import get_redis_connection
            redis_conn = get_redis_connection("default")
            
            # 使用Lua脚本确保原子性
            lua_script = """
            local current = redis.call('GET', KEYS[1])
            if current then
                current = tonumber(current) + tonumber(ARGV[1])
            else
                current = tonumber(ARGV[1])
            end
            redis.call('SET', KEYS[1], current)
            if tonumber(ARGV[2]) > 0 then
                redis.call('EXPIRE', KEYS[1], ARGV[2])
            end
            return current
            """
            
            timeout = timeout or settings.CACHE_TIMEOUT
            result = redis_conn.eval(
                lua_script, 1, key, delta, timeout
            )
            
            return int(result)
        except Exception as e:
            logger.error(f"安全增加计数器失败: {str(e)}")
            raise CacheException(f"安全增加计数器失败: {str(e)}")
