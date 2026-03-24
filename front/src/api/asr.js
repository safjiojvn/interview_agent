/**
 * ASR 服务接口：完整语音转写
 * 与独立 ASR 微服务（端口 8001）对接
 *
 * 流程：录音 → 停止 → 一次性发送完整音频 → 返回转写文字
 */

import { ASR_BASE_URL } from '../config';

/**
 * 发送完整 PCM 到 ASR 做一次性转写
 * @param {ArrayBuffer} pcmData - pcm_s16le 原始字节
 * @returns {Promise<{ audio_session_id: string, text: string }>}
 */
export async function postAsrTranscribe(pcmData) {
  const form = new FormData();
  const blob = pcmData instanceof Blob ? pcmData : new Blob([pcmData]);
  form.append('file', blob, 'audio.pcm');

  console.log('[ASR API] POST to', `${ASR_BASE_URL}/asr/transcribe`, '| size:', blob.size, 'bytes');
  const res = await fetch(`${ASR_BASE_URL}/asr/transcribe`, {
    method: 'POST',
    body: form,
  });
  console.log('[ASR API] response status:', res.status);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `ASR ${res.status}`);
  }
  const json = await res.json();
  console.log('[ASR API] response json:', json);
  return json;
}
