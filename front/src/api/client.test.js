import { describe, it, expect, vi, beforeEach } from 'vitest';
import request, { get, post } from '../api/client';

describe('client API', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    global.fetch = vi.fn();
  });

  describe('request', () => {
    it('应该正确构建请求 URL', async () => {
      global.fetch.mockResolvedValueOnce({
        ok: true,
        headers: { get: () => 'application/json' },
        json: () => Promise.resolve({ data: 'test' }),
      });

      await request('/api/test', { method: 'GET' });

      expect(global.fetch).toHaveBeenCalledWith(
        expect.stringContaining('/api/test'),
        expect.objectContaining({ method: 'GET' })
      );
    });

    it('应该处理完整的 URL', async () => {
      global.fetch.mockResolvedValueOnce({
        ok: true,
        headers: { get: () => 'application/json' },
        json: () => Promise.resolve({ data: 'test' }),
      });

      await request('http://example.com/api/test');

      expect(global.fetch).toHaveBeenCalledWith(
        'http://example.com/api/test',
        expect.any(Object)
      );
    });

    it('应该设置 Content-Type 为 JSON（当 body 不是 FormData）', async () => {
      global.fetch.mockResolvedValueOnce({
        ok: true,
        headers: { get: () => 'application/json' },
        json: () => Promise.resolve({}),
      });

      await request('/api/test', { method: 'POST', body: JSON.stringify({}) });

      expect(global.fetch).toHaveBeenCalledWith(
        expect.any(String),
        expect.objectContaining({
          headers: expect.objectContaining({ 'Content-Type': 'application/json' }),
        })
      );
    });

    it('不应该设置 Content-Type（当 body 是 FormData）', async () => {
      global.fetch.mockResolvedValueOnce({
        ok: true,
        headers: { get: () => 'text/plain' },
        text: () => Promise.resolve('ok'),
      });

      const formData = new FormData();
      await request('/api/upload', { method: 'POST', body: formData });

      const call = global.fetch.mock.calls[0];
      expect(call[1].headers['Content-Type']).toBeUndefined();
    });

    it('应该解析 JSON 响应', async () => {
      const mockData = { message: 'success' };
      global.fetch.mockResolvedValueOnce({
        ok: true,
        headers: { get: () => 'application/json' },
        json: () => Promise.resolve(mockData),
      });

      const result = await request('/api/test');
      expect(result).toEqual(mockData);
    });

    it('应该返回文本响应（非 JSON）', async () => {
      global.fetch.mockResolvedValueOnce({
        ok: true,
        headers: { get: () => 'text/plain' },
        text: () => Promise.resolve('plain text'),
      });

      const result = await request('/api/test');
      expect(result).toBe('plain text');
    });

    it('HTTP 错误时应该抛出异常', async () => {
      global.fetch.mockResolvedValueOnce({
        ok: false,
        status: 404,
        text: () => Promise.resolve('Not Found'),
      });

      await expect(request('/api/notfound')).rejects.toThrow('Not Found');
    });

    it('应该尝试解析错误响应的 JSON detail', async () => {
      global.fetch.mockResolvedValueOnce({
        ok: false,
        status: 400,
        text: () => Promise.resolve(JSON.stringify({ detail: '验证失败' })),
      });

      await expect(request('/api/error')).rejects.toThrow('验证失败');
    });
  });

  describe('get', () => {
    it('应该发起 GET 请求', async () => {
      global.fetch.mockResolvedValueOnce({
        ok: true,
        headers: { get: () => 'application/json' },
        json: () => Promise.resolve({}),
      });

      await get('/api/test');
      expect(global.fetch).toHaveBeenCalledWith(
        expect.any(String),
        expect.objectContaining({ method: 'GET' })
      );
    });
  });

  describe('post', () => {
    it('应该发起 POST 请求并序列化 body 为 JSON', async () => {
      global.fetch.mockResolvedValueOnce({
        ok: true,
        headers: { get: () => 'application/json' },
        json: () => Promise.resolve({}),
      });

      await post('/api/create', { name: 'test' });
      expect(global.fetch).toHaveBeenCalledWith(
        expect.any(String),
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({ name: 'test' }),
        })
      );
    });
  });
});
