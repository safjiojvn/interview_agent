/**
 * TTS 服务接口：调用后端 /api/tts 代理阿里云语音合成。
 *
 * 三种面试模式对应三种音色风格（面试官为女性，声音自然）：
 *   - voice:      常规面试 → 亲和、鼓励、温暖
 *   - video:      视频面试 → 专业、沉稳、从容
 *   - pressure:   压力面试 → 严厉、冷峻、施压
 *
 * 后端 /api/tts 接口内部调阿里云 REST API，返回 MP3 音频流，
 * 前端拿到后转成 Blob URL 交给 <audio> 标签播放。
 *
 * 降级策略：后端接口失败 → 浏览器内置 speechSynthesis
 */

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
 * @param {'voice'|'video'|'pressure'} mode  面试模式，对应不同音色
 * @returns {Promise<{ audio_url: string, is_fallback: boolean }>}
 */
export async function generateTTS(text, mode = 'voice') {
  if (!text?.trim()) throw new Error('TTS text is empty');

  try {
    console.log(`[TTS] mode=${mode}, 请求后端 TTS...`);
    const resp = await fetch(`/api/tts?text=${encodeURIComponent(text)}&mode=${mode}`, {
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
 * 直接用浏览器 speechSynthesis 朗读（由调用方传入回调使用）
 */
export function speakWithBrowserTTS(text, mode, { onStart, onEnd, onError }) {
  cancelSpeechSynthesis();

  const utter = new SpeechSynthesisUtterance(text);
  // 优先选中文语音
  const voices = speechSynthesis.getVoices();
  const zhVoice = voices.find((v) => v.lang.includes('zh'));
  if (zhVoice) utter.voice = zhVoice;
  utter.lang = 'zh-CN';
  utter.rate = 1.0;
  utter.pitch = 1.0;

  utter.onstart = onStart;
  utter.onend = onEnd;
  utter.onerror = (e) => {
    if (e.error !== 'canceled') onError?.(e);
  };

  speechSynthesis.speak(utter);
  return utter;
}
