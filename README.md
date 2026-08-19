# IELTS Tutor

一个面向雅思 6.5–7.5 目标的桌面端英语学习工具，基于 PySide6 构建，集成 AI 评分、AI 自检与本地语音能力（Whisper / Edge-TTS）。

## ✨ 功能特性

### 📖 阅读 (Reading)
- 多源外刊文章抓取：BBC、Guardian、Nature、Economist、China Daily、Global Times、Sixth Tone、Shine、SCMP（可在配置中逐个启用/关闭）
- 正文自动提取（trafilatura，BeautifulSoup 兜底）与关键词话题分类
- 文章难度自动分级：Flesch-Kincaid 可读性 + AWL 学术词汇密度 → 预估 IELTS 分数（5.0–9.0）
- 定时抓取调度（默认 24h），自动过滤目标分数区间并按内容哈希去重入库
- 定时阅读计时与会话统计（阅读篇数、总时长、平均 WPM）
- AI 生成阅读理解题（True/False/Not Given、多选、句子填空；未配置 AI 时自动降级为本地模板生成）

### 🎧 听力 (Listening)
- IELTS 听力模拟测试：全文播放 + 单选/填空作答，自动判分并估算 band（内置 Demo 篇章，离线可用）
- 听写训练（Dictation）：句子级播放、词级对齐判分、整体正确率统计
- Edge-TTS 语音合成（免费、无需额外 API Key），音频本地缓存
- 播放器支持 0.75x / 1.0x / 1.25x / 1.5x 变速与进度拖动

### 🗣️ 口语 (Speaking)
- Part 1 / Part 2 / Part 3 模拟练习（内置题库，也可由 AI 基于新闻话题生成）
- Part 2 准备计时（默认 60s）与作答计时（默认 120s），其余部分时限可配置
- 麦克风录音（PyAudio → WAV）与本地 Whisper 语音转文字
- AI 评分反馈：流利度、词汇、语法、发音四个维度，附优缺点与改进建议

### ✍️ 写作 (Writing)
- Task 1（图表描述）与 Task 2（议论文）题库，各题型时限与最低字数可配置
- 编辑器内置倒计时与实时字数统计
- 本地语法检查（language-tool-python）+ AI 四维评分（任务完成度、连贯衔接、词汇、语法）
- AI 输出逐句修改建议与 band 7.5–8.0 范文参考

### 📝 词汇 (Vocabulary)
- 从已读文章中自动提取生词（AWL 词优先、按词频排序、过滤常见词）
- SM-2 间隔重复算法（new → learning → review → mastered 状态流转）
- 闪卡复习模式与单词详情（音标、释义、同义词、搭配、例句）
- 学习统计：各状态词数、掌握度、平均难度因子、每日到期复习量

### 📊 学习仪表盘 (Dashboard)
- 连续学习天数（streak）、总学习时长
- 各模块统计卡片：词汇总量/已掌握/今日到期、阅读篇数、写作篇数

### 🤖 AI 引擎
- 统一多 Provider 客户端：DeepSeek / OpenAI / Claude 可切换，支持 base_url 与模型自定义
- 响应缓存（data/ai_cache），相同请求直接命中缓存，节省调用
- AI 自检机制：每次 AI 输出经第二轮质检（temperature=0）检查事实准确性、评分一致性、格式合规，发现问题自动返回修正版本，并记录到数据库 ai_reviews 表

## 🏗 架构

```
┌────────────────────────────────────────────────────────────┐
│  UI 层 (ui/)                                               │
│  main.py ──► main_window.py (Sidebar + QStackedWidget)     │
│   ├─ dashboard.py        学习仪表盘                         │
│   ├─ modules/reading/ui   ├─ modules/listening/ui          │
│   ├─ modules/speaking/ui  ├─ modules/writing/ui            │
│   └─ modules/vocabulary/ui                                 │
└───────────────┬────────────────────────────────────────────┘
                ▼ 调用各模块 Manager（会话、题库、统计）
┌────────────────────────────────────────────────────────────┐
│  业务层                                                     │
│  modules/*/manager.py                                      │
│   │                                                        │
│   ├─ engine/  阅读内容管线                                   │
│   │   sources.py ─► scraper.py ─► extractor.py             │
│   │        ─► difficulty.py (FK+AWL 分级) ─► scheduler.py   │
│   ├─ ai/      AI 能力                                       │
│   │   question_gen.py        阅读/口语/写作题、词汇例句生成   │
│   │   speaking_grader.py     口语四维评分                   │
│   │   writing_grader.py      写作批改 + 范文                 │
│   │   self_review.py         输出二次质检                    │
│   ├─ 本地能力                                               │
│   │   listening: edge-tts 合成 ─► QMediaPlayer 变速播放     │
│   │   speaking : PyAudio 录音 ─► Whisper 转写               │
│   │   writing  : language-tool-python 语法检查              │
│   │   vocabulary: SM-2 间隔重复 (srs.py)                    │
└───────────────┬────────────────────────────────────────────┘
                ▼
┌────────────────────────────────────────────────────────────┐
│  基础设施层 (core/)                                         │
│  config.py (YAML 配置) · ai_client.py (多 Provider + 缓存)  │
│  database.py (SQLite/WAL + Repository) · models.py          │
└────────────────────────────────────────────────────────────┘
```

