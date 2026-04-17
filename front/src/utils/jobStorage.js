/**
 * 岗位数据本地存储管理（首页与岗位管理共用）
 */

const JOBS_KEY = 'offer_pp_jobs';
const CUSTOM_JOB_ID_PREFIX = 'custom_';

// 预设岗位列表
export const PRESET_JOBS = [
  {
    id: 'frontend',
    name: '前端开发工程师',
    description:
      '1. 负责前端架构设计与技术选型\n2. 开发高质量的 Web/移动端应用\n3. 优化页面性能与用户体验\n4. 与后端团队协作完成接口对接\n5. 编写技术文档与代码规范',
  },
  {
    id: 'backend',
    name: '后端开发工程师',
    description:
      '1. 设计并实现高并发、高可用的后端服务\n2. 数据库设计与性能优化\n3. API 接口开发与维护\n4. 系统性能调优与架构优化\n5. 技术难题攻关与团队协作',
  },
  {
    id: 'product',
    name: '产品经理',
    description:
      '1. 需求调研与竞品分析\n2. 产品功能设计与 PRD 撰写\n3. 项目管理与跨部门协调\n4. 用户反馈收集与产品迭代\n5. 数据分析与商业化推进',
  },
  {
    id: 'designer',
    name: 'UI/UX 设计师',
    description:
      '1. 产品视觉设计与品牌建设\n2. 用户界面与交互设计\n3. 设计规范与组件库建设\n4. 用户体验研究与可用性测试\n5. 与开发团队协作确保设计落地',
  },
  {
    id: 'operation',
    name: '运营专员',
    description:
      '1. 内容运营与选题策划\n2. 用户增长与留存分析\n3. 活动策划与数据复盘\n4. 社群运营与用户维护\n5. 渠道拓展与合作对接',
  },
  {
    id: 'algorithm',
    name: '算法工程师',
    description:
      '1. 机器学习模型设计与训练\n2. 算法优化与性能提升\n3. 数据处理与特征工程\n4. 模型部署与在线服务\n5. 前沿技术调研与落地',
  },
];

// 保存自定义岗位列表
export function saveCustomJobs(customJobs) {
  localStorage.setItem(JOBS_KEY, JSON.stringify(customJobs));
}

// 获取自定义岗位列表（内部用）
function getCustomJobsRaw() {
  return JSON.parse(localStorage.getItem(JOBS_KEY) || '[]');
}

// 获取所有岗位（预设 + 自定义；被克隆过的预设保留但标记）
export function getAllJobs() {
  try {
    const customJobs = getCustomJobsRaw();
    const replacedPresetIds = new Set(
      customJobs.filter((j) => j.originalId != null).map((j) => j.originalId),
    );
    const visiblePresets = PRESET_JOBS.filter((p) => !replacedPresetIds.has(p.id));
    return [...visiblePresets, ...customJobs];
  } catch {
    return [...PRESET_JOBS];
  }
}

// 根据 ID 获取岗位（优先找自定义克隆体，找不到再找原始预设）
/** 是否为预设「后端开发工程师」或其克隆（点击岗位管理时进入静态展示页，不进入编辑） */
export function isBackendPresetJob(job) {
  if (!job) return false;
  if (job.id === 'backend') return true;
  if (job.originalId === 'backend') return true;
  return false;
}

export function getJobById(jobId) {
  const customJobs = getCustomJobsRaw();
  // 先在自定义中找（克隆体优先）
  const customMatch = customJobs.find((j) => j.id === jobId || j.originalId === jobId);
  if (customMatch) return customMatch;
  // 再在预设中找
  return PRESET_JOBS.find((p) => p.id === jobId) || null;
}

// 添加自定义岗位
export function addCustomJob(job) {
  const customJobs = getCustomJobsRaw();
  const newJob = {
    ...job,
    id: CUSTOM_JOB_ID_PREFIX + Date.now(),
    isCustom: true,
  };
  customJobs.push(newJob);
  saveCustomJobs(customJobs);
  return newJob;
}

// 更新自定义岗位
export function updateCustomJob(jobId, updates) {
  const customJobs = getCustomJobsRaw();
  const index = customJobs.findIndex((j) => j.id === jobId);
  if (index !== -1) {
    customJobs[index] = { ...customJobs[index], ...updates };
    saveCustomJobs(customJobs);
    return customJobs[index];
  }
  return null;
}

// 删除自定义岗位
export function deleteCustomJob(jobId) {
  const customJobs = getCustomJobsRaw();
  saveCustomJobs(customJobs.filter((j) => j.id !== jobId));
}

// 判断是否为自定义岗位
export function isCustomJob(jobId) {
  return jobId.startsWith(CUSTOM_JOB_ID_PREFIX);
}

// 克隆/更新预设岗位（编辑预设时调用）
// presetJob: 预设岗位对象
// overrides: { name, description }
export function clonePresetJob(presetJob, overrides) {
  const customJobs = getCustomJobsRaw();
  const existing = customJobs.find((j) => j.originalId === presetJob.id);
  if (existing) {
    Object.assign(existing, overrides);
    saveCustomJobs(customJobs);
    return existing;
  }
  const clone = {
    ...presetJob,
    ...overrides,
    id: 'preset_' + presetJob.id + '_' + Date.now(),
    originalId: presetJob.id,
    isCustom: true,
  };
  customJobs.push(clone);
  saveCustomJobs(customJobs);
  return clone;
}
