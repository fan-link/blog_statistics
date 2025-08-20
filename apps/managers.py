import logging
from django.db import models
from .exceptions import DatabaseException

logger = logging.getLogger('blog_statistics')


class ReadingStatisticsManager(models.Manager):
    """阅读统计模型管理器，处理数据库相关操作"""
    
    def create_or_increment(self, article_id, user_id):
        """
        创建或增加用户的阅读次数
        
        Args:
            article_id: 文章ID
            user_id: 用户ID
            
        Returns:
            ReadingStatistics: 创建或更新后的统计对象
            
        Raises:
            DatabaseException: 数据库操作异常
        """
        try:
            # 尝试获取已存在的统计记录
            statistics, created = self.get_or_create(
                article_id=article_id,
                user_id=user_id,
                defaults={'reading_count': 1}
            )
            
            if not created:
                # 如果记录已存在，增加阅读次数并保存
                statistics.reading_count += 1
                statistics.save()
                
            return statistics
        except Exception as e:
            logger.error(f"数据库操作异常: {str(e)}")
            raise DatabaseException(f"更新阅读统计失败: {str(e)}")
    
    def get_total_readings(self, article_id):
        """
        获取文章总阅读次数
        
        Args:
            article_id: 文章ID
            
        Returns:
            int: 总阅读次数
            
        Raises:
            DatabaseException: 数据库操作异常
        """
        try:
            from django.db.models import Sum
            result = self.filter(article_id=article_id).aggregate(total=Sum('reading_count'))
            print(f"获取总阅读次数成功: {result['total']}")
            return result['total'] or 0
        except Exception as e:
            logger.error(f"获取总阅读次数失败: {str(e)}")
            raise DatabaseException(f"获取总阅读次数失败: {str(e)}")
    
    def get_unique_readers(self, article_id):
        """
        获取文章独立阅读人数
        
        Args:
            article_id: 文章ID
            
        Returns:
            int: 独立阅读人数
            
        Raises:
            DatabaseException: 数据库操作异常
        """
        try:
            return self.filter(article_id=article_id).count()
        except Exception as e:
            logger.error(f"获取独立阅读人数失败: {str(e)}")
            raise DatabaseException(f"获取独立阅读人数失败: {str(e)}")
