# 心晴港湾 · AI 心理健康支持系统

> 基于 Flask + Uni-app 的全流程心理健康支持方案，集成 AI 对话、情绪计算、危机预警与管理后台能力。

## 功能亮点
- **AI 心理对话**：支持一个预设提示词的心理健康为主的ai对话功能 支持保存对话历史记录 支持流式输出 支持从对话中提取相关信息
- **情感分析面板**：展示多维度情绪趋势、平均分、积极/消极次数，并给出个性化建议。
- **危机预警链路**：关键词检测 → 自动创建紧急记录 → 通知紧急联系人/管理员，支撑危机干预。
- **心理知识库**：分类筛选、搜索和推荐常见心理健康文章，辅助自助学习。
- **管理员后台**：仪表盘、用户列表、紧急记录处理、系统状态检测等运营能力。
- **多端适配**：Uni-app 一套代码输出 H5 / 微信小程序等多平台。
- **AI 对话配置**：后端通过环境变量接入硅基流动（SiliconFlow），仅需配置模型名与 API Key。

## 技术栈
| 层级 | 技术 | 说明 |
| --- | --- | --- |
| 后端 | Flask, Flask-SQLAlchemy, JWT-Extended, CORS | 模块化蓝图 + ORM，支持 SQLite / MySQL |
| AI 能力 | 自定义 EmotionAnalyzer & EmergencyNotifier | 统一封装 AI 调用与情绪打分、紧急通知 |
| 前端 | Uni-app (Vue 3 + Pinia + Vite) | 移动优先 UI、Pinia 管理认证/对话/系统状态 |
| 数据存储 | SQLite 默认，可切至 MySQL | `DATABASE_URL` 控制 |

## 系统架构
```
用户/管理端
    │
Uni-app (H5/小程序) ──> Flask API (auth/chat/emotion/admin/knowledge/system)
    │                                    │
    │                                    ├─ SQLAlchemy ORM → SQLite/MySQL
    │                                    ├─ EmotionAnalyzer / EmergencyNotifier
    │                                    
```

## 目录速览
```
backend/            Flask 应用、蓝图、ORM、AI/情绪工具、初始化脚本
frontend/           Uni-app 工程（pages、stores、api、styles 等）
README.md           当前文档
requirements.txt    Python 运行依赖
功能文档             详细业务与功能说明
```

## 环境要求
- Python ≥ 3.10，pip ≥ 22
- Node.js ≥ 18 + npm / yarn
- （可选）MySQL 8.x、Ollama 服务端
- Windows PowerShell / WSL 均可

## 快速开始
### 1. 后端 API
```powershell
# 进入虚拟环境（推荐）
cd backend
python -m venv .venv
.venv\\Scripts\\activate

# 安装依赖（根目录 requirements.txt）
pip install -r ..\\requirements.txt

# 初始化示例数据
python init_database.py

# 启动服务
python run.py  # http://localhost:5000
```

### 2. 前端 Uni-app
```powershell
cd frontend
npm install   # 或 yarn install

# H5 调试/构建
npm run dev:h5
npm run build:h5

# 微信小程序
npm run dev:mp-weixin
```

## AI 配置（环境变量）
- 当前统一使用硅基流动（SiliconFlow），不再在管理员页面修改 AI 配置。
- 在后端运行环境中配置：
  - `AI_MODEL`（例如 `deepseek-chat`）
  - `AI_API_KEY`（硅基流动密钥）
- API Base URL 固定为 `https://api.siliconflow.cn/v1`。
- 管理端保留“数据控制”入口，可直接清空对话记录、紧急记录或知识库数据。

## 数据库初始化
1. 运行 `python backend/init_database.py`（或 `simple_init.py`）清空并重建表。
2. 默认写入管理员账号 `admin/admin123` 与测试学生 `20210001/123456`，以及一条 AI 配置记录（本地 Ollama）。

## 常用命令
| 目的 | 命令 |
| --- | --- |
| 安装 Python 依赖 | `pip install -r requirements.txt` |
| 启动后端 | `python backend/run.py` |
| 初始化数据库 | `python backend/init_database.py` |
| 前端 H5 调试 | `npm run dev:h5` |
| 前端 H5 构建 | `npm run build:h5` |
| 小程序调试 | `npm run dev:mp-weixin` |

## 故障排查
- **无法连接数据库**：检查 `DATABASE_URL`，若使用 SQLite 确保进程拥有写权限；MySQL 需添加 `?charset=utf8mb4`。
- **JWT 验证失败**：确认前端携带 `Authorization: Bearer <token>`，并确保前后端 `JWT_SECRET_KEY` 一致。
- **Ollama 请求超时**：查看 `backend/app/utils/ollama_client.py`，日志会输出错误；必要时降低温度或关闭 AI 功能（fallback 文案已内置）。
- **Uni-app `uni` 命令不存在**：本项目使用 `@dcloudio/vite-plugin-uni`，直接 `npm run dev:h5` 即会调用本地 `uni` CLI，无需全局安装。
- **外部 API 无响应**：确认后端环境变量 `AI_MODEL`、`AI_API_KEY` 已正确配置。

## 下一步建议
- 增加自动化测试（PyTest / Vitest）覆盖关键 API 与组件。
- 将 `EmergencyNotifier` 与真实短信 / IM 服务打通，完善告警链路。
- 在 CI 中集成 Lint / Build 验证，保障多端交付质量。
