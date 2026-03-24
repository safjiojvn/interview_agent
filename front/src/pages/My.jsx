import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../config';
import { getAllJobs } from '../utils/jobStorage';
import { getAllResumes } from '../utils/resumeStorage';
import styles from './My.module.css';

// 面试记录 storage key
const RECORDS_KEY = 'offer_pp_interview_records';

function getRecords() {
  try {
    return JSON.parse(localStorage.getItem(RECORDS_KEY) || '[]');
  } catch {
    return [];
  }
}

function calcStats() {
  const records = getRecords();
  const count = records.length;
  const maxScore = records.reduce((max, r) => Math.max(max, r.score || 0), 0);
  const totalMinutes = records.reduce((sum, r) => sum + (r.durationMinutes || 0), 0);
  let hours = Math.floor(totalMinutes / 60);
  let mins = totalMinutes % 60;
  const timeStr = hours > 0 ? `${hours}h${mins > 0 ? mins + 'm' : ''}` : `${mins}m`;
  return { count, maxScore, timeStr };
}

const MENUS = [
  {
    path: ROUTES.JOB_MANAGEMENT,
    label: '岗位管理',
    desc: '管理面试岗位与简历',
    svgPath: 'M3 7h18M3 12h18M3 17h18',
  },
  {
    path: ROUTES.INTERVIEW_RECORDS,
    label: '面试记录',
    desc: '回顾历史面试表现',
    svgPath: 'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2',
  },
  {
    path: ROUTES.MY_COLLECTIONS,
    label: '我的收藏',
    desc: '收藏的面试题与回答',
    svgPath: 'M5 5a2 2 0 012-2h10a2 2 0 012 2v16l-7-3.5L5 21V5z',
  },
];

export function My() {
  const navigate = useNavigate();
  const [stats, setStats] = useState({ count: 0, maxScore: 0, timeStr: '0m' });
  const [jobCount, setJobCount] = useState(0);
  const [resumeCount, setResumeCount] = useState(0);

  useEffect(() => {
    setStats(calcStats());
    setJobCount(getAllJobs().length);
    setResumeCount(Object.keys(getAllResumes()).length);
  }, []);

  return (
    <div className={styles.page}>
      {/* 用户信息 */}
      <header className={styles.header}>
        <div className={styles.avatar}>
          <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
            <path d="M20 21v-2a4 4 0 00-4-4H8a4 4 0 00-4 4v2" strokeLinecap="round" strokeLinejoin="round"/>
            <circle cx="12" cy="7" r="4"/>
          </svg>
        </div>
        <div className={styles.userInfo}>
          <span className={styles.name}>用户</span>
          <span className={styles.sub}>{jobCount} 个岗位 · {resumeCount} 份简历</span>
        </div>
      </header>

      {/* 统计卡片 */}
      <div className={styles.stats}>
        <div className={styles.stat}>
          <span className={styles.statValue}>{stats.count}</span>
          <span className={styles.statLabel}>面试次数</span>
        </div>
        <div className={styles.statDivider} />
        <div className={styles.stat}>
          <span className={styles.statValue}>{stats.maxScore}</span>
          <span className={styles.statLabel}>最高得分</span>
        </div>
        <div className={styles.statDivider} />
        <div className={styles.stat}>
          <span className={styles.statValue}>{stats.timeStr}</span>
          <span className={styles.statLabel}>练习时长</span>
        </div>
      </div>

      {/* 菜单列表 */}
      <div className={styles.menu}>
        {MENUS.map((m) => (
          <button
            key={m.path}
            type="button"
            className={styles.menuItem}
            onClick={() => navigate(m.path)}
          >
            <span className={styles.menuIcon}>
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <path d={m.svgPath} />
              </svg>
            </span>
            <span className={styles.menuText}>
              <span className={styles.menuLabel}>{m.label}</span>
              <span className={styles.menuDesc}>{m.desc}</span>
            </span>
            <span className={styles.menuArrow}>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <path d="M9 18l6-6-6-6" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
            </span>
          </button>
        ))}
      </div>
    </div>
  );
}
