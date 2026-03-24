/**
 * 录音 Hook：录音 → 停止 → 一次性完整转写
 * - Web：使用 Web Audio API，录完一段后一次性发送到 ASR
 * - Android/iOS：使用 @capgo/capacitor-audio-recorder 原生插件
 */
import { useState, useRef, useCallback, useEffect } from 'react';
import { CapacitorAudioRecorder } from '@capgo/capacitor-audio-recorder';
import { postAsrTranscribe } from '../api/asr';

const TARGET_SAMPLE_RATE = 16000;
const CHUNK_MS = 100;
const RMS_THRESHOLD = 200;

function isSilent(pcm) {
  let sum = 0;
  for (let i = 0; i < pcm.length; i++) sum += Math.abs(pcm[i] > 0 ? pcm[i] : pcm[i] + 1);
  return (sum / pcm.length) < RMS_THRESHOLD;
}

function resampleTo16k(input, fromRate) {
  if (fromRate === TARGET_SAMPLE_RATE) return input;
  const ratio = fromRate / TARGET_SAMPLE_RATE;
  const outputLen = Math.round(input.length / ratio);
  const output = new Float32Array(outputLen);
  for (let i = 0; i < outputLen; i++) {
    const srcIdx = i * ratio;
    const lo = Math.floor(srcIdx);
    output[i] = input[lo] + (input[lo + 1] - input[lo]) * (srcIdx - lo);
  }
  return output;
}

function generateId() {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
}

async function decodeBlobToPcm(blob) {
  const buf = await blob.arrayBuffer();
  const data = new Uint8Array(buf);

  // 尝试按 WAV 格式解析（CapacitorAudioRecorder 通常返回 WAV）
  try {
    if (data[0] === 0x52 && data[1] === 0x49 && data[2] === 0x46 && data[3] === 0x46) {
      // "RIFF" — WAV 文件
      // 找 data chunk 偏移
      let offset = 12;
      while (offset < data.length - 8) {
        const chunkId = String.fromCharCode(data[offset], data[offset + 1], data[offset + 2], data[offset + 3]);
        const chunkSize = data[offset + 4] | (data[offset + 5] << 8) | (data[offset + 6] << 16) | (data[offset + 7] << 24);
        if (chunkId === 'data') {
          const audioBytes = offset + 8 + chunkSize <= data.length
            ? data.slice(offset + 8, offset + 8 + chunkSize)
            : data.slice(offset + 8); // 截断到实际大小
          const pcm = new Int16Array(Math.floor(audioBytes.length / 2));
          const view = new DataView(audioBytes.buffer, audioBytes.byteOffset);
          for (let i = 0; i < pcm.length; i++) {
            pcm[i] = view.getInt16(i * 2, true);
          }
          return pcm;
        }
        offset += 8 + chunkSize + (chunkSize % 2); // chunk 对齐填充
      }
    }
  } catch (_) {}

  // 兜底：当作 raw pcm_s16le
  const dv = new DataView(buf);
  const pcm = new Int16Array(Math.floor(dv.byteLength / 2));
  for (let i = 0; i < pcm.length; i++) pcm[i] = dv.getInt16(i * 2, true);
  return pcm;
}


// ─── Web 版本 ─────────────────────────────────────────────────
function useVoiceAsrWeb() {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);  // 识别中
  const [partialText, setPartialText] = useState('');
  const [finalText, setFinalText] = useState('');
  const [error, setError] = useState('');

  const ctxRef         = useRef(null);
  const streamRef      = useRef(null);
  const processorRef   = useRef(null);
  const timerRef       = useRef(null);
  const chunksRef      = useRef([]);
  const collectingRef  = useRef(false);
  const stoppedRef     = useRef(false);
  const transcriptRef  = useRef('');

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
    setError('');
    setPartialText('');
    setFinalText('');
    setIsProcessing(false);
    stoppedRef.current = false;
    chunksRef.current = [];
    transcriptRef.current = '';

    const getUserMedia =
      navigator.mediaDevices?.getUserMedia?.bind(navigator.mediaDevices) ||
      navigator.getUserMedia?.bind(navigator) ||
      navigator.webkitGetUserMedia?.bind(navigator);

    if (!getUserMedia) {
      console.error('[ASR Web] getUserMedia not available');
      setError('当前浏览器不支持麦克风采集');
      return;
    }

    const doSetup = (stream) => {
      streamRef.current = stream;
      const AudioCtxClass = window.AudioContext || window.webkitAudioContext;
      const ctx = new AudioCtxClass({ sampleRate: TARGET_SAMPLE_RATE });
      ctxRef.current = ctx;

      const src = ctx.createMediaStreamSource(stream);
      const processor = ctx.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;

      processor.onaudioprocess = (e) => {
        if (!collectingRef.current) return;
        const input = e.inputBuffer.getChannelData(0);
        const pcm = resampleTo16k(input, ctx.sampleRate);
        if (isSilent(pcm)) return;
        chunksRef.current.push(new Int16Array(pcm).slice());
      };

      src.connect(processor);
      processor.connect(ctx.destination);

      collectingRef.current = true;
      setIsRecording(true);
    };

    let called = false;
    const onError = (e) => {
      if (called) return;
      called = true;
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
      onError({ name: 'TimeoutError', message: '获取麦克风权限超时' });
    }, 5000);
  }, []);

  const stop = useCallback(async () => {
    console.log('[ASR Web] stop() called, isRecording:', isRecording);
    if (stoppedRef.current) return finalText || null;
    stoppedRef.current = true;
    collectingRef.current = false;
    setIsRecording(false);

    const chunks = chunksRef.current;
    chunksRef.current = [];
    _cleanup();

    console.log('[ASR Web] chunks collected:', chunks.length, 'total samples:', chunks.reduce((a, c) => a + c.length, 0));

    if (!chunks.length) {
      console.warn('[ASR Web] No audio chunks collected');
      setError('无音频数据');
      return null;
    }

    const total = chunks.reduce((a, c) => a + c.length, 0);
    const merged = new Int16Array(total);
    let off = 0;
    for (const c of chunks) { merged.set(c, off); off += c.length; }

    console.log('[ASR Web] merged PCM length:', merged.length);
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
    transcriptRef.current = '';
  }, []);

  useEffect(() => () => { _cleanup(); }, [_cleanup]);

  return { start, stop, isRecording, isProcessing, partialText, finalText, error, reset };
}


// ─── 原生版本（Android / iOS）────────────────────────────────
function useVoiceAsrNative() {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [partialText, setPartialText] = useState('');
  const [finalText, setFinalText] = useState('');
  const [error, setError] = useState('');

  const stoppedRef     = useRef(false);
  const transcriptRef  = useRef('');

  const transcribePcm = useCallback(async (buf) => {
    try {
      const res = await postAsrTranscribe(buf);
      const text = res?.text?.trim();
      if (text) {
        transcriptRef.current = text;
        setFinalText(text);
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
      await CapacitorAudioRecorder.startRecording({ sampleRate: TARGET_SAMPLE_RATE, bitRate: 128000 });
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
    transcriptRef.current = '';
  }, []);

  return { start, stop, isRecording, isProcessing, partialText, finalText, error, reset };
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
