import { useNavigate, useLocation } from 'react-router-dom';
import { ROUTES } from '../config';
import { getJobById } from '../utils/jobStorage';
import styles from './PresetJobStaticBackend.module.css';

const REQUIREMENTS = [
  { num: 1, text: '设计并实现高并发、高可用的后端服务，保障系统稳定性' },
  { num: 2, text: '数据库设计与性能优化，熟悉 MySQL、Redis 等常用组件' },
  { num: 3, text: '参与系统架构设计，推动技术方案落地与代码质量提升' },
  { num: 4, text: '熟悉微服务架构，有 Spring Boot / Go 等框架使用经验' },
];

const AI_TIPS = [
  '重点复习分布式系统设计，如 CAP 理论、一致性协议',
  '准备 2-3 个高并发场景的项目案例，用 STAR 法则组织',
  '熟悉常见算法题：链表、树、动态规划是高频考点',
];

/**
 * 预设「后端开发工程师」岗位详情：与设计稿「屏幕3：岗位详情」完整版一致（写死展示）。
 */
export function PresetJobStaticBackend() {
  const navigate = useNavigate();
  const location = useLocation();
  const routeJobId = location.state?.jobId;
  const activeJob = getJobById(routeJobId || 'backend') || getJobById('backend');

  const handleStartInterview = () => {
    if (activeJob) {
      sessionStorage.setItem('selected_job', JSON.stringify(activeJob));
    }
    sessionStorage.setItem('interview_type', 'voice');
    sessionStorage.setItem('pressure_mode', 'normal');
    sessionStorage.setItem('interview_mode', 'full');
    sessionStorage.setItem('interview_language', 'chinese');
    navigate(ROUTES.INTERVIEW);
  };

  return (
    <div className={styles.page}>
      <header className={styles.subTopbar}>
        <button type="button" className={styles.backBtn} onClick={() => navigate(ROUTES.JOB_MANAGEMENT)}>
          <span className={styles.backArrow}>‹</span>
          <span className={styles.backText}>岗位管理</span>
        </button>
        <h1 className={styles.subTitle}>岗位详情</h1>
        <span className={styles.topSpacer} aria-hidden />
      </header>

      <div className={styles.detailBody}>
        <div className={styles.detailHero}>
          <div className={styles.detailPosName}>后端开发工程师</div>
          <div className={styles.detailTags}>
            <span className={styles.detailTag}>互联网</span>
            <span className={styles.detailTag}>3-5 年经验</span>
            <span className={styles.detailTag}>本科及以上</span>
          </div>
          <div className={styles.detailStats}>
            <div className={styles.dstat}>
              <div className={styles.dstatNum}>8</div>
              <div className={styles.dstatLabel}>面试次数</div>
            </div>
            <div className={styles.dstat}>
              <div className={styles.dstatNum}>82</div>
              <div className={styles.dstatLabel}>最高得分</div>
            </div>
            <div className={styles.dstat}>
              <div className={styles.dstatNum}>96m</div>
              <div className={styles.dstatLabel}>练习时长</div>
            </div>
          </div>
        </div>

        <section className={styles.detailSection}>
          <div className={styles.detailSectionTitle}>岗位要求</div>
          {REQUIREMENTS.map((r) => (
            <div key={r.num} className={styles.reqItem}>
              <div className={styles.reqNum}>{r.num}</div>
              <div className={styles.reqText}>{r.text}</div>
            </div>
          ))}
        </section>

        <section className={styles.resumeSection}>
          <div className={styles.detailSectionTitle}>我的简历</div>
          <div className={styles.resumeRow}>
            <div className={styles.resumeIcon} aria-hidden>
              📄
            </div>
            <div className={styles.resumeInfo}>
              <div className={styles.resumeName}>后端开发工程师简历.pdf</div>
              <div className={styles.resumeMeta}>上传于 2026-03-20 · 2.4 MB</div>
            </div>
            <span className={styles.resumeBadge}>已上传</span>
          </div>
        </section>

        <section className={`${styles.detailSection} ${styles.aiSection}`}>
          <div className={styles.detailSectionTitle}>AI 备考建议</div>
          {AI_TIPS.map((text, i) => (
            <div key={i} className={styles.reqItem}>
              <div className={styles.reqIcon} aria-hidden>
                💡
              </div>
              <div className={styles.reqText}>{text}</div>
            </div>
          ))}
        </section>
      </div>

      <div className={styles.ctaBar}>
        <div className={styles.ctaInner}>
          <button type="button" className={styles.startBtn} onClick={handleStartInterview}>
            开始面试 →
          </button>
        </div>
      </div>
    </div>
  );
}
