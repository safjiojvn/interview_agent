import { useState, useEffect, useCallback, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../config';
import { getAllJobs } from '../utils/jobStorage';
import { getAllResumes } from '../utils/resumeStorage';
import styles from './My.module.css';

/**
 * 个人页顶部展示用演示数据（与本地面试记录无关）。
 * 构建/运行前设置环境变量 VITE_MY_PROFILE_USE_REAL=true 可改回读取真实统计。
 */
const USE_REAL_PROFILE = import.meta.env.VITE_MY_PROFILE_USE_REAL === 'true';

const PROFILE_DEMO = {
  displayName: '陈晨',
  /** 头像内展示的简称（单字） */
  avatarLetter: '晨',
  jobCount: 6,
  resumeCount: 4,
  /** 累计：面试场次 */
  interviewCount: 12,
  /** 累计：历史最高得分 */
  maxScore: 86,
  /** 累计：练习总时长展示文案 */
  practiceTotalLabel: '240m',
  streakDays: 7,
  /** 今日目标用：已完成面试次数 */
  todayInterviewsDone: 0,
  /** 今日目标用：已练时长（分钟），如 30 → 显示 30min / 2h */
  todayPracticeMinutes: 30,
};

const RECORDS_KEY = 'offer_pp_interview_records';
const COLLECTIONS_NEW_KEY = 'mine_collections_new_seen';
const NOTIFY_KEY = 'mine_notify_enabled';

function getRecords() {
  try {
    return JSON.parse(localStorage.getItem(RECORDS_KEY) || '[]');
  } catch {
    return [];
  }
}

function localDateKey(d) {
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
}

function recordDay(r) {
  const raw = r.date || r.createdAt || r.finishedAt || r.ts || r.timestamp || r.time;
  if (raw == null) return null;
  if (typeof raw === 'number') return localDateKey(new Date(raw));
  const s = String(raw);
  return s.length >= 10 ? s.slice(0, 10) : null;
}

function computeStreak(records) {
  const days = new Set();
  records.forEach((r) => {
    const k = recordDay(r);
    if (k) days.add(k);
  });
  if (days.size === 0) return 0;
  let streak = 0;
  const check = new Date();
  for (let i = 0; i < 400; i++) {
    const key = localDateKey(check);
    if (days.has(key)) {
      streak += 1;
      check.setDate(check.getDate() - 1);
    } else {
      if (streak === 0 && i === 0) {
        check.setDate(check.getDate() - 1);
        continue;
      }
      break;
    }
  }
  return streak;
}

function todayStats(records) {
  const today = localDateKey(new Date());
  let interviews = 0;
  let minutes = 0;
  records.forEach((r) => {
    const k = recordDay(r);
    if (k !== today) return;
    interviews += 1;
    minutes += Number(r.durationMinutes) || 0;
  });
  return { interviews, minutes };
}

function calcStats() {
  const records = getRecords();
  const count = records.length;
  const maxScore = records.reduce((max, r) => Math.max(max, Number(r.score) || 0), 0);
  const totalMinutes = records.reduce((sum, r) => sum + (Number(r.durationMinutes) || 0), 0);
  const hours = Math.floor(totalMinutes / 60);
  const mins = totalMinutes % 60;
  const timeStr = hours > 0 ? `${hours}h${mins > 0 ? `${mins}m` : ''}` : `${mins}m`;
  const streak = computeStreak(records);
  const { interviews, minutes } = todayStats(records);
  return { count, maxScore, timeStr, streak, todayInterviews: interviews, todayMinutes: minutes };
}

function latestReportSessionId(records) {
  const withId = records.filter((r) => r.sessionId);
  if (withId.length === 0) return null;
  return withId.reduce((best, r) => {
    const t = Number(r.ts) || Number(r.timestamp) || 0;
    const bt = Number(best.ts) || Number(best.timestamp) || 0;
    return t >= bt ? r : best;
  }).sessionId;
}

const GOAL_INTERVIEW = 1;
/** 今日练习时长目标（分钟），展示为「已练分钟 / 120m」 */
const GOAL_PRACTICE_MINUTES = 120;

function practiceGoalLabel(minutes) {
  const m = Math.max(0, Math.floor(Number(minutes) || 0));
  return `${m} / ${GOAL_PRACTICE_MINUTES}m`;
}

export function My() {
  const navigate = useNavigate();
  const [stats, setStats] = useState({
    count: 0,
    maxScore: 0,
    timeStr: '0m',
    streak: 0,
    todayInterviews: 0,
    todayMinutes: 0,
  });
  const [jobCount, setJobCount] = useState(0);
  const [resumeCount, setResumeCount] = useState(0);
  const [notifyOn, setNotifyOn] = useState(() => localStorage.getItem(NOTIFY_KEY) !== '0');
  const [showCollectionsNew, setShowCollectionsNew] = useState(
    () => localStorage.getItem(COLLECTIONS_NEW_KEY) !== '1'
  );

  const refresh = useCallback(() => {
    if (!USE_REAL_PROFILE) return;
    setStats(calcStats());
    setJobCount(getAllJobs().length);
    setResumeCount(Object.keys(getAllResumes()).length);
  }, []);

  useEffect(() => {
    refresh();
    const onFocus = () => refresh();
    window.addEventListener('focus', onFocus);
    return () => window.removeEventListener('focus', onFocus);
  }, [refresh]);

  const profile = useMemo(() => {
    if (USE_REAL_PROFILE) {
      return {
        displayName: '用户',
        avatarLetter: '用',
        jobCount,
        resumeCount,
        bannerInterviewCount: stats.count,
        bannerMaxScore: stats.maxScore,
        bannerPracticeLabel: stats.timeStr,
        bannerStreak: stats.streak,
        todayInterviews: stats.todayInterviews,
        todayPracticeMinutes: stats.todayMinutes,
      };
    }
    return {
      displayName: PROFILE_DEMO.displayName,
      avatarLetter: PROFILE_DEMO.avatarLetter,
      jobCount: PROFILE_DEMO.jobCount,
      resumeCount: PROFILE_DEMO.resumeCount,
      bannerInterviewCount: PROFILE_DEMO.interviewCount,
      bannerMaxScore: PROFILE_DEMO.maxScore,
      bannerPracticeLabel: PROFILE_DEMO.practiceTotalLabel,
      bannerStreak: PROFILE_DEMO.streakDays,
      todayInterviews: PROFILE_DEMO.todayInterviewsDone,
      todayPracticeMinutes: PROFILE_DEMO.todayPracticeMinutes,
    };
  }, [USE_REAL_PROFILE, jobCount, resumeCount, stats]);

  const interviewPct = Math.min(100, (profile.todayInterviews / GOAL_INTERVIEW) * 100);
  const timePct = Math.min(100, (profile.todayPracticeMinutes / GOAL_PRACTICE_MINUTES) * 100);
  const goalInProgress =
    profile.todayInterviews < GOAL_INTERVIEW || profile.todayPracticeMinutes < GOAL_PRACTICE_MINUTES;

  const toggleNotify = () => {
    const next = !notifyOn;
    setNotifyOn(next);
    localStorage.setItem(NOTIFY_KEY, next ? '1' : '0');
  };

  const goCollections = () => {
    localStorage.setItem(COLLECTIONS_NEW_KEY, '1');
    setShowCollectionsNew(false);
    navigate(ROUTES.MY_COLLECTIONS);
  };

  const goReport = () => {
    const records = getRecords();
    const sid = latestReportSessionId(records);
    if (sid) {
      navigate(ROUTES.REPORT.replace(':sessionId', sid));
    } else {
      navigate(ROUTES.INTERVIEW_RECORDS);
    }
  };

  const handleLogout = () => {
    if (window.confirm('确定退出登录？')) {
      navigate(ROUTES.HOME, { replace: true });
    }
  };

  return (
    <div className={styles.page}>
      <div className={styles.body}>
        <section className={styles.profileBanner}>
          <div className={styles.profileTop}>
            <div className={styles.avatar} aria-hidden>
              <span className={styles.avatarLetter}>{profile.avatarLetter}</span>
            </div>
            <div>
              <div className={styles.profileName}>{profile.displayName}</div>
              <div className={styles.profileTags}>
                <span className={styles.profileTag}>{profile.jobCount} 个岗位</span>
                <span className={styles.profileTag}>{profile.resumeCount} 份简历</span>
              </div>
            </div>
          </div>
          <div className={styles.bannerStats}>
            <div className={styles.bstat}>
              <div className={styles.bstatNum}>{profile.bannerInterviewCount}</div>
              <div className={styles.bstatLabel}>面试次数</div>
            </div>
            <div className={styles.bstat}>
              <div className={styles.bstatNum}>{profile.bannerMaxScore}</div>
              <div className={styles.bstatLabel}>最高得分</div>
            </div>
            <div className={styles.bstat}>
              <div className={styles.bstatNum}>{profile.bannerPracticeLabel}</div>
              <div className={styles.bstatLabel}>练习时长</div>
            </div>
            <div className={styles.bstat}>
              <div className={styles.bstatNum}>{profile.bannerStreak}</div>
              <div className={styles.bstatLabel}>连续天数</div>
            </div>
          </div>
        </section>

        <section className={styles.goalCard}>
          <div className={styles.goalHeader}>
            <span className={styles.goalTitle}>今日目标</span>
            <span className={styles.goalBadge}>{goalInProgress ? '进行中' : '已完成'}</span>
          </div>
          <div className={styles.goalRow}>
            <span className={styles.goalRowLabel}>完成面试</span>
            <div className={styles.goalBarWrap}>
              <div className={styles.goalBar} style={{ width: `${interviewPct}%` }} />
            </div>
            <span className={styles.goalPct}>
              {profile.todayInterviews} / {GOAL_INTERVIEW}
            </span>
          </div>
          <div className={styles.goalRow}>
            <span className={styles.goalRowLabel}>练习时长</span>
            <div className={styles.goalBarWrap}>
              <div className={styles.goalBar} style={{ width: `${timePct}%` }} />
            </div>
            <span className={styles.goalPct}>
              {practiceGoalLabel(profile.todayPracticeMinutes)}
            </span>
          </div>
        </section>

        <section className={styles.menuCard}>
          <button
            type="button"
            className={styles.menuItem}
            onClick={() => navigate(ROUTES.JOB_MANAGEMENT)}
          >
            <div className={`${styles.menuIcon} ${styles.menuIconDark}`} aria-hidden>
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <rect x="2" y="2" width="7" height="7" rx="2" fill="#fff" />
                <rect x="11" y="2" width="7" height="7" rx="2" fill="rgba(255,255,255,0.35)" />
                <rect x="2" y="11" width="7" height="7" rx="2" fill="rgba(255,255,255,0.35)" />
                <rect x="11" y="11" width="7" height="7" rx="2" fill="rgba(255,255,255,0.35)" />
              </svg>
            </div>
            <div className={styles.menuText}>
              <div className={styles.menuTitle}>岗位管理</div>
              <div className={styles.menuDesc}>管理面试岗位与简历</div>
            </div>
            <div className={styles.menuRight}>
              <span className={styles.menuCount}>{profile.jobCount}</span>
              <span className={styles.menuArrow}>›</span>
            </div>
          </button>

          <button
            type="button"
            className={styles.menuItem}
            onClick={() => navigate(ROUTES.INTERVIEW_RECORDS)}
          >
            <div className={styles.menuIcon} aria-hidden>
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <rect
                  x="3"
                  y="1"
                  width="14"
                  height="18"
                  rx="2.5"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  fill="none"
                />
                <rect x="6" y="6" width="8" height="1.5" rx="0.75" fill="currentColor" />
                <rect x="6" y="9.5" width="8" height="1.5" rx="0.75" fill="currentColor" />
                <rect x="6" y="13" width="5" height="1.5" rx="0.75" fill="currentColor" />
              </svg>
            </div>
            <div className={styles.menuText}>
              <div className={styles.menuTitle}>面试记录</div>
              <div className={styles.menuDesc}>回顾历史面试表现</div>
            </div>
            <div className={styles.menuRight}>
              <span className={styles.menuArrow}>›</span>
            </div>
          </button>

          <button type="button" className={styles.menuItem} onClick={goCollections}>
            <div className={styles.menuIcon} aria-hidden>
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path
                  d="M10 2 L12.2 7.5 L18 8 L13.8 12 L15.2 18 L10 15 L4.8 18 L6.2 12 L2 8 L7.8 7.5 Z"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  fill="none"
                  strokeLinejoin="round"
                />
              </svg>
            </div>
            <div className={styles.menuText}>
              <div className={styles.menuTitle}>我的收藏</div>
              <div className={styles.menuDesc}>收藏的面试题与回答</div>
            </div>
            <div className={styles.menuRight}>
              {showCollectionsNew && <span className={styles.menuNew}>NEW</span>}
              <span className={styles.menuArrow}>›</span>
            </div>
          </button>

          <button type="button" className={styles.menuItem} onClick={goReport}>
            <div className={styles.menuIcon} aria-hidden>
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <circle cx="10" cy="10" r="8" stroke="currentColor" strokeWidth="1.5" fill="none" />
                <path
                  d="M10 5 L10 10 L14 13"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                />
              </svg>
            </div>
            <div className={styles.menuText}>
              <div className={styles.menuTitle}>AI 分析报告</div>
              <div className={styles.menuDesc}>查看能力雷达与提升建议</div>
            </div>
            <div className={styles.menuRight}>
              <span className={styles.menuArrow}>›</span>
            </div>
          </button>
        </section>

        <section className={styles.settingsCard}>
          <button type="button" className={styles.settingItem} onClick={toggleNotify}>
            <div className={styles.settingLeft}>
              <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden>
                <path
                  d="M9 1 L10.5 4 L14 3.5 L14 7 L17 9 L14 11 L14 14.5 L10.5 14 L9 17 L7.5 14 L4 14.5 L4 11 L1 9 L4 7 L4 3.5 L7.5 4 Z"
                  stroke="#888"
                  strokeWidth="1.3"
                  fill="none"
                />
                <circle cx="9" cy="9" r="2.5" stroke="#888" strokeWidth="1.3" fill="none" />
              </svg>
              <span className={styles.settingLabel}>通知提醒</span>
            </div>
            <div className={`${styles.toggle} ${notifyOn ? styles.toggleOn : ''}`} aria-hidden />
          </button>
          <button type="button" className={styles.settingItem}>
            <div className={styles.settingLeft}>
              <svg width="18" height="18" viewBox="0 0 18 18" fill="none" aria-hidden>
                <circle cx="9" cy="9" r="7.5" stroke="#888" strokeWidth="1.3" fill="none" />
                <ellipse cx="9" cy="9" rx="3" ry="7.5" stroke="#888" strokeWidth="1.3" fill="none" />
                <line x1="1.5" y1="9" x2="16.5" y2="9" stroke="#888" strokeWidth="1.3" />
              </svg>
              <span className={styles.settingLabel}>语言</span>
            </div>
            <div className={styles.settingValueRow}>
              <span className={styles.settingValue}>简体中文</span>
              <span className={styles.settingChevron}>›</span>
            </div>
          </button>
        </section>

        <button type="button" className={styles.logoutBtn} onClick={handleLogout}>
          退出登录
        </button>
      </div>
    </div>
  );
}
