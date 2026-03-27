import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { createSession, nextQuestion } from '../api/interview';
import { generateTTS, speakWithBrowserTTS, cancelSpeechSynthesis } from '../api/tts';
import { PageHeader } from '../components/PageHeader';
import { Button } from '../components/Button';
import { VirtualInterviewer } from '../components/VirtualInterviewer';
import useVoiceAsr from '../hooks/useVoiceAsr';
import { ROUTES } from '../config';
import { getResumeByJobId } from '../utils/resumeStorage';
import styles from './Interview.module.css';

const MAX_QUESTIONS = 9;
const PLACEHOLDER_JD = '后端开发工程师，要求 Python 和分布式系统经验';
const PLACEHOLDER_RESUME = '';

// 调试用：模拟回答列表，按题目顺序使用
const DEBUG_ANSWERS = [
  '我熟悉 Python 的核心特性，包括装饰器、生成器、上下文管理器等。我在项目中经常使用装饰器来实现日志记录和权限验证。',
  '关于数据结构，我熟悉常见的时间复杂度和空间复杂度分析。对于大规模数据处理，我会根据具体场景选择合适的数据结构，比如用字典实现 O(1) 查找，用堆实现优先队列。',
  '在系统设计方面，我了解微服务架构和分布式系统的基本原则。我曾经在项目中设计过一个消息队列系统，使用 Redis 做缓存，RabbitMQ 做消息分发。',
  '我认为团队合作最重要的是沟通和责任意识。我习惯在项目开始前明确分工，在开发过程中及时同步进度，遇到问题主动求助或讨论解决方案。',
  '关于并发与异步，我理解 Python 里多线程适合 I/O 密集，多进程适合 CPU 密集；在高并发服务里我会优先用异步（例如 FastAPI + async/await）并把阻塞操作下沉到线程池或任务队列。',
  '在数据库方面，我会先从模型设计和索引入手：为高频查询建立组合索引，避免回表；写入场景用批量写、分库分表或消息队列削峰；同时通过慢查询日志和执行计划持续优化。',
  '我做过一次线上性能排查：先用 APM/日志定位到某个接口 P95 飙升，再用压测复现；最终发现是外部依赖超时导致线程耗尽，通过设置超时重试策略、熔断降级以及连接池参数调整解决。',
  '在分布式一致性上，我能区分强一致与最终一致。比如订单/支付我倾向强一致的关键链路（幂等、事务消息/Outbox），非关键数据用事件驱动的最终一致，并做好补偿与对账。',
  '我会用 STAR 讲项目：背景是…任务是…我负责…采取了…最终结果…；同时我会复盘可改进点，比如监控告警、容量评估、灰度发布和回滚预案，保证系统可观测和可演进。',
];

function formatTime(totalSeconds) {
  const m = Math.floor(totalSeconds / 60);
  const s = totalSeconds % 60;
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}

