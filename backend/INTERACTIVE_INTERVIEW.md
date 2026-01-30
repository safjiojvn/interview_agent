# 交互式面试流程使用指南

## 功能概述

实现了完整的交互式面试流程，面试官 AI Agent 会根据：
1. 岗位描述和简历生成第一个问题
2. 用户回答后，根据回答内容生成下一个问题
3. 支持多轮问答，问题会基于历史对话逐步深入

## 核心特性

- ✅ **会话管理**：每个面试会话有独立的 session_id
- ✅ **历史记录**：保存所有问答历史，支持上下文理解
- ✅ **智能追问**：根据用户回答进行深入追问
- ✅ **情感识别**：可选的情感识别结果会影响问题生成

## API 接口

### 1. 创建面试会话并获取第一个问题

**接口**: `POST /api/interview/create-session`

**请求体**:
```json
{
  "jd": "后端开发工程师，要求 Python 和分布式系统经验",
  "resume": "张三，有3年Python开发经验，熟悉微服务架构"
}
```

**响应**:
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "first_question": "请介绍一下你在微服务架构方面的项目经验。"
}
```

### 2. 获取下一个问题（核心接口）

**接口**: `POST /api/interview/next-question`

**请求体**:
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "user_answer": "我在上一个项目中负责订单服务的重构，使用了消息队列做削峰填谷...",
  "emotion_label": "confident",
  "emotion_confidence": 0.85
}
```

**响应**:
```json
{
  "question": "你提到使用了消息队列，能详细说说你是如何设计消息队列的消费策略的吗？",
  "question_number": 2
}
```

### 3. 获取会话摘要

**接口**: `GET /api/interview/session/{session_id}`

**响应**:
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "jd": "后端开发工程师...",
  "question_count": 3,
  "created_at": "2024-01-01T10:00:00",
  "updated_at": "2024-01-01T10:15:00",
  "qa_history": [
    {
      "question": "请介绍一下你在微服务架构方面的项目经验。",
      "answer": "我在上一个项目中负责订单服务的重构...",
      "timestamp": "2024-01-01T10:00:00"
    },
    {
      "question": "你提到使用了消息队列，能详细说说...",
      "answer": "我们使用了 Kafka，采用了...",
      "timestamp": "2024-01-01T10:05:00"
    },
    {
      "question": "在消息队列的消费过程中，你们是如何保证消息不丢失的？",
      "answer": null,
      "timestamp": "2024-01-01T10:15:00"
    }
  ]
}
```

## 完整使用流程

### 步骤 1：创建会话

```bash
curl -X POST "http://127.0.0.1:8000/api/interview/create-session" \
  -H "Content-Type: application/json" \
  -d '{
    "jd": "后端开发工程师，要求 Python 和分布式系统经验",
    "resume": "张三，有3年Python开发经验，熟悉微服务架构"
  }'
```

**响应**:
```json
{
  "session_id": "abc-123",
  "first_question": "请介绍一下你在微服务架构方面的项目经验。"
}
```

### 步骤 2：用户回答第一个问题

用户回答：`"我在上一个项目中负责订单服务的重构，使用了消息队列做削峰填谷..."`

### 步骤 3：获取下一个问题

```bash
curl -X POST "http://127.0.0.1:8000/api/interview/next-question" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "abc-123",
    "user_answer": "我在上一个项目中负责订单服务的重构，使用了消息队列做削峰填谷..."
  }'
```

**响应**:
```json
{
  "question": "你提到使用了消息队列，能详细说说你是如何设计消息队列的消费策略的吗？",
  "question_number": 2
}
```

### 步骤 4：重复步骤 2-3

继续回答和获取下一个问题，直到面试结束。

## 前端集成示例

```javascript
// 1. 创建会话
const createSession = async (jd, resume) => {
  const response = await fetch('http://127.0.0.1:8000/api/interview/create-session', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ jd, resume })
  });
  const data = await response.json();
  return data; // { session_id, first_question }
};

// 2. 获取下一个问题
const getNextQuestion = async (sessionId, userAnswer, emotion = null) => {
  const response = await fetch('http://127.0.0.1:8000/api/interview/next-question', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      user_answer: userAnswer,
      emotion_label: emotion?.label,
      emotion_confidence: emotion?.confidence
    })
  });
  const data = await response.json();
  return data; // { question, question_number }
};

// 3. 使用示例
async function startInterview() {
  // 创建会话
  const { session_id, first_question } = await createSession(
    "后端开发工程师...",
    "张三，有3年Python开发经验..."
  );
  
  // 显示第一个问题
  console.log("问题1:", first_question);
  
  // 用户回答
  const answer1 = "我在上一个项目中负责订单服务的重构...";
  
  // 获取下一个问题
  const { question: question2, question_number } = await getNextQuestion(
    session_id,
    answer1
  );
  
  console.log(`问题${question_number}:`, question2);
  
  // 继续循环...
}
```

## 与原有接口的区别

### 原有接口（仍可用）

- `POST /api/interview/analyze-position-greet` - 生成单个开场问题（无会话）
- `POST /api/interview/analyze-answer-report` - 分析回答并生成报告（无会话）

### 新接口（交互式流程）

- `POST /api/interview/create-session` - 创建会话并获取第一个问题
- `POST /api/interview/next-question` - 获取下一个问题（基于回答）
- `GET /api/interview/session/{session_id}` - 获取会话摘要

## 注意事项

1. **会话存储**：当前使用内存存储，服务重启后会丢失。生产环境建议使用 Redis 或数据库。

2. **会话过期**：建议实现会话过期机制，避免内存泄漏。

3. **并发访问**：当前实现支持多会话并发，但未做并发控制。生产环境建议添加锁机制。

4. **问题数量限制**：建议设置最大问题数量，避免无限循环。

## 后续优化建议

1. **持久化存储**：使用数据库存储会话数据
2. **会话过期**：自动清理过期会话
3. **问题类型**：支持不同类型的问题（技术、行为、场景等）
4. **面试结束判断**：根据回答质量自动判断是否结束面试
5. **总结报告**：面试结束后自动生成总结报告
