/**
 * ASR 服务接口：分片语音识别
 * 与独立 ASR 微服务（端口 8001）对接
 */

import { ASR_BASE_URL } from '../config';

/**
 * 发送一片 PCM 到 ASR
 * @param {string} sessionId - 音频会话 ID（如 UUID）
 * @param {number} seq - 序号，从 0 递增
 * @param {boolean} isLast - 是否最后一片
 * @param {Blob|ArrayBuffer} pcmData - pcm_s16le 原始字节
 * @returns {Promise<{ partial_text?: string, final_text?: string }>}
 */
export async function postAsrChunk(sessionId, seq, isLast, pcmData) {
  const form = new FormData();
  form.append('session_id', sessionId);
  form.append('seq', String(seq));
  form.append('is_last', isLast ? 'true' : 'false');
  const blob = pcmData instanceof Blob ? pcmData : new Blob([pcmData]);
  form.append('file', blob, 'chunk.pcm');

  const res = await fetch(`${ASR_BASE_URL}/asr/chunk`, {
    method: 'POST',
    body: form,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `ASR ${res.status}`);
  }
  return res.json();
}
