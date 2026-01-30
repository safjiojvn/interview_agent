# 评估系统使用指南

## 功能概述

评估系统（Evaluator Agent）负责对面试回答进行多维度评估，生成详细的评分和改进建议。

## 评估维度

每道问题的回答会从以下 5 个维度进行评估：

1. **总体评分** (overall_score): 0-100 分，综合所有维度的整体表现
2. **技术维度** (technical_score): 0-100 分
   - 技术深度、准确性
   - 项目经验、技术栈掌握程度
   - 解决问题的能力
3. **表达维度** (expression_score): 0-100 分
   - 语言表达清晰度
   - 条理性、结构化
   - 流畅度、连贯性
4. **逻辑维度** (logic_score): 0-100 分
   - 思维逻辑性
   - 问题分析能力
   - 解决方案的合理性
5. **沟通维度** (communication_score): 0-100 分
   - 沟通能力
   - 理解能力
   - 互动效果

## 评分标准

- **90-100 分**: 优秀，表现突出
- **80-89 分**: 良好，基本满足要求
- **70-79 分**: 中等，有改进空间
- **60-69 分**: 及格，需要加强
- **0-59 分**: 不及格，需要大幅提升

## API 接口

### 1. 评估单个问题的回答

**接口**: `POST /api/interview/evaluate-answer`

**请求体**:
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "question_number": 1,
  "emotion_analysis": "情感分析结果字符串（可选，预留）"
}
```

**响应**:
```json
{
  "question_number": 1,
  "question": "请介绍一下你在微服务架构方面的项目经验。",
  "answer": "我在上一个项目中负责订单服务的重构...",
  "overall_score": 85.0,
  "technical_score": 88.0,
  "expression_score": 82.0,
  "logic_score": 87.0,
  "communication_score": 83.0,
  "improvement_suggestions": "你的回答展现了良好的技术基础...建议在表达时可以更加结构化..."
}
```

### 2. 生成综合评估报告

**接口**: `POST /api/interview/evaluate-comprehensive`

**请求体**:
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**响应**:
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "overall_score": 83.5,
  "overall_assessment": "候选人在技术面试中整体表现良好...",
  "overall_suggestions": "建议候选人在表达方面可以更加结构化...",
  "technical_score": 85.0,
  "expression_score": 81.0,
  "logic_score": 84.0,
  "communication_score": 82.0,
  "question_evaluations": [
    {
      "question_number": 1,
      "question": "问题1...",
      "answer": "回答1...",
      "overall_score": 85.0,
      "technical_score": 88.0,
      "expression_score": 82.0,
      "logic_score": 87.0,
      "communication_score": 83.0,
      "improvement_suggestions": "改进建议1..."
    },
    {
      "question_number": 2,
      "question": "问题2...",
      "answer": "回答2...",
      "overall_score": 82.0,
      ...
    }
  ]
}
```

## 使用流程

### 完整面试+评估流程

```
1. 创建会话 → 获取第一个问题
   POST /api/interview/create-session
   ↓
2. 用户回答第一个问题
   ↓
3. 获取下一个问题
   POST /api/interview/next-question
   ↓
4. 用户回答第二个问题
   ↓
5. 重复步骤 3-4，直到面试结束
   ↓
6. 评估每道题（可选，可随时评估已回答的问题）
   POST /api/interview/evaluate-answer
   ↓
7. 生成综合评估报告
   POST /api/interview/evaluate-comprehensive
```

### 示例：评估单题

```bash
# 评估第1个问题的回答
curl -X POST "http://127.0.0.1:8000/api/interview/evaluate-answer" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "your_session_id",
    "question_number": 1,
    "emotion_analysis": "情感分析结果（可选）"
  }'
```

### 示例：生成综合报告

```bash
# 生成综合评估报告（评估所有已回答的问题）
curl -X POST "http://127.0.0.1:8000/api/interview/evaluate-comprehensive" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "your_session_id"
  }'
```

