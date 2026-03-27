/**
 * 简历上传 API（对接当前后端 parse-resume 接口）
 * 后端当前仅支持 PDF 文件解析。
 */
import { post } from './client';

/**
 * 上传简历（FormData）
 * @param {File} file
 * @returns {Promise<object>}
 */
export async function uploadResume(file) {
  const formData = new FormData();
  formData.append('file', file);
  return post('/api/interview/parse-resume', formData);
}
