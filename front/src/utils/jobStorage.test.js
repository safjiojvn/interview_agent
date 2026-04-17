import { describe, it, expect, vi, beforeEach } from 'vitest';

// 在模块导入前 mock localStorage
const mockLocalStorage = {
  data: {},
  getItem: vi.fn((key) => mockLocalStorage.data[key] || null),
  setItem: vi.fn((key, value) => { mockLocalStorage.data[key] = value; }),
  removeItem: vi.fn((key) => { delete mockLocalStorage.data[key]; }),
  clear: vi.fn(() => { mockLocalStorage.data = {}; }),
};

vi.stubGlobal('localStorage', mockLocalStorage);

// 必须在 mock 后导入模块
import {
  PRESET_JOBS,
  getAllJobs,
  getJobById,
  addCustomJob,
  updateCustomJob,
  deleteCustomJob,
  isCustomJob,
  clonePresetJob,
  isBackendPresetJob,
} from '../utils/jobStorage';

describe('jobStorage 工具', () => {
  beforeEach(() => {
    mockLocalStorage.data = {};
    vi.clearAllMocks();
  });

  describe('PRESET_JOBS', () => {
    it('应该有预设岗位列表', () => {
      expect(PRESET_JOBS).toBeDefined();
      expect(Array.isArray(PRESET_JOBS)).toBe(true);
      expect(PRESET_JOBS.length).toBeGreaterThan(0);
    });

    it('每个预设岗位应该有 id 和 name', () => {
      PRESET_JOBS.forEach((job) => {
        expect(job).toHaveProperty('id');
        expect(job).toHaveProperty('name');
        expect(job).toHaveProperty('description');
      });
    });
  });

  describe('getAllJobs', () => {
    it('应该返回所有预设岗位（无自定义时）', () => {
      const jobs = getAllJobs();
      expect(jobs.length).toBe(PRESET_JOBS.length);
      expect(jobs).toEqual(PRESET_JOBS);
    });

    it('应该合并自定义岗位和预设岗位', () => {
      addCustomJob({ name: '测试岗位', description: '测试描述' });
      const jobs = getAllJobs();
      expect(jobs.length).toBe(PRESET_JOBS.length + 1);
      expect(jobs.some((j) => j.name === '测试岗位')).toBe(true);
      expect(mockLocalStorage.setItem).toHaveBeenCalled();
    });
  });

  describe('getJobById', () => {
    it('应该通过 ID 获取预设岗位', () => {
      const job = getJobById('frontend');
      expect(job).toBeDefined();
      expect(job?.id).toBe('frontend');
      expect(job?.name).toBe('前端开发工程师');
    });

    it('应该返回 null 当岗位不存在', () => {
      const job = getJobById('nonexistent');
      expect(job).toBeNull();
    });

    it('应该优先返回自定义克隆体而非原始预设', () => {
      const cloned = clonePresetJob(PRESET_JOBS[0], { name: '克隆岗位' });
      const job = getJobById('frontend');
      expect(job?.name).toBe('克隆岗位');
      expect(job?.originalId).toBe('frontend');
    });
  });

  describe('addCustomJob', () => {
    it('应该添加自定义岗位并返回', () => {
      const newJob = addCustomJob({ name: '新岗位', description: '描述' });
      expect(newJob.name).toBe('新岗位');
      expect(newJob.isCustom).toBe(true);
      expect(newJob.id).toMatch(/^custom_/);
    });

    it('添加后应该保存到 localStorage', () => {
      addCustomJob({ name: '测试', description: '测试描述' });
      expect(mockLocalStorage.setItem).toHaveBeenCalledWith(
        'offer_pp_jobs',
        expect.any(String)
      );
    });
  });

  describe('updateCustomJob', () => {
    it('应该更新已存在的自定义岗位', () => {
      const newJob = addCustomJob({ name: '原名', description: '原描述' });
      const updated = updateCustomJob(newJob.id, { name: '新名' });
      expect(updated).not.toBeNull();
      expect(updated?.name).toBe('新名');
    });

    it('应该返回 null 当岗位不存在', () => {
      const result = updateCustomJob('custom_999999', { name: '不存在' });
      expect(result).toBeNull();
    });
  });

  describe('deleteCustomJob', () => {
    it('应该删除指定的自定义岗位', () => {
      const newJob = addCustomJob({ name: '待删除', description: '描述' });
      deleteCustomJob(newJob.id);
      const jobs = getAllJobs();
      expect(jobs.some((j) => j.id === newJob.id)).toBe(false);
    });
  });

  describe('isCustomJob', () => {
    it('应该正确识别自定义岗位 ID', () => {
      expect(isCustomJob('custom_123')).toBe(true);
      expect(isCustomJob('frontend')).toBe(false);
    });
  });

  describe('clonePresetJob', () => {
    it('应该克隆预设岗位并标记 originalId', () => {
      const clone = clonePresetJob(PRESET_JOBS[0], { name: '克隆版' });
      expect(clone.originalId).toBe('frontend');
      expect(clone.name).toBe('克隆版');
      expect(clone.isCustom).toBe(true);
    });

    it('重复克隆应该更新已有克隆而非创建新的', () => {
      const first = clonePresetJob(PRESET_JOBS[0], { name: '第一次' });
      const firstId = first.id;
      const second = clonePresetJob(PRESET_JOBS[0], { name: '第二次' });
      // 第二次克隆应该返回同一对象（通过 ID 验证）
      expect(second.id).toBe(firstId);
      // 验证通过 getJobById 获取的是更新后的数据
      const job = getJobById('frontend');
      expect(job?.name).toBe('第二次');
    });
  });

  describe('isBackendPresetJob', () => {
    it('应该正确识别后端预设岗位', () => {
      expect(isBackendPresetJob({ id: 'backend' })).toBe(true);
      expect(isBackendPresetJob({ originalId: 'backend' })).toBe(true);
      expect(isBackendPresetJob({ id: 'frontend' })).toBe(false);
      expect(isBackendPresetJob(null)).toBe(false);
      expect(isBackendPresetJob(undefined)).toBe(false);
    });
  });
});
