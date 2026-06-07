/**
 * 模拟面试后端 API 封装
 * 与 FastAPI 接口一一对应，便于扩展与 Mock
 */

import { post, get } from './client';
import { API_BASE_URL } from '../config';

/**
 * 上传简历 PDF，解析为结构化 JSON
 * @param {File} file - PDF 文件
 * @returns {Promise<{ parsed: object }>}
 */
export function parseResume(file) {
  const form = new FormData();
  form.append('file', file);
  return post('/api/interview/parse-resume', form);
}

/**
 * 创建面试会话，获取第一个问题（含开场）
 * @param {{ jd: string, resume?: string }} params
 * @returns {Promise<{ session_id: string, first_question: string, ... }>}
 */
export function createSession({ jd, resume = '' }) {
  return post('/api/interview/session', { jd, resume });
}

/**
 * 提交用户回答，获取下一题或结束
 * @param {{ session_id: string, user_answer: string }} params
 * @returns {Promise<{ next_question?: string, interview_ended?: boolean, end_message?: string, ... }>}
 */
export function nextQuestion({ session_id, user_answer }) {
  return post('/api/interview/answer', { session_id, user_answer });
}

/**
 * 提前结束练习，基于当前已回答内容生成报告
 */
export function finishSession(sessionId) {
  return post(`/api/interview/session/${sessionId}/finish`, {});
}

/**
 * 获取会话摘要与问答历史
 */
export function getSession(sessionId) {
  return get(`/api/interview/session/${sessionId}`);
}

/**
 * 获取面试评估结果（综合得分、双雷达图、能力分析、复盘、建议）
 */
export function getEvaluation(sessionId) {
  return get(`/api/interview/session/${sessionId}/evaluation`);
}

/**
 * 下载 Markdown 格式的面试报告文件
 */
export function downloadReportMarkdown(sessionId) {
  const url = `${API_BASE_URL}/api/interview/session/${sessionId}/report.md`;
  const a = document.createElement('a');
  a.href = url;
  a.download = `面试报告_${sessionId}.md`;
  a.click();
}

