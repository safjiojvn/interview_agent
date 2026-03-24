import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { PageHeader } from '../components/PageHeader';
import { ROUTES } from '../config';
import { getEvaluation } from '../api/interview';
import { Button } from '../components/Button';
import { getResumeByJobId } from '../utils/resumeStorage';
import { openResumeWindow } from '../utils/resumeIdb';
import styles from './Report.module.css';

export function Report() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!sessionId) return;
    getEvaluation(sessionId)
      .then(setData)
      .catch((err) => setError(err.message || '获取报告失败'))
      .finally(() => setLoading(false));
  }, [sessionId]);

  if (loading) {
    return (
      <div className={styles.page}>
        <PageHeader title="测评综合报告" />
        <div className={styles.loading}>加载中...</div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className={styles.page}>
        <PageHeader title="测评综合报告" />
        <div className={styles.error}>
          {error || '暂无数据'}
          <br />
          （可先完成一场面试或使用模拟数据）
        </div>
        <Button onClick={() => navigate(ROUTES.MY)}>返回我的</Button>
      </div>
    );
  }

  const score = data.overall_score ?? 0;
  const summary = data.final_summary || {};
  const highlights = data.ability_analysis?.highlights || [summary.total_comment].filter(Boolean);
  const improvements = data.final_summary?.improvement_suggestions || '';

  // 从 sessionStorage 取 jobId，再查简历
  const jobId = sessionStorage.getItem('interview_job_id');
  const resumeRecord = jobId ? getResumeByJobId(jobId) : null;
  const hasResume = !!(resumeRecord?.blobId);

  const handleOpenResume = async () => {
    if (!resumeRecord?.blobId) return;
    await openResumeWindow(resumeRecord.blobId);
  };

  return (
    <div className={styles.page}>
      <PageHeader
        title="测评综合报告"
        right={<button type="button">分享</button>}
      />
      <div className={styles.hero}>
        <div className={styles.heroLabel}>综合得分</div>
        <div className={styles.heroScore}>{score}</div>
        <div className={styles.heroSub}>击败了同岗位 91.5%的候选人</div>
        {hasResume && (
          <button
            type="button"
            className={styles.resumeLink}
            onClick={handleOpenResume}
          >
            查看简历
          </button>
        )}
      </div>
      <section className={styles.section}>
        <h3 className={styles.sectionTitle}>能力维度透视</h3>
        <div className={styles.radarPlaceholder}>
          雷达图（technical_radar / non_technical_radar）
        </div>
      </section>
      <section className={styles.section}>
        <h3 className={styles.sectionTitle}>亮点表现</h3>
        {highlights.length ? (
          highlights.map((text, i) => (
            <div key={i} className={styles.highlight}>
              ✦ {typeof text === 'string' ? text : text.text || ''}
            </div>
          ))
        ) : (
          <p className={styles.empty}>暂无</p>
        )}
      </section>
      <section className={styles.section}>
        <h3 className={styles.sectionTitle}>待改建议</h3>
        {improvements ? (
          <p className={styles.improve}>{improvements}</p>
        ) : (
          <p className={styles.empty}>暂无</p>
        )}
      </section>
      <div className={styles.cta}>
        <Button fullWidth primary onClick={() => navigate(ROUTES.HOME)}>
          再练一次
        </Button>
      </div>
    </div>
  );
}