## 🛠 技术栈

| 组件 | 技术 |
|------|------|
| GUI 框架 | PySide6 ≥ 6.7 |
| AI 接口 | DeepSeek / OpenAI / Claude（多 Provider 可切换，core/ai_client.py 统一封装） |
| 配置 | PyYAML |
| 文章抓取 | requests + feedparser + trafilatura（正文提取，BeautifulSoup 兜底） |
| 难度分析 | 自实现 Flesch-Kincaid + AWL 密度（data/awl.json） |
| 语音合成 | edge-tts |
| 语音识别 | openai-whisper（本地 base 模型）+ PyAudio（录音） |
| 语法检查 | language-tool-python |
| 数据存储 | SQLite（WAL 模式） |
| 测试 | pytest / pytest-cov |
| 打包 | PyInstaller |

## 🚀 快速开始

### 环境要求

- Python 3.10+
- FFmpeg（Whisper 语音识别需要，并加入 PATH）
- 网络连接（文章抓取、Edge-TTS、AI 接口、LanguageTool 首次下载）

### 安装

```bash
git clone https://github.com/wty0131/IELTS-Tutor.git
cd IELTS-Tutor

# （可选）创建虚拟环境
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 可选依赖：
# 1) 使用 deepseek / openai Provider 需要 openai 包（代码中也会提示）
pip install openai
# 2) 口语录音需要 pyaudio
pip install pyaudio

# 下载 NLTK 停用词数据（词汇提取使用，首次）
python -c "import nltk; nltk.download('stopwords')"
```

### 配置

```bash
# 复制配置模板
cp config.example.yaml config.yaml
# Windows: copy config.example.yaml config.yaml

# 编辑 config.yaml，填入你的 AI API Key（见下方"配置说明"）
```

### 启动

```bash
python main.py
```

### 运行测试

```bash
pytest
```

## ⚙️ 配置说明

所有配置集中在 `config.yaml`（由 `config.example.yaml` 复制而来，该文件已被 .gitignore 忽略，不会提交密钥）。

### AI Provider 切换

```yaml
ai:
  provider: "deepseek"        # deepseek | openai | claude
  model: "deepseek-chat"
  base_url: "https://api.deepseek.com"   # deepseek 需指定；openai 使用官方地址
  api_key: "<YOUR_API_KEY>"   # 留空则读取 api_key_env 指定的环境变量
  api_key_env: "ANTHROPIC_API_KEY"
  max_tokens: 4096
  temperature_generation: 0.7   # 生成类任务温度
  temperature_review: 0.0       # 自检温度（固定 0，保证确定性）
  self_review_enabled: true     # 是否启用 AI 自检
  cache_responses: true         # 是否缓存 AI 响应
```

- **DeepSeek**：国内可直接访问，性价比高
- **OpenAI**：兼容 OpenAI API 格式
- **Claude**：评分质量高，需配置 Anthropic API Key（可通过环境变量注入，避免明文写入配置文件）

> API Key 推荐通过环境变量设置（如 `ANTHROPIC_API_KEY`），不要将真实密钥写入 `config.yaml` 或提交到仓库。

### 文章源配置

```yaml
scraping:
  sources:
    bbc:
      enabled: true
      rss_url: "https://feeds.bbci.co.uk/news/rss.xml"
      rate_limit_seconds: 5      # 抓取间隔（礼貌限速）
      max_articles_per_fetch: 10
    # guardian / nature / chinadaily / globaltimes / sixthtone / shine 同结构
    economist:                   # 有付费墙，默认关闭
      enabled: false
    scmp:
      enabled: false
  scheduler:
    interval_hours: 24           # 抓取间隔
    auto_fetch: false            # 是否自动定时抓取
```

> 部分海外媒体源（BBC、Guardian、Nature 等）访问受网络环境影响；China Daily、Global Times、Sixth Tone、Shine 等国内源通常可直接访问。请根据你的实际网络环境配置 `scraping.sources` 的启用状态。

### 难度与学习参数

```yaml
difficulty:
  band_min: 6.5        # 目标分数下限（低于此分数的文章不入库）
  band_max: 7.5        # 目标分数上限

modules:
  reading:
    timed_reading_minutes: 20
  listening:
    default_speed: 1.0
    speed_options: [0.75, 1.0, 1.25, 1.5]
  speaking:
    part2_prep_seconds: 60
    part2_speak_seconds: 120
    part1_answer_seconds: 30
    part3_answer_seconds: 60
  writing:
    task1_time_minutes: 20
    task2_time_minutes: 40
    task1_min_words: 150
    task2_min_words: 250
  vocabulary:
    daily_new_words: 15
    max_review_per_day: 50
    mastery_threshold: 0.9
```

