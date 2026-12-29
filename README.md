# Python 智能编程辅导助手

这是 PythonTutor 的云端部署版本，使用 Streamlit 运行。

- 入口文件：\pp.py\
- 依赖：\equirements.txt\
- 启动：\streamlit run app.py\

## Streamlit Community Cloud 部署

1. 打开 https://share.streamlit.io 并用 GitHub 登录。
2. 选择 **Create app / Deploy a public app from GitHub**。
3. Repository 选择本仓库，Branch 选择 \main\，Main file path 填 \pp.py\。
4. 点击 Deploy，等待构建完成。

## 注意

- 免费云端环境没有 Docker，运行学生代码、变量追踪、判题等项目执行功能不可用；知识学习、概念题、静态检查和算法演示仍可使用。
- 数据库为本地 SQLite，在云端属于临时存储，重启或重新部署后可能重置。
- 本项目按本机学习场景设计，公开分享时请勿存放敏感信息或配置 API Key。
