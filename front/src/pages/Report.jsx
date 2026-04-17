import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ROUTES } from '../config';
import { getEvaluation, downloadReportMarkdown } from '../api/interview';
import { getResumeByJobId as getResumeJson } from '../utils/resumeStorage';
import { getResumeBlob } from '../utils/resumeIdb';
import styles from './Report.module.css';

const TECH_KEYS = [
  'language_core',
  'data_structure_algorithm',
  'system_design',
  'network_concurrency',
  'engineering_tools',
];

const NON_KEYS = [
  'self_awareness',
  'learning_ability',
  'project_retrospective',
  'teamwork',
  'stress_resistance',
];

const LABEL_TECH = {
  language_core: '语言核心',
  data_structure_algorithm: '数据结构',
  system_design: '系统设计',
  network_concurrency: '网络并发',
  engineering_tools: '工程工具',
};

const LABEL_NON = {
  self_awareness: '自我认知',
  learning_ability: '学习能力',
  project_retrospective: '项目复盘',
  teamwork: '团队协作',
  stress_resistance: '抗压能力',
};

/** 后端 InterviewPhase.value → 中文标签 */
const PHASE_LABEL_MAP = {
  self_intro:           '自我介绍',
  technical_rag:        '技术型',
  technical_project:    '项目型',
  behavioral_rag:       '非技术型',
  behavioral_story:     '情景型',
  completed:             '面试结束',
};

function num(v) {
  const n = Number(v);
  return Number.isFinite(n) ? n : 0;
}

function avgOf(obj, keys) {
  if (!obj || !keys.length) return 0;
  const vals = keys.map((k) => num(obj[k]));
  const s = vals.reduce((a, b) => a + b, 0);
  return vals.length ? s / vals.length : 0;
}

/** 五维雷达 0–100，米色界面风格 */
function PentagonRadar({ values, labelMap, keys }) {
  const cx = 140;
  const cy = 120;
  const maxR = 88;
  const n = keys.length;
  const start = -Math.PI / 2;

  const point = (value, i, radiusScale = 1) => {
    const angle = start + (i * 2 * Math.PI) / n;
    const r = maxR * radiusScale * (num(value) / 100);
    return { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) };
  };

  const outerVertex = (i) => {
    const angle = start + (i * 2 * Math.PI) / n;
    return { x: cx + maxR * Math.cos(angle), y: cy + maxR * Math.sin(angle), angle };
  };

  const gridLevels = [0.35, 0.65, 1];
  const gridPolys = gridLevels.map((lv) =>
    keys
      .map((_, i) => {
        const angle = start + (i * 2 * Math.PI) / n;
        const r = maxR * lv;
        return `${cx + r * Math.cos(angle)},${cy + r * Math.sin(angle)}`;
      })
      .join(' '),
  );

  const dataPoly = keys.map((_, i) => point(values[i], i, 1)).map((p) => `${p.x},${p.y}`).join(' ');

  const labelOuter = (i) => {
    const angle = start + (i * 2 * Math.PI) / n;
    const r = maxR + 13;
    return { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle), angle };
  };

  return (
    <div className={styles.radarScoreWrap}>
      <svg width="100%" height="auto" viewBox="0 0 290 260" className={styles.radarSvgFit}>
        {gridPolys.map((pts, idx) => (
          <polygon key={idx} points={pts} fill="none" stroke="#e0dcd6" strokeWidth="1" />
        ))}
        {keys.map((_, i) => {
          const o = outerVertex(i);
          return (
            <line
              key={i}
              x1={cx}
              y1={cy}
              x2={o.x}
              y2={o.y}
              stroke="#e0dcd6"
              strokeWidth="1"
            />
          );
        })}
        <polygon
          points={dataPoly}
          fill="rgba(26,26,26,0.1)"
          stroke="#1a1a1a"
          strokeWidth="1.5"
        />
        {keys.map((_, i) => {
          const p = point(values[i], i, 1);
          return <circle key={i} cx={p.x} cy={p.y} r="3" fill="#1a1a1a" />;
        })}
        {keys.map((k, i) => {
          const lp = labelOuter(i);
          const label = labelMap[k] || k;
          const anchor =
            Math.abs(lp.x - cx) < 8 ? 'middle' : lp.x > cx ? 'start' : 'end';
          const dy = lp.y < cy - 20 ? -2 : lp.y > cy + 20 ? 12 : 4;
          return (
            <text
              key={`l-${k}`}
              x={lp.x}
              y={lp.y}
              textAnchor={anchor}
              fontSize="11"
              fill="#999"
              dy={dy}
            >
              {label}
            </text>
          );
        })}
        {keys.map((k, i) => {
          const p = point(values[i], i, 1);
          const sc = num(values[i]).toFixed(1);
          return (
            <text
              key={`s-${k}`}
              x={p.x}
              y={p.y}
              dy="-8"
              textAnchor="middle"
              fontSize="10"
              fontWeight="700"
              fill="#1a1a1a"
            >
              {sc}
            </text>
          );
        })}
      </svg>
    </div>
  );
}

