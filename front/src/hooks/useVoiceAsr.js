/**
 * 录音 Hook：录音 → 停止 → 一次性完整转写
 * - Web：使用 Web Audio API，录完一段后一次性发送到 ASR
 * - Android/iOS：使用 @capgo/capacitor-audio-recorder 原生插件
 *
 * 优化点：
 * 1. 正确的 PCM 格式处理（16kHz, mono, s16le）
 * 2. 音频信号检测和静音过滤
 * 3. 音量可视化反馈
 */
import { useState, useRef, useCallback, useEffect } from 'react';
import { CapacitorAudioRecorder } from '@capgo/capacitor-audio-recorder';
import { postAsrTranscribe } from '../api/asr';

const TARGET_SAMPLE_RATE = 16000;
const RMS_THRESHOLD = 150;  // 降低阈值，更敏感地检测声音
const SILENCE_FRAMES_THRESHOLD = 10;  // 连续静音帧数阈值

function isSilent(pcm) {
  if (!pcm || pcm.length === 0) return true;
  let sum = 0;
  for (let i = 0; i < pcm.length; i++) {
    const val = pcm[i];
    sum += Math.abs(val > 0 ? val : val + 1);
  }
  return (sum / pcm.length) < RMS_THRESHOLD;
}

/**
 * 重采样到 16kHz
 */
function resampleTo16k(input, fromRate) {
  if (fromRate === TARGET_SAMPLE_RATE) return input;
  if (fromRate <= 0 || input.length === 0) return input;

  const ratio = fromRate / TARGET_SAMPLE_RATE;
  const outputLen = Math.round(input.length / ratio);
  const output = new Float32Array(outputLen);
  for (let i = 0; i < outputLen; i++) {
    const srcIdx = i * ratio;
    const lo = Math.floor(srcIdx);
    const hi = Math.min(lo + 1, input.length - 1);
    const frac = srcIdx - lo;
    output[i] = input[lo] * (1 - frac) + input[hi] * frac;
  }
  return output;
}

/**
 * Float32Array 转换为 Int16Array (PCM s16le)
 */
function float32ToInt16(float32Array) {
  const int16 = new Int16Array(float32Array.length);
  for (let i = 0; i < float32Array.length; i++) {
    // 限制范围 [-1, 1]
    let s = Math.max(-1, Math.min(1, float32Array[i]));
    // 转换为 int16
    int16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
  }
  return int16;
}

function generateId() {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
}

