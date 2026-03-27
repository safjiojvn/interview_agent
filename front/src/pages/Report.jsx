import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { PageHeader } from '../components/PageHeader';
import { ROUTES } from '../config';
import { getEvaluation, downloadReportMarkdown } from '../api/interview';
import { Button } from '../components/Button';
import { getResumeByJobId as getResumeJson } from '../utils/resumeStorage';
import { getResumeBlob } from '../utils/resumeIdb';
import styles from './Report.module.css';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8000';

function RadarChart({ data, title, color = '#6366f1', size = 200 }) {
  if (!data || Object.keys(data).length === 0) {
    return <div className={styles.radarPlaceholder}>暂无数据</div>;
  }

  const labels = Object.keys(data);
  const values = Object.values(data);
  const n = labels.length;
  const center = size / 2;
  const maxRadius = (size / 2) - 30;
  const step = (2 * Math.PI) / n;
  const startAngle = -Math.PI / 2;

  const getPoint = (value, index, radius = maxRadius) => {
    const angle = startAngle + index * step;
    const r = (value / 10) * radius;
    return {
      x: center + r * Math.cos(angle),
      y: center + r * Math.sin(angle),
    };
  };

  const getLabelPoint = (index) => {
    const angle = startAngle + index * step;
    const r = maxRadius + 20;
    return {
      x: center + r * Math.cos(angle),
      y: center + r * Math.sin(angle),
    };
  };

  const getPolygonPoints = () => {
    return values.map((v, i) => {
      const p = getPoint(v, i);
      return `${p.x},${p.y}`;
    }).join(' ');
  };

  const gridLevels = [0.2, 0.4, 0.6, 0.8, 1];

  return (
    <div className={styles.radarWrapper}>
      <div className={styles.radarTitle}>{title}</div>
      <svg width={size} height={size} className={styles.radarSvg}>
        {gridLevels.map((level, i) => {
          const gridPoints = labels.map((_, j) => {
            const p = getPoint(10, j, maxRadius * level);
            return `${p.x},${p.y}`;
          }).join(' ');
          return (
            <polygon
              key={i}
              points={gridPoints}
              fill="none"
              stroke="rgba(150,150,150,0.2)"
              strokeWidth="1"
            />
          );
        })}

        {labels.map((_, i) => {
          const p1 = getPoint(10, i);
          return (
            <line
              key={i}
              x1={center}
              y1={center}
              x2={p1.x}
              y2={p1.y}
              stroke="rgba(150,150,150,0.2)"
              strokeWidth="1"
            />
          );
        })}

        <polygon
          points={getPolygonPoints()}
          fill={color}
          fillOpacity="0.3"
          stroke={color}
          strokeWidth="2"
        />

        {values.map((v, i) => {
          const p = getPoint(v, i);
          return (
            <circle
              key={i}
              cx={p.x}
              cy={p.y}
              r="4"
              fill={color}
            />
          );
        })}
      </svg>

      <div className={styles.radarLabels}>
        {labels.map((label, i) => {
          const p = getLabelPoint(i);
          const labelText = {
            language_core: '语言核心',
            data_structure_algorithm: '数据结构算法',
            system_design: '系统设计',
            network_concurrency: '网络并发',
            engineering_tools: '工程工具',
            self_awareness: '自我认知',
            learning_ability: '学习能力',
            project_retrospective: '项目复盘',
            teamwork: '团队协作',
            stress_resistance: '抗压能力',
          }[label] || label;

          const labelValue = values[i];
          return (
            <div
              key={i}
              className={styles.radarLabel}
              style={{
                left: p.x,
                top: p.y,
                transform: 'translate(-50%, -50%)',
              }}
            >
              <span className={styles.radarLabelText}>{labelText}</span>
              <span className={styles.radarLabelScore}>{labelValue}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function Report() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [progress, setProgress] = useState(0); // 0=未开始，60=第一阶段，90=慢爬，100=完成
  const [error, setError] = useState('');
  const [resumeModal, setResumeModal] = useState({ open: false, url: null, name: '' });
  const [resumeRecord, setResumeRecord] = useState(null);

  const jobId = sessionStorage.getItem('interview_job_id');

  // 进度模拟：0 → 60 → 慢爬到90 → API回来100
  useEffect(() => {
    if (!sessionId) return;

    // 阶段1：瞬间拉到60%
    setProgress(60);

    // 阶段2：慢爬到90%
    const crawlTimer = setInterval(() => {
      setProgress((p) => {
        if (p >= 90) {
          clearInterval(crawlTimer);
          return 90;
        }
        return p + 1;
      });
    }, 280);

    // 阶段3：API响应后跳到100%，显示报告
    getEvaluation(sessionId)
      .then((res) => {
        clearInterval(crawlTimer);
        setProgress(100);
        setTimeout(() => setData(res), 350); // 等动画显示100%后再展示报告
      })
      .catch((err) => {
        clearInterval(crawlTimer);
        setError(err.message || '获取报告失败');
        setProgress(100);
        setTimeout(() => setData(null), 350);
      });

    return () => clearInterval(crawlTimer);
  }, [sessionId]);

  useEffect(() => {
    if (!jobId) return;
    const record = getResumeJson(jobId);
    setResumeRecord(record);
  }, [jobId]);

  useEffect(() => {
    return () => {
      if (resumeModal.url) {
        URL.revokeObjectURL(resumeModal.url);
      }
    };
  }, [resumeModal.url]);

  const handleDownloadMarkdown = () => {
    if (!sessionId) return;
    downloadReportMarkdown(sessionId);
  };

  const handleOpenResume = async () => {
    if (!resumeRecord?.blobId) return;

    const blob = await getResumeBlob(resumeRecord.blobId);
    if (!blob) {
      alert('简历文件未找到，请重新上传。');
      return;
    }
    const url = URL.createObjectURL(blob);
    setResumeModal({ open: true, url, name: resumeRecord.fileName || '简历' });
  };

  const handleCloseResumeModal = () => {
    if (resumeModal.url) {
      URL.revokeObjectURL(resumeModal.url);
    }
    setResumeModal({ open: false, url: null, name: '' });
  };

  const isLoading = data === null && progress < 100;

  if (isLoading) {
    return (
      <div className={styles.page}>
        <PageHeader title="测评综合报告" />
        <div className={styles.loadingWrap}>
          <p className={styles.loadingTitle}>
            {progress < 60 ? '正在生成测评报告' : progress < 100 ? '正在生成报告' : '报告生成完成'}
          </p>
          <p className={styles.loadingSub}>
            {progress < 60
              ? 'AI 正在读取面试记录…'
              : progress < 90
              ? '正在综合分析各项能力…'
              : '即将为您呈现报告'}
          </p>
          <div className={styles.loadingTrack}>
            <div
              className={`${styles.loadingFill} ${progress >= 100 ? styles.loadingFillDone : ''}`}
              style={{ width: `${progress}%` }}
            />
          </div>
          <span className={styles.loadingPercent}>{progress}%</span>
        </div>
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
  const technicalRadar = data.technical_radar || {};
  const nonTechnicalRadar = data.non_technical_radar || {};
  const abilityAnalysis = data.ability_analysis || {};
  const dimensionCommentary = data.dimension_commentary || {};
  const interviewReplay = data.interview_replay || [];
  const finalSummary = data.final_summary || {};

  const labelText = (key) => ({
    language_core: '语言核心',
    data_structure_algorithm: '数据结构算法',
    system_design: '系统设计',
    network_concurrency: '网络并发',
    engineering_tools: '工程工具',
    self_awareness: '自我认知',
    learning_ability: '学习能力',
    project_retrospective: '项目复盘',
    teamwork: '团队协作',
    stress_resistance: '抗压能力',
  }[key] || key);

  const hasResume = !!(resumeRecord?.blobId);

  return (
    <div className={styles.page}>
      <PageHeader
        title="测评综合报告"
        right={
          data.report_markdown && (
            <button type="button" onClick={handleDownloadMarkdown}>
              下载报告
            </button>
          )
        }
      />

      <div className={styles.hero}>
        <div className={styles.heroLabel}>综合得分</div>
        <div className={styles.heroScore}>{score}</div>
        <div className={styles.heroSub}>满分 100 分</div>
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
        {data.jd && (
          <details className={styles.jdDetails}>
            <summary className={styles.jdSummary}>查看岗位描述</summary>
            <p className={styles.jdText}>{data.jd}</p>
          </details>
        )}
        <h3 className={styles.sectionTitle}>技术能力雷达</h3>
        <RadarChart data={technicalRadar} title="" color="#6366f1" size={260} />
      </section>

      <section className={styles.section}>
        <h3 className={styles.sectionTitle}>非技术能力雷达</h3>
        <RadarChart data={nonTechnicalRadar} title="" color="#22c55e" size={260} />
      </section>

      {dimensionCommentary.technical_overview && (
        <section className={styles.section}>
          <h3 className={styles.sectionTitle}>技术能力分析</h3>
          <p className={styles.commentary}>{dimensionCommentary.technical_overview}</p>
          {abilityAnalysis.technical && Object.keys(abilityAnalysis.technical).length > 0 && (
            <div className={styles.abilityList}>
              {Object.entries(abilityAnalysis.technical).map(([key, value]) => (
                <div key={key} className={styles.abilityItem}>
                  <span className={styles.abilityKey}>{labelText(key)}:</span>
                  <span className={styles.abilityValue}>{value}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {dimensionCommentary.non_technical_overview && (
        <section className={styles.section}>
          <h3 className={styles.sectionTitle}>非技术能力分析</h3>
          <p className={styles.commentary}>{dimensionCommentary.non_technical_overview}</p>
          {abilityAnalysis.non_technical && Object.keys(abilityAnalysis.non_technical).length > 0 && (
            <div className={styles.abilityList}>
              {Object.entries(abilityAnalysis.non_technical).map(([key, value]) => (
                <div key={key} className={styles.abilityItem}>
                  <span className={styles.abilityKey}>{labelText(key)}:</span>
                  <span className={styles.abilityValue}>{value}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {interviewReplay.length > 0 && (
        <section className={styles.section}>
          <h3 className={styles.sectionTitle}>面试问答复盘</h3>
          <div className={styles.replayList}>
            {interviewReplay.map((item, index) => {
              const scoreNum = typeof item.score === 'number' ? item.score : Number(item.score);
              const scoreSafe = Number.isFinite(scoreNum) ? scoreNum : null;
              const scorePct = scoreSafe === null ? 0 : Math.max(0, Math.min(100, scoreSafe));

              return (
                <div key={index} className={styles.replayItem}>
                <div className={styles.replayTopRow}>
                  <div className={styles.replayTopLeft}>
                    <div className={styles.replayQuestion}>
                      <span className={styles.replayLabel}>题目:</span>
                      <span>{item.question}</span>
                    </div>
                    <div className={styles.replayAnswer}>
                      <span className={styles.replayLabel}>回答摘要:</span>
                      <span>{item.answer_summary}</span>
                    </div>
                  </div>
                  <div className={styles.replayTopRight}>
                    <div className={styles.scoreBarWrap} aria-label={`得分 ${item.score ?? '-'}`}>
                      <div className={styles.scoreBarTrack}>
                        <div className={styles.scoreBarFill} style={{ width: `${scorePct}%` }} />
                      </div>
                      <div className={styles.scoreBarText}>{item.score ?? '-'}</div>
                    </div>
                  </div>
                </div>

                <details className={styles.detailDetails}>
                  <summary className={styles.detailSummary}>查看出题分析</summary>
                  <div className={styles.replayDetails}>
                    <div className={styles.replayField}>
                      <span className={styles.replayLabel}>改进建议:</span>
                      <span>{item.improvement_suggestion || '-'}</span>
                    </div>
                    <div className={styles.replayField}>
                      <span className={styles.replayLabel}>详细评价:</span>
                      <span>{item.evaluation || '-'}</span>
                    </div>
                    <div className={styles.replayField}>
                      <span className={styles.replayLabel}>参考回答:</span>
                      <span>{item.optimization_note || '-'}</span>
                    </div>
                  </div>
                </details>
              </div>
              );
            })}
          </div>
        </section>
      )}

      {finalSummary.total_comment && (
        <section className={styles.section}>
          <h3 className={styles.sectionTitle}>综合评语</h3>
          <p className={styles.summaryText}>{finalSummary.total_comment}</p>
        </section>
      )}

      {finalSummary.improvement_suggestions && (
        <section className={styles.section}>
          <h3 className={styles.sectionTitle}>提升建议</h3>
          <p className={styles.suggestionsText}>{finalSummary.improvement_suggestions}</p>
        </section>
      )}

      <div className={styles.cta}>
        <Button fullWidth primary onClick={() => navigate(ROUTES.HOME)}>
          再练一次
        </Button>
      </div>

      {/* 简历预览模态框 */}
      {resumeModal.open && (
        <div className={styles.modalOverlay} onClick={handleCloseResumeModal}>
          <div className={styles.modalContent} onClick={(e) => e.stopPropagation()}>
            <div className={styles.modalHeader}>
              <span className={styles.modalTitle}>{resumeModal.name}</span>
              <button
                type="button"
                className={styles.modalClose}
                onClick={handleCloseResumeModal}
              >
                ×
              </button>
            </div>
            <div className={styles.modalBody}>
              <iframe
                src={resumeModal.url}
                className={styles.resumeIframe}
                title={resumeModal.name}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