export function Report() {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [resumeModal, setResumeModal] = useState({ open: false, url: null, name: '' });
  const [resumeRecord, setResumeRecord] = useState(null);
  const [slideIndex, setSlideIndex] = useState(0);
  const [techDimOpen, setTechDimOpen] = useState(false);
  const [nonDimOpen, setNonDimOpen] = useState(false);
  const [answerOpen, setAnswerOpen] = useState({});
  /** 追问展开折叠态：key = `${qIdx}-${sIdx}` */
  const [segOpen, setSegOpen] = useState({});
  /** 左右滑动翻页：存最新 slideIndex 避免闭包陷阱 */
  const swipeRef = useRef(null);
  const slideIdxRef = useRef(0);

  /** 从面试过程 sessionStorage 读取 phase 标签序列 */
  const phaseLabels = useMemo(() => {
    try {
      const raw = sessionStorage.getItem('interview_phase_labels');
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  }, []);

  const jobId = sessionStorage.getItem('interview_job_id');

  const jobName = useMemo(() => {
    try {
      const raw = sessionStorage.getItem('selected_job');
      if (raw) {
        const j = JSON.parse(raw);
        if (j?.name) return j.name;
      }
    } catch {
      /* ignore */
    }
    if (jobId) {
      const r = getResumeJson(jobId);
      if (r?.jobTitle) return r.jobTitle;
    }
    return '应聘岗位';
  }, [jobId]);

  const topTags = useMemo(() => {
    if (!data) return [];
    const tr = data.technical_radar || {};
    const nr = data.non_technical_radar || {};
    const pairs = [
      ...TECH_KEYS.map((k) => ({ k: LABEL_TECH[k] || k, v: num(tr[k]) })),
      ...NON_KEYS.map((k) => ({ k: LABEL_NON[k] || k, v: num(nr[k]) })),
    ];
    pairs.sort((a, b) => b.v - a.v);
    const seen = new Set();
    const out = [];
    for (const p of pairs) {
      if (seen.has(p.k)) continue;
      seen.add(p.k);
      out.push(`${p.k} ★`);
      if (out.length >= 4) break;
    }
    return out;
  }, [data]);

  useEffect(() => {
    setSlideIndex(0);
  }, [sessionId]);

  useEffect(() => {
    if (!sessionId) return;
    setProgress(60);
    const crawlTimer = setInterval(() => {
      setProgress((p) => {
        if (p >= 90) {
          clearInterval(crawlTimer);
          return 90;
        }
        return p + 1;
      });
    }, 280);

    getEvaluation(sessionId)
      .then((res) => {
        clearInterval(crawlTimer);
        setProgress(100);
        setTimeout(() => setData(res), 350);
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
    setResumeRecord(getResumeJson(jobId));
  }, [jobId]);

  useEffect(() => {
    return () => {
      if (resumeModal.url) URL.revokeObjectURL(resumeModal.url);
    };
  }, [resumeModal.url]);

  const handleDownload = useCallback(() => {
    if (!sessionId) return;
    downloadReportMarkdown(sessionId);
  }, [sessionId]);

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
    if (resumeModal.url) URL.revokeObjectURL(resumeModal.url);
    setResumeModal({ open: false, url: null, name: '' });
  };

  const isLoading = data === null;

  if (isLoading) {
    return (
      <div className={styles.page}>
        <div className={styles.shell}>
          <header className={styles.topbar}>
            <button type="button" className={styles.topbarBack} onClick={() => navigate(-1)}>
              ‹
            </button>
            <h1 className={styles.topbarTitle}>面试评估报告</h1>
            <span className={styles.topbarRight} />
          </header>
          <div className={styles.loadingWrap}>
            <p className={styles.loadingTitle}>
              {progress < 100 ? '正在生成面试评估报告' : '报告生成完成'}
            </p>
            <p className={styles.loadingSub}>正在汇总得分、雷达与各题复盘…</p>
            <div className={styles.loadingTrack}>
              <div
                className={`${styles.loadingFill} ${progress >= 100 ? styles.loadingFillDone : ''}`}
                style={{ width: `${progress}%` }}
              />
            </div>
            <span className={styles.loadingPercent}>{progress}%</span>
          </div>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className={styles.page}>
        <div className={styles.shell}>
          <header className={styles.topbar}>
            <button type="button" className={styles.topbarBack} onClick={() => navigate(ROUTES.MY)}>
              ‹
            </button>
            <h1 className={styles.topbarTitle}>面试评估报告</h1>
            <span className={styles.topbarRight} />
          </header>
          <div className={styles.error}>{error || '暂无数据'}</div>
          <button type="button" className={styles.downloadBtn} onClick={() => navigate(ROUTES.HOME)}>
            返回
          </button>
        </div>
      </div>
    );
  }

  const technicalRadar = data.technical_radar || {};
  const nonTechnicalRadar = data.non_technical_radar || {};
  const abilityAnalysis = data.ability_analysis || { technical: {}, non_technical: {} };
  const dimensionCommentary = data.dimension_commentary || {};
  const interviewReplay = data.interview_replay || [];
  const finalSummary = data.final_summary || {};

  const techVals = TECH_KEYS.map((k) => num(technicalRadar[k])*10);
  const nonVals = NON_KEYS.map((k) => num(nonTechnicalRadar[k])*10);

  const techAvg = avgOf(technicalRadar, TECH_KEYS).toFixed(1);
  const nonAvg = avgOf(nonTechnicalRadar, NON_KEYS).toFixed(1);
  const overallScore = num(data.overall_score);
  const overviewText =
    [dimensionCommentary.technical_overview, dimensionCommentary.non_technical_overview]
      .filter(Boolean)
      .join('\n\n') || finalSummary.total_comment || '暂无总体评价。';

  const questionCount = data.question_count || interviewReplay.length;
  const slideCount = 1 + interviewReplay.length + 1;

  const goSlide = (n) => {
    const next = Math.max(0, Math.min(slideCount - 1, n));
    slideIdxRef.current = next;
    setSlideIndex(next);
  };

  const toggleAnswer = (idx) => {
    setAnswerOpen((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  const hasResume = !!(resumeRecord?.blobId);

  return (
    <div className={styles.page}>
      <div className={styles.shell}>
        <header className={styles.topbar}>
          <button type="button" className={styles.topbarBack} onClick={() => navigate(-1)}>
            ‹
          </button>
          <h1 className={styles.topbarTitle}>面试评估报告</h1>
        </header>

        <div className={styles.dots}>
          {Array.from({ length: slideCount }).map((_, i) => (
            <button
              key={i}
              type="button"
              className={i === slideIndex ? styles.dotActive : styles.dot}
              onClick={() => goSlide(i)}
              aria-label={`第 ${i + 1} 页`}
            />
          ))}
        </div>

        <div
          className={styles.slidesWrap}
          ref={swipeRef}
          onTouchStart={(e) => {
            swipeRef.current._tX = e.touches[0].clientX;
          }}
          onTouchMove={(e) => {
            if (swipeRef.current._tX === undefined) return;
            swipeRef.current._dx = e.touches[0].clientX - swipeRef.current._tX;
          }}
          onTouchEnd={() => {
            if (swipeRef.current._dx === undefined) return;
            if (swipeRef.current._dx < -50) goSlide(slideIdxRef.current + 1);
            else if (swipeRef.current._dx > 50) goSlide(slideIdxRef.current - 1);
            swipeRef.current._tX = undefined;
            swipeRef.current._dx = undefined;
          }}
        >
          {/* 概览 */}
          <div
            className={`${styles.slide} ${slideIndex === 0 ? styles.slideActive : ''}`}
            aria-hidden={slideIndex !== 0}
          >
            <div className={styles.slideScroll}>
              <div className={styles.scoreBanner}>
                <div className={styles.scoreTop}>
                  <div className={styles.scoreNum}>{overallScore.toFixed(1)}</div>
                  <div className={styles.scoreNumSub}>
                    综合得分
                    <br />
                    {jobName}
                  </div>
                </div>
                <div className={styles.scoreMeta}>
                  <div className={styles.scoreMetaItem}>
                    <div className={styles.scoreMetaLabel}>技术均分</div>
                    <div className={styles.scoreMetaVal}>{techAvg*10}</div>
                  </div>
                  <div className={styles.scoreMetaItem}>
                    <div className={styles.scoreMetaLabel}>非技术均分</div>
                    <div className={styles.scoreMetaVal}>{nonAvg*10}</div>
                  </div>
                  <div className={styles.scoreMetaItem}>
                    <div className={styles.scoreMetaLabel}>题目数量</div>
                    <div className={styles.scoreMetaVal}>{11} 题</div>
                  </div>
                </div>
              </div>

              {hasResume && (
                <button type="button" className={styles.resumeChip} onClick={handleOpenResume}>
                  查看简历
                </button>
              )}

              <div className={styles.evalCard}>
                <div className={styles.evalTitle}>总体评价</div>
                <div className={styles.evalText}>{overviewText}</div>
              </div>

              <div className={styles.radarCard}>
                <div className={styles.radarCardTitle}>技术维度雷达</div>
                <PentagonRadar values={techVals} labelMap={LABEL_TECH} keys={TECH_KEYS} />
                <div className={styles.collapseItem}>
                  <button
                    type="button"
                    className={styles.collapseHeader}
                    onClick={() => setTechDimOpen((o) => !o)}
                  >
                    <span className={styles.collapseHeaderLabel}>各维度简评</span>
                    <span className={`${styles.collapseArrow} ${techDimOpen ? styles.collapseArrowOpen : ''}`}>
                      ▼
                    </span>
                  </button>
                  {techDimOpen && (
                    <div className={styles.collapseBody}>
                      {TECH_KEYS.map((k) => (
                        <div key={k}>
                          <div className={styles.dimRow}>
                            <span className={styles.dimName}>{LABEL_TECH[k]}</span>
                            <span className={styles.collapseScore}>
                              {num(technicalRadar[k]).toFixed(1)}
                            </span>
                          </div>
                          <div className={styles.dimText}>{abilityAnalysis.technical?.[k] || '—'}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div className={styles.radarCard}>
                <div className={styles.radarCardTitle}>非技术维度雷达</div>
                <PentagonRadar values={nonVals} labelMap={LABEL_NON} keys={NON_KEYS} />
                <div className={styles.collapseItem}>
                  <button
                    type="button"
                    className={styles.collapseHeader}
                    onClick={() => setNonDimOpen((o) => !o)}
                  >
                    <span className={styles.collapseHeaderLabel}>各维度简评</span>
                    <span className={`${styles.collapseArrow} ${nonDimOpen ? styles.collapseArrowOpen : ''}`}>
                      ▼
                    </span>
                  </button>
                  {nonDimOpen && (
                    <div className={styles.collapseBody}>
                      {NON_KEYS.map((k) => (
                        <div key={k}>
                          <div className={styles.dimRow}>
                            <span className={styles.dimName}>{LABEL_NON[k]}</span>
                            <span className={styles.collapseScore}>
                              {num(nonTechnicalRadar[k]).toFixed(1)}
                            </span>
                          </div>
                          <div className={styles.dimText}>{abilityAnalysis.non_technical?.[k] || '—'}</div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* 逐题 */}
          {interviewReplay.map((item, qIdx) => {
            const slideI = 1 + qIdx;
            const scoreN = num(item.score);
            const scorePct = Math.max(0, Math.min(100, scoreN));
            const open = !!answerOpen[qIdx];
            const phaseTag = phaseLabels[qIdx] || '面试环节';
            const segments = item.segments || [];

            return (
              <div
                key={qIdx}
                className={`${styles.slide} ${slideIndex === slideI ? styles.slideActive : ''}`}
                aria-hidden={slideIndex !== slideI}
              >
                <div className={styles.slideScroll}>
                  {/* 题号 + 题型双标签 */}
                  <div className={styles.qNumBadgeRow}>
                    <div className={styles.qNumBadge}>第 {qIdx + 1} 题</div>
                    <div className={styles.phaseTag}>{phaseTag}</div>
                  </div>

                  {/* 主问题 */}
                  <div className={styles.qBlock}>
                    <div className={styles.qBlockLabel}>题目</div>
                    <div className={styles.qBlockText}>{item.question || '—'}</div>
                  </div>

                  {/* 回答原文 */}
                  <div className={styles.answerCollapse}>
                    <button
                      type="button"
                      className={styles.answerCollapseHeader}
                      onClick={() => toggleAnswer(qIdx)}
                    >
                      <span className={styles.answerCollapseLabel}>回答原文</span>
                      <span className={`${styles.answerCollapseArrow} ${open ? styles.collapseArrowOpen : ''}`}>
                        ▼
                      </span>
                    </button>
                    {open && (
                      <div className={styles.answerCollapseBody}>{item.answer || '—'}</div>
                    )}
                  </div>

                  {/* 主问题得分 */}
                  <div className={styles.qScoreBar}>
                    <div className={styles.qScoreBarTop}>
                      <span className={styles.qScoreBarLabel}>本题得分</span>
                      <span className={styles.qScoreBarNum}>{scoreN.toFixed(1)}</span>
                    </div>
                    <div className={styles.qScoreBarTrack}>
                      <div className={styles.qScoreBarFill} style={{ width: `${scorePct}%` }} />
                    </div>
                  </div>

                  {/* 主问题评估 */}
                  <div className={styles.qBlock}>
                    <div className={styles.qBlockLabel}>评估</div>
                    <div className={styles.qBlockText}>{item.evaluation || '—'}</div>
                  </div>

                  {/* 主问题优化建议 */}
                  <div className={styles.suggestCard}>
                    <div className={styles.suggestLabel}>优化建议</div>
                    <div className={styles.suggestText}>{item.improvement || '—'}</div>
                  </div>

                  {/* 追问段落（同页展开） */}
                  {segments.map((seg, sIdx) => {
                    const segKey = `${qIdx}-${sIdx}`;
                    const isExpanded = !!segOpen[segKey];
                    const segScore = num(seg.score);
                    const segScorePct = Math.max(0, Math.min(100, segScore));
                    return (
                      <div key={segKey} className={styles.segmentBlock}>
                        <button
                          type="button"
                          className={styles.segmentToggle}
                          onClick={() => setSegOpen((prev) => ({ ...prev, [segKey]: !prev[segKey] }))}
                        >
                          <span className={styles.segmentTag}>追问</span>
                          <span className={styles.segmentQText}>{seg.question || '—'}</span>
                          <span className={`${styles.collapseArrow} ${isExpanded ? styles.collapseArrowOpen : ''}`}>▼</span>
                        </button>
                        {isExpanded && (
                          <div className={styles.segmentBody}>
                            <div className={styles.answerCollapseBody}>{seg.answer || '—'}</div>
                            <div className={styles.qScoreBar} style={{ marginTop: 12 }}>
                              <div className={styles.qScoreBarTop}>
                                <span className={styles.qScoreBarLabel}>追问得分</span>
                                <span className={styles.qScoreBarNum}>{segScore.toFixed(1)}</span>
                              </div>
                              <div className={styles.qScoreBarTrack}>
                                <div className={styles.qScoreBarFill} style={{ width: `${segScorePct}%` }} />
                              </div>
                            </div>
                            <div className={styles.qBlock} style={{ marginTop: 12 }}>
                              <div className={styles.qBlockLabel}>追问评估</div>
                              <div className={styles.qBlockText}>{seg.evaluation || '—'}</div>
                            </div>
                            <div className={styles.suggestCard} style={{ marginTop: 12 }}>
                              <div className={styles.suggestLabel}>追问优化建议</div>
                              <div className={styles.suggestText}>{seg.improvement || '—'}</div>
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            );
          })}

          {/* 综合建议 */}
          <div
            className={`${styles.slide} ${slideIndex === slideCount - 1 ? styles.slideActive : ''}`}
            aria-hidden={slideIndex !== slideCount - 1}
          >
            <div className={styles.slideScroll}>
              <div className={styles.finalHero}>
                <div className={styles.finalHeroScore}>{overallScore.toFixed(1)}</div>
                <div className={styles.finalHeroLabel}>综合评分 · {jobName}</div>
                <div className={styles.finalHeroTags}>
                  {topTags.map((t) => (
                    <span key={t} className={styles.finalHeroTag}>
                      {t}
                    </span>
                  ))}
                </div>
              </div>
              <div className={styles.finalSectionTitle}>综合建议</div>
              <div className={styles.finalCard}>
                <div className={styles.finalCardText}>
                  {[finalSummary.total_comment, finalSummary.comprehensive_suggestions].filter(Boolean).join('\n\n') ||
                    '暂无综合建议。'}
                </div>
              </div>
              {data.report_markdown ? (
                <button type="button" className={styles.downloadBtn} onClick={handleDownload}>
                  ↓ 下载评估报告
                </button>
              ) : null}
              <button
                type="button"
                className={styles.secondaryBtn}
                onClick={() => navigate(ROUTES.HOME)}
              >
                再练一次
              </button>
            </div>
          </div>
        </div>

      </div>

      {resumeModal.open && (
        <div className={styles.modalOverlay} onClick={handleCloseResumeModal}>
          <div className={styles.modalContent} onClick={(e) => e.stopPropagation()}>
            <div className={styles.modalHeader}>
              <span className={styles.modalTitle}>{resumeModal.name}</span>
              <button type="button" className={styles.modalClose} onClick={handleCloseResumeModal}>
                ×
              </button>
            </div>
            <div className={styles.modalBody}>
              <iframe src={resumeModal.url} className={styles.resumeIframe} title={resumeModal.name} />
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