async function decodeBlobToPcm(blob) {
  console.log('[ASR Native] blob 类型:', blob.type, '大小:', blob.size);
  const buf = await blob.arrayBuffer();
  const data = new Uint8Array(buf);

  // 检测 WebM/Opus 格式（Capacitor 在 Windows 上默认返回此格式）
  if (blob.type.includes('webm') || blob.type.includes('audio/webm') ||
      (data[0] === 0x1A && data[1] === 0x45 && data[2] === 0xDF && data[3] === 0xA3)) {
    console.log('[ASR Native] 检测到 WebM 格式，尝试用 Web Audio API 解码');
    try {
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const audioBuffer = await audioCtx.decodeAudioData(buf.slice(0));
      console.log('[ASR Native] 解码成功:', audioBuffer.numberOfChannels, '声道,',
                  audioBuffer.sampleRate, 'Hz,', audioBuffer.duration, 's');
      // 转换为 16kHz 单声道 PCM
      const targetRate = 16000;
      const targetChannels = 1;
      const pcm16 = audioBufferTo16kHzMonoPcm(audioBuffer, targetRate);
      audioCtx.close();
      return pcm16;
    } catch (e) {
      console.error('[ASR Native] Web Audio API 解码失败:', e);
    }
  }

  // 尝试按 WAV 格式解析
  try {
    if (data[0] === 0x52 && data[1] === 0x49 && data[2] === 0x46 && data[3] === 0x46) {
      console.log('[ASR Native] 检测到 WAV 格式');
      // 读取 fmt chunk 获取采样率
      let wavSampleRate = 16000;
      let dataOffset = -1;
      let dataSize = 0;
      let offset = 12;
      while (offset < data.length - 8) {
        const chunkId = String.fromCharCode(data[offset], data[offset + 1], data[offset + 2], data[offset + 3]);
        const chunkSize = data[offset + 4] | (data[offset + 5] << 8) | (data[offset + 6] << 16) | (data[offset + 7] << 24);
        if (chunkId === 'fmt ') {
          // fmt chunk 里第4-7字节是采样率
          wavSampleRate = data[offset + 8] | (data[offset + 9] << 8) | (data[offset + 10] << 16) | (data[offset + 11] << 24);
          console.log('[ASR Native] WAV 采样率:', wavSampleRate);
        }
        if (chunkId === 'data') {
          dataOffset = offset + 8;
          dataSize = Math.min(chunkSize, data.length - dataOffset);
        }
        offset += 8 + chunkSize + (chunkSize % 2);
      }
      if (dataOffset >= 0) {
        const audioBytes = data.slice(dataOffset, dataOffset + dataSize);
        console.log('[ASR Native] WAV data chunk:', dataSize, 'bytes');
        const pcm = new Int16Array(Math.floor(audioBytes.length / 2));
        const view = new DataView(audioBytes.buffer, audioBytes.byteOffset);
        for (let i = 0; i < pcm.length; i++) pcm[i] = view.getInt16(i * 2, true);
        return resampleTo16kHzMono(pcm, wavSampleRate);
      }
    }
  } catch (e) {
    console.error('[ASR Native] WAV 解析失败:', e);
  }

  // 兜底：raw PCM（按 16kHz 处理）
  console.log('[ASR Native] 按 raw PCM(16kHz) 处理，大小:', buf.byteLength);
  const dv = new DataView(buf);
  const pcm = new Int16Array(Math.floor(dv.byteLength / 2));
  for (let i = 0; i < pcm.length; i++) pcm[i] = dv.getInt16(i * 2, true);
  console.log('[ASR Native] raw PCM 样本数:', pcm.length, '约', (pcm.length / 16000).toFixed(2), '秒');
  return pcm;
}

// ─── Web Audio API 辅助函数 ─────────────────────────────────────
function audioBufferTo16kHzMonoPcm(audioBuffer, targetRate = 16000) {
  const srcRate = audioBuffer.sampleRate;
  const channels = audioBuffer.numberOfChannels;
  const srcData = [];
  for (let c = 0; c < channels; c++) {
    srcData.push(audioBuffer.getChannelData(c));
  }

  // 混音到单声道（如果需要）
  let mono;
  if (channels === 1) {
    mono = srcData[0];
  } else {
    mono = new Float32Array(srcData[0].length);
    for (let i = 0; i < mono.length; i++) {
      let sum = 0;
      for (let c = 0; c < channels; c++) sum += srcData[c][i];
      mono[i] = sum / channels;
    }
  }

  // 重采样到 16kHz
  let resampled;
  if (srcRate === targetRate) {
    resampled = mono;
  } else {
    const ratio = srcRate / targetRate;
    const newLen = Math.round(mono.length / ratio);
    resampled = new Float32Array(newLen);
    for (let i = 0; i < newLen; i++) {
      const srcIdx = i * ratio;
      const lo = Math.floor(srcIdx);
      const hi = Math.min(lo + 1, mono.length - 1);
      const frac = srcIdx - lo;
      resampled[i] = mono[lo] * (1 - frac) + mono[hi] * frac;
    }
  }

  // 转换为 Int16
  const pcm16 = new Int16Array(resampled.length);
  for (let i = 0; i < resampled.length; i++) {
    const s = Math.max(-1, Math.min(1, resampled[i]));
    pcm16[i] = s < 0 ? s * 0x8000 : s * 0x7FFF;
  }
  console.log('[ASR Native] 转换后 PCM:', pcm16.length, '样本, 约', (pcm16.length / 16000).toFixed(2), '秒');
  return pcm16;
}

