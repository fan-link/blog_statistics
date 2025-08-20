import uuid
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User
from .managers import ReadingStatisticsManager


class Article(models.Model):
    """文章模型"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ReadingStatisticsManager()
    
    class Meta:
        db_table = 'blog_article'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title

class ReadingStatistics(models.Model):
    """阅读统计模型"""
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='statistics')
    user_id = models.UUIDField()  # 用户ID，可以是匿名用户的临时ID
    reading_count = models.IntegerField(default=0)  # 该用户阅读该文章的次数
    first_read_at = models.DateTimeField(default=timezone.now)  # 首次阅读时间
    last_read_at = models.DateTimeField(auto_now=True)  # 最后一次阅读时间
    
    objects = ReadingStatisticsManager()
    
    class Meta:
        db_table = 'blog_reading_statistics'
        unique_together = ('article', 'user_id')  # 一个用户对一篇文章只有一条统计记录
    
    def __str__(self):
        return f"{self.article.title} - User {self.user_id}"

