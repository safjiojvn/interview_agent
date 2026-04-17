/**
 * 简历数据本地存储管理
 */

const RESUMES_KEY = 'offer_pp_resumes';

// 获取所有简历
export function getAllResumes() {
  try {
    return JSON.parse(localStorage.getItem(RESUMES_KEY) || '{}');
  } catch {
    return {};
  }
}

// 保存所有简历
export function saveAllResumes(resumes) {
  localStorage.setItem(RESUMES_KEY, JSON.stringify(resumes));
}

// 获取岗位对应的简历
export function getResumeByJobId(jobId) {
  const resumes = getAllResumes();
  return resumes[jobId] || null;
}

// 保存岗位对应的简历
export function saveResume(jobId, resumeData) {
  const resumes = getAllResumes();
  resumes[jobId] = {
    ...resumeData,
    id: resumeData.id || `resume_${jobId}_${Date.now()}`,
    uploadTime: Date.now(),
  };
  saveAllResumes(resumes);
  return resumes[jobId];
}

// 删除岗位对应的简历
export function deleteResumeByJobId(jobId) {
  const resumes = getAllResumes();
  delete resumes[jobId];
  saveAllResumes(resumes);
}

// 更新简历解析结果
export function updateResumeParsedData(jobId, parsedData, parsedText) {
  const resumes = getAllResumes();
  if (resumes[jobId]) {
    resumes[jobId].parsedData = parsedData;
    resumes[jobId].parsedText = parsedText;
    saveAllResumes(resumes);
  }
}

// 检查简历是否已上传
export function hasResume(jobId) {
  const resumes = getAllResumes();
  return !!resumes[jobId];
}

// 获取简历数量
export function getResumeCount() {
  const resumes = getAllResumes();
  return Object.keys(resumes).length;
}

// 获取所有简历列表（带岗位信息）
export function getResumeList() {
  const resumes = getAllResumes();
  return Object.entries(resumes).map(([jobId, data]) => ({ jobId, ...data }));
}
