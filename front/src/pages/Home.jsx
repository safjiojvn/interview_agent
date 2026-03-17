import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../config';
import { Button } from '../components/Button';
import styles from './Home.module.css';

const MODES = [
  { id: 'full', title: '全真模式', sub: '刷新面试状态', icon: '🎬', selected: true },
  { id: 'practice', title: '练习模式', sub: '结合往期练习情况', icon: '💼', selected: false },
];

const INTERVIEW_TYPE = [
  { id: 'voice', title: 'AI 语音问答', sub: '语音情感分析', icon: '🎤' },
  { id: 'video', title: 'AI 视频面试', sub: '开启微表情分析', icon: '📹' },
];

const PRESSURE_OPTIONS = [
  { id: 'normal', label: '正常' },
  { id: 'pressure', label: '压力' },
  { id: 'gentle', label: '温柔' },
];

export function Home() {
  const navigate = useNavigate();
  const [mode, setMode] = useState('full');
  const [interviewType, setInterviewType] = useState('voice'); // 语音 / 视频二选一
  const [pressure, setPressure] = useState('normal');
  const [pressureOpen, setPressureOpen] = useState(false);

  const handleStart = () => {
    navigate(ROUTES.INTERVIEW);
  };

  return (
    <div className={styles.page}>
      <div className={styles.modes}>
        {MODES.map((m) => (
          <button
            key={m.id}
            type="button"
            className={mode === m.id ? styles.modeCardActive : styles.modeCard}
            onClick={() => setMode(m.id)}
          >
            <span className={styles.modeIcon}>{m.icon}</span>
            <span className={styles.modeTitle}>{m.title}</span>
            <span className={styles.modeSub}>{m.sub}</span>
            {mode === m.id && <span className={styles.check}>✓</span>}
          </button>
        ))}
      </div>
      <section className={styles.section}>
        <h3 className={styles.sectionTitle}>面试岗位选择</h3>
        <div className={styles.select}>下拉菜单 ▼</div>
      </section>
      <section className={styles.section}>
        <h3 className={styles.sectionTitle}>面试环节配置（二选一）</h3>
        <div className={styles.typeRow}>
          {INTERVIEW_TYPE.map((t) => (
            <button
              key={t.id}
              type="button"
              className={interviewType === t.id ? styles.typeCardActive : styles.typeCard}
              onClick={() => setInterviewType(t.id)}
            >
              <span className={styles.rowIcon}>{t.icon}</span>
              <div className={styles.typeInfo}>
                <span className={styles.rowTitle}>{t.title}</span>
                <span className={styles.rowSub}>{t.sub}</span>
              </div>
            </button>
          ))}
        </div>
      </section>
      <section className={styles.section}>
        <h3 className={styles.sectionTitle}>压力模式</h3>
        <div
          className={styles.select}
          onClick={() => setPressureOpen(!pressureOpen)}
          role="button"
          tabIndex={0}
        >
          {PRESSURE_OPTIONS.find((p) => p.id === pressure)?.label ?? '正常'} ▼
        </div>
        {pressureOpen && (
          <div className={styles.dropdown}>
            {PRESSURE_OPTIONS.map((p) => (
              <button
                key={p.id}
                type="button"
                className={styles.dropdownItem}
                onClick={() => {
                  setPressure(p.id);
                  setPressureOpen(false);
                }}
              >
                {p.label}
              </button>
            ))}
          </div>
        )}
      </section>
      <div className={styles.cta}>
        <Button fullWidth primary onClick={handleStart}>
          开始面试
        </Button>
      </div>
    </div>
  );
}
