import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../config';
import styles from './InterviewRecords.module.css';

const MOCK_RECORDS = [
  { id: 's1', title: '高级前端开发中心 - 字节跳动模', date: '2026年01月25日 14:30', tags: ['视频面试', '50门真题库'], score: 88 },
  { id: 's2', title: 'Node.js 高性能开发专项练', date: '2026年01月20日 09:15', tags: ['语音面试', '后端专项'], score: 75 },
  { id: 's3', title: '测试实习生通用能力测评', date: '2026年01月15日 20:00', tags: ['视频面试'], score: 62 },
];

export function InterviewRecords() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');
  const records = MOCK_RECORDS.filter(
    (r) => !search.trim() || r.title.includes(search) || r.tags.some((t) => t.includes(search)),
  );

  const handleViewReport = (sessionId) => {
    navigate(ROUTES.REPORT.replace(':sessionId', sessionId));
  };

  return (
    <div className={styles.page}>
      <header className={styles.subTopbar}>
        <button type="button" className={styles.backBtn} onClick={() => navigate(ROUTES.MY)}>
          <span className={styles.backArrow}>‹</span>
          <span className={styles.backText}>返回</span>
        </button>
        <h1 className={styles.subTitle}>面试记录</h1>
        <span className={styles.topSpacer} aria-hidden />
      </header>

      <div className={styles.searchWrap}>
        <span className={styles.searchIcon} aria-hidden>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="11" cy="11" r="7" stroke="currentColor" strokeWidth="2" />
            <path d="M16.5 16.5 21 21" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
        </span>
        <input
          type="text"
          placeholder="搜索记录"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className={styles.search}
        />
      </div>

      <div className={styles.list}>
        {records.map((r) => (
          <div key={r.id} className={styles.card}>
            <div className={styles.cardTitle}>{r.title}</div>
            <div className={styles.cardMeta}>{r.date}</div>
            <div className={styles.tags}>
              {r.tags.map((t) => (
                <span key={t} className={styles.tag}>
                  {t}
                </span>
              ))}
            </div>
            <div className={styles.cardFooter}>
              <span className={styles.score}>{r.score} 分</span>
              <button type="button" className={styles.reportBtn} onClick={() => handleViewReport(r.id)}>
                查看详情报告
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
