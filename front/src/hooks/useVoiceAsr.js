/**
 * 录音 + 分片送 ASR，实时拿 partial_text / final_text
 * PCM 16k mono s16le，约 800ms 一片
 */
import { useState, useRef, useCallback, useEffect } from 'react';
import { postAsrChunk } from '../api/asr';

const TARGET_SAMPLE_RATE = 16000;
const CHUNK_MS = 800;
const CHUNK_SAMPLES = Math.floor((TARGET_SAMPLE_RATE * CHUNK_MS) / 1000);

function floatTo16(float32Array) {
  const len = float32Array.length;
  const buf = new ArrayBuffer(len * 2);
  const view = new DataView(buf);
  for (let i = 0; i < len; i++) {
    const s = Math.max(-1, Math.min(1, float32Array[i]));
    view.setInt16(i * 2, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return buf;
}

function resampleTo16k(float32Array, fromSampleRate) {
  if (fromSampleRate === TARGET_SAMPLE_RATE) return floatTo16(float32Array);
  const ratio = fromSampleRate / TARGET_SAMPLE_RATE;
  const outLen = Math.floor(float32Array.length / ratio);
  const out = new Float32Array(outLen);
  for (let i = 0; i < outLen; i++) {
    const srcIdx = i * ratio;
    const j = Math.floor(srcIdx);
    const t = srcIdx - j;
    const next = j + 1 < float32Array.length ? float32Array[j + 1] : float32Array[j];
    out[i] = float32Array[j] * (1 - t) + next * t;
  }
  return floatTo16(out);
}

function generateId() {
  return 'asr-' + Date.now() + '-' + Math.random().toString(36).slice(2, 9);
}

export function useVoiceAsr() {
  const [isRecording, setIsRecording] = useState(false);
  const [partialText, setPartialText] = useState('');
  const [finalText, setFinalText] = useState('');
  const [error, setError] = useState('');

  const streamRef = useRef(null);
  const contextRef = useRef(null);
  const processorRef = useRef(null);
  const sessionIdRef = useRef(null);
  const seqRef = useRef(0);
  const chunksRef = useRef([]);
  const timerRef = useRef(null);
  const stoppedRef = useRef(false);

  const sendOneChunk = useCallback(async (pcmInt16, isLast) => {
    const sessionId = sessionIdRef.current;
    if (!sessionId) return null;
    const seq = seqRef.current++;
    const buf = pcmInt16.buffer.slice(pcmInt16.byteOffset, pcmInt16.byteOffset + pcmInt16.byteLength);
    try {
      const res = await postAsrChunk(sessionId, seq, isLast, buf);
      if (res.partial_text != null) setPartialText((p) => res.partial_text ?? p);
      if (res.final_text != null) {
        setFinalText(res.final_text || '');
        if (isLast) setPartialText('');
      }
      return res;
    } catch (e) {
      setError(e.message || 'ASR 请求失败');
      return null;
    }
  }, []);

  const start = useCallback(async () => {
    setError('');
    setPartialText('');
    setFinalText('');
    stoppedRef.current = false;
    sessionIdRef.current = generateId();
    seqRef.current = 0;
    chunksRef.current = [];

    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
    } catch (e) {
      setError('无法获取麦克风权限');
      return;
    }

    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    contextRef.current = ctx;
    const src = ctx.createMediaStreamSource(stream);
    const processor = ctx.createScriptProcessor(4096, 1, 1);
    processorRef.current = processor;

    processor.onaudioprocess = (e) => {
      if (stoppedRef.current) return;
      const input = e.inputBuffer.getChannelData(0);
      const pcm = resampleTo16k(input, ctx.sampleRate);
      const view = new Int16Array(pcm);
      chunksRef.current.push(view.slice());
    };

    src.connect(processor);
    processor.connect(ctx.destination);
    setIsRecording(true);

    const samplesPerTick = Math.floor((TARGET_SAMPLE_RATE * CHUNK_MS) / 1000);
    timerRef.current = setInterval(async () => {
      if (stoppedRef.current) return;
      const chunks = chunksRef.current;
      if (chunks.length === 0) return;
      let acc = 0;
      const toSend = [];
      while (chunks.length > 0 && acc < samplesPerTick) {
        const c = chunks.shift();
        toSend.push(c);
        acc += c.length;
      }
      if (acc === 0) return;
      const merged = new Int16Array(acc);
      let offset = 0;
      for (const c of toSend) {
        merged.set(c, offset);
        offset += c.length;
      }
      await sendOneChunk(merged, false);
    }, CHUNK_MS);
  }, [sendOneChunk]);

  const stop = useCallback(async () => {
    if (stoppedRef.current) return null;
    stoppedRef.current = true;
    setIsRecording(false);

    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    const stream = streamRef.current;
    const processor = processorRef.current;
    const ctx = contextRef.current;
    if (processor) processor.disconnect();
    if (stream) stream.getTracks().forEach((t) => t.stop());
    if (ctx) ctx.close();
    streamRef.current = null;
    processorRef.current = null;
    contextRef.current = null;

    const chunks = chunksRef.current;
    let lastRes = null;
    if (chunks.length > 0) {
      let total = 0;
      for (const c of chunks) total += c.length;
      const merged = new Int16Array(total);
      let offset = 0;
      for (const c of chunks) {
        merged.set(c, offset);
        offset += c.length;
      }
      lastRes = await sendOneChunk(merged, true);
    } else {
      lastRes = await sendOneChunk(new Int16Array(0), true);
    }
    chunksRef.current = [];
    return lastRes?.final_text ?? null;
  }, [sendOneChunk]);

  useEffect(() => () => {
    if (timerRef.current) clearInterval(timerRef.current);
  }, []);

  const reset = useCallback(() => {
    setPartialText('');
    setFinalText('');
    setError('');
  }, []);

  return { start, stop, isRecording, partialText, finalText, error, reset };
}
