"""
自定义异常类
"""

class BlogException(Exception):
    """博客系统基础异常"""
    pass

class CacheException(BlogException):
    """缓存相关异常"""
    pass

class DatabaseException(BlogException):
    """数据库相关异常"""
    pass

class StatisticsException(BlogException):
    """统计相关异常"""
    pass
