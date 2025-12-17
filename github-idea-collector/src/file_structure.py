# 文件结构获取模块

import requests
import os
import time
import random
from cache_manager import CacheManager

# 初始化缓存管理器
cache_manager = CacheManager(max_size=100 * 1024 * 1024, max_age=7 * 24 * 3600)

# 带重试的请求函数
def retry_request(url, headers, max_retries=3, timeout=10):
    """
    带重试机制的HTTP请求
    :param url: 请求URL
    :param headers: 请求头
    :param max_retries: 最大重试次数
    :param timeout: 超时时间
    :return: 响应对象
    """
    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=headers, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                raise e
            # 指数退避重试
            delay = (2 ** attempt) + random.uniform(0, 1)
            time.sleep(delay)
    return None

# 获取GitHub项目的文件结构
def get_file_structure(repo_url, max_depth=1, github_token=None):
    """
    获取GitHub项目的文件结构，只关注README文件
    :param repo_url: 项目URL，如 https://github.com/user/repo
    :param max_depth: 最大递归深度，避免超时
    :param github_token: GitHub Token，用于增加API速率限制
    :return: 文件结构字典
    """
    try:
        # 解析仓库信息
        parts = repo_url.split("/")
        owner, repo = parts[-2], parts[-1]
        
        # GitHub API URL获取文件结构
        api_url = f"https://api.github.com/repos/{owner}/{repo}/contents"
        
        headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitHub Idea Collector"
        }
        
        # 添加GitHub Token（如果提供）
        if github_token:
            headers["Authorization"] = f"token {github_token}"
        
        # 获取根目录内容
        response = retry_request(api_url, headers)
        items = response.json()
        
        structure = {}
        for item in items:
            # 只关注README文件
            if item["type"] == "file" and item["name"].lower().startswith("readme"):
                structure[item["name"]] = {
                    "type": "file",
                    "url": item["html_url"],
                    "download_url": item["download_url"]
                }
        
        return structure
        
    except requests.exceptions.RequestException as e:
        return {"error": f"获取文件结构失败: {e}"}
    except Exception as e:
        return {"error": f"处理文件结构失败: {e}"}

# 获取文件内容
def get_file_content(repo_url, file_path, github_token=None):
    """
    获取文件内容，只处理README文件
    :param repo_url: 项目URL
    :param file_path: 文件路径
    :param github_token: GitHub Token，用于增加API速率限制
    :return: 文件内容
    """
    # 只处理README文件
    if not file_path.lower().startswith("readme"):
        return f"不支持预览该文件类型，仅支持README文件"
    
    # 检查缓存
    cached_content = cache_manager.get_cached_file(repo_url, file_path)
    if cached_content is not None:
        return cached_content
    
    try:
        # 解析仓库信息
        parts = repo_url.split("/")
        owner, repo = parts[-2], parts[-1]
        
        # GitHub API URL获取文件内容
        api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{file_path}"
        
        headers = {
            "Accept": "application/vnd.github.v3.raw",
            "User-Agent": "GitHub Idea Collector"
        }
        
        # 添加GitHub Token（如果提供）
        if github_token:
            headers["Authorization"] = f"token {github_token}"
        
        # 发送请求
        response = retry_request(api_url, headers)
        content = response.text
        
        # 解析README中的图片链接并下载
        import re
        # 匹配Markdown图片链接: ![alt text](image url)
        img_pattern = r'!\[.*?\]\((.*?)\)'
        img_urls = re.findall(img_pattern, content)
        
        for img_url in img_urls:
            try:
                # 下载图片到本地缓存
                # 解析图片文件名
                import os
                img_filename = os.path.basename(img_url.split('?')[0])
                
                # 如果是相对路径，构建完整URL
                if img_url.startswith('http'):
                    full_img_url = img_url
                else:
                    # 相对路径，构建完整URL
                    if img_url.startswith('/'):
                        full_img_url = f"https://github.com{img_url}"
                    else:
                        # 获取README文件所在目录
                        readme_dir = os.path.dirname(file_path) if os.path.dirname(file_path) else ''
                        full_img_url = f"https://raw.githubusercontent.com/{owner}/{repo}/main/{readme_dir}/{img_url}" if readme_dir else f"https://raw.githubusercontent.com/{owner}/{repo}/main/{img_url}"
                
                # 检查图片是否已缓存
                if not cache_manager.is_cached(repo_url, f"images/{img_filename}"):
                    # 发送请求下载图片
                    img_response = retry_request(full_img_url, headers)
                    img_content = img_response.content
                    
                    # 缓存图片
                    cache_manager.cache_file(repo_url, f"images/{img_filename}", img_content)
                    
                    # 添加延迟，遵循GitHub robots.txt
                    time.sleep(1)
            except Exception as img_e:
                # 图片下载失败不影响README内容获取
                print(f"图片下载失败: {img_e}")
        
        # 缓存文件内容
        cache_manager.cache_file(repo_url, file_path, content)
        
        # 添加延迟，遵循GitHub robots.txt
        time.sleep(1)
        
        return content
    except requests.exceptions.RequestException as e:
        return f"获取文件内容失败: {e}"
    except Exception as e:
        return f"处理文件内容失败: {e}"

# 将文件结构转换为Treeview数据
def build_treeview_structure(parent, structure, tree):
    """
    递归构建Treeview结构
    :param parent: 父节点ID
    :param structure: 文件结构字典
    :param tree: Treeview对象
    """
    if "error" in structure:
        tree.insert(parent, "end", text=structure["error"])
        return
    
    for name, item in structure.items():
        if item["type"] == "dir":
            node_id = tree.insert(parent, "end", text=f"📁 {name}")
            if "children" in item and item["children"]:
                build_treeview_structure(node_id, item["children"], tree)
        else:
            tree.insert(parent, "end", text=f"📄 {name}")