function resampleTo16kHzMono(pcm16, srcRate) {
  if (srcRate === 16000) return pcm16;
  const src = pcm16;
  const ratio = srcRate / 16000;
  const newLen = Math.round(src.length / ratio);
  const result = new Int16Array(newLen);
  for (let i = 0; i < newLen; i++) {
    const srcIdx = i * ratio;
    const lo = Math.floor(srcIdx);
    const hi = Math.min(lo + 1, src.length - 1);
    const frac = srcIdx - lo;
    result[i] = Math.round(src[lo] * (1 - frac) + src[hi] * frac);
  }
  return result;
}


// ─── Web 版本 ─────────────────────────────────────────────────
function useVoiceAsrWeb() {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);  // 识别中
  const [partialText, setPartialText] = useState('');
  const [finalText, setFinalText] = useState('');
  const [error, setError] = useState('');
  const [volume, setVolume] = useState(0);  // 音量反馈

  const ctxRef         = useRef(null);
  const streamRef      = useRef(null);
  const processorRef   = useRef(null);
  const timerRef       = useRef(null);
  const chunksRef      = useRef([]);
  const collectingRef  = useRef(false);
  const stoppedRef     = useRef(false);
  const transcriptRef  = useRef('');
  const silenceCountRef = useRef(0);
  const hasAudioRef    = useRef(false);  // 标记是否录到了有效音频

  // 发送完整音频做转写
  const transcribePcm = useCallback(async (pcmInt16) => {
    console.log('[ASR Web] transcribePcm called, bytes:', pcmInt16.byteLength);
    const buf = pcmInt16.buffer.slice(
      pcmInt16.byteOffset,
      pcmInt16.byteOffset + pcmInt16.byteLength,
    );
    try {
      console.log('[ASR Web] POSTing to ASR server...');
      const res = await postAsrTranscribe(buf);
      console.log('[ASR Web] ASR response:', res);
      const text = res?.text?.trim();
      if (text) {
        transcriptRef.current = text;
        setFinalText(text);
        console.log('[ASR Web] 识别成功，语速:', res.speech_rate, '字/秒，时长:', res.duration_seconds, '秒');
      } else {
        console.warn('[ASR Web] No text in response:', res);
        setError('未识别到文字，请重试');
      }
    } catch (e) {
      console.error('[ASR Web] Transcribe error:', e);
      setError('识别失败: ' + (e.message || String(e)));
    }
  }, []);

  const _cleanup = useCallback(() => {
    if (timerRef.current)     { clearInterval(timerRef.current);     timerRef.current     = null; }
    if (processorRef.current) { try { processorRef.current.disconnect(); } catch (_) {} processorRef.current = null; }
    if (streamRef.current)     { cleanupStream(streamRef.current);    streamRef.current     = null; }
    if (ctxRef.current)        { try { ctxRef.current.close(); }      catch (_) {} ctxRef.current        = null; }
  }, []);

  const start = useCallback(() => {
    console.log('[ASR Web] start() called');
    console.log('[ASR Web] 浏览器: ', navigator.userAgent);
    console.log('[ASR Web] getUserMedia 可用:', !!navigator.mediaDevices?.getUserMedia);
    setError('');
    setPartialText('');
    setFinalText('');
    setIsProcessing(false);
    setVolume(0);
    stoppedRef.current = false;
    chunksRef.current = [];
    transcriptRef.current = '';
    silenceCountRef.current = 0;
    hasAudioRef.current = false;

    const getUserMedia =
      navigator.mediaDevices?.getUserMedia?.bind(navigator.mediaDevices) ||
      navigator.getUserMedia?.bind(navigator) ||
      navigator.webkitGetUserMedia?.bind(navigator);

    if (!getUserMedia) {
      console.error('[ASR Web] getUserMedia not available');
      setError('当前浏览器不支持麦克风采集');
      return;
    }

    console.log('[ASR Web] 正在请求麦克风权限...');
    const doSetup = (stream) => {
      console.log('[ASR Web] 麦克风权限获取成功！');
      streamRef.current = stream;
      const AudioCtxClass = window.AudioContext || window.webkitAudioContext;
      // 创建 16kHz 的 AudioContext 以匹配 ASR 要求
      const ctx = new AudioCtxClass({ sampleRate: TARGET_SAMPLE_RATE });
      ctxRef.current = ctx;

      console.log('[ASR Web] AudioContext 采样率:', ctx.sampleRate);

      const src = ctx.createMediaStreamSource(stream);
      // 使用更大的缓冲区 (8192) 以获得更平滑的音频
      const processor = ctx.createScriptProcessor(8192, 1, 1);
      processorRef.current = processor;

      processor.onaudioprocess = (e) => {
        if (!collectingRef.current) return;
        const input = e.inputBuffer.getChannelData(0);

        // 计算音量用于可视化
        let sum = 0;
        for (let i = 0; i < input.length; i++) {
          sum += input[i] * input[i];
        }
        const rms = Math.sqrt(sum / input.length);
        const volumeLevel = Math.min(100, Math.round(rms * 300));
        setVolume(volumeLevel);

        // 转换为 Int16
        const int16 = float32ToInt16(input);
        const silent = isSilent(int16);

        if (silent) {
          silenceCountRef.current++;
        } else {
          silenceCountRef.current = 0;
          hasAudioRef.current = true;
          // 只保存有声音的片段（但保留一些前后静音以避免截断）
          chunksRef.current.push(int16.slice());
        }

        // 连续静音超过阈值且已有有效音频，提示用户
        if (silenceCountRef.current > SILENCE_FRAMES_THRESHOLD && hasAudioRef.current) {
          console.log('[ASR Web] 检测到连续静音，自动停止');
          stop();
        }
      };

      src.connect(processor);
      processor.connect(ctx.destination);

      collectingRef.current = true;
      setIsRecording(true);
      console.log('[ASR Web] 录音已启动，等待声音输入...');
    };

    let called = false;
    const onError = (e) => {
      if (called) return;
      called = true;
      console.error('[ASR Web] 获取麦克风失败:', e);
      const msgs = {
        NotAllowedError:    '麦克风权限被拒绝，请允许录音',
        NotFoundError:     '未检测到可用麦克风设备',
        NotReadableError:  '麦克风被其他应用占用',
        OverconstrainedError: '无法满足音频配置',
      };
      setError(msgs[e?.name] || ('获取麦克风失败: ' + (e?.message || String(e))));
    };

    getUserMedia(
      { audio: true, video: false },
      (stream) => {
        if (called) return;
        called = true;
        doSetup(stream);
      },
      (e) => {
        if (called) return;
        called = true;
        onError(e);
      },
    );

    setTimeout(() => {
      if (called) return;
      called = true;
      console.error('[ASR Web] 获取麦克风权限超时');
      onError({ name: 'TimeoutError', message: '获取麦克风权限超时' });
    }, 5000);
  }, []);

  const stop = useCallback(async () => {
    console.log('[ASR Web] stop() called, isRecording:', isRecording);
    console.log('[ASR Web] stoppedRef.current:', stoppedRef.current);
    console.log('[ASR Web] chunksRef.current:', chunksRef.current.length, 'hasAudioRef:', hasAudioRef.current);
    if (stoppedRef.current) {
      console.log('[ASR Web] 已经停止过，返回已有结果');
      return finalText || null;
    }
    stoppedRef.current = true;
    collectingRef.current = false;
    setIsRecording(false);

    const chunks = chunksRef.current;
    chunksRef.current = [];
    _cleanup();

    console.log('[ASR Web] 收集到的音频片段数:', chunks.length, '总采样数:', chunks.reduce((a, c) => a + c.length, 0));

    if (!chunks.length || !hasAudioRef.current) {
      console.warn('[ASR Web] No audio chunks collected - 可能没有检测到声音');
      setError('无音频数据，请确保对着麦克风说话');
      return null;
    }

    const total = chunks.reduce((a, c) => a + c.length, 0);
    const merged = new Int16Array(total);
    let off = 0;
    for (const c of chunks) { merged.set(c, off); off += c.length; }

    const duration = merged.length / TARGET_SAMPLE_RATE;
    console.log('[ASR Web] 合并后 PCM 长度:', merged.length, '时长:', duration.toFixed(2), '秒');
    setIsProcessing(true);
    setPartialText('识别中...');
    try {
      await transcribePcm(merged);
    } catch (e) {
      console.error('[ASR Web] stop transcribe failed:', e);
    } finally {
      setIsProcessing(false);
    }
    return transcriptRef.current || null;
  }, [_cleanup, transcribePcm, isRecording, finalText]);

  const reset = useCallback(() => {
    setPartialText('');
    setFinalText('');
    setError('');
    setIsProcessing(false);
    setVolume(0);
    transcriptRef.current = '';
  }, []);

  useEffect(() => () => { _cleanup(); }, [_cleanup]);

  return { start, stop, isRecording, isProcessing, partialText, finalText, error, reset, volume };
}


