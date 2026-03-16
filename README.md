# 📖 智能小说阅读器

一个基于 Streamlit 和 SiliconFlow API 的智能小说阅读器，支持 AI 对话、角色扮演、Token 优化等功能。

## ✨ 功能特性

### 📚 阅读功能
- **多格式支持**: 支持 TXT 和 PDF 格式
- **智能章节解析**: 自动识别章节标题，支持多种章节格式
- **阅读进度保存**: 自动保存和恢复阅读进度
- **主题切换**: 浅色、护眼、深色三种主题
- **字体调节**: 可自定义字体大小

### 🤖 AI 功能
- **剧情问答**: 向 AI 询问剧情、人物、背景等问题
- **角色扮演**: AI 以小说角色的身份与你对话
- **多模型支持**: 支持 Qwen、DeepSeek、GLM、Llama 等多种模型
- **角色特质提取**: 自动提取角色性格、说话风格等信息

### ⚡ 性能优化
- **Token 优化**: 章节摘要缓存，节省约 95% Token
- **上下文管理**: 智能压缩对话历史
- **本地缓存**: 角色档案和章节摘要持久化存储
- **实时统计**: 显示 Token 使用量和请求次数

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone <repository-url>
cd 小说2
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 API

复制配置文件模板：

```bash
cp .env.example .env
```

编辑 `.env` 文件，填入你的 SiliconFlow API 密钥：

```
SILICONFLOW_API_KEY=sk-xxxxxxxxxxxxxxxx
SILICONFLOW_BASE_URL=https://api.siliconflow.cn/v1
```

> 获取 API 密钥：访问 [SiliconFlow 官网](https://cloud.siliconflow.cn/) 注册并创建密钥

### 4. 启动应用

```bash
streamlit run app.py
```

应用将在浏览器中自动打开：http://localhost:8501

## 📖 使用指南

### 上传小说

1. 在侧边栏点击「📤 上传小说」
2. 选择 TXT 或 PDF 文件上传
3. 文件将自动解析并保存到本地

### 阅读小说

1. 在「📚 我的书架」中选择已上传的小说
2. 使用「上一章」「下一章」按钮切换章节
3. 阅读进度会自动保存

### AI 对话

1. 确保 API 已连接（显示 ✅ API已连接）
2. 选择对话模式：
   - **📖 剧情问答**: 向 AI 询问剧情相关问题
   - **🎭 角色扮演**: AI 以角色身份与你对话
3. 在输入框中输入问题即可开始对话

### 角色扮演

1. 选择「🎭 角色扮演」模式
2. 输入要扮演的角色名称
3. 点击「🔍 提取角色特质」自动分析角色
4. 开始与角色对话

### 模型选择

在侧边栏「🤖 模型设置」中选择不同的 AI 模型：

| 模型 | 特点 |
|------|------|
| Qwen2.5-7B | 中文理解强，性价比高 |
| Qwen2.5-14B | 更强的中文能力 |
| Qwen2.5-72B | 顶级中文理解 |
| DeepSeek-V2.5 | 推理能力强 |
| DeepSeek-V3 | 最新版本 |
| GLM-4-9B | 中文对话优秀 |
| Llama-3.1-8B | 英文能力强 |
| Step-3.5-Flash | 响应速度快 |

## 📁 项目结构

```
小说2/
├── app.py                 # 主应用入口
├── config.py              # 配置管理
├── requirements.txt       # 依赖列表
│
├── llm/                   # LLM 模块
│   ├── client.py          # API 客户端
│   ├── context_manager.py # 上下文管理
│   └── prompts.py         # Prompt 模板
│
├── reader/                # 阅读器模块
│   ├── parser.py          # 小说解析
│   └── manager.py         # 状态管理
│
├── utils/                 # 工具模块
│   └── helpers.py         # 文件操作
│
├── novels/                # 小说存储目录
├── progress/              # 进度和缓存目录
│   └── context_cache/     # 上下文缓存
└── chat_history/          # 对话历史
```

## 🔧 配置说明

### config.py

```python
SILICONFLOW_API_KEY = "your-api-key"  # API 密钥
SILICONFLOW_BASE_URL = "https://api.siliconflow.cn/v1"  # API 地址
SILICONFLOW_MODEL = "stepfun-ai/Step-3.5-Flash"  # 默认模型

AVAILABLE_MODELS = [...]  # 可选模型列表
```

### 支持的章节格式

- 第X章、第X节、第X回、第X集、第X卷、第X篇
- Chapter X / CHAPTER X

## 📊 Token 优化策略

| 优化项 | 原方案 | 优化后 | 节省 |
|--------|--------|--------|------|
| 当前章节 | 2000字符原文 | 100字摘要 | ~95% |
| 前文上下文 | 2章完整内容 | 3章摘要 | ~90% |
| System Prompt | ~300字符 | ~100字符 | ~66% |
| 对话历史 | 最近10条 | 压缩摘要+最近4条 | ~50% |

## 🛠️ 技术栈

- **前端框架**: Streamlit
- **LLM API**: SiliconFlow
- **PDF 解析**: PyMuPDF
- **状态管理**: Streamlit Session State
- **数据持久化**: JSON 文件存储

## 📝 更新日志

### v1.0.0
- 初始版本发布
- 支持 TXT/PDF 格式
- AI 对话功能
- 角色扮演功能
- Token 优化
- 多模型支持

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！
