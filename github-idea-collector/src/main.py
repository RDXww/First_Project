# GitHub Idea Collector
# 主程序入口

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import subprocess
import threading
import webbrowser
import requests
import json
import time
from github_crawler import crawl_projects
from file_structure import get_file_structure, get_file_content
from cache_manager import CacheManager

# 初始化缓存管理器
cache_manager = CacheManager()

class GitHubIdeaCollector:
    def __init__(self, root):
        self.root = root
        self.root.title("GitHub Idea Collector")
        self.root.geometry("1000x600")
        
        # 设置文件路径
        self.settings_file = os.path.join(os.path.dirname(__file__), "settings.json")
        
        # 初始化设置
        self.settings = {
            "per_page": 10,
            "days": 30,
            "sources": ["github"],
            "max_depth": 1,
            "cache_size": 100,
            "cache_age": 7,
            "github_token": "",
            "is_logged_in": False
        }
        
        # 读取保存的设置
        self.load_settings()
        
        # 初始化数据
        self.projects = []
        self.current_project = None
        self.current_file_structure = None
        
        # 创建GUI组件
        self.create_widgets()
        
        # 初始加载数据
        self.load_projects()
    
    def load_settings(self):
        """
        从文件中加载设置
        """
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:
                        saved_settings = json.loads(content)
                        # 更新当前设置
                        self.settings.update(saved_settings)
        except json.JSONDecodeError:
            print(f"加载设置失败: 无效的JSON格式")
        except Exception as e:
            print(f"加载设置失败: {str(e)}")
    
    def save_settings_to_file(self):
        """
        将设置保存到文件
        """
        try:
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"保存设置失败: {str(e)}")
    
    def create_widgets(self):
        # 创建菜单栏
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)
        
        # 文件菜单
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="文件", menu=file_menu)
        file_menu.add_command(label="刷新数据", command=self.load_projects)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        
        # 账号菜单
        account_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="账号", menu=account_menu)
        account_menu.add_command(label="登录GitHub", command=self.show_login_window)
        account_menu.add_command(label="注销", command=self.logout)
        
        # 设置菜单
        settings_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="设置", menu=settings_menu)
        settings_menu.add_command(label="爬取设置", command=self.open_settings)
        
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 左侧项目列表
        left_frame = ttk.Frame(main_frame)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 项目列表标题
        ttk.Label(left_frame, text="GitHub 热门项目", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=5)
        
        # 项目列表
        self.project_tree = ttk.Treeview(left_frame, columns=("name", "stars", "change"), show="headings")
        self.project_tree.heading("name", text="项目名称")
        self.project_tree.heading("stars", text="Stars")
        self.project_tree.heading("change", text="Star变化")
        
        self.project_tree.column("name", width=300)
        self.project_tree.column("stars", width=100, anchor=tk.CENTER)
        self.project_tree.column("change", width=100, anchor=tk.CENTER)
        
        self.project_tree.pack(fill=tk.BOTH, expand=True, pady=5)
        self.project_tree.bind("<<TreeviewSelect>>", self.on_project_select)
        
        # 右侧详情
        self.right_frame = ttk.Frame(main_frame)
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 项目描述
        ttk.Label(self.right_frame, text="项目描述", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=5)
        self.description_text = tk.Text(self.right_frame, height=5, wrap=tk.WORD, font=("Arial", 10))
        self.description_text.pack(fill=tk.X, pady=5)
        self.description_text.config(state=tk.DISABLED)
        
        # 文件结构标题
        ttk.Label(self.right_frame, text="README文件", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=5)
        
        # 文件结构Treeview
        self.file_tree = ttk.Treeview(self.right_frame)
        self.file_tree.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 添加Treeview滚动条
        tree_scroll = ttk.Scrollbar(self.file_tree, orient=tk.VERTICAL, command=self.file_tree.yview)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_tree.configure(yscrollcommand=tree_scroll.set)
        
        # 底部操作栏
        bottom_frame = ttk.Frame(self.right_frame)
        bottom_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5)
        
        # URL显示
        ttk.Label(bottom_frame, text="项目URL: ").pack(side=tk.LEFT, padx=5)
        self.url_var = tk.StringVar()
        url_entry = ttk.Entry(bottom_frame, textvariable=self.url_var, width=50)
        url_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 文件预览按钮
        self.preview_button = ttk.Button(bottom_frame, text="预览文件", command=self.preview_file, state=tk.DISABLED)
        self.preview_button.pack(side=tk.RIGHT, padx=5)
        
        # 一键Clone按钮
        clone_button = ttk.Button(bottom_frame, text="一键Clone", command=self.clone_project)
        clone_button.pack(side=tk.RIGHT, padx=5)
    
    def load_projects(self):
        """加载GitHub项目数据"""
        # 显示加载提示
        self.status_var = tk.StringVar()
        self.status_var.set("正在爬取GitHub热门项目，请稍候...")
        status_window = tk.Toplevel(self.root)
        status_window.title("加载中")
        status_window.geometry("300x100")
        status_window.transient(self.root)
        status_window.grab_set()
        
        ttk.Label(status_window, textvariable=self.status_var).pack(pady=20)
        progress = ttk.Progressbar(status_window, mode='indeterminate')
        progress.pack(fill=tk.X, padx=20, pady=10)
        progress.start()
        
        # 清空现有项目
        for item in self.project_tree.get_children():
            self.project_tree.delete(item)
        
        # 在新线程中执行爬取
        def do_crawl():
            try:
                # 爬取数据
                self.projects = crawl_projects(
                    per_page=self.settings.get("per_page", 10),
                    days=self.settings.get("days", 30),
                    sources=self.settings.get("sources", ["github"]),
                    github_token=self.settings.get("github_token", "")
                )
                
                # 在主线程中更新UI
                def update_ui():
                    # 添加到列表
                    if self.projects:
                        for index, project in enumerate(self.projects):
                            self.project_tree.insert("", tk.END, values=(project["name"], project["stars"], project["star_change"]), iid=index)
                        messagebox.showinfo("提示", f"成功加载 {len(self.projects)} 个项目")
                    else:
                        messagebox.showwarning("提示", "未加载到任何项目，请检查GitHub Token或网络连接")
                    status_window.destroy()
                
                self.root.after(0, update_ui)
            except Exception as e:
                def show_error():
                    messagebox.showerror("错误", f"爬取失败: {str(e)}")
                    status_window.destroy()
                self.root.after(0, show_error)
        
        # 启动爬取线程
        crawl_thread = threading.Thread(target=do_crawl)
        crawl_thread.daemon = True
        crawl_thread.start()
    
    def show_login_window(self):
        """显示GitHub登录窗口"""
        # 创建登录窗口
        login_window = tk.Toplevel(self.root)
        login_window.title("GitHub登录")
        login_window.geometry("400x300")
        login_window.transient(self.root)
        login_window.grab_set()
        
        # 登录框架
        login_frame = ttk.Frame(login_window, padding="20")
        login_frame.pack(fill=tk.BOTH, expand=True)
        
        # 标题
        ttk.Label(login_frame, text="GitHub登录", font=("Arial", 14, "bold")).pack(anchor=tk.CENTER, pady=20)
        
        # 提示信息
        ttk.Label(login_frame, text="请输入您的GitHub个人访问令牌（Personal Access Token）:", wraplength=350).pack(anchor=tk.CENTER, pady=10)
        
        # Token输入框
        token_var = tk.StringVar()
        token_frame = ttk.Frame(login_frame)
        token_frame.pack(fill=tk.X, pady=10)
        ttk.Label(token_frame, text="Token: ", width=10).pack(side=tk.LEFT, padx=5)
        token_entry = ttk.Entry(token_frame, textvariable=token_var, show="*", width=30)
        token_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        # 帮助链接
        help_label = tk.Label(login_frame, text="如何获取GitHub个人访问令牌？", fg="blue", cursor="hand2")
        help_label.pack(anchor=tk.CENTER, pady=10)
        help_label.bind("<Button-1>", lambda e: webbrowser.open("https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/creating-a-personal-access-token"))
        
        # 登录按钮
        def login():
            token = token_var.get().strip()
            if not token:
                messagebox.showwarning("警告", "请输入个人访问令牌")
                return
            
            # 验证Token有效性
            headers = {
                "Authorization": f"token {token}",
                "User-Agent": "GitHub Idea Collector"
            }
            
            try:
                response = requests.get("https://api.github.com/user", headers=headers, timeout=10)
                if response.status_code == 200:
                    # Token有效，保存设置
                    self.settings["github_token"] = token
                    self.settings["is_logged_in"] = True
                    # 将设置保存到文件
                    self.save_settings_to_file()
                    messagebox.showinfo("成功", "登录成功！")
                    login_window.destroy()
                else:
                    messagebox.showerror("错误", f"登录失败: {response.json().get('message', '无效的令牌')}")
            except requests.exceptions.RequestException as e:
                messagebox.showerror("错误", f"网络错误: {str(e)}")
        
        # 按钮框架
        button_frame = ttk.Frame(login_frame)
        button_frame.pack(fill=tk.X, pady=20)
        
        ttk.Button(button_frame, text="登录", command=login, width=10).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="取消", command=login_window.destroy, width=10).pack(side=tk.RIGHT, padx=5)
    
    def open_settings(self):
        """打开设置窗口"""
        # 创建设置窗口
        settings_window = tk.Toplevel(self.root)
        settings_window.title("设置")
        settings_window.geometry("500x450")
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # 设置框架
        settings_frame = ttk.Frame(settings_window, padding="10")
        settings_frame.pack(fill=tk.BOTH, expand=True)
        
        # 使用Notebook创建多个标签页
        notebook = ttk.Notebook(settings_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 爬取设置标签页
        crawl_frame = ttk.Frame(notebook)
        notebook.add(crawl_frame, text="爬取设置")
        
        # 爬取数量设置
        ttk.Label(crawl_frame, text="爬取设置", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=10)
        
        per_page_frame = ttk.Frame(crawl_frame)
        per_page_frame.pack(fill=tk.X, pady=5)
        ttk.Label(per_page_frame, text="获取项目数量(n): ", width=20).pack(side=tk.LEFT, padx=5)
        self.per_page_var = tk.StringVar(value=str(self.settings.get("per_page", 10)))
        per_page_entry = ttk.Entry(per_page_frame, textvariable=self.per_page_var, width=10)
        per_page_entry.pack(side=tk.LEFT, padx=5)
        ttk.Label(per_page_frame, text="(1-100)").pack(side=tk.LEFT, padx=5)
        
        # 天数设置
        days_frame = ttk.Frame(crawl_frame)
        days_frame.pack(fill=tk.X, pady=5)
        ttk.Label(days_frame, text="统计天数(m): ", width=20).pack(side=tk.LEFT, padx=5)
        self.days_var = tk.StringVar(value=str(self.settings.get("days", 30)))
        days_entry = ttk.Entry(days_frame, textvariable=self.days_var, width=10)
        days_entry.pack(side=tk.LEFT, padx=5)
        ttk.Label(days_frame, text="(1-365)").pack(side=tk.LEFT, padx=5)
        
        # GitHub Token设置
        token_frame = ttk.Frame(crawl_frame)
        token_frame.pack(fill=tk.X, pady=5)
        ttk.Label(token_frame, text="GitHub Token: ", width=20).pack(side=tk.LEFT, padx=5)
        self.token_var = tk.StringVar(value=self.settings.get("github_token", ""))
        token_entry = ttk.Entry(token_frame, textvariable=self.token_var, show="*")
        token_entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        ttk.Label(token_frame, text="(可选，用于增加API速率限制)").pack(side=tk.LEFT, padx=5)
        
        # 爬取来源设置
        ttk.Label(crawl_frame, text="爬取来源:", font=("Arial", 10, "bold")).pack(anchor=tk.W, pady=10)
        
        self.sources_vars = {
            "github": tk.BooleanVar(value="github" in self.settings.get("sources", ["github"])),
            "gitlab": tk.BooleanVar(value="gitlab" in self.settings.get("sources", [])),
            "gitee": tk.BooleanVar(value="gitee" in self.settings.get("sources", []))
        }
        
        ttk.Checkbutton(crawl_frame, text="GitHub", variable=self.sources_vars["github"]).pack(anchor=tk.W, padx=15, pady=5)
        ttk.Checkbutton(crawl_frame, text="GitLab", variable=self.sources_vars["gitlab"]).pack(anchor=tk.W, padx=15, pady=5)
        ttk.Checkbutton(crawl_frame, text="Gitee", variable=self.sources_vars["gitee"]).pack(anchor=tk.W, padx=15, pady=5)
        
        # 文件结构设置标签页
        file_frame = ttk.Frame(notebook)
        notebook.add(file_frame, text="文件结构")
        
        ttk.Label(file_frame, text="文件结构设置", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=10)
        
        # 文件结构最大深度
        depth_frame = ttk.Frame(file_frame)
        depth_frame.pack(fill=tk.X, pady=5)
        ttk.Label(depth_frame, text="最大递归深度: ", width=20).pack(side=tk.LEFT, padx=5)
        self.max_depth_var = tk.StringVar(value=str(self.settings.get("max_depth", 3)))
        depth_entry = ttk.Entry(depth_frame, textvariable=self.max_depth_var, width=10)
        depth_entry.pack(side=tk.LEFT, padx=5)
        ttk.Label(depth_frame, text="(1-5, 建议3)").pack(side=tk.LEFT, padx=5)
        
        # 缓存设置标签页
        cache_frame = ttk.Frame(notebook)
        notebook.add(cache_frame, text="缓存设置")
        
        ttk.Label(cache_frame, text="缓存设置", font=("Arial", 12, "bold")).pack(anchor=tk.W, pady=10)
        
        # 最大缓存大小
        cache_size_frame = ttk.Frame(cache_frame)
        cache_size_frame.pack(fill=tk.X, pady=5)
        ttk.Label(cache_size_frame, text="最大缓存大小: ", width=20).pack(side=tk.LEFT, padx=5)
        self.cache_size_var = tk.StringVar(value=str(self.settings.get("cache_size", 100)))
        cache_size_entry = ttk.Entry(cache_size_frame, textvariable=self.cache_size_var, width=10)
        cache_size_entry.pack(side=tk.LEFT, padx=5)
        ttk.Label(cache_size_frame, text="MB").pack(side=tk.LEFT, padx=5)
        
        # 缓存生命周期
        cache_age_frame = ttk.Frame(cache_frame)
        cache_age_frame.pack(fill=tk.X, pady=5)
        ttk.Label(cache_age_frame, text="缓存生命周期: ", width=20).pack(side=tk.LEFT, padx=5)
        self.cache_age_var = tk.StringVar(value=str(self.settings.get("cache_age", 7)))
        cache_age_entry = ttk.Entry(cache_age_frame, textvariable=self.cache_age_var, width=10)
        cache_age_entry.pack(side=tk.LEFT, padx=5)
        ttk.Label(cache_age_frame, text="天").pack(side=tk.LEFT, padx=5)
        
        # 保存按钮
        def save_settings():
            # 保存设置
            self.settings["per_page"] = int(self.per_page_var.get())
            # 保存天数设置
            self.settings["days"] = int(self.days_var.get())
            
            sources = []
            for source, var in self.sources_vars.items():
                if var.get():
                    sources.append(source)
            self.settings["sources"] = sources
            
            # 保存GitHub Token
            self.settings["github_token"] = self.token_var.get()
            
            # 保存文件结构设置
            self.settings["max_depth"] = int(self.max_depth_var.get())
            
            # 保存缓存设置
            self.settings["cache_size"] = int(self.cache_size_var.get())
            self.settings["cache_age"] = int(self.cache_age_var.get())
            
            # 将设置保存到文件
            self.save_settings_to_file()
            
            messagebox.showinfo("提示", "设置已保存")
            settings_window.destroy()
        
        ttk.Button(settings_window, text="保存", command=save_settings).pack(side=tk.RIGHT, padx=10, pady=10)
        ttk.Button(settings_window, text="取消", command=settings_window.destroy).pack(side=tk.RIGHT, pady=10)
    
    def logout(self):
        """注销GitHub账号"""
        if messagebox.askyesno("确认", "确定要注销当前GitHub账号吗？"):
            self.settings["github_token"] = ""
            self.settings["is_logged_in"] = False
            # 将设置保存到文件
            self.save_settings_to_file()
            messagebox.showinfo("成功", "已注销")
    
    def on_project_select(self, event):
        """项目选择事件"""
        selected_item = self.project_tree.selection()[0]
        index = int(selected_item)
        project = self.projects[index]
        
        # 更新URL
        self.url_var.set(project["url"])
        
        # 显示项目描述
        self.description_text.config(state=tk.NORMAL)
        self.description_text.delete(1.0, tk.END)
        self.description_text.insert(tk.END, project.get("description", "暂无描述"))
        self.description_text.config(state=tk.DISABLED)
        
        # 保存当前选择的项目
        self.current_project = project
        
        # 清空现有文件结构
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        
        # 在新线程中获取文件结构
        def load_file_structure():
            file_structure = get_file_structure(
                project["url"], 
                max_depth=self.settings.get("max_depth", 1),
                github_token=self.settings.get("github_token", "")
            )
            
            # 在主线程中更新UI
            def update_ui():
                # 保存文件结构
                self.current_file_structure = file_structure
                # 构建Treeview
                self.build_file_tree("", file_structure, self.file_tree)
                # 展开根节点
                for item in self.file_tree.get_children():
                    self.file_tree.item(item, open=True)
            
            self.root.after(0, update_ui)
        
        # 启动加载线程
        load_thread = threading.Thread(target=load_file_structure)
        load_thread.daemon = True
        load_thread.start()
    
    def build_file_tree(self, parent, structure, tree):
        """
        递归构建文件Treeview，并添加双击事件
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
                    self.build_file_tree(node_id, item["children"], tree)
            else:
                # 存储文件路径信息
                file_path = name
                if parent != "":
                    # 获取父节点文本，去掉图标
                    parent_text = tree.item(parent, "text")[2:]
                    file_path = f"{parent_text}/{name}"
                
                node_id = tree.insert(parent, "end", text=f"📄 {name}", values=(file_path,))
                
                # 绑定双击事件
                tree.bind("<<TreeviewSelect>>", self.on_file_select)
                tree.bind("<Double-1>", self.on_file_double_click)
    
    def on_file_select(self, event):
        """文件选择事件"""
        selection = self.file_tree.selection()
        if not selection:
            # 没有选中任何项目，禁用预览按钮
            self.preview_button.config(state=tk.DISABLED)
            return
        
        selected_item = selection[0]
        item = self.file_tree.item(selected_item)
        
        # 检查是否为文件
        if item["text"].startswith("📄 "):
            # 显示预览按钮
            self.preview_button.config(state=tk.NORMAL)
        else:
            # 不是文件，禁用预览按钮
            self.preview_button.config(state=tk.DISABLED)
    
    def on_file_double_click(self, event):
        """文件双击事件，预览文件内容"""
        self.preview_file()
    
    def preview_file(self):
        """预览文件内容"""
        selected_item = self.file_tree.selection()[0]
        item = self.file_tree.item(selected_item)
        
        # 检查是否为文件
        if not item["text"].startswith("📄 "):
            messagebox.showwarning("警告", "请选择一个文件进行预览")
            return
        
        # 获取文件路径
        file_path = item["values"][0] if item["values"] else item["text"][2:]
        
        # 在新线程中获取文件内容
        def load_file_content():
            content = get_file_content(
                self.current_project["url"], 
                file_path,
                github_token=self.settings.get("github_token", "")
            )
            
            # 在主线程中更新UI
            def update_ui():
                self.show_file_preview(file_path, content)
            
            self.root.after(0, update_ui)
        
        # 启动加载线程
        content_thread = threading.Thread(target=load_file_content)
        content_thread.daemon = True
        content_thread.start()
    
    def show_file_preview(self, file_path, content):
        """
        显示文件预览窗口
        :param file_path: 文件路径
        :param content: 文件内容
        """
        # 创建预览窗口
        preview_window = tk.Toplevel(self.root)
        preview_window.title(f"文件预览: {file_path}")
        preview_window.geometry("800x600")
        preview_window.transient(self.root)
        
        # 获取文件扩展名
        file_ext = os.path.splitext(file_path)[1].lower()
        
        # 根据文件类型选择显示方式
        if file_ext in [".png", ".jpg", ".jpeg", ".gif"]:
            # 图像文件
            self.show_image_preview(preview_window, content)
        elif file_ext in [".md", ".markdown"]:
            # Markdown文件
            self.show_markdown_preview(preview_window, content)
        elif file_ext in [".py", ".java", ".cpp", ".c", ".h", ".js", ".html", ".css", ".json", ".xml"]:
            # 代码文件
            self.show_code_preview(preview_window, content, file_ext)
        else:
            # 普通文本文件
            self.show_text_preview(preview_window, content)
    
    def show_text_preview(self, window, content):
        """显示普通文本预览"""
        # 创建文本框
        text_frame = ttk.Frame(window)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 添加滚动条
        y_scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL)
        x_scroll = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL)
        
        # 创建文本框
        text = tk.Text(
            text_frame,
            wrap=tk.NONE,
            font=("Consolas", 10),
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set,
            bg="#f0f0f0",
            fg="#333"
        )
        
        # 配置滚动条
        y_scroll.config(command=text.yview)
        x_scroll.config(command=text.xview)
        
        # 布局
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 插入内容
        text.insert(tk.END, content)
        
        # 禁用编辑
        text.config(state=tk.DISABLED)
    
    def show_code_preview(self, window, content, file_ext):
        """显示代码文件预览，带有语法高亮"""
        # 创建文本框
        text_frame = ttk.Frame(window)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 添加滚动条
        y_scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL)
        x_scroll = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL)
        
        # 创建文本框，支持语法高亮
        text = tk.Text(
            text_frame,
            wrap=tk.NONE,
            font=("Consolas", 10),
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set,
            bg="#f0f0f0",
            fg="#333"
        )
        
        # 配置滚动条
        y_scroll.config(command=text.yview)
        x_scroll.config(command=text.xview)
        
        # 布局
        y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        try:
            # 使用pygments进行语法高亮
            from pygments import highlight
            from pygments.lexers import get_lexer_by_name, guess_lexer
            from pygments.formatters import TerminalFormatter
            from pygments.styles import get_style_by_name
            
            # 根据文件扩展名获取lexer
            lexer_map = {
                ".py": "python",
                ".java": "java",
                ".cpp": "cpp",
                ".c": "c",
                ".h": "c",
                ".js": "javascript",
                ".html": "html",
                ".css": "css",
                ".json": "json",
                ".xml": "xml"
            }
            
            lexer_name = lexer_map.get(file_ext, "text")
            
            if lexer_name == "text":
                # 尝试猜测lexer
                lexer = guess_lexer(content)
            else:
                lexer = get_lexer_by_name(lexer_name)
            
            # 使用TerminalFormatter生成带颜色的文本
            formatter = TerminalFormatter(style="monokai")
            highlighted_content = highlight(content, lexer, formatter)
            
            # 简化的语法高亮，提取文本内容
            text.insert(tk.END, content)
            
        except ImportError:
            # 如果pygments不可用，显示普通文本
            text.insert(tk.END, content)
        except Exception as e:
            # 发生错误，显示普通文本
            text.insert(tk.END, content)
        
        # 禁用编辑
        text.config(state=tk.DISABLED)
    
    def show_markdown_preview(self, window, content):
        """显示Markdown文件预览"""
        try:
            # 使用markdown库解析Markdown
            import markdown
            
            # 将Markdown转换为HTML
            html_content = markdown.markdown(content)
            
            # 创建WebView或使用Label显示HTML
            # 简化方案：使用文本框显示解析后的内容
            
            # 创建文本框
            text_frame = ttk.Frame(window)
            text_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            # 添加滚动条
            y_scroll = ttk.Scrollbar(text_frame, orient=tk.VERTICAL)
            x_scroll = ttk.Scrollbar(text_frame, orient=tk.HORIZONTAL)
            
            # 创建文本框
            text = tk.Text(
                text_frame,
                wrap=tk.WORD,
                font=(
                    "Arial", 10
                ),
                yscrollcommand=y_scroll.set,
                xscrollcommand=x_scroll.set,
                bg="#ffffff",
                fg="#333"
            )
            
            # 配置滚动条
            y_scroll.config(command=text.yview)
            x_scroll.config(command=text.xview)
            
            # 布局
            y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
            x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
            text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            
            # 插入Markdown内容（保留原始格式）
            text.insert(tk.END, content)
            
            # 添加HTML预览选项
            button_frame = ttk.Frame(window)
            button_frame.pack(fill=tk.X, padx=5, pady=5)
            
            def open_in_browser():
                """在浏览器中打开HTML预览"""
                import tempfile
                import webbrowser
                import os
                import re
                
                try:
                    # 替换HTML中的图片链接为本地缓存路径
                    processed_html = html_content
                    
                    # 匹配Markdown图片链接生成的HTML <img>标签
                    img_pattern = r'<img[^>]+src=["\']([^"\']+)["\'][^>]*>'
                    img_srcs = re.findall(img_pattern, processed_html)
                    
                    for img_src in img_srcs:
                        try:
                            # 获取图片文件名
                            img_filename = os.path.basename(img_src.split('?')[0])
                            
                            # 检查图片是否已缓存
                            if cache_manager.is_cached(self.current_project["url"], f"images/{img_filename}"):
                                # 获取本地缓存路径
                                img_cache_path = cache_manager.get_cache_path(self.current_project["url"], f"images/{img_filename}")
                                # 转换为file://协议路径
                                local_img_url = f"file:///{os.path.abspath(img_cache_path).replace(os.sep, '/')}"
                                # 替换HTML中的图片链接
                                processed_html = processed_html.replace(img_src, local_img_url)
                        except Exception as img_e:
                            # 图片替换失败不影响整体预览
                            print(f"图片替换失败: {img_e}")
                    
                    # 创建临时HTML文件，使用utf-8编码
                    with tempfile.NamedTemporaryFile(mode='w', suffix='.html', delete=False, encoding='utf-8') as f:
                        f.write(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Markdown Preview</title></head><body>{processed_html}</body></html>")
                        temp_file_path = f.name
                    
                    # 使用默认浏览器打开
                    # 修复文件路径格式，确保跨平台兼容
                    temp_file_path = os.path.abspath(temp_file_path)
                    webbrowser.open(f"file:///{temp_file_path.replace(os.sep, '/')}")
                except Exception as e:
                    messagebox.showerror("错误", f"无法在浏览器中打开预览: {str(e)}")
            
            ttk.Button(button_frame, text="在浏览器中打开", command=open_in_browser).pack(side=tk.RIGHT, padx=5)
            
        except ImportError:
            # 如果markdown库不可用，显示普通文本
            self.show_text_preview(window, content)
        except Exception as e:
            # 发生错误，显示普通文本
            self.show_text_preview(window, content)
        
        # 禁用编辑
        text.config(state=tk.DISABLED)
    
    def show_image_preview(self, window, content):
        """显示图像预览"""
        try:
            from PIL import Image, ImageTk
            import io
            
            # 将内容转换为图像
            image_data = io.BytesIO(content.encode() if isinstance(content, str) else content)
            image = Image.open(image_data)
            
            # 创建画布
            canvas = tk.Canvas(window)
            canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            # 添加滚动条
            y_scroll = ttk.Scrollbar(window, orient=tk.VERTICAL, command=canvas.yview)
            x_scroll = ttk.Scrollbar(window, orient=tk.HORIZONTAL, command=canvas.xview)
            canvas.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)
            
            y_scroll.pack(side=tk.RIGHT, fill=tk.Y)
            x_scroll.pack(side=tk.BOTTOM, fill=tk.X)
            
            # 调整图像大小以适应窗口
            window_width = window.winfo_width() - 20
            window_height = window.winfo_height() - 20
            image_width, image_height = image.size
            
            # 计算缩放比例
            scale = min(window_width / image_width, window_height / image_height, 1.0)
            new_width = int(image_width * scale)
            new_height = int(image_height * scale)
            
            # 缩放图像
            resized_image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            photo = ImageTk.PhotoImage(resized_image)
            
            # 在画布上显示图像
            canvas.create_image(0, 0, anchor=tk.NW, image=photo)
            canvas.image = photo  # 保持引用，防止被垃圾回收
            
            # 设置画布滚动区域
            canvas.config(scrollregion=canvas.bbox(tk.ALL))
        except Exception as e:
            # 图像显示失败，显示错误信息
            error_label = ttk.Label(window, text=f"无法显示图像: {str(e)}")
            error_label.pack(pady=20)
    
    def clone_project(self):
        """一键Clone项目"""
        selected_item = self.project_tree.selection()
        if not selected_item:
            messagebox.showwarning("警告", "请先选择一个项目")
            return
        
        index = int(selected_item[0])
        project = self.projects[index]
        url = project["url"]
        
        # 选择保存位置
        save_dir = filedialog.askdirectory(title="选择保存位置")
        if not save_dir:
            return
        
        # 检查git命令是否可用
        git_path = self.find_git_executable()
        if not git_path:
            messagebox.showerror("错误", "未找到git命令，请确保已安装Git for Windows并将其添加到环境变量PATH中")
            return
        
        # 执行git clone
        repo_name = project['name'].split('/')[-1]
        save_path = os.path.join(save_dir, repo_name)
        
        # 使用列表形式传递命令参数，避免路径包含空格的问题
        clone_cmd = [git_path, "clone", url, save_path]
        
        max_retries = 3
        retry_delay = 5  # 秒
        
        for attempt in range(max_retries):
            try:
                # 使用shell=False，避免路径解析问题
                result = subprocess.run(clone_cmd, shell=False, check=True, capture_output=True, text=True)
                messagebox.showinfo("成功", f"项目已成功克隆到: {save_path}")
                return
            except subprocess.CalledProcessError as e:
                error_msg = e.stderr
                # 检测网络相关错误
                network_errors = ["Connection was reset", "Could not resolve host", "Network is unreachable", "Operation timed out"]
                if any(error in error_msg for error in network_errors):
                    if attempt < max_retries - 1:
                        # 还有重试机会，显示重试提示
                        retry = messagebox.askyesno("网络错误", f"克隆失败: {error_msg}\n\n这可能是网络连接问题，是否重试？\n重试次数: {attempt + 1}/{max_retries}")
                        if retry:
                            # 等待一段时间后重试
                            messagebox.showinfo("提示", f"将在 {retry_delay} 秒后重试...")
                            time.sleep(retry_delay)
                            continue
                        else:
                            break
                    else:
                        # 重试次数用完
                        messagebox.showerror("错误", f"克隆失败: {error_msg}\n\n已重试 {max_retries} 次，均失败。请检查网络连接后再试。")
                else:
                    # 其他错误，直接显示
                    messagebox.showerror("错误", f"克隆失败: {error_msg}")
                break
            except Exception as e:
                messagebox.showerror("错误", f"克隆失败: {str(e)}")
                break
    
    def find_git_executable(self):
        """
        查找git可执行文件路径
        :return: git可执行文件路径，如果找不到返回None
        """
        # 首先检查环境变量PATH中是否有git
        try:
            result = subprocess.run("where git", shell=True, capture_output=True, text=True, check=True)
            return result.stdout.strip().split('\n')[0]  # 返回第一个找到的git路径
        except subprocess.CalledProcessError:
            # 如果PATH中没有，尝试从常见安装路径查找
            common_paths = [
                r"C:\Program Files\Git\cmd\git.exe",
                r"C:\Program Files (x86)\Git\cmd\git.exe",
                r"C:\Git\cmd\git.exe",
                os.path.join(os.environ.get("USERPROFILE", ""), r"AppData\Local\Programs\Git\cmd\git.exe")
            ]
            
            for path in common_paths:
                if os.path.exists(path):
                    return path
            
            return None

if __name__ == "__main__":
    root = tk.Tk()
    app = GitHubIdeaCollector(root)
    root.mainloop()
