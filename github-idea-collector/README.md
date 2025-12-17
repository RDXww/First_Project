# GitHub Idea Collector

GitHub Idea Collector 是一款用于每日爬取 GitHub 上 star 数变化最多的热门项目的应用程序，帮助开发者发现最新、最受欢迎的开源项目。

## 功能特性

### 🚀 核心功能
- **每日热门项目**: 自动爬取 GitHub 上 star 数变化最多的前 N 个项目
- **项目详情**: 显示项目描述、URL 和文件结构
- **一键克隆**: 支持直接将项目克隆到本地
- **README 预览**: 支持在线预览项目 README 文件
- **多来源支持**: 支持从 GitHub、GitLab、Gitee 爬取项目

### ⚙️ 配置选项
- **可调整爬取数量**: 支持设置获取项目的数量 (1-100)
- **可调整统计天数**: 支持设置统计最近多少天的 star 变化
- **多来源选择**: 可选择要爬取的代码托管平台
- **GitHub Token 保存**: 自动保存 GitHub Token，避免每次重启都要重新输入
- **缓存管理**: 支持设置缓存大小和生命周期

### 🛡️ 错误处理
- **网络异常处理**: 网络连接失败时提供重试选项
- **Git 路径处理**: 支持包含空格的 Git 安装路径
- **GitHub API 限流处理**: 提示用户添加 Token 以增加 API 速率限制

## 技术栈

| 类别 | 技术 | 用途 |
|------|------|------|
| **前端** | Tkinter | GUI 界面开发 |
| **后端** | Python | 核心逻辑实现 |
| **API** | GitHub API | 获取项目数据 |
| **数据存储** | SQLite | 存储项目信息和 star 历史 |
| **缓存** | 本地文件系统 | 存储 README 文件和图片 |
| **网络请求** | Requests | API 请求处理 |
| **Markdown 解析** | Markdown | README 文件解析 |
| **代码高亮** | Pygments | 代码文件高亮显示 |
| **图片处理** | Pillow | 图片显示 |

## 安装和使用

### 环境要求
- Python 3.7+
- Windows 操作系统
- Git for Windows (用于克隆项目)

### 安装步骤

1. **克隆项目**
   ```bash
   git clone https://github.com/your-username/github-idea-collector.git
   cd github-idea-collector
   ```

2. **安装依赖**
   ```bash
   pip install -r requirements.txt
   ```

3. **运行程序**
   ```bash
   python src/main.py
   ```

### 使用说明

1. **首次启动**
   - 程序会自动加载 GitHub 热门项目
   - 可以通过菜单栏的"设置"调整爬取参数

2. **查看项目详情**
   - 在左侧列表中点击项目名称
   - 右侧会显示项目描述和 README 文件结构

3. **预览 README**
   - 在文件结构中选择 README 文件
   - 点击"预览文件"按钮查看内容

4. **克隆项目**
   - 选择项目后，点击"一键Clone"
   - 选择保存位置，等待克隆完成

5. **配置设置**
   - 点击菜单栏"设置" -> "爬取设置"
   - 调整爬取数量、统计天数和来源
   - 保存设置后会立即生效

## 配置选项

### 爬取设置
- **获取项目数量(n)**: 每次爬取的项目数量 (1-100)
- **统计天数(m)**: 统计最近多少天的 star 变化
- **GitHub Token**: 用于增加 API 速率限制
- **爬取来源**: 可选择 GitHub、GitLab、Gitee

### 文件结构设置
- **最大递归深度**: 文件结构的最大递归深度 (1-5)

### 缓存设置
- **最大缓存大小**: 缓存的最大大小 (MB)
- **缓存生命周期**: 缓存文件的保留时间 (天)

## 常见问题和解决方案

### Q: 克隆项目时提示 "'git' 不是内部或外部命令"
**A**: 请确保已安装 Git for Windows 并将其添加到环境变量 PATH 中。程序会自动查找 Git 安装路径，如仍有问题，请手动配置 PATH。

### Q: 爬取失败，提示 API 速率限制
**A**: 请在设置中添加 GitHub Token 以增加 API 速率限制。可以在 GitHub 上生成个人访问令牌，无需特殊权限。

### Q: 克隆项目时提示 "Connection was reset"
**A**: 这是网络连接问题，程序会提供重试选项。可以检查网络连接后重试，或更换网络环境。

### Q: 程序界面无法正常显示
**A**: 请确保 Python 和 Tkinter 正确安装。如果问题仍然存在，可以尝试重新安装依赖。

## 项目结构

```
github-idea-collector/
├── src/
│   ├── main.py                 # 主程序入口，GUI 实现
│   ├── github_crawler.py       # GitHub API 爬取逻辑
│   ├── file_structure.py       # 文件结构获取逻辑
│   ├── cache_manager.py        # 缓存管理
│   ├── settings.json           # 设置存储
│   ├── github_projects.db      # SQLite 数据库
│   └── requirements.txt        # 依赖列表
└── README.md                   # 项目说明文档
```

## 开发和贡献

### 开发环境设置
1. 克隆项目到本地
2. 安装依赖 `pip install -r requirements.txt`
3. 运行 `python src/main.py` 启动开发环境

### 贡献指南
- 欢迎提交 Issue 报告 Bug 或建议新功能
- 欢迎提交 Pull Request 改进代码
- 请遵循项目的代码风格和命名规范

## 许可证

本项目采用 MIT 许可证，详见 LICENSE 文件。

## 更新日志

### v1.0.0
- 初始版本
- 实现 GitHub 热门项目爬取
- 支持 README 预览和一键克隆

### v1.1.0
- 添加多来源支持 (GitHub、GitLab、Gitee)
- 实现 GitHub Token 保存功能
- 优化设置界面

### v1.2.0
- 改进网络异常处理，添加重试机制
- 支持包含空格的 Git 路径
- 优化 README 图片预览

### v1.3.0
- 移除 star 变化趋势图
- 简化界面设计
- 优化缓存管理

## 联系信息

如有问题或建议，欢迎通过以下方式联系：
- GitHub: [your-username](https://github.com/your-username)
- Email: your-email@example.com

---

**GitHub Idea Collector** - 发现优秀开源项目的得力助手！