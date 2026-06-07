/**
 * ASR 服务接口：完整语音转写 / 分片流式转写
 * 与独立 ASR 微服务（端口 8001）对接
 *
 * 支持两种流程：
 * 1. 录音 → 停止 → 一次性发送完整音频 → 返回转写文字
 * 2. 录音中定时发送 PCM 分片 → 返回逐步修正的 partial_text → 停止时返回 final_text
 */

import { Capacitor } from '@capacitor/core';
import { ASR_BASE_URL } from '../config';

/**
 * ASR 请求的基础 URL：
 *   - 浏览器（platform='web'）：用相对路径，走 Vite proxy 转发到 localhost:8001
 *   - APK（platform='android'/'ios'）：用完整 URL 直连后端，因为 APK 没有 Vite proxy
 */
function getAsrBaseUrl() {
  return Capacitor.getPlatform() === 'web' ? '' : ASR_BASE_URL;
}

/**
 * 发送完整 PCM 到 ASR 做一次性转写
 * @param {ArrayBuffer} pcmData - pcm_s16le 原始字节
 * @returns {Promise<{ audio_session_id: string, text: string, speech_rate: number, duration_seconds: number }>}
 */
export async function postAsrTranscribe(pcmData) {
  const form = new FormData();
  const blob = pcmData instanceof Blob ? pcmData : new Blob([pcmData]);
  // 重要：使用 .pcm 后缀以便后端识别格式
  form.append('file', blob, 'audio.pcm');

  const baseUrl = getAsrBaseUrl();

  console.log('[ASR API] 准备发送音频到 ASR 服务');
  console.log('[ASR API] 目标地址:', `${baseUrl}/asr/transcribe`);
  console.log('[ASR API] 文件大小:', blob.size, 'bytes');
  console.log('[ASR API] 文件类型:', blob.type || 'application/octet-stream (raw PCM)');

  const res = await fetch(`${baseUrl}/asr/transcribe`, {
    method: 'POST',
    body: form,
  });

  console.log('[ASR API] HTTP 状态码:', res.status);

  if (!res.ok) {
    const text = await res.text();
    console.error('[ASR API] 请求失败:', text);
    throw new Error(text || `ASR ${res.status}`);
  }
  const json = await res.json();
  console.log('[ASR API] 响应数据:', json);

  // 后端返回的是列表格式 [{key, text, timestamp, ...}]，需要提取 text
  let text = '';
  if (Array.isArray(json) && json.length > 0) {
    text = json[0].text || '';
  } else if (typeof json.text === 'string') {
    text = json.text;
  }

  return {
    text: text,
    speech_rate: 0,
    duration_seconds: 0,
  };
}

/**
 * 发送 PCM 分片到 ASR 做准流式转写。
 * 后端会按 session_id + seq 组装已经收到的音频，并返回当前完整文本。
 *
 * @param {ArrayBuffer|TypedArray|Blob} pcmData - pcm_s16le 原始字节
 * @param {{ sessionId?: string, seq: number, isLast?: boolean }} options
 * @returns {Promise<{ audio_session_id: string, seq: number, partial_text: string, final_text: string, text: string, speech_rate: number, duration_seconds: number }>}
 */
export async function postAsrChunk(pcmData, options) {
  const { sessionId, seq, isLast = false } = options || {};
  const form = new FormData();
  const blob = pcmData instanceof Blob ? pcmData : new Blob([pcmData || new ArrayBuffer(0)]);

  if (sessionId) form.append('session_id', sessionId);
  form.append('seq', String(seq));
  form.append('is_last', isLast ? 'true' : 'false');
  form.append('file', blob, `audio-${seq}.pcm`);

  const baseUrl = getAsrBaseUrl();
  console.log('[ASR API] 发送流式分片:', {
    url: `${baseUrl}/asr/chunk`,
    sessionId,
    seq,
    isLast,
    bytes: blob.size,
  });

  const res = await fetch(`${baseUrl}/asr/chunk`, {
    method: 'POST',
    body: form,
  });

  if (!res.ok) {
    const text = await res.text();
    console.error('[ASR API] 分片请求失败:', text);
    throw new Error(text || `ASR chunk ${res.status}`);
  }

  const json = await res.json();
  const partialText = typeof json.partial_text === 'string' ? json.partial_text : '';
  const finalText = typeof json.final_text === 'string' ? json.final_text : '';

  return {
    ...json,
    partial_text: partialText,
    final_text: finalText,
    text: finalText || partialText,
  };
}
