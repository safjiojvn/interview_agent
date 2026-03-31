# 模拟面试后端（FastAPI）

该后端负责整场模拟面试的编排与评估闭环，核心能力包括：

- 双面试官串行提问（技术 + 非技术）
- 多轮追问与状态机推进
- 单题异步评估与建议生成
- 终局综合评估（雷达维度 + 总评）
- 报告导出（Markdown / HTML / PDF）

---

## 技术架构

- **Web 框架**：FastAPI
- **多智能体能力**：Agno + DeepSeek
- **题库检索**：MySQL（技术题/非技术题）
- **持久化**：进程内会话 + 可选 PostgreSQL
- **报告生成**：结构化评估 + Markdown 渲染 + PDF 导出

---

## 核心机制

### 1) 会话状态机编排

后端通过会话状态机驱动整场流程：

- 自我介绍
- 技术题阶段（题库题 + 项目深挖）
- 非技术阶段（行为题 + 情景深挖）
- 面试结束与终局评估

每轮会记录题目、回答、阶段元数据与评估结果，保证可追溯。

### 2) 追问分段模型

同一题可包含主问与多轮追问，内部以分段结构保存，带来两个收益：

- 用户体验更像真实面试（追问不“跳题”）
- 复盘更细粒度（每段回答都可独立评估）

### 3) 多智能体协同

- 技术面试官：技术题润色、项目深挖
- 非技术面试官：行为题润色、情景追问、阶段过渡
- 评估智能体：逐题评分与改进建议
- 终局评估智能体：综合雷达与最终建议

### 4) 评估闭环

- 每次回答后触发异步单题评估
- 面试结束后汇总全量问答与评估证据，输出终局报告
- 支持结构化结果与报告文件双输出，便于产品展示与用户留存

---

## 本地运行

```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

配置 `backend/.env`：

- `DEEPSEEK_API_KEY`（建议配置）
- `DEEPSEEK_MODEL_ID`（可选）
- `POSTGRES_DSN`（可选）
- `DATABASE_URL`（用于 MySQL 题库检索）

启动：

```powershell
python run.py
```

---

## 文档索引

- 代码结构：[`app/README.md`](./app/README.md)
- Swagger 联调参考：[`docs/Swagger测试流程.md`](./docs/Swagger测试流程.md)
- 评估展示说明：[`docs/评估接口与前端报告展示.md`](./docs/评估接口与前端报告展示.md)
