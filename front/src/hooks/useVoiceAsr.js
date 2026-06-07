/**
 * 录音 Hook：语音识别
 *
 * 三条路径：
 * 1. Capacitor Android / iOS → @capgo/capacitor-audio-recorder 录完 → FunASR 批量识别
 * 2. Web 浏览器             → Web Audio API 录音中分片 → 后端 ASR 准流式识别
 *
 * 对外接口完全一致：
 *   start()              开始录音
 *   stop()               停止并等待最终结果
 *   cancel()             取消
 *   partialText (state)  录音中的实时转写文本
 *   finalText (state)    最终识别结果
 *   error / isRecording / isProcessing / volume
 */
import { useState, useRef, useCallback, useEffect } from 'react';
import { Capacitor } from '@capacitor/core';
import { CapacitorAudioRecorder } from '@capgo/capacitor-audio-recorder';
import { postAsrChunk, postAsrTranscribe } from '../api/asr';

const TARGET_SAMPLE_RATE = 16000;
const RMS_THRESHOLD = 150;
const SILENCE_FRAMES_THRESHOLD = 10;
const STREAM_CHUNK_INTERVAL_MS = 2000;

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

function mergePcmChunks(chunks) {
  const total = chunks.reduce((a, c) => a + c.length, 0);
  const merged = new Int16Array(total);
  let off = 0;
  for (const c of chunks) {
    merged.set(c, off);
    off += c.length;
  }
  return merged;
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


// ─── 统一版本（兼容所有平台）────────────────────────────

export default function useVoiceAsr() {
  // 统一的状态
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [partialText, setPartialText] = useState('');
  const [finalText, setFinalText] = useState('');
  const [error, setError] = useState('');
  const [volume, setVolume] = useState(0);

  // Refs
  const stoppedRef = useRef(false);
  const transcriptRef = useRef('');
  const streamRef = useRef(null);
  const ctxRef = useRef(null);
  const processorRef = useRef(null);
  const collectingRef = useRef(false);
  const chunksRef = useRef([]);
  const streamBufferRef = useRef([]);
  const streamTimerRef = useRef(null);
  const streamSessionIdRef = useRef('');
  const streamSeqRef = useRef(0);
  const streamRequestRef = useRef(null);
  const silenceCountRef = useRef(0);
  const hasAudioRef = useRef(false);

  // 平台检测 - 必须明确是原生平台才使用原生录音
  const platform = (typeof Capacitor !== 'undefined') ? Capacitor.getPlatform() : 'web';
  // 必须是真正的 Android/iOS Capacitor 环境
  const isNativePlatform = platform === 'android' || platform === 'ios';
  const hasNativeRecorder = isNativePlatform && 
    typeof Capacitor !== 'undefined' && 
    !!Capacitor.Plugins?.CapacitorAudioRecorder;

  console.log('[useVoiceAsr] 平台检测:', { platform, isNativePlatform, hasNativeRecorder });

  // 转写 PCM 数据的函数
  const transcribePcm = useCallback(async (buf) => {
    try {
      const res = await postAsrTranscribe(buf);
      const text = res?.text?.trim();
      if (text) {
        transcriptRef.current = text;
        setFinalText(text);
        console.log('[ASR] 识别成功，语速:', res.speech_rate, '字/秒');
      } else {
        console.warn('[ASR] No text in response:', res);
        setError('未识别到文字，请重试');
      }
    } catch (e) {
      setError('识别失败: ' + (e.message || String(e)));
    }
  }, []);

  const clearStreamTimer = useCallback(() => {
    if (streamTimerRef.current) {
      clearInterval(streamTimerRef.current);
      streamTimerRef.current = null;
    }
  }, []);

  const flushWebStreamChunk = useCallback(async (isLast = false) => {
    if (streamRequestRef.current) {
      if (!isLast) return null;
      try {
        await streamRequestRef.current;
      } catch (_) {
        // 上一个分片失败时，仍尝试发送最终分片，让 stop() 有机会拿到结果。
      }
    }

    const chunks = streamBufferRef.current;
    if (!chunks.length && !isLast) return null;
    if (!chunks.length && isLast && !streamSessionIdRef.current) return null;

    streamBufferRef.current = [];
    const merged = mergePcmChunks(chunks);
    const seq = streamSeqRef.current++;

    const request = postAsrChunk(merged, {
      sessionId: streamSessionIdRef.current,
      seq,
      isLast,
    })
      .then((res) => {
        if (res?.audio_session_id) {
          streamSessionIdRef.current = res.audio_session_id;
        }

        const text = (res?.final_text || res?.partial_text || res?.text || '').trim();
        if (text) {
          transcriptRef.current = text;
          if (isLast) {
            setFinalText(text);
            setPartialText(text);
          } else {
            setPartialText(text);
          }
        }

        return res;
      })
      .catch((e) => {
        console.error('[ASR Web] stream chunk failed:', e);
        if (isLast) {
          setError('识别失败: ' + (e.message || String(e)));
        }
        throw e;
      })
      .finally(() => {
        if (streamRequestRef.current === request) {
          streamRequestRef.current = null;
        }
      });

    streamRequestRef.current = request;
    return request;
  }, []);

  // Web Audio API 录音开始
  const startWebRecording = useCallback(async () => {
    setError('');
    setPartialText('');
    setFinalText('');
    setIsProcessing(false);
    setVolume(0);
    stoppedRef.current = false;
    chunksRef.current = [];
    streamBufferRef.current = [];
    streamSessionIdRef.current = '';
    streamSeqRef.current = 0;
    streamRequestRef.current = null;
    silenceCountRef.current = 0;
    hasAudioRef.current = false;
    collectingRef.current = true;
    clearStreamTimer();

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
      streamRef.current = stream;
      const AudioCtxClass = window.AudioContext || window.webkitAudioContext;
      const ctx = new AudioCtxClass({ sampleRate: TARGET_SAMPLE_RATE });
      ctxRef.current = ctx;
      const src = ctx.createMediaStreamSource(stream);
      const processor = ctx.createScriptProcessor(8192, 1, 1);
      processorRef.current = processor;

      processor.onaudioprocess = (e) => {
        if (!collectingRef.current) return;
        const input = e.inputBuffer.getChannelData(0);

        let sum = 0;
        for (let i = 0; i < input.length; i++) {
          sum += input[i] * input[i];
        }
        const rms = Math.sqrt(sum / input.length);
        const volumeLevel = Math.min(100, Math.round(rms * 300));
        setVolume(volumeLevel);

        const int16 = float32ToInt16(input);
        const silent = isSilent(int16);

        if (silent) {
          silenceCountRef.current++;
        } else {
          silenceCountRef.current = 0;
          hasAudioRef.current = true;
          const chunk = int16.slice();
          chunksRef.current.push(chunk);
          streamBufferRef.current.push(chunk);
        }
      };

      src.connect(processor);
      processor.connect(ctx.destination);

      setIsRecording(true);
      streamTimerRef.current = setInterval(() => {
        flushWebStreamChunk(false).catch(() => {});
      }, STREAM_CHUNK_INTERVAL_MS);
      console.log('[ASR Web] 录音已启动');
    } catch (e) {
      setError('启动录音失败: ' + (e.message || String(e)));
    }
  }, [clearStreamTimer, flushWebStreamChunk]);

  // Native 录音开始（Capacitor）
  const startNativeRecording = useCallback(async () => {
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
      await CapacitorAudioRecorder.startRecording({
        sampleRate: TARGET_SAMPLE_RATE,
        bitRate: 128000,
      });
      setIsRecording(true);
    } catch (e) {
      setError('启动录音失败: ' + (e.message || String(e)));
    }
  }, []);

  // 统一开始函数
  const start = useCallback(async () => {
    if (hasNativeRecorder) {
      await startNativeRecording();
    } else {
      await startWebRecording();
    }
  }, [hasNativeRecorder, startNativeRecording, startWebRecording]);

  // 清理函数
  const _cleanup = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(t => t.stop());
      streamRef.current = null;
    }
    if (processorRef.current) {
      try { processorRef.current.disconnect(); } catch (_) {}
      processorRef.current = null;
    }
    if (ctxRef.current) {
      try { ctxRef.current.close(); } catch (_) {}
      ctxRef.current = null;
    }
  }, []);

  // Web 停止
  const stopWebRecording = useCallback(async () => {
    if (stoppedRef.current) return transcriptRef.current || null;
    stoppedRef.current = true;
    collectingRef.current = false;
    clearStreamTimer();
    setIsRecording(false);

    const chunks = chunksRef.current;
    chunksRef.current = [];
    _cleanup();

    console.log('[ASR Web] 收集到的音频片段数:', chunks.length);

    if (!chunks.length || !hasAudioRef.current) {
      console.warn('[ASR Web] No audio chunks collected');
      setError('无音频数据，请确保对着麦克风说话');
      return null;
    }

    const total = chunks.reduce((a, c) => a + c.length, 0);
    const merged = new Int16Array(total);
    let off = 0;
    for (const c of chunks) { merged.set(c, off); off += c.length; }

    setIsProcessing(true);
    if (!transcriptRef.current) setPartialText('识别中...');
    try {
      await flushWebStreamChunk(true);
      if (!transcriptRef.current) {
        await transcribePcm(merged);
      } else {
        setFinalText(transcriptRef.current);
      }
    } catch (e) {
      console.error('[ASR Web] stop transcribe failed:', e);
    } finally {
      setIsProcessing(false);
    }
    return transcriptRef.current || null;
  }, [_cleanup, clearStreamTimer, flushWebStreamChunk, transcribePcm]);

  // Native 停止
  const stopNativeRecording = useCallback(async () => {
    if (stoppedRef.current) return transcriptRef.current || null;
    stoppedRef.current = true;
    setIsRecording(false);

    try {
      const result = await CapacitorAudioRecorder.stopRecording();
      if (result?.blob) {
        const pcm = await decodeBlobToPcm(result.blob);

        if (!pcm || pcm.length === 0) {
          setError('录音数据无效，请重试');
          return null;
        }

        if (isSilent(pcm)) {
          setError('未检测到声音，请确保对着麦克风说话');
          return null;
        }

        console.log('[ASR Native] PCM length:', pcm.length);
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
  }, [transcribePcm]);

  // 统一停止函数
  const stop = useCallback(async () => {
    if (hasNativeRecorder) {
      return stopNativeRecording();
    } else {
      return stopWebRecording();
    }
  }, [hasNativeRecorder, stopNativeRecording, stopWebRecording]);

  const cancel = useCallback(async () => {
    stoppedRef.current = true;
    collectingRef.current = false;
    clearStreamTimer();
    setIsRecording(false);
    setIsProcessing(false);
    setPartialText('');
    _cleanup();
    if (hasNativeRecorder) {
      try { await CapacitorAudioRecorder.stopRecording(); } catch (_) {}
    }
  }, [_cleanup, clearStreamTimer, hasNativeRecorder]);

  const reset = useCallback(() => {
    setPartialText('');
    setFinalText('');
    setError('');
    setIsProcessing(false);
    setVolume(0);
    transcriptRef.current = '';
    streamSessionIdRef.current = '';
    streamSeqRef.current = 0;
    streamBufferRef.current = [];
  }, []);

  useEffect(() => () => {
    clearStreamTimer();
    _cleanup();
  }, [_cleanup, clearStreamTimer]);

  return { start, stop, cancel, isRecording, isProcessing, partialText, finalText, error, reset, volume };
}
