import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { createSession, finishSession, getEvaluation, nextQuestion } from '../api/interview';
import { generateTTS, speakWithBrowserTTS, cancelSpeechSynthesis } from '../api/tts';
import { isNativeTtsAvailable, speakWithNativeTts, stopNativeTts } from '../plugins/NativeTts';
import { PageHeader } from '../components/PageHeader';
import useVoiceAsr from '../hooks/useVoiceAsr';
import { ROUTES } from '../config';
import { getResumeByJobId } from '../utils/resumeStorage';
import imgGentle from '../assets/gentle.png';
import imgNormal from '../assets/normal.png';
import imgStress from '../assets/stress.png';
import styles from './Interview.module.css';

const MAX_QUESTIONS = 11;
const PLACEHOLDER_JD = '后端开发工程师，要求 Python 和分布式系统经验';
const PLACEHOLDER_RESUME = '';
const READ_ANSWER_DELAY_MS = 5000;
const LONG_PRESS_MS = 280;

const PRESSURE_IMG = {
  gentle: imgGentle,
  normal: imgNormal,
  stress: imgStress,
};

// 加载时轮播的消息
const LOADING_TIPS = [
  '正在分析您的简历内容',
  '正在匹配岗位要求',
  '正在生成个性化面试问题',
  '正在准备 AI 面试官',
  '稍等片刻，马上开始',
];

// 提交后分析中的轮播提示语
const ANALYZING_TIPS = [
  '正在识别您的回答',
  '正在评估回答要点',
  '正在匹配您的经历',
  '正在生成下一道题',
  '正在准备个性化追问',
  '正在分析您的表达逻辑',
  '稍等片刻，马上继续',
  'AI 正在认真思考中',
  '正在为您量身定制下一题',
  '马上就好，请稍候',
];

/**
 * 题型标签映射（与后端 InterviewPhase.value 对齐）
 * is_follow_up=true → "追问"，否则按 phase 显示
 */
const PHASE_LABELS = {
  self_intro:          '自我介绍',
  technical_rag:        '技术型',
  technical_project:    '项目型',
  behavioral_rag:       '非技术型',
  behavioral_story:     '情景型',
  completed:            '面试结束',
};

function getQuestionTypeLabel(phase, isFollowUp) {
  if (isFollowUp) return '追问';
  return PHASE_LABELS[phase] || phase || '面试环节';
}

