# GitHub 爬取模块

import requests
import json
import sqlite3
import os
import time
import random

# 数据库初始化
def init_db():
    db_path = os.path.join(os.path.dirname(__file__), "github_projects.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 创建项目表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS projects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        url TEXT,
        stars INTEGER,
        last_stars INTEGER,
        star_change INTEGER,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        source TEXT DEFAULT 'github'
    )
    ''')
    
    # 创建项目star历史表
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS project_star_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_name TEXT,
        stars INTEGER,
        recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (project_name) REFERENCES projects(name)
    )
    ''')
    
    # 添加source列（如果不存在）
    try:
        cursor.execute("ALTER TABLE projects ADD COLUMN source TEXT DEFAULT 'github'")
    except sqlite3.OperationalError:
        # 列已经存在，忽略错误
        pass
    
    conn.commit()
    conn.close()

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

# 获取GitHub热门项目
def crawl_github(per_page=50, days=30, github_token=None):
    """
    爬取GitHub热门项目
    :param per_page: 每页项目数量
    :param days: 统计最近多少天的star变化
    :param github_token: GitHub Token，用于增加API速率限制
    :return: 项目列表
    """
    # 初始化数据库
    init_db()
    
    # GitHub API URL，获取trending项目
    urls = [
        f"https://api.github.com/search/repositories?q=stars:>1000&sort=stars&order=desc&per_page={per_page}",
        f"https://api.github.com/search/repositories?q=stars:>1000&sort=updated&order=desc&per_page={per_page}",
        f"https://api.github.com/search/repositories?q=created:>{time.strftime('%Y-%m-%d', time.localtime(time.time() - days*24*3600))}&sort=stars&order=desc&per_page={per_page}"
    ]
    
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "GitHub Idea Collector"
    }
    
    # 添加GitHub Token（如果提供）
    if github_token:
        headers["Authorization"] = f"token {github_token}"
    
    all_items = []
    
    try:
        for url in urls:
            # 发送请求，带重试机制
            response = retry_request(url, headers)
            
            # 解析数据
            data = response.json()
            items = data.get("items", [])
            all_items.extend(items)
            
            # 遵循robots.txt的crawl-delay，设置为1秒
            time.sleep(1)
        
        # 去重，根据full_name去重
        unique_items = {}
        for item in all_items:
            if item["full_name"] not in unique_items:
                unique_items[item["full_name"]] = item
        
        items = list(unique_items.values())
        
        # 数据库连接
        db_path = os.path.join(os.path.dirname(__file__), "github_projects.db")
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        projects = []
        
        for item in items:
            name = item["full_name"]
            url = item["html_url"]
            description = item.get("description", "")
            current_stars = item["stargazers_count"]
            
            # 查询历史数据
            cursor.execute("SELECT stars FROM projects WHERE name = ?", (name,))
            result = cursor.fetchone()
            
            if result:
                last_stars = result[0]
                star_change = current_stars - last_stars
            else:
                last_stars = current_stars
                star_change = 0
            
            # 更新数据库
            cursor.execute('''
            INSERT OR REPLACE INTO projects (name, url, stars, last_stars, star_change, updated_at, source)
            VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, ?)
            ''', (name, url, current_stars, last_stars, star_change, "github"))
            
            # 插入star历史记录
            cursor.execute('''
            INSERT INTO project_star_history (project_name, stars, recorded_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ''', (name, current_stars))
            
            # 查询该项目近days天的star历史
            cursor.execute('''
            SELECT stars, recorded_at FROM project_star_history 
            WHERE project_name = ? AND recorded_at >= datetime('now', '-' || ? || ' days')
            ORDER BY recorded_at ASC
            ''', (name, days))
            star_history = cursor.fetchall()
            
            # 格式化历史数据
            star_trend = []
            for stars, recorded_at in star_history:
                star_trend.append({
                    "stars": stars,
                    "date": recorded_at
                })
            
            projects.append({
                "name": name,
                "url": url,
                "description": description,
                "stars": current_stars,
                "star_change": star_change,
                "source": "github",
                "star_trend": star_trend
            })
        
        conn.commit()
        conn.close()
        
        # 按star变化排序，取前per_page个
        projects.sort(key=lambda x: x["star_change"], reverse=True)
        return projects[:per_page]
        
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 403:
            # GitHub API速率限制
            print(f"爬取失败: {e}\n建议: 请在设置中添加GitHub Token以增加API速率限制")
        else:
            print(f"爬取失败: {e}")
        return []
    except requests.exceptions.RequestException as e:
        print(f"爬取失败: 网络错误 - {e}")
        return []
    except Exception as e:
        print(f"处理数据失败: {e}")
        return []

# 获取GitLab热门项目
def crawl_gitlab(per_page=50, days=30):
    """
    爬取GitLab热门项目（示例实现）
    :param per_page: 每页项目数量
    :param days: 统计最近多少天的star变化
    :return: 项目列表
    """
    # 示例实现，返回空列表
    # 实际实现时需要添加GitLab API调用逻辑
    return []

# 获取Gitee热门项目
def crawl_gitee(per_page=50, days=30):
    """
    爬取Gitee热门项目（示例实现）
    :param per_page: 每页项目数量
    :param days: 统计最近多少天的star变化
    :return: 项目列表
    """
    # 示例实现，返回空列表
    # 实际实现时需要添加Gitee API调用逻辑
    return []

# 统一爬取入口函数
def crawl_projects(per_page=50, days=30, sources=None, github_token=None):
    """
    统一爬取入口，支持多来源爬取
    :param per_page: 每页项目数量
    :param days: 统计最近多少天的star变化
    :param sources: 爬取来源列表
    :param github_token: GitHub Token，用于增加API速率限制
    :return: 项目列表
    """
    if sources is None:
        sources = ["github"]
    
    all_projects = []
    
    # 根据sources调用不同的爬取函数
    for source in sources:
        if source == "github":
            github_projects = crawl_github(per_page=per_page, days=days, github_token=github_token)
            all_projects.extend(github_projects)
        elif source == "gitlab":
            gitlab_projects = crawl_gitlab(per_page=per_page, days=days)
            all_projects.extend(gitlab_projects)
        elif source == "gitee":
            gitee_projects = crawl_gitee(per_page=per_page, days=days)
            all_projects.extend(gitee_projects)
    
    # 合并所有项目，按star_change排序
    all_projects.sort(key=lambda x: x["star_change"], reverse=True)
    
    # 去重，根据name去重
    unique_projects = {}
    for project in all_projects:
        if project["name"] not in unique_projects:
            unique_projects[project["name"]] = project
    
    # 返回前per_page个项目
    return list(unique_projects.values())[:per_page]
