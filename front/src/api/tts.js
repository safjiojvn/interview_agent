/**
 * TTS 服务接口：调用后端 /api/tts 代理阿里云语音合成。
 *
 * 三种压力模式对应三种语音风格（差别拉大）：
 *   - gentle:  温柔鼓励 → 年轻女声，语速极慢，语调偏低
 *   - normal:  专业正常 → 成熟女声，语速正常，中性语调
 *   - stress:  施压逼问 → 冷峻女声，语速极快，语调偏高
 *
 * 后端 /api/tts 接口内部调阿里云 REST API，返回 MP3 音频流，
 * 前端拿到后转成 Blob URL 交给 <audio> 标签播放。
 *
 * 降级策略：后端接口失败 → 浏览器内置 speechSynthesis
 */

import { Capacitor } from '@capacitor/core';
import { API_BASE_URL } from '../config';

/**
 * TTS 请求的基础 URL：
 *   - 浏览器（platform='web'）：用相对路径，走 Vite proxy 转发到 localhost:8080
 *   - APK（platform='android'/'ios'）：用完整 URL 直连后端，因为 APK 没有 Vite proxy
 */
function getTtsBaseUrl() {
  return Capacitor.getPlatform() === 'web' ? '' : API_BASE_URL;
}

/**
 * 清除浏览器内置 speechSynthesis（防止旧语音"抢播"）
 */
export function cancelSpeechSynthesis() {
  if (typeof window !== 'undefined' && window.speechSynthesis) {
    window.speechSynthesis.cancel();
  }
}

/**
 * 调用后端 TTS 接口（阿里云代理），返回可播放的音频 Blob URL
 * @param {string} text  待合成文本
 * @param {'gentle'|'normal'|'stress'} pressureMode  压力模式，对应三种语音风格
 * @returns {Promise<{ audio_url: string, is_fallback: boolean }>}
 */
export async function generateTTS(text, pressureMode = 'normal') {
  if (!text?.trim()) throw new Error('TTS text is empty');

  try {
    console.log(`[TTS] pressure=${pressureMode}, 请求后端 TTS...`);
    const resp = await fetch(`${getTtsBaseUrl()}/api/tts/?text=${encodeURIComponent(text)}&mode=${pressureMode}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
    });

    if (!resp.ok) {
      const errBody = await resp.text();
      console.warn(`[TTS] 后端 TTS 失败 (${resp.status}): ${errBody}，降级到浏览器 TTS`);
      return { audio_url: '__BROWSER_TTS__', is_fallback: true };
    }

    // 把二进制音频转成 Blob URL
    const blob = await resp.blob();
    const audioUrl = URL.createObjectURL(blob);
    console.log('[TTS] 生成成功，audio_url:', audioUrl.slice(0, 60) + '...');
    return { audio_url: audioUrl, is_fallback: false };
  } catch (err) {
    console.warn('[TTS] 请求后端 TTS 异常，降级到浏览器 TTS:', err.message);
    return { audio_url: '__BROWSER_TTS__', is_fallback: true };
  }
}

/**
 * 直接用浏览器 speechSynthesis 朗读（降级路径）
 * pressureMode 影响语速和语调：
 *   gentle → 语速很慢、语调低；normal → 正常；stress → 语速很快、语调高
 */
export function speakWithBrowserTTS(text, { onStart, onEnd, onError }, pressureMode = 'normal') {
  cancelSpeechSynthesis();

  const run = () => {
    const utter = new SpeechSynthesisUtterance(text);
    const voices = speechSynthesis.getVoices();
    const zhVoice = voices.find((v) => v.lang.includes('zh'));
    if (zhVoice) utter.voice = zhVoice;
    utter.lang = 'zh-CN';

    const rateMap = { gentle: 0.7, normal: 1.0, stress: 1.3 };
    const pitchMap = { gentle: 0.85, normal: 1.0, stress: 1.15 };
    utter.rate = rateMap[pressureMode] ?? 1.0;
    utter.pitch = pitchMap[pressureMode] ?? 1.0;

    utter.onstart = onStart;
    utter.onend = onEnd;
    utter.onerror = (e) => {
      const code = e.error || '';
      if (code === 'canceled' || code === 'interrupted') return;
      onError?.(e);
    };

    speechSynthesis.speak(utter);
  };

  if (typeof speechSynthesis === 'undefined') {
    onError?.(new Error('speechSynthesis unavailable'));
    return;
  }

  let started = false;
  const runOnce = () => {
    if (started) return;
    started = true;
    run();
  };

  if (speechSynthesis.getVoices().length > 0) {
    runOnce();
  } else {
    speechSynthesis.addEventListener('voiceschanged', runOnce, { once: true });
    setTimeout(runOnce, 280);
  }
}