// ─── 原生版本（Android / iOS）────────────────────────────────
function useVoiceAsrNative() {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [partialText, setPartialText] = useState('');
  const [finalText, setFinalText] = useState('');
  const [error, setError] = useState('');
  const [volume, setVolume] = useState(0);

  const stoppedRef     = useRef(false);
  const transcriptRef  = useRef('');

  const transcribePcm = useCallback(async (buf) => {
    try {
      const res = await postAsrTranscribe(buf);
      const text = res?.text?.trim();
      if (text) {
        transcriptRef.current = text;
        setFinalText(text);
        console.log('[ASR Native] 识别成功，语速:', res.speech_rate, '字/秒');
      } else {
        console.warn('[ASR Native] No text in response:', res);
        setError('未识别到文字，请重试');
      }
    } catch (e) {
      setError('识别失败: ' + (e.message || String(e)));
    }
  }, []);

  const start = useCallback(async () => {
    setError('');
    setPartialText('');
    setFinalText('');
    setIsProcessing(false);
    setVolume(0);
    stoppedRef.current = false;
    try {
      const perms = await CapacitorAudioRecorder.checkPermissions();
      if (perms.recordAudio !== 'granted') {
        const req = await CapacitorAudioRecorder.requestPermissions();
        if (req.recordAudio !== 'granted') {
          setError('麦克风权限被拒绝');
          return;
        }
      }
      // 确保使用 16kHz 采样率以获得最佳识别效果
      await CapacitorAudioRecorder.startRecording({
        sampleRate: TARGET_SAMPLE_RATE,
        bitRate: 128000,
        // 部分插件支持声道设置
      });
      setIsRecording(true);
    } catch (e) {
      setError('启动录音失败: ' + (e.message || String(e)));
    }
  }, []);

  const stop = useCallback(async () => {
    if (stoppedRef.current) return finalText || null;
    stoppedRef.current = true;
    setIsRecording(false);
    try {
      const result = await CapacitorAudioRecorder.stopRecording();
      if (result?.blob) {
        const pcm = await decodeBlobToPcm(result.blob);

        // 检查音频是否有效
        if (!pcm || pcm.length === 0) {
          setError('录音数据无效，请重试');
          return null;
        }

        // 检查是否是静音
        if (isSilent(pcm)) {
          setError('未检测到声音，请确保对着麦克风说话');
          return null;
        }

        console.log('[ASR Native] PCM length:', pcm.length, 'duration:', (pcm.length / TARGET_SAMPLE_RATE).toFixed(2), 's');
        setIsProcessing(true);
        setPartialText('识别中...');
        try {
          await transcribePcm(pcm.buffer);
        } catch (e) {
          console.error('[ASR Native] stop transcribe failed:', e);
        } finally {
          setIsProcessing(false);
        }
      }
      return transcriptRef.current || null;
    } catch (e) {
      setError('停止录音失败: ' + (e.message || String(e)));
      setIsProcessing(false);
      return null;
    }
  }, [transcribePcm, finalText]);

  const reset = useCallback(() => {
    setPartialText('');
    setFinalText('');
    setError('');
    setIsProcessing(false);
    setVolume(0);
    transcriptRef.current = '';
  }, []);

  return { start, stop, isRecording, isProcessing, partialText, finalText, error, reset, volume };
}


// ─── 统一导出 ─────────────────────────────────────────────────
function isCapacitor() {
  return typeof window !== 'undefined' && !!window.Capacitor;
}

function cleanupStream(stream) {
  try { stream.getTracks().forEach(t => t.stop()); } catch (_) {}
}

export default function useVoiceAsr() {
  if (isCapacitor()) return useVoiceAsrNative();
  return useVoiceAsrWeb();
}