function formatTime(totalSeconds) {
  const m = Math.floor(totalSeconds / 60);
  const s = totalSeconds % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

/** 四态麦克风按钮：idle → recording → submitting → done（点击驱动） */
function MicButton({ state, disabled, onClick }) {
  const isDone = state === 'done';
  return (
    <button
      type="button"
      className={`${styles.micBtn} ${state === 'recording' ? styles.micBtnRecording : ''} ${isDone ? styles.micBtnDone : ''}`}
      disabled={disabled || isDone}
      onClick={onClick}
      aria-label={
        state === 'idle' ? '开始作答' :
        state === 'recording' ? '结束录音' :
        state === 'submitting' ? '提交中' : '已提交'
      }
    >
      {/* 单次扩散环（点击瞬间触发一次） */}
      <span className={`${styles.micPulseRing} ${state === 'recording' ? styles.micPulseRingActive : ''}`} aria-hidden />

      {/* 呼吸环（录音中持续） */}
      <span className={`${styles.micBreathRing} ${state === 'recording' ? styles.micBreathRingActive : ''}`} aria-hidden />

      {/* 主图标容器 */}
      <span className={styles.micIconWrap}>
        {/* 麦克风（idle / recording） */}
        <svg
          className={`${styles.micSvgIcon} ${state === 'submitting' ? styles.micSvgIconOut : ''} ${isDone ? styles.micSvgIconHidden : ''}`}
          width="26"
          height="26"
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden
        >
          <rect x="7" y="5" width="10" height="10" rx="2.5" stroke="currentColor" strokeWidth="1.75" />
          <path d="M12 15v3.5M8.5 19.5h7" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" />
        </svg>

        {/* 声波柱（录音中） */}
        <span className={`${styles.micWaveBars} ${state === 'recording' ? styles.micWaveBarsActive : ''}`} aria-hidden>
          {[0, 1, 2, 3, 4].map((i) => (
            <span key={i} className={styles.micWaveBar} style={{ animationDelay: `${i * 0.08}s` }} />
          ))}
        </span>

        {/* 对勾（submitting draw-on → done 常驻） */}
        <svg
          className={`${styles.micCheckSvg} ${isDone ? styles.micCheckSvgDone : ''} ${state === 'submitting' ? styles.micCheckSvgAnim : ''}`}
          width="26"
          height="26"
          viewBox="0 0 52 64"
          fill="none"
          aria-hidden
        >
          <path
            className={styles.micCheckPath}
            d="M12 32 L22 42 L40 22"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            fill="none"
            strokeDasharray="42"
            strokeDashoffset="42"
          />
        </svg>
      </span>
    </button>
  );
}

export function Interview({ debugLoading = false }) {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const fromUrl = searchParams.get('debug') === 'loading';
  const isDebug = debugLoading || fromUrl;
  const videoRef = useRef(null);
  const audioRef = useRef(null);
  const playIdRef = useRef(0);
  const sessionStartedRef = useRef(false);
  const longPressTimerRef = useRef(null);
  /** 报告生成动画帧 ref */
  const reportAnimRef = useRef(null);

  // Debug 模式：直接进入报告加载页，无需 sessionId
  const [step, setStep] = useState(isDebug ? 'ended' : 'creating');
  const [sessionId, setSessionId] = useState(null);
  const [questionIndex, setQuestionIndex] = useState(1);
  /** 当前问题文本（用于练习模式评估显示） */
  const [currentQuestion, setCurrentQuestion] = useState('');
  /** 报告生成加载页：进度 0-100（整数），小数漂移值，活跃步骤索引 */
  const [reportProgress, setReportProgress] = useState(0);
  const [reportFloat, setReportFloat] = useState(0); // 88%以上小数漂移
  const [reportStep, setReportStep] = useState(-1); // -1=未开始，0-3=步骤索引
  const [typeHistory, setTypeHistory] = useState([]);
  const [endMessage, setEndMessage] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [autoSpeak] = useState(true);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [ttsError, setTtsError] = useState('');
  const [cameraError, setCameraError] = useState('');
  const [recSeconds, setRecSeconds] = useState(0);
  const [loadingTip, setLoadingTip] = useState(LOADING_TIPS[0]);
  /** micBtn 四态：idle | recording | submitting | done */
  const [micState, setMicState] = useState('idle');
  /** idle | recording | asr | review | submit */
  const [answerFlow, setAnswerFlow] = useState('idle');
  const [displayedAnswer, setDisplayedAnswer] = useState('');
  /** 分析中轮播提示语下标 */
  const [analyzingTipIdx, setAnalyzingTipIdx] = useState(0);
  /** 练习模式：当前评估结果 */
  const [currentEvaluation, setCurrentEvaluation] = useState(null);
  /** 练习模式：历史答题记录 */
  const [evaluatedRecords, setEvaluatedRecords] = useState([]);
  /** 练习模式：历史记录是否展开 */
  const [historyExpanded, setHistoryExpanded] = useState(false);
  /** 练习模式：下一题文本（用户点击"下一题"后才播报） */
  const [pendingNextQuestion, setPendingNextQuestion] = useState('');

  /** 面试官状态行（done 态时等待下一题开始说话才切 idle） */
  const analyzingTip = ANALYZING_TIPS[analyzingTipIdx];

  const interviewType = sessionStorage.getItem('interview_type') || 'voice';
  const isVideo = interviewType === 'video';
  const isPracticeMode = sessionStorage.getItem('interview_mode') === 'practice';
  const pressureMode = sessionStorage.getItem('pressure_mode') || 'normal';
  const interviewerImg = PRESSURE_IMG[pressureMode] || PRESSURE_IMG.normal;

  const {
    start: startVoice,
    stop: stopVoice,
    isRecording,
    isProcessing,
    partialText,
    finalText,
    error: asrError,
    reset: resetVoice,
  } = useVoiceAsr();

  const currentTypeLabel =
    typeHistory.length > 0 ? typeHistory[typeHistory.length - 1].label : '准备中';
  const liveTranscript = (finalText || partialText || '').trim();

  const stopSpeaking = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    cancelSpeechSynthesis();
    stopNativeTts();
  }, []);

  const speakQuestion = useCallback(
    async (text) => {
      if (!text) return;
      setTtsError('');

      const playId = ++playIdRef.current;
      stopSpeaking();

      const onStart = () => {
        if (playId !== playIdRef.current) {
          cancelSpeechSynthesis();
          return;
        }
        setIsSpeaking(true);
      };
      const onEnd = () => {
        if (playId !== playIdRef.current) return;
        setIsSpeaking(false);
      };
      const onError = () => {
        if (playId !== playIdRef.current) return;
        setIsSpeaking(false);
        setTtsError('语音播报失败，请重试');
      };

      try {
        const pm = sessionStorage.getItem('pressure_mode') || 'normal';

        // 优先使用后端阿里云TTS
        try {
          const { audio_url, is_fallback } = await generateTTS(text, pm);
          if (playId !== playIdRef.current) return;

          if (is_fallback || audio_url === '__BROWSER_TTS__') {
            speakWithBrowserTTS(text, { onStart, onEnd, onError }, pm);
            return;
          }

          const audio = new Audio(audio_url);
          audioRef.current = audio;
          audio.onplay = onStart;
          audio.onended = onEnd;
          audio.onerror = onError;
          try {
            await audio.play();
          } catch (err) {
            if (err.name === 'NotAllowedError') {
              console.warn('[Interview] 后端TTS自动播放被拦截，降级到浏览器TTS');
              // 降级到浏览器 TTS
              speakWithBrowserTTS(text, { onStart, onEnd, onError }, pm);
            } else {
              throw err;
            }
          }
          return;
        } catch (ttsErr) {
          console.warn('[Interview] 后端 TTS 失败，降级到原生 TTS:', ttsErr);
        }

        // 原生 TTS 作为第二降级
        if (isNativeTtsAvailable()) {
          try {
            await speakWithNativeTts(text, { onStart, onEnd, onError }, pm);
            return;
          } catch (err) {
            console.warn('[Interview] 原生 TTS 也失败，降级到浏览器 TTS:', err);
          }
        }

        // 最后降级到浏览器内置 TTS
        speakWithBrowserTTS(text, { onStart, onEnd, onError }, pm);
      } catch (err) {
        if (playId !== playIdRef.current) return;
        setIsSpeaking(false);
        console.error('[Interview] TTS error:', err);
        setTtsError('语音播报失败，请重试');
      }
    },
    [stopSpeaking],
  );

  /** 启动报告生成进度动画（requestAnimationFrame 驱动，时间基准） */
  const startReportAnimRef = useRef(null);
  startReportAnimRef.current = () => {
    // 用时间驱动，不用累加误差
    const startTs = performance.now();

    let floatDir = 1;
    let floatVal = 0;

    const tick = (ts) => {
      const elapsed = (ts - startTs) / 1000; // 秒
      let pct = 0;
      let float = 0;

      if (elapsed <= 3) {
        // 0→40%，easeOut
        const t = elapsed / 3;
        pct = 40 * (1 - (1 - t) ** 3);
      } else if (elapsed <= 10) {
        // 40→80%，匀速
        pct = 40 + (elapsed - 3) * (40 / 7);
      } else {
        // 80→88%，easeIn，越来越慢
        const t = Math.min(1, (elapsed - 10) / 5);
        pct = 80 + 8 * (t ** 2);
        // 小数漂移：88.0↔88.9，让进度条看起来活着
        floatVal += 0.012;
        if (floatVal >= 0.9) floatDir = -1;
        if (floatVal <= 0) floatDir = 1;
        floatVal += floatDir * 0.012;
        floatVal = Math.max(0, Math.min(0.9, floatVal));
        float = floatVal;
      }

      pct = Math.min(pct, 88);
      const displayPct = Math.round(pct * 10) / 10;

      setReportProgress(displayPct);
      setReportFloat(float);

      // 触发步骤亮起（由时间触发）
      const elapsedMs = elapsed * 1000;
      if (elapsedMs >= 0)    setReportStep(0);
      if (elapsedMs >= 1500) setReportStep(1);
      if (elapsedMs >= 4000) setReportStep(2);
      if (elapsedMs >= 7000) setReportStep(3);

      reportAnimRef.current = requestAnimationFrame(tick);
    };

    reportAnimRef.current = requestAnimationFrame(tick);
  };

  /** step === 'ended' 时启动生成报告；动画只承担等待反馈，完成后立即跳转 */
  useEffect(() => {
    if (step !== 'ended' || !sessionId) return;
    let cancelled = false;
    setReportProgress(0);
    setReportFloat(0);
    setReportStep(-1);
    startReportAnimRef.current();

    getEvaluation(sessionId)
      .catch((err) => {
        console.error('[Interview] report prebuild failed:', err);
      })
      .finally(() => {
        if (cancelled) return;
        if (reportAnimRef.current) cancelAnimationFrame(reportAnimRef.current);
        setReportProgress(100);
      });

    return () => {
      cancelled = true;
      if (reportAnimRef.current) cancelAnimationFrame(reportAnimRef.current);
    };
  }, [step, sessionId]);

  /** 进度到 100 时跳转 */
  useEffect(() => {
    if (reportProgress >= 100 && step === 'ended') {
      if (reportAnimRef.current) cancelAnimationFrame(reportAnimRef.current);
      navigate(ROUTES.REPORT.replace(':sessionId', sessionId));
    }
  }, [reportProgress, step, sessionId, navigate]);

  useEffect(() => {
    if (step !== 'creating') return;
    let idx = 0;
    const interval = setInterval(() => {
      idx = (idx + 1) % LOADING_TIPS.length;
      setLoadingTip(LOADING_TIPS[idx]);
    }, 2000);
    return () => clearInterval(interval);
  }, [step]);

  useEffect(() => {
    if (!isVideo || step !== 'question') return;
    let stream;
    setCameraError('');
    (async () => {
      if (!navigator.mediaDevices?.getUserMedia) {
        setCameraError('当前环境不支持摄像头');
        return;
      }
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 720 } },
          audio: false,
        });
        const el = videoRef.current;
        if (el) {
          el.srcObject = stream;
          el.playsInline = true;
          await el.play().catch(() => {});
        }
      } catch (e) {
        setCameraError(e?.message || '无法打开摄像头，请检查权限');
      }
    })();
    return () => {
      stream?.getTracks().forEach((t) => t.stop());
      const el = videoRef.current;
      if (el) el.srcObject = null;
    };
  }, [isVideo, step]);

  useEffect(() => {
    if (!isRecording) {
      setRecSeconds(0);
      return;
    }
    const id = setInterval(() => setRecSeconds((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, [isRecording]);

  const selectedJob = (() => {
    try {
      const raw = sessionStorage.getItem('selected_job');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  })();

  const jdText = selectedJob
    ? `${selectedJob.name}${selectedJob.description ? '：' + selectedJob.description : ''}`
    : PLACEHOLDER_JD;

  const resumeData = selectedJob ? getResumeByJobId(selectedJob.id) : null;

  const sessionParams = {
    jd: jdText,
    resume: resumeData || PLACEHOLDER_RESUME,
    pressure_mode: pressureMode,
  };

  useEffect(() => {
    if (selectedJob?.id) {
      sessionStorage.setItem('interview_job_id', selectedJob.id);
    }

    if (sessionStartedRef.current) return;
    sessionStartedRef.current = true;

    createSession(sessionParams)
      .then((res) => {
        setSessionId(res.session_id);
        const firstQuestion = res.first_question || '没接收到问题';
        setCurrentQuestion(firstQuestion);
        setTypeHistory([{ index: 1, phase: res.phase || 'self_intro', label: getQuestionTypeLabel(res.phase || 'self_intro', false) }]);
        sessionStorage.setItem('interview_phase_labels', JSON.stringify([getQuestionTypeLabel(res.phase || 'self_intro', false)]));
        speakQuestion(firstQuestion);
        setStep('question');
        setAnswerFlow('idle');
        setDisplayedAnswer('');
        resetVoice();
      })
      .catch((err) => {
        setError(err.message || '创建会话失败，请确认后端已启动');
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- 仅进入页时创建一次会话
  }, []);

  useEffect(() => () => stopSpeaking(), [stopSpeaking]);

  /** 练习模式：点击"下一题"按钮 */
  const handleNextQuestion = useCallback(() => {
    if (!pendingNextQuestion || isSpeaking) return;
    const nextIdx = questionIndex + 1;
    setCurrentQuestion(pendingNextQuestion);
    setCurrentEvaluation(null);  // 清空当前评估，准备下一题
    setPendingNextQuestion('');

    // 更新进度（和全真模式保持一致）
    const phase = '';
    const label = getQuestionTypeLabel(phase, false);
    setQuestionIndex(nextIdx);
    setTypeHistory((h) => {
      const updated = [...h, { index: nextIdx, phase, label }];
      sessionStorage.setItem('interview_phase_labels', JSON.stringify(updated.map((t) => t.label)));
      return updated;
    });

    speakQuestion(pendingNextQuestion);
  }, [pendingNextQuestion, isSpeaking, speakQuestion, questionIndex]);

  const submitGuardRef = useRef(false);

  const handleFinishPractice = useCallback(async () => {
    if (!sessionId || submitting || isRecording || isProcessing) return;
    stopSpeaking();
    setSubmitting(true);
    setError('');
    try {
      const res = await finishSession(sessionId);
      setEndMessage(res.end_message || '练习已结束');
      setStep('ended');
    } catch (err) {
      setError(err.message || '提前结束失败');
    } finally {
      setSubmitting(false);
    }
  }, [sessionId, submitting, isRecording, isProcessing, stopSpeaking]);

  const submitAnswerAndNext = useCallback(async (recognizedText = '') => {
    if (!sessionId || submitGuardRef.current) return;
    submitGuardRef.current = true;
    const answerText = recognizedText || displayedAnswer.trim() || '（未识别到有效语音）';

    setAnswerFlow('submit');
    setSubmitting(true);
    setError('');

    resetVoice();

    try {                                                                                                                                                                       
      const res = await nextQuestion({ session_id: sessionId, user_answer: answerText });
      
      // 保存当前问题和序号（用于评估和历史记录，在更新前捕获）
      const currentQ = currentQuestion || '';
      const currentIdx = questionIndex;
      
      // 练习模式：解析评估结果并更新状态
      if (isPracticeMode && res.evaluation) {
        const evalWithContext = {
          ...res.evaluation,
          question: currentQ,
          answer: answerText,
          questionIndex: currentIdx,
        };
        setCurrentEvaluation(evalWithContext);
        setEvaluatedRecords((prev) => [
          ...prev,
          {
            questionIndex: currentIdx,
            question: currentQ,
            answer: answerText,
            evaluation: res.evaluation,
            score: res.evaluation.score,
          },
        ]);
      }
      
      if (res.interview_ended) {
        setEndMessage(res.end_message || '面试结束');
        setStep('ended');
        return;
      }
      const next = res.next_question || res.question || '';
      const nextIdx = questionIndex + 1;
      const follow = !!res.is_follow_up;
      const phase = res.phase || '';
      const label = getQuestionTypeLabel(phase, follow);
      setDisplayedAnswer('');

      // 练习模式：保存下一题但不立即播报，等用户点击"下一题"
      if (isPracticeMode) {
        setPendingNextQuestion(next);
        // 练习模式：不更新 questionIndex 和 typeHistory，等点击"下一题"后再更新
        setCurrentQuestion(currentQ); // 保持显示当前题目
      } else {
        // 全真模式：立即更新进度和播报下一题
        setTypeHistory((h) => {
          const updated = [...h, { index: nextIdx, phase, label }];
          sessionStorage.setItem('interview_phase_labels', JSON.stringify(updated.map((t) => t.label)));
          return updated;
        });
        setQuestionIndex(nextIdx);
        setCurrentQuestion(next);
        if (autoSpeak) speakQuestion(next);
      }
    } catch (err) {
      setError(err.message || '提交失败');
      setAnswerFlow('review');
      setMicState('idle');
    } finally {
      setSubmitting(false);
      submitGuardRef.current = false;
    }
  }, [
    sessionId,
    questionIndex,
    navigate,
    autoSpeak,
    speakQuestion,
    resetVoice,
    currentQuestion,
    isPracticeMode,
    displayedAnswer,
  ]);

  // 松开录音后：ASR 结束 → 立即显示 done，对勾动画 → 1.5s 后提交
  useEffect(() => {
    if (answerFlow !== 'asr') return;
    if (isRecording) return;
    if (isProcessing) return;

    const recognizedText = (finalText || partialText || '').trim();

    // 立即切到 done：对勾 draw-on 动画
    setMicState('done');

    // 开始轮播分析提示语
    setAnalyzingTipIdx(0);
    const tipInterval = setInterval(() => {
      setAnalyzingTipIdx((i) => (i + 1) % ANALYZING_TIPS.length);
    }, 1500);

    // 1.6s 后实际提交
    const t = setTimeout(() => {
      submitAnswerAndNext(recognizedText);
    }, 1600);

    return () => {
      clearTimeout(t);
      clearInterval(tipInterval);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [answerFlow, isRecording, finalText, partialText, isProcessing]);

  // done 态：等下一题开始说话才切回 idle（对勾常驻直到下一题出现）
  useEffect(() => {
    if (micState !== 'done') return;
    if (isSpeaking) {
      // 下一题开始说话，立即切回 idle
      setMicState('idle');
      setAnswerFlow('idle');
      return;
    }
    // autoSpeak=false 时，最长等 3s 也切回 idle（防止永远卡住）
    const fallback = setTimeout(() => {
      setMicState('idle');
      setAnswerFlow('idle');
    }, 3000);
    return () => clearTimeout(fallback);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isSpeaking]);

  const clearLongPressTimer = () => {
    if (longPressTimerRef.current) {
      clearTimeout(longPressTimerRef.current);
      longPressTimerRef.current = null;
    }
  };

  const canUseMic =
    step === 'question' &&
    !isSpeaking &&
    !submitting &&
    !isProcessing &&
    (micState === 'idle' || micState === 'recording');

  // 点击麦克风按钮：idle→recording，recording→submitting
  const handleMicClick = () => {
    if (!canUseMic) return;

    if (micState === 'idle') {
      stopSpeaking();
      setMicState('recording');
      setAnswerFlow('recording');
      startVoice();
    } else if (micState === 'recording') {
      stopVoice();
      setMicState('submitting');
      setAnswerFlow('asr');
    }
  };

  const headerRightPill = () => {
    if (isSpeaking) return 'AI 播报中';
    if (micState === 'submitting' || answerFlow === 'submit') return 'AI 分析中';
    if (isProcessing) return 'AI 分析中';
    return '面试进行中';
  };

  const statusLine = () => {
    if (isSpeaking) return 'AI 面试官正在提问…';
    if (micState === 'recording') return `正在聆听，请说话…`;
    if (micState === 'done' || answerFlow === 'submit') return analyzingTip;
    return '点击下方按钮开始作答';
  };

  const renderAnswerDock = () => (
    <div className={styles.answerDock}>
      {/* 红点 + 计时器同处一行 */}
      <span className={styles.answerDockTimerRow}>
        <span className={`${styles.answerDockRecDot} ${micState !== 'recording' ? styles.answerDockRecDotHidden : ''}`} aria-hidden="true" />
        <span className={`${styles.answerDockTimer} ${micState === 'recording' ? styles.answerDockTimerVisible : ''}`} aria-live="polite">
          {formatTime(recSeconds)}
        </span>
      </span>

      <div className={styles.answerDockBody}>
        {/* hint + button 整体居中，hint 在 button 正上方 */}
        <div className={styles.micDockCenter}>
          {/* hint：录音时"再次点击以结束"，空闲时"点击开始作答" */}
          <div className={styles.micHintSlot}>
            {micState === 'recording' ? (
              <p className={styles.micHintText}>再次点击以结束</p>
            ) : micState === 'idle' && !isSpeaking ? (
              <p className={styles.micHintText}>点击开始作答</p>
            ) : null}
          </div>

          <div className={styles.micBtnWrapper}>
            <MicButton state={micState} disabled={!canUseMic && micState !== 'recording'} onClick={handleMicClick} />
          </div>
        </div>

        {/* submitting：轮播提示语（单独占一行，位于 button 下方） */}
        {micState === 'submitting' && (
          <p className={styles.micAnalyzingTip} aria-live="polite" key={analyzingTipIdx}>
            {ANALYZING_TIPS[analyzingTipIdx]}
          </p>
        )}
      </div>
    </div>
  );

  const renderTranscriptDock = () => {
    if (!liveTranscript || (micState !== 'recording' && micState !== 'submitting' && answerFlow !== 'asr')) {
      return null;
    }

    return (
      <div className={styles.transcriptDock} aria-live="polite">
        <div className={styles.transcriptDockInner}>
          <p className={styles.transcriptDockText}>{liveTranscript}</p>
        </div>
      </div>
    );
  };

  const renderPracticeQuickBar = () => {
    if (!isPracticeMode || currentEvaluation || evaluatedRecords.length <= 0) return null;

    return (
      <div className={styles.practiceQuickBar}>
        <span>已完成 {evaluatedRecords.length} 题</span>
        <button
          type="button"
          onClick={handleFinishPractice}
          disabled={submitting || isRecording || isProcessing}
        >
          提前结束
        </button>
      </div>
    );
  };

  const progressPercent = Math.min(100, Math.round((questionIndex / MAX_QUESTIONS) * 100));
  /** 题型标签在进度条上的水平锚点，避免贴边被裁切 */
  const progressPillLeft = Math.min(88, Math.max(12, progressPercent));

  const renderProgressBlock = () => (
    <div className={styles.progressModern} role="navigation" aria-label="面试环节进度">
      <div className={styles.progressHudRow}>
        <div className={styles.progressPillTrack}>
          <div
            className={styles.progressTypePill}
            style={{ left: `${progressPillLeft}%`, transform: 'translateX(-50%)' }}
            title={`第 ${questionIndex} 题 · ${currentTypeLabel}`}
          >
            {currentTypeLabel}
          </div>
        </div>
        <span className={styles.progressDoneLabel}>完成 {progressPercent}%</span>
      </div>
      <div className={styles.progressLineTrack} aria-hidden>
        <div className={styles.progressLineFill} style={{ width: `${progressPercent}%` }} />
      </div>
    </div>
  );

  const renderInterviewerCard = () => (
    <div className={`${styles.interviewerCard} ${isSpeaking ? styles.interviewerCardSpeaking : ''}`}>
      <div className={styles.interviewerImgOuter}>
        {isSpeaking && (
          <>
            <span className={styles.speakRipple} aria-hidden />
            <span className={styles.speakRipple} aria-hidden />
            <span className={styles.speakRipple} aria-hidden />
          </>
        )}
        <div className={styles.interviewerImgWrap}>
          <img src={interviewerImg} alt="" className={styles.interviewerImg} />
        </div>
      </div>
      <p className={styles.interviewerCardTitle}>AI 面试官</p>
      <p className={styles.interviewerCardSub}>{currentTypeLabel}考察</p>
      <div className={styles.interviewerStatus}>
        <span className={styles.interviewerStatusDot} />
        <span>{statusLine()}</span>
      </div>
    </div>
  );

  if (step === 'creating') {
    return (
      <div className={styles.page}>
        <div className={styles.creatingWrap}>
          <div className={styles.loadingDots}>
            <span />
            <span />
            <span />
          </div>
          <p className={styles.creatingTitle}>正在准备面试</p>
          <p className={styles.creatingSub}>{loadingTip}</p>
          {error && <p className={styles.error}>{error}</p>}
        </div>
      </div>
    );
  }

  if (step === 'ended') {
    // 实际进度 = 整数进度 + 小数漂移（88%以上）
    const displayPct = reportProgress >= 88
      ? reportProgress + reportFloat
      : reportProgress;
    const showSkeleton = reportProgress >= 40;
    const showScoreOutline = reportProgress >= 80;

    return (
      <div className={styles.page}>
        <div className={styles.reportGenWrap}>
          {/* 顶部标题 */}
          <p className={styles.reportGenTitle}>{endMessage || '面试结束'}</p>
          <p className={styles.reportGenSub}>你已完成全部 {MAX_QUESTIONS} 道题目</p>

          {/* 进度条区块 */}
          <div className={styles.reportGenProgressBlock}>
            {/* 进度条轨道 */}
            <div className={styles.reportGenTrack} role="progressbar"
              aria-valuenow={Math.round(displayPct)} aria-valuemin={0} aria-valuemax={100}>
              <div
                className={styles.reportGenFill}
                style={{ width: `${Math.min(100, displayPct)}%` }}
              />
            </div>
            {/* 百分比文字 */}
            <span className={styles.reportGenPct}>{Math.round(displayPct)}%</span>
          </div>

          {/* 步骤列表 */}
          <div className={styles.reportGenSteps}>
            {[
              '分析你的表达逻辑结构',
              '评估技术深度与准确性',
              '生成各维度得分',
              '撰写改进建议',
            ].map((text, i) => (
              <div
                key={i}
                className={`${styles.reportGenStep} ${reportStep >= i ? styles.reportGenStepDone : ''}`}
              >
                <span className={styles.reportGenStepDot} aria-hidden />
                <span className={styles.reportGenStepText}>{text}</span>
              </div>
            ))}
          </div>

          {/* 数据预览骨架卡（40% 淡入） */}
          <div
            className={`${styles.reportGenCard} ${showSkeleton ? styles.reportGenCardVisible : ''}`}
            aria-hidden={!showSkeleton}
          >
            {showScoreOutline ? (
              <div className={styles.reportGenScore}>
                <div className={styles.reportGenScoreNum}>--</div>
                <div className={styles.reportGenScoreLabel}>综合评分即将揭晓</div>
              </div>
            ) : (
              <div className={styles.reportGenCardPlaceholder}>
                <div className={styles.reportGenCardLine} style={{ width: '70%' }} />
                <div className={styles.reportGenCardLine} style={{ width: '90%', marginTop: 10 }} />
                <div className={styles.reportGenCardLine} style={{ width: '55%', marginTop: 10 }} />
              </div>
            )}
          </div>

          {/* 底部焦虑缓解文案 */}
          <p className={styles.reportGenFooter}>评估通常需要 15–30 秒，请稍候</p>
        </div>
      </div>
    );
  }

  // 顶部标题显示岗位面试
  const headerTitle = (
    <span className={styles.headerTitleCluster}>
      <span className={styles.headerTypeName}>
        {selectedJob?.name ? `${selectedJob.name}面试` : 'AI 面试'}
      </span>
    </span>
  );

  if (isVideo) {
    return (
      <div className={styles.shellVideo}>
        <PageHeader
          className={styles.creamHeader}
          title={headerTitle}
        />
        <div className={styles.shellVideoBody}>
          {renderProgressBlock()}
          {renderInterviewerCard()}
          <div className={styles.cameraSlot}>
            <video ref={videoRef} className={styles.cameraVideoSlot} muted playsInline />
            {cameraError && (
              <div className={styles.cameraSlotFallback}>
                <span>{cameraError}</span>
              </div>
            )}
          </div>
          {renderTranscriptDock()}
          {renderPracticeQuickBar()}
        </div>
        {renderAnswerDock()}
        {(error || asrError || ttsError) && (
          <p className={styles.shellError}>{error || asrError || ttsError}</p>
        )}
      </div>
    );
  }

  return (
    <div className={styles.shell}>
      <PageHeader
        className={styles.creamHeader}
        title={headerTitle}
      />
      <div className={styles.shellBody}>
        {renderProgressBlock()}
        {renderInterviewerCard()}
        {renderTranscriptDock()}
        {renderPracticeQuickBar()}
      </div>
      {renderAnswerDock()}
      {/* 练习模式：当前评估结果 */}
      {isPracticeMode && currentEvaluation && (
        <div className={styles.evaluationCard}>
          <div className={styles.evaluationHeader}>
            <div>
              <span className={styles.evaluationTitle}>答题评估</span>
              <span className={styles.evaluationMeta}>第 {currentEvaluation.questionIndex || questionIndex} 题</span>
            </div>
            {currentEvaluation.score != null && (
              <span className={styles.evaluationScore}>
                {Math.round(currentEvaluation.score)}分
              </span>
            )}
          </div>
          {currentEvaluation.question && (
            <div className={styles.evalQuestion}>
              <strong>问题：</strong>{currentEvaluation.question}
            </div>
          )}
          {currentEvaluation.answer && (
            <div className={styles.evalAnswer}>
              <strong>回答：</strong>{currentEvaluation.answer}
            </div>
          )}
          {currentEvaluation.evaluation && (
            <p className={styles.evaluationText}>{currentEvaluation.evaluation}</p>
          )}
          {currentEvaluation.improvement && (
            <p className={styles.evaluationImprovement}>
              <strong>改进建议：</strong>{currentEvaluation.improvement}
            </p>
          )}
          <div className={styles.practiceActions}>
            {pendingNextQuestion && (
              <button
                className={styles.nextQuestionBtn}
                onClick={handleNextQuestion}
                disabled={isSpeaking || isRecording || submitting}
              >
                {isSpeaking ? 'AI 播报中...' : '下一题'}
              </button>
            )}
            <button
              type="button"
              className={styles.finishPracticeBtn}
              onClick={handleFinishPractice}
              disabled={submitting || isRecording || isProcessing}
            >
              提前结束并生成报告
            </button>
          </div>
        </div>
      )}
      {/* 练习模式：历史答题记录 */}
      {isPracticeMode && evaluatedRecords.length > 0 && (
        <div className={styles.historySection}>
          <button
            className={styles.historyToggle}
            onClick={() => setHistoryExpanded((v) => !v)}
          >
            <span>历史答题记录 ({evaluatedRecords.length}题)</span>
            <span className={styles.historyArrow}>{historyExpanded ? '▲' : '▼'}</span>
          </button>
          {historyExpanded && (
            <div className={styles.historyList}>
              {evaluatedRecords.map((record, idx) => (
                <div key={idx} className={styles.historyItem}>
                  <div className={styles.historyItemHeader}>
                    <span>第{record.questionIndex}题</span>
                    {record.score != null && (
                      <span className={styles.historyScore}>{Math.round(record.score)}分</span>
                    )}
                  </div>
                  <p className={styles.historyQuestion}>{record.question}</p>
                  <p className={styles.historyAnswer}>{record.answer}</p>
                  {record.evaluation?.evaluation && (
                    <p className={styles.historyEval}>{record.evaluation.evaluation}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
      {(error || asrError || ttsError) && (
        <p className={styles.shellError}>{error || asrError || ttsError}</p>
      )}
    </div>
  );
}