## 📁 项目结构

```
IELTS-Tutor/
├── main.py                  # 应用入口：加载配置、初始化数据库、启动主窗口
├── config.example.yaml      # 配置模板（复制为 config.yaml 使用）
├── requirements.txt         # Python 依赖
├── ai/                      # AI 提示词、评分、题目生成、自检
│   ├── prompts.py           # 全部 Prompt 模板（写作/口语/阅读/词汇/自检）
│   ├── speaking_grader.py   # 口语评分（四维度）
│   ├── writing_grader.py    # 写作批改（四维度 + 修改建议 + 范文）
│   ├── question_gen.py      # 题目生成（阅读题/口语题/写作题/词汇例句）
│   └── self_review.py       # AI 输出二次质检（自检）
├── core/                    # 核心基础设施
│   ├── config.py            # YAML 配置加载（单例，支持环境变量覆盖）
│   ├── ai_client.py         # 多 Provider AI 客户端（含响应缓存）
│   ├── database.py          # SQLite 连接、建表、Repository 层
│   └── models.py            # 数据模型（Article/Word/UserVocab/LearningSession/AIReview）
├── engine/                  # 内容引擎：抓取 → 提取 → 分级 → 入库
│   ├── scraper.py           # HTTP 客户端：限速、重试
│   ├── sources.py           # 9 个新闻源抓取器 + 工厂方法
│   ├── extractor.py         # 正文提取（trafilatura，BS4 兜底）
│   ├── difficulty.py        # Flesch-Kincaid + AWL → IELTS 分级
│   └── scheduler.py         # 抓取调度：分级过滤 → 去重 → 入库
├── modules/                 # 五大学习模块
│   ├── reading/             # 阅读：文章列表 / 阅读器 / 计时 / 测验
│   ├── listening/           # 听力：模拟测试 / 听写 / 变速播放器
│   ├── speaking/            # 口语：题库 / 录音转写 / 评分反馈
│   ├── writing/             # 写作：题库 / 编辑器 / 批改反馈
│   └── vocabulary/          # 词汇：生词提取 / SM-2 闪卡 / 统计
├── ui/                      # 界面层
│   ├── main_window.py       # 主窗口：侧边栏 + 模块切换
│   ├── sidebar.py           # 侧边栏导航
│   ├── dashboard.py         # 学习仪表盘
│   ├── theme.py             # 明/暗主题
│   └── widgets.py           # 通用组件（统计卡片等）
├── data/                    # 数据目录
│   ├── awl.json             # AWL 学术词汇表（内置）
│   ├── topics.json          # 口语/写作题库（内置）
│   ├── ielts_tutor.db       # 运行时生成的 SQLite 数据库
│   ├── audio/               # Edge-TTS 生成的音频缓存（运行时）
│   ├── recordings/          # 口语录音（运行时）
│   └── ai_cache/            # AI 响应缓存（运行时）
└── tests/                   # pytest 测试
    ├── test_srs.py
    ├── test_difficulty.py
    └── test_ai_self_review.py
```

## ⚠️ 注意事项

- **可选依赖**：`requirements.txt` 未包含 `openai` 与 `pyaudio`。使用 deepseek/openai Provider 需额外安装 `openai`；口语录音需额外安装 `pyaudio`。
- **FFmpeg**：Whisper 转写依赖 FFmpeg，需确保其可被命令行找到（加入 PATH）。
- **NLTK 数据**：词汇提取使用 NLTK 停用词，需先执行 `nltk.download('stopwords')`。
- **LanguageTool**：首次执行语法检查时 language-tool-python 会下载 LanguageTool（en-US）语言包，需要网络，耗时较长。
- **Edge-TTS**：依赖微软在线语音服务，合成时需联网；音频生成到 `data/audio/` 后本地缓存，重复使用不再联网。
- **密钥安全**：`config.yaml` 已被 .gitignore 忽略；请勿把真实 API Key 提交到仓库，推荐通过环境变量注入。
- **无 AI 降级**：未配置 API Key 时，口语/写作评分返回空结果并提示；阅读与听力题目自动降级为本地模板生成，核心学习功能仍可用。
- **预留依赖**：requirements.txt 中的 textstat、matplotlib 目前未被核心代码直接调用（难度计算为自实现），属预留依赖，不影响运行。
- 首次启动会自动创建数据库 `data/ielts_tutor.db`（SQLite，WAL 模式）与 `data/audio`、`data/recordings`、`data/ai_cache` 目录。

## 📦 打包为 EXE

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "IELTS-Tutor" main.py
```

> 注意：Whisper 与 PySide6 体积较大，打包产物可能很大；具体打包配置请参考源码与 PyInstaller 文档。

## License

The repository currently does not include a LICENSE file, so no specific open-source license is declared. Please contact the author for permission before using, modifying or distributing this project.
