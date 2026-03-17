import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { createSession, nextQuestion } from '../api/interview';
import { PageHeader } from '../components/PageHeader';
import { Button } from '../components/Button';
import { useVoiceAsr } from '../hooks/useVoiceAsr';
import { ROUTES } from '../config';
import styles from './Interview.module.css';

const PLACEHOLDER_JD = '后端开发工程师，要求 Python 和分布式系统经验';
const PLACEHOLDER_RESUME = '';

export function Interview() {
  const navigate = useNavigate();
  const [step, setStep] = useState('creating');
  const [sessionId, setSessionId] = useState(null);
  const [currentQuestion, setCurrentQuestion] = useState('');
  const [questionIndex, setQuestionIndex] = useState(1);
  const [endMessage, setEndMessage] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const {
    start: startVoice,
    stop: stopVoice,
    isRecording,
    partialText,
    finalText,
    error: asrError,
    reset: resetVoice,
  } = useVoiceAsr();

  useEffect(() => {
    createSession({ jd: PLACEHOLDER_JD, resume: PLACEHOLDER_RESUME })
      .then((res) => {
        setSessionId(res.session_id);
        setCurrentQuestion(res.first_question || '没接收到问题');
        setStep('question');
      })
      .catch((err) => {
        setError(err.message || '创建会话失败，请确认后端已启动');
      });
  }, []);

  const displayText = finalText || partialText;

  const handleAnswerComplete = async () => {
    let answerText = '';
    if (isRecording) {
      answerText = (await stopVoice() || '').trim();
    } else {
      // 停止后 ASR 的 final_text 可能还没返回，用当前显示内容（finalText 或 partialText）
      answerText = (finalText || partialText || '').trim();
    }
    if (!sessionId) return;
    if (!answerText) {
      setError('请先点击麦克风说话，再点击「回答完毕」');
      return;
    }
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
          setCurrentQuestion(res.next_question || res.question || '');
          setQuestionIndex((i) => i + 1);
        }
      })
      .catch((err) => setError(err.message || '提交失败'))
      .finally(() => setSubmitting(false));
  };

  if (step === 'creating') {
    return (
      <div className={styles.page}>
        <div className={styles.center}>
          <div className={styles.spinner} />
          <p>正在创建面试会话...</p>
          {error && <p className={styles.error}>{error}</p>}
        </div>
      </div>
    );
  }

  if (step === 'ended') {
    return (
      <div className={styles.page}>
        <div className={styles.center}>
          <p className={styles.endMessage}>{endMessage}</p>
          <p>即将跳转到测评报告...</p>
        </div>
      </div>
    );
  }

  return (
    <div className={styles.page}>
      <PageHeader
        title={`第 ${questionIndex}/5 题`}
        right={<span className={styles.subTitle}>通用技术面</span>}
      />
      <div className={styles.content}>
        <div className={styles.questionBlock}>
          <p className={styles.questionText}>「{currentQuestion}」</p>
        </div>
        <div className={styles.answerArea}>
          <button
            type="button"
            className={`${styles.voiceBtn} ${isRecording ? styles.voiceBtnActive : ''}`}
            onClick={isRecording ? stopVoice : startVoice}
            disabled={submitting}
          >
            <span className={styles.voiceIcon}>🎤</span>
            {isRecording ? '点击结束录音' : '点击开始说话'}
          </button>
          <div className={styles.transcript}>
            {displayText ? (
              <p className={styles.transcriptText}>「{displayText}」</p>
            ) : (
              <p className={styles.transcriptPlaceholder}>实时转写将显示在此处</p>
            )}
          </div>
        </div>
        {(error || asrError) && (
          <p className={styles.error}>{error || asrError}</p>
        )}
        <Button
          fullWidth
          primary
          onClick={handleAnswerComplete}
          disabled={submitting}
        >
          {submitting ? '提交中...' : '回答完毕，下一题'}
        </Button>
      </div>
    </div>
  );
}
