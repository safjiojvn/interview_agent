/**
 * 简历上传 API（向后端推送解析完成的简历数据）
 */

const BASE_URL = 'http://127.0.0.1:8000';

/**
 * 上传简历（FormData 方式，保留完整文件）
 * @param {File}    file
 * @param {string}  jobId
 * @param {string}  blobId     - IndexedDB 中的 blobId
 * @param {string}  fileName
 * @param {string}  fileType
 * @param {number}  fileSize
 * @param {object}  [parsedData]   - 结构化解析结果
 * @param {string}  [parsedText]  - 原始文本
 * @returns {Promise<object>}
 */
export async function uploadResume(file, { jobId, blobId, fileName, fileType, fileSize, parsedData, parsedText }) {
  const formData = new FormData();
  formData.append('file', file);
  formData.append('job_id', jobId);
  formData.append('file_name', fileName);
  formData.append('file_type', fileType);
  formData.append('file_size', String(fileSize));
  formData.append('blob_id', blobId);
  // 为了便于后端验证 & 调试，始终传递 parsed_data / parsed_text 字段
  formData.append('parsed_data', JSON.stringify(parsedData || {}));
  formData.append('parsed_text', parsedText || '');

  const resp = await fetch(`${BASE_URL}/resume/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!resp.ok) {
    const errText = await resp.text().catch(() => 'unknown error');
    throw new Error(`简历上传失败: HTTP ${resp.status} — ${errText}`);
  }

  return await resp.json();
}