## 在 Swagger UI 中测试

### 步骤 1：完成面试问答

1. 创建会话：`POST /api/interview/create-session`
2. 获取问题：`POST /api/interview/next-question`
3. 重复问答，直到完成所有问题

### 步骤 2：评估单题（可选）

1. 找到 `POST /api/interview/evaluate-answer`
2. 填写：
   - `session_id`: 你的会话 ID
   - `question_number`: 要评估的问题序号（从1开始）
   - `emotion_analysis`: 情感分析结果（可选）
3. 执行，查看评分和改进建议

### 步骤 3：生成综合报告

1. 找到 `POST /api/interview/evaluate-comprehensive`
2. 填写 `session_id`
3. 执行，查看：
   - 最终总分
   - 总体评估
   - 总体建议
   - 各维度平均分
   - 每道题的详细评估

## 情感分析结果（预留）

`emotion_analysis` 参数用于接收情感识别结果，格式为字符串。

**示例**：
```json
{
  "emotion_analysis": "候选人在回答过程中表现出自信，语速适中，语调平稳，整体情绪稳定。"
}
```

当前该功能为预留接口，后续可接入 C 角色的语音情感识别模块。

## 评估结果说明

### 单题评估结果

- **各项评分**：0-100 分的数值
- **改进建议**：200-300 字的详细建议，包括：
  - 回答的亮点
  - 不足之处
  - 具体的改进方向

### 综合评估报告

- **最终总分**：所有问题总体评分的平均值
- **各维度平均分**：技术、表达、逻辑、沟通四个维度的平均分
- **总体评估**：200-300 字，对候选人整体表现的综合评价
- **总体建议**：200-300 字，针对候选人的整体改进建议
- **每道题详情**：包含每道题的所有评分和改进建议

## 注意事项

1. **评估时机**：
   - 可以随时评估已回答的问题
   - 建议在面试结束后生成综合报告
   - 综合报告会自动评估所有已回答的问题

2. **问题序号**：
   - 从 1 开始计数
   - 必须已回答才能评估
   - 可以通过 `GET /api/interview/session/{session_id}` 查看所有问题

3. **评估结果存储**：
   - 评估结果会保存在会话中
   - 重复评估同一问题会更新结果
   - 综合报告会使用已保存的评估结果（如果存在）

4. **情感分析**：
   - 当前为预留功能
   - 可以传入字符串格式的情感分析结果
   - 会影响评估结果

## 前端集成示例

```javascript
// 评估单题
const evaluateAnswer = async (sessionId, questionNumber, emotionAnalysis = null) => {
  const response = await fetch('http://127.0.0.1:8000/api/interview/evaluate-answer', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId,
      question_number: questionNumber,
      emotion_analysis: emotionAnalysis
    })
  });
  return await response.json();
};

// 生成综合报告
const generateComprehensiveReport = async (sessionId) => {
  const response = await fetch('http://127.0.0.1:8000/api/interview/evaluate-comprehensive', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      session_id: sessionId
    })
  });
  return await response.json();
};

// 使用示例
async function completeInterview() {
  // ... 完成面试问答 ...
  
  // 评估每道题（可选）
  for (let i = 1; i <= questionCount; i++) {
    const evaluation = await evaluateAnswer(sessionId, i);
    console.log(`问题${i}评分:`, evaluation.overall_score);
  }
  
  // 生成综合报告
  const report = await generateComprehensiveReport(sessionId);
  console.log('最终总分:', report.overall_score);
  console.log('总体评估:', report.overall_assessment);
  console.log('总体建议:', report.overall_suggestions);
}
```

## 后续优化建议

1. **评估模板**：支持不同岗位的评估标准
2. **历史对比**：支持与历史面试结果对比
3. **可视化报告**：生成图表形式的评估报告
4. **批量评估**：支持一次性评估所有问题
5. **评估导出**：支持导出 PDF 格式的评估报告