export function Interview() {
  const navigate = useNavigate();
  const videoRef = useRef(null);
  const audioRef = useRef(null);
  const [step, setStep] = useState('creating');
  const [sessionId, setSessionId] = useState(null);
  const [currentQuestion, setCurrentQuestion] = useState('');
  const [isFollowUp, setIsFollowUp] = useState(false);
  const [questionIndex, setQuestionIndex] = useState(1);
  const [endMessage, setEndMessage] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [autoSpeak, setAutoSpeak] = useState(true);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [ttsError, setTtsError] = useState('');
  const [cameraError, setCameraError] = useState('');
  const [recSeconds, setRecSeconds] = useState(0);

  // 从首页读取面试类型
  const interviewType = sessionStorage.getItem('interview_type') || 'voice';
  const isVideo = interviewType === 'video';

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

  const displayText = finalText || (isProcessing ? '识别中...' : partialText);

  const stopSpeaking = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause();
      audioRef.current.currentTime = 0;
    }
    cancelSpeechSynthesis(); // 确保旧 browser TTS 也被停掉
    setIsSpeaking(false);
  }, []);

  const speakQuestion = useCallback(
    async (text) => {
      if (!text) return;
      setTtsError('');
      stopSpeaking();
      setIsSpeaking(true);

      try {
        const { audio_url, is_fallback } = await generateTTS(text, interviewType);

        if (is_fallback || audio_url === '__BROWSER_TTS__') {
          // 降级：使用浏览器内置 TTS
          speakWithBrowserTTS(text, interviewType, {
            onStart: () => setIsSpeaking(true),
            onEnd: () => setIsSpeaking(false),
            onError: (e) => {
              setIsSpeaking(false);
              console.error('[Interview] Browser TTS error:', e);
              setTtsError('语音播报失败，请重试');
            },
          });
          setIsSpeaking(false); // 浏览器 TTS 立即返回，状态由 onstart/onend 控制
          return;
        }

        // 正常：播放 Gradio 生成的音频
        const audio = new Audio(audio_url);
        audioRef.current = audio;
        audio.onended = () => setIsSpeaking(false);
        audio.onerror = (e) => {
          setIsSpeaking(false);
          console.error('[Interview] TTS audio error:', e);
          setTtsError('语音播报失败，请重试');
        };
        await audio.play();
      } catch (err) {
        setIsSpeaking(false);
        console.error('[Interview] TTS error:', err);
        setTtsError('语音播报失败，请重试');
      }
    },
    [interviewType, stopSpeaking],
  );

  // 视频模式：申请摄像头预览（仅视频流，不申请麦克风权限）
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

  // 录音计时器
  useEffect(() => {
    if (!isRecording) {
      setRecSeconds(0);
      return;
    }
    const id = setInterval(() => setRecSeconds((s) => s + 1), 1000);
    return () => clearInterval(id);
  }, [isRecording]);

  // 从 sessionStorage 读取面试配置
  const selectedJob = (() => {
    try {
      const raw = sessionStorage.getItem('selected_job');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  })();
  const pressureMode = sessionStorage.getItem('pressure_mode') || null;

  // 构造 JD 和简历数据
  const jdText = selectedJob
    ? `${selectedJob.name}${selectedJob.description ? '：' + selectedJob.description : ''}`
    : PLACEHOLDER_JD;

  // 读取已上传的简历
  const resumeData = selectedJob ? getResumeByJobId(selectedJob.id) : null;

  // 构造请求参数并打印调试信息
  const sessionParams = {
    jd: jdText,
    resume: resumeData || PLACEHOLDER_RESUME,
    pressure_mode: pressureMode,
  };

  // 避免在每次 render 刷屏，只在关键参数变化时打印
  useEffect(() => {
    // console.log('[Interview] 简历数据:', resumeData);
  }, [resumeData]);

  useEffect(() => {
    // console.log('[Interview] 创建会话参数:', sessionParams);
  }, [jdText, pressureMode, resumeData]);

  useEffect(() => {
    // 把 jobId 写入 sessionStorage，方便报告页找简历
    if (selectedJob?.id) {
      sessionStorage.setItem('interview_job_id', selectedJob.id);
    }

    createSession(sessionParams)
      .then((res) => {
        setSessionId(res.session_id);
        const firstQuestion = res.first_question || '没接收到问题';
        setCurrentQuestion(firstQuestion);
        setIsFollowUp(false);
        speakQuestion(firstQuestion);
        setStep('question');
      })
      .catch((err) => {
        setError(err.message || '创建会话失败，请确认后端已启动');
      });
  }, [speakQuestion]);

  useEffect(() => () => stopSpeaking(), [stopSpeaking]);

  const handleAnswerComplete = async () => {
    console.log('[Interview] handleAnswerComplete, isRecording:', isRecording, 'finalText:', finalText, 'partialText:', partialText);
    // 调试模式：使用预设回答；生产时改为 finalText || partialText
    const answerText = DEBUG_ANSWERS[questionIndex - 1] || finalText || partialText || '（跳过）';
    console.log('[Interview] answerText:', answerText);
    if (!sessionId) return;
    const finalAnswer = answerText;
    setSubmitting(true);
    setError('');
    resetVoice();
    nextQuestion({ session_id: sessionId, user_answer: answerText })
      .then((res) => {
        if (res.interview_ended) {
          setEndMessage(res.end_message || '面试结束');
          setStep('ended');
          setTimeout(() => {
            navigate(ROUTES.REPORT.replace(':sessionId', sessionId));
          }, 1500);
        } else {
          const next = res.next_question || res.question || '';
          setCurrentQuestion(next);
          setIsFollowUp(!!res.is_follow_up);
          if (autoSpeak) speakQuestion(next);
          setQuestionIndex((i) => i + 1);
        }
      })
      .catch((err) => setError(err.message || '提交失败'))
      .finally(() => setSubmitting(false));
  };

  const showFollowUpHint = isFollowUp;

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
          <p className={styles.creatingSub}>AI 面试官正在分析简历与岗位匹配度</p>
          {error && <p className={styles.error}>{error}</p>}
        </div>
      </div>
    );
  }

  if (step === 'ended') {
    return (
      <div className={styles.page}>
        <div className={styles.creatingWrap}>
          <div className={styles.loadingDots} style={{ background: 'rgba(16,185,129,0.15)' }}>
            <span style={{ background: '#10b981' }} />
            <span style={{ background: '#10b981' }} />
            <span style={{ background: '#10b981' }} />
          </div>
          <p className={styles.creatingTitle}>{endMessage || '面试结束'}</p>
          <p className={styles.creatingSub}>正在生成您的专属测评报告…</p>
        </div>
      </div>
    );
  }

  // ── 视频模式布局 ────────────────────────────────────────────────
  if (isVideo) {
    return (
      <div className={styles.pageVideo}>
        <PageHeader
          title={
            <span className={styles.headerTitleWrapInline}>
              <span className={styles.headerTitleMainInline}>第 {questionIndex}/{MAX_QUESTIONS} 题</span>
              <span
                className={[
                  styles.headerFollowUpInline,
                  showFollowUpHint ? '' : styles.headerFollowUpHidden,
                ].filter(Boolean).join(' ')}
              >
                追问
              </span>
            </span>
          }
          right={<span className={styles.subTitle}>{isSpeaking ? 'AI 播报中' : '等待中'}</span>}
        />

        <div className={styles.splitVideo}>
          {/* 上半：虚拟面试官 */}
          <section className={styles.aiPanel}>
            <div className={styles.aiBg} />
            <div className={styles.aiStatusBadge}>
              <span className={styles.aiStatusDot} />
              AI 面试官
            </div>
            <div className={styles.aiCharacter}>
              <VirtualInterviewer speaking={isSpeaking} />
            </div>
            <div className={styles.aiCaption}>
              <p className={styles.aiCaptionText}>{currentQuestion || '…'}</p>
            </div>
          </section>

          {/* 下半：摄像头 */}
          <section className={styles.cameraPanel}>
            <video ref={videoRef} className={styles.cameraVideo} muted playsInline />
            {cameraError && (
              <div className={styles.cameraFallback}>
                <span>{cameraError}</span>
              </div>
            )}
            {isRecording && (
              <div className={styles.recBadge}>
                <span className={styles.recDot} />
                REC {formatTime(recSeconds)}
              </div>
            )}
            <div className={styles.userTranscript}>
              {displayText ? (
                <p className={styles.userTranscriptText}>「{displayText}」</p>
              ) : (
                <p className={styles.userTranscriptPlaceholder}>说话内容将实时显示</p>
              )}
            </div>
            <div className={styles.cameraActions}>
              {/* 录音按钮 */}
              <button
                type="button"
                className={`${styles.voiceFab} ${isRecording ? styles.voiceFabActive : ''}`}
                onClick={() => {
                  stopSpeaking();
                  if (isRecording) {
                    stopVoice();
                  } else {
                    startVoice();
                  }
                }}
                disabled={submitting}
                aria-pressed={isRecording}
              >
                <span className={styles.voiceFabIcon}>
                  {isRecording ? (
                    <svg width="32" height="32" viewBox="0 0 38 38" fill="none" aria-hidden="true">
                      <rect x="5"  y="14" width="5" height="10" rx="2.5" fill="#f472b6">
                        <animate attributeName="height" values="10;18;10" dur="0.8s" repeatCount="indefinite" begin="0s"    calcMode="spline" keySplines="0.45 0 0.55 1" />
                        <animate attributeName="y"      values="14;8;14"  dur="0.8s" repeatCount="indefinite" begin="0s"    calcMode="spline" keySplines="0.45 0 0.55 1" />
                      </rect>
                      <rect x="16" y="10" width="5" height="18" rx="2.5" fill="#f472b6">
                        <animate attributeName="height" values="18;8;18"  dur="0.8s" repeatCount="indefinite" begin="0.15s" calcMode="spline" keySplines="0.45 0 0.55 1" />
                        <animate attributeName="y"      values="10;15;10" dur="0.8s" repeatCount="indefinite" begin="0.15s" calcMode="spline" keySplines="0.45 0 0.55 1" />
                      </rect>
                      <rect x="27" y="12" width="5" height="14" rx="2.5" fill="#f472b6">
                        <animate attributeName="height" values="14;22;14" dur="0.8s" repeatCount="indefinite" begin="0.3s"  calcMode="spline" keySplines="0.45 0 0.55 1" />
                        <animate attributeName="y"      values="12;8;12"  dur="0.8s" repeatCount="indefinite" begin="0.3s"  calcMode="spline" keySplines="0.45 0 0.55 1" />
                      </rect>
                    </svg>
                  ) : (
                    <svg width="32" height="32" viewBox="0 0 38 38" fill="none" aria-hidden="true">
                      <rect x="12" y="5"  width="14" height="22" rx="7" stroke="white" strokeWidth="2.5" fill="none" />
                      <path d="M19 27 C19 31 14 34 9 34"  stroke="white" strokeWidth="2.5" strokeLinecap="round" fill="none" />
                      <path d="M19 27 C19 31 24 34 29 34" stroke="white" strokeWidth="2.5" strokeLinecap="round" fill="none" />
                      <line x1="19" y1="32" x2="19" y2="37" stroke="white" strokeWidth="2.5" strokeLinecap="round" />
                    </svg>
                  )}
                </span>
                <span className={styles.voiceFabLabel}>
                  {isRecording ? '结束录音' : '开始说话'}
                </span>
              </button>
              {/* 提交按钮 */}
              <button
                type="button"
                className={styles.doneFab}
                onClick={handleAnswerComplete}
                disabled={submitting}
              >
                <span className={styles.doneFabInner} />
                <span className={styles.doneFabLabel}>
                  {submitting ? '提交中…' : '回答完毕'}
                </span>
              </button>
            </div>
          </section>
        </div>

        <div className={styles.videoFooter}>
          <div className={styles.footerRow}>
            <button
              type="button"
              className={styles.linkBtn}
              onClick={() => speakQuestion(currentQuestion)}
              disabled={!currentQuestion}
            >
              {isSpeaking ? '播报中…' : '重播题目'}
            </button>
            <button
              type="button"
              className={styles.linkBtn}
              onClick={() => {
                if (autoSpeak) {
                  stopSpeaking();
                  setAutoSpeak(false);
                } else {
                  setAutoSpeak(true);
                  speakQuestion(currentQuestion);
                }
              }}
            >
              {autoSpeak ? '关闭自动播报' : '开启自动播报'}
            </button>
          </div>
          {(error || asrError || ttsError) && (
            <p className={styles.error}>{error || asrError || ttsError}</p>
          )}
        </div>
      </div>
    );
  }

  // ── 语音模式布局 ────────────────────────────────────────────────
  return (
    <div className={styles.page}>
      <PageHeader
        title={
          <span className={styles.headerTitleWrapInline}>
            <span className={styles.headerTitleMainInline}>第 {questionIndex}/{MAX_QUESTIONS} 题</span>
            <span
              className={[
                styles.headerFollowUpInline,
                showFollowUpHint ? '' : styles.headerFollowUpHidden,
              ].filter(Boolean).join(' ')}
            >
              追问
            </span>
          </span>
        }
        right={<span className={styles.subTitle}>语音面试</span>}
      />
      <div className={styles.content}>
        <div className={styles.questionBlock}>
          <p className={styles.questionText}>「{currentQuestion}」</p>
          <div className={styles.questionActions}>
            <button
              type="button"
              className={styles.smallBtn}
              onClick={() => speakQuestion(currentQuestion)}
              disabled={!currentQuestion}
            >
              {isSpeaking ? '播报中...' : '重播题目'}
            </button>
            <button
              type="button"
              className={styles.smallBtn}
              onClick={() => {
                if (autoSpeak) {
                  stopSpeaking();
                  setAutoSpeak(false);
                } else {
                  setAutoSpeak(true);
                  speakQuestion(currentQuestion);
                }
              }}
            >
              {autoSpeak ? '关闭自动播报' : '开启自动播报'}
            </button>
          </div>
        </div>

        {/* 录音大按钮 */}
        <div className={styles.voiceArea}>
          <button
            type="button"
            style={isRecording ? { borderColor: 'var(--accent)', background: 'var(--accent-bg)', animation: 'pulseBtn 1.2s ease-in-out infinite' } : {}}
            className={styles.voiceBtn}
            onClick={() => {
              stopSpeaking();
              if (isRecording) {
                stopVoice();
              } else {
                startVoice();
              }
            }}
            disabled={submitting}
            aria-pressed={isRecording}
          >
            <span className={styles.voiceIcon}>
              {isRecording ? (
                <svg width="38" height="38" viewBox="0 0 38 38" fill="none" aria-hidden="true">
                  <rect x="5"  y="12" width="6" height="14" rx="3" fill="#4f8ef7">
                    <animate attributeName="height" values="14;22;14" dur="0.8s" repeatCount="indefinite" begin="0s"    calcMode="spline" keySplines="0.45 0 0.55 1" />
                    <animate attributeName="y"      values="12;6;12"   dur="0.8s" repeatCount="indefinite" begin="0s"    calcMode="spline" keySplines="0.45 0 0.55 1" />
                    <animate attributeName="opacity" values="1;1;1"    dur="0.8s" repeatCount="indefinite" begin="0s"    />
                  </rect>
                  <rect x="16" y="7" width="6" height="24" rx="3" fill="#4f8ef7">
                    <animate attributeName="height" values="24;10;24" dur="0.8s" repeatCount="indefinite" begin="0.15s" calcMode="spline" keySplines="0.45 0 0.55 1" />
                    <animate attributeName="y"      values="7;14;7"   dur="0.8s" repeatCount="indefinite" begin="0.15s" calcMode="spline" keySplines="0.45 0 0.55 1" />
                    <animate attributeName="opacity" values="1;1;1"    dur="0.8s" repeatCount="indefinite" begin="0.15s" />
                  </rect>
                  <rect x="27" y="10" width="6" height="18" rx="3" fill="#4f8ef7">
                    <animate attributeName="height" values="18;26;18" dur="0.8s" repeatCount="indefinite" begin="0.3s"  calcMode="spline" keySplines="0.45 0 0.55 1" />
                    <animate attributeName="y"      values="10;6;10"  dur="0.8s" repeatCount="indefinite" begin="0.3s"  calcMode="spline" keySplines="0.45 0 0.55 1" />
                    <animate attributeName="opacity" values="1;1;1"    dur="0.8s" repeatCount="indefinite" begin="0.3s"  />
                  </rect>
                </svg>
              ) : (
                <svg width="38" height="38" viewBox="0 0 38 38" fill="none" aria-hidden="true">
                  <rect x="12" y="5"  width="14" height="22" rx="7" stroke="currentColor" strokeWidth="2.5" fill="none" />
                  <path d="M19 27 C19 31 14 34 9 34"  stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" fill="none" />
                  <path d="M19 27 C19 31 24 34 29 34" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" fill="none" />
                  <line x1="19" y1="32" x2="19" y2="37" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" />
                </svg>
              )}
            </span>
            <span className={styles.voiceBtnText}>
              {isRecording ? `录音中 ${formatTime(recSeconds)}` : '点击开始说话'}
            </span>
          </button>
          {isRecording && (
            <p className={styles.recordingHint}>正在聆听，请说话…</p>
          )}
        </div>

        <div className={styles.transcript}>
          {displayText ? (
            <p className={styles.transcriptText}>「{displayText}」</p>
          ) : (
            <p className={styles.transcriptPlaceholder}>实时转写将显示在此处</p>
          )}
        </div>

        {(error || asrError || ttsError) && (
          <p className={styles.error}>{error || asrError || ttsError}</p>
        )}

        <Button fullWidth primary onClick={handleAnswerComplete} disabled={submitting}>
          {submitting ? '提交中...' : '回答完毕，下一题'}
        </Button>
      </div>
    </div>
  );
}
