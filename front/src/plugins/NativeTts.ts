/**
 * 原生 TTS 插件（Capacitor）
 *
 * iOS/Android 使用 @capacitor-community/text-to-speech 原生合成语音。
 * 关键优势：AVAudioSessionCategoryPlayback 不需要用户手势即可播放，
 * 完美解决 iOS WebView autoplay 被拦截的问题。
 *
 * 工作流程：
 * 1. speak() → 调用系统 TTS 引擎合成音频并直接播放
 * 2. stop()   → 立即停止当前播放
 * 3. 回调通过 Promise resolve/reject 传递（该插件不支持精确的 onend 回调，
 *    但 speak() 返回的 Promise 在播放结束后 resolve）
 *
 * 降级：Web 浏览器 → generateTTS() 后端 + Audio 元素 / speechSynthesis
 */

import { Capacitor } from '@capacitor/core';

const rateMap  = { gentle: 0.6, normal: 1.0, stress: 1.4 };
const pitchMap = { gentle: 0.85, normal: 1.0, stress: 1.15 };
const langMap  = { gentle: 'zh-CN', normal: 'zh-CN', stress: 'zh-CN' };

/**
 * 检测是否应该使用原生 TTS。
 * 条件：Capacitor 已初始化 + 平台是 ios/android（排除 web 和 electron）
 *
 * 注意：Capacitor.getPlatform() 在 Android/iOS WebView 里可能返回 'web'，
 * 因此同时检查 navigator.userAgent。
 */
export function isNativeTtsAvailable() {
  if (typeof window === 'undefined') return false;
  if (!window.Capacitor) return false;
  const platform = Capacitor.getPlatform();
  if (platform === 'ios' || platform === 'android') return true;
  // UA 补充检测（应对 getPlatform() 返回 'web' 的情况）
  const ua = navigator.userAgent;
  if (/iPhone|iPad|iPod/i.test(ua)) return true;
  if (/Android/i.test(ua)) return true;
  return false;
}

/**
 * 原生 TTS 播放（无用户手势限制）。
 * @param text           要播放的文本
 * @param pressureMode   gentle | normal | stress
 * @param callbacks      onStart / onEnd / onError
 * @returns Promise，resolve 表示播放完成，reject 表示失败
 */
export async function speakWithNativeTts(text, { onStart, onEnd, onError }, pressureMode = 'normal') {
  const { TextToSpeech } = await import('@capacitor-community/text-to-speech');

  const rate  = rateMap[pressureMode]  ?? 1.0;
  const pitch = pitchMap[pressureMode] ?? 1.0;

  // category 'playback' → AVAudioSessionCategoryPlayback
  // iOS 上不需要用户手势即可播放，且可以后台播放
  const options = {
    text,
    lang: langMap[pressureMode] ?? 'zh-CN',
    rate,
    pitch,
    volume: 1.0,
    category: 'playback',
  };

  try {
    onStart?.();
    await TextToSpeech.speak(options);
    onEnd?.();
    return;
  } catch (err) {
    onError?.(err);
    throw err;
  }
}

/**
 * 停止原生 TTS 播放。
 */
export async function stopNativeTts() {
  try {
    const { TextToSpeech } = await import('@capacitor-community/text-to-speech');
    await TextToSpeech.stop();
  } catch (_) {
    // ignore
  }
}
