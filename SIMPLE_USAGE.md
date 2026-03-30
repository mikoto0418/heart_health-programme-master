# 心晴港湾快速使用指引

本项目包含 Flask 后端与 Uni-app 前端，按下列步骤可快速运行。

## 1. 环境准备
- Python 3.10+
- Node.js 18+

## 2. 后端启动
```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r ..\requirements.txt
python init_database.py
```

在启动前设置 AI 环境变量（硅基流动）：
```powershell
$env:AI_MODEL="deepseek-chat"
$env:AI_API_KEY="your-siliconflow-key"
```

启动后端：
```powershell
python run.py
```

## 3. 前端启动
```powershell
cd frontend
npm install
npm run dev:h5
```

## 4. 默认账号
- 管理员：`admin / admin123`
- 学生：`20210001 / 123456`

## 5. 说明
- 管理员页面已不再提供 AI 配置入口。
- AI 模型和密钥统一通过环境变量管理。
