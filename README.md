# IELTS Tutor

一个面向雅思 6.5–7.5 目标的桌面端英语学习工具，基于 PySide6 构建，集成 AI 评分与自检。

## ✨ 功能模块

### 📖 阅读 (Reading)
- 多源外刊文章抓取（BBC、Guardian、Nature、China Daily 等）
- 文章难度自动分级（Flesch-Kincaid + AWL 词汇密度）
- 定时阅读模式与 AI 生成阅读理解题
- 支持代理访问海外媒体源

### 🎧 听力 (Listening)
- IELTS 听力模拟测试
- 听写训练（Dictation），可调速播放
- Edge-TTS 语音合成，免费高质量
- 支持 0.75x / 1.0x / 1.25x / 1.5x 变速

### 🗣 口语 (Speaking)
- Part 1 / Part 2 / Part 3 真题模拟
- 内置录音功能，自动计时
- AI 评分反馈：发音、流利度、词汇、语法四个维度
- 支持本地 Whisper 语音转文字

### ✍️ 写作 (Writing)
- Task 1（图表描述）和 Task 2（议论文）
- 内置计时器与字数统计
- AI 批改：语法纠错（language-tool-python）、词汇丰富度、结构评分
- AI 自检机制确保评分一致性

### 📝 词汇 (Vocabulary)
- 阅读中自动提取生词（AWL 学术词汇）
- 间隔重复记忆系统（SRS）
- 闪卡复习模式
- 学习统计与掌握度追踪

## 🛠 技术栈

| 组件 | 技术 |
|------|------|
| GUI 框架 | PySide6 |
| AI 接口 | DeepSeek / Claude / OpenAI（多 Provider 可切换） |
| 文章抓取 | trafilatura + feedparser + requests |
| 难度分析 | textstat (Flesch-Kincaid) + AWL |
| 语音合成 | edge-tts |
| 语音识别 | openai-whisper |
| 语法检查 | language-tool-python |
| 数据存储 | SQLite |
| 图表 | matplotlib |

## 📁 项目结构

```
ielts-tutor/
├── main.py                 # 应用入口
├── config.example.yaml     # 配置模板
├── requirements.txt        # 依赖列表
├── ai/                     # AI 提示词、评分、自检
│   ├── prompts.py          # 各模块 Prompt 模板
│   ├── speaking_grader.py  # 口语评分
│   ├── writing_grader.py   # 写作批改
│   └── self_review.py      # AI 输出自检
├── core/                   # 核心基础设施
│   ├── config.py           # 配置加载器
│   ├── database.py         # 数据库初始化与连接
│   ├── models.py           # ORM 模型
│   └── ai_client.py        # 多 Provider AI 客户端（含缓存）
├── engine/                 # 内容引擎
│   ├── scraper.py          # HTTP 抓取 + 速率限制
│   ├── sources.py          # 新闻源定义
│   ├── extractor.py        # 正文提取
│   ├── scheduler.py        # 定时抓取调度
│   └── difficulty.py       # 文章难度分级
├── modules/                # 五大学习模块
│   ├── reading/            # 阅读模块
│   ├── listening/          # 听力模块
│   ├── speaking/           # 口语模块
│   ├── writing/            # 写作模块
│   └── vocabulary/         # 词汇模块
├── ui/                     # 主窗口界面
│   ├── main_window.py      # 主窗口 + 模块切换
│   ├── sidebar.py          # 侧边栏导航
│   ├── dashboard.py        # 学习仪表盘
│   └── theme.py            # 主题（明/暗）
├── data/                   # 数据文件
│   ├── awl.json            # AWL 学术词汇表
│   └── topics.json         # 口语/写作题库
└── tests/                  # 测试
```

## 🚀 快速开始

### 环境要求

- Python 3.10+
- FFmpeg（Whisper 语音识别需要）

### 安装

```bash
# 克隆仓库
git clone https://github.com/wty0131/IELTS-Tutor.git
cd IELTS-Tutor

# 安装依赖
pip install -r requirements.txt

# 下载 NLTK 数据（首次）
python -c "import nltk; nltk.download('punkt'); nltk.download('wordnet')"
```

### 配置

```bash
# 复制配置模板
cp config.example.yaml config.yaml

# 编辑 config.yaml，填入你的 AI API Key
# 支持 DeepSeek / Claude / OpenAI
```

### 启动

```bash
python main.py
```

## ⚙️ 配置说明

### AI Provider 切换

在 `config.yaml` 中修改 `ai.provider`：

```yaml
ai:
  provider: "deepseek"   # deepseek | claude | openai
  model: "deepseek-chat"
  base_url: "https://api.deepseek.com"
  api_key: "your-key-here"
```

- **DeepSeek**：国内可直接访问，性价比高
- **Claude**：评分质量最高，需代理 + Anthropic API Key
- **OpenAI**：兼容 OpenAI API 格式

### 代理配置

从中国大陆访问海外媒体源（BBC、Guardian 等）需配置代理：

```yaml
scraping:
  proxy: "http://127.0.0.1:10808"  # V2Ray/Clash 代理地址
```

### 学习参数

可自定义各模块的学习参数：

```yaml
modules:
  reading:
    timed_reading_minutes: 20
  speaking:
    part2_prep_seconds: 60
    part2_speak_seconds: 120
  vocabulary:
    daily_new_words: 15
```

## 📦 打包为 EXE

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "IELTS-Tutor" main.py
```

## 📄 License

MIT License
