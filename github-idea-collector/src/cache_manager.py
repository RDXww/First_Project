# 缓存管理模块

import os
import json
import time
import shutil
import hashlib

class CacheManager:
    def __init__(self, cache_dir=None, max_size=100 * 1024 * 1024, max_age=7 * 24 * 3600):
        """
        初始化缓存管理器
        :param cache_dir: 缓存目录，默认使用系统临时目录
        :param max_size: 最大缓存大小（字节），默认100MB
        :param max_age: 最大缓存年龄（秒），默认7天
        """
        if cache_dir is None:
            self.cache_dir = os.path.join(os.path.dirname(__file__), "cache")
        else:
            self.cache_dir = cache_dir
        
        self.max_size = max_size
        self.max_age = max_age
        
        # 创建缓存目录
        os.makedirs(self.cache_dir, exist_ok=True)
        
        # 创建元数据文件
        self.metadata_file = os.path.join(self.cache_dir, "metadata.json")
        if not os.path.exists(self.metadata_file):
            with open(self.metadata_file, "w") as f:
                json.dump({}, f)
    
    def _get_metadata(self):
        """获取缓存元数据"""
        with open(self.metadata_file, "r") as f:
            return json.load(f)
    
    def _save_metadata(self, metadata):
        """保存缓存元数据"""
        with open(self.metadata_file, "w") as f:
            json.dump(metadata, f, indent=2)
    
    def _get_project_key(self, repo_url):
        """
        生成项目唯一标识符
        :param repo_url: 项目URL
        :return: 项目键
        """
        return hashlib.md5(repo_url.encode()).hexdigest()
    
    def _get_file_key(self, repo_url, file_path):
        """
        生成文件唯一标识符
        :param repo_url: 项目URL
        :param file_path: 文件路径
        :return: 文件键
        """
        return hashlib.md5((repo_url + file_path).encode()).hexdigest()
    
    def get_cache_path(self, repo_url, file_path=None):
        """
        获取缓存路径
        :param repo_url: 项目URL
        :param file_path: 文件路径，None表示项目根目录
        :return: 缓存路径
        """
        project_key = self._get_project_key(repo_url)
        project_dir = os.path.join(self.cache_dir, project_key)
        
        if file_path is None:
            return project_dir
        else:
            return os.path.join(project_dir, file_path)
    
    def cache_file(self, repo_url, file_path, content):
        """
        缓存文件内容
        :param repo_url: 项目URL
        :param file_path: 文件路径
        :param content: 文件内容
        """
        cache_path = self.get_cache_path(repo_url, file_path)
        
        # 创建目录
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        
        # 写入文件
        with open(cache_path, "wb") as f:
            if isinstance(content, str):
                f.write(content.encode("utf-8"))
            else:
                f.write(content)
        
        # 更新元数据
        metadata = self._get_metadata()
        file_key = self._get_file_key(repo_url, file_path)
        
        file_size = os.path.getsize(cache_path)
        
        metadata[file_key] = {
            "repo_url": repo_url,
            "file_path": file_path,
            "file_size": file_size,
            "created_at": time.time(),
            "accessed_at": time.time()
        }
        
        self._save_metadata(metadata)
        
        # 检查并清理缓存
        self.clean_cache()
    
    def get_cached_file(self, repo_url, file_path):
        """
        获取缓存的文件内容（文本）
        :param repo_url: 项目URL
        :param file_path: 文件路径
        :return: 文件内容，None表示未缓存
        """
        cache_path = self.get_cache_path(repo_url, file_path)
        
        if not os.path.exists(cache_path):
            return None
        
        # 更新访问时间
        metadata = self._get_metadata()
        file_key = self._get_file_key(repo_url, file_path)
        
        if file_key in metadata:
            metadata[file_key]["accessed_at"] = time.time()
            self._save_metadata(metadata)
        
        # 读取文件内容
        with open(cache_path, "rb") as f:
            return f.read().decode("utf-8")
    
    def get_cached_file_binary(self, repo_url, file_path):
        """
        获取缓存的文件内容（二进制）
        :param repo_url: 项目URL
        :param file_path: 文件路径
        :return: 文件内容，None表示未缓存
        """
        cache_path = self.get_cache_path(repo_url, file_path)
        
        if not os.path.exists(cache_path):
            return None
        
        # 更新访问时间
        metadata = self._get_metadata()
        file_key = self._get_file_key(repo_url, file_path)
        
        if file_key in metadata:
            metadata[file_key]["accessed_at"] = time.time()
            self._save_metadata(metadata)
        
        # 读取文件内容
        with open(cache_path, "rb") as f:
            return f.read()
    
    def is_cached(self, repo_url, file_path):
        """
        检查文件是否已缓存
        :param repo_url: 项目URL
        :param file_path: 文件路径
        :return: 是否已缓存
        """
        cache_path = self.get_cache_path(repo_url, file_path)
        return os.path.exists(cache_path)
    
    def get_cache_size(self):
        """
        获取当前缓存大小
        :return: 缓存大小（字节）
        """
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(self.cache_dir):
            for filename in filenames:
                if filename != "metadata.json":
                    filepath = os.path.join(dirpath, filename)
                    total_size += os.path.getsize(filepath)
        return total_size
    
    def clean_cache(self):
        """
        清理缓存
        1. 删除过期缓存
        2. 如果超过最大大小，删除最久未访问的缓存
        """
        current_time = time.time()
        metadata = self._get_metadata()
        
        # 1. 删除过期缓存
        expired_keys = []
        for file_key, data in metadata.items():
            if current_time - data["created_at"] > self.max_age:
                expired_keys.append(file_key)
        
        for file_key in expired_keys:
            cache_path = self.get_cache_path(metadata[file_key]["repo_url"], metadata[file_key]["file_path"])
            if os.path.exists(cache_path):
                os.remove(cache_path)
            del metadata[file_key]
        
        # 2. 检查缓存大小
        current_size = self.get_cache_size()
        
        if current_size > self.max_size:
            # 按访问时间排序，删除最久未访问的缓存
            sorted_keys = sorted(metadata.keys(), key=lambda k: metadata[k]["accessed_at"])
            
            while current_size > self.max_size and sorted_keys:
                file_key = sorted_keys.pop(0)
                file_data = metadata[file_key]
                
                cache_path = self.get_cache_path(file_data["repo_url"], file_data["file_path"])
                if os.path.exists(cache_path):
                    file_size = os.path.getsize(cache_path)
                    os.remove(cache_path)
                    current_size -= file_size
                
                del metadata[file_key]
        
        # 保存更新后的元数据
        self._save_metadata(metadata)
    
    def clear_cache(self, repo_url=None):
        """
        清空缓存
        :param repo_url: 项目URL，None表示清空所有缓存
        """
        if repo_url is None:
            # 清空所有缓存
            for dirpath, dirnames, filenames in os.walk(self.cache_dir):
                for filename in filenames:
                    if filename != "metadata.json":
                        os.remove(os.path.join(dirpath, filename))
            
            # 清空元数据
            self._save_metadata({})
        else:
            # 清空特定项目的缓存
            project_key = self._get_project_key(repo_url)
            project_dir = os.path.join(self.cache_dir, project_key)
            
            if os.path.exists(project_dir):
                shutil.rmtree(project_dir)
            
            # 更新元数据
            metadata = self._get_metadata()
            keys_to_delete = [k for k, v in metadata.items() if v["repo_url"] == repo_url]
            for key in keys_to_delete:
                del metadata[key]
            
            self._save_metadata(metadata)
