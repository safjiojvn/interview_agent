import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../config';
import { getAllJobs, deleteCustomJob, isBackendPresetJob } from '../utils/jobStorage';
import { getResumeByJobId } from '../utils/resumeStorage';
import styles from './JobManagement.module.css';

export function JobManagement() {
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);

  useEffect(() => {
    setJobs(getAllJobs());
  }, []);

  const handleAdd = () => {
    navigate(ROUTES.EDIT_JOB);
  };

  const handleEdit = (id) => {
    navigate(`/my/jobs/edit/${id}`);
  };

  const handleOpenJob = (job) => {
    if (isBackendPresetJob(job)) {
      navigate(ROUTES.JOB_STATIC_BACKEND, { state: { jobId: job.id } });
      return;
    }
    handleEdit(job.id);
  };

  const handleDelete = (e, jobId) => {
    e.stopPropagation();
    const job = jobs.find((j) => j.id === jobId);
    if (!job) return;

    const isCustom =
      job.isCustom || job.id.startsWith('preset_') || job.id.startsWith('custom_');

    if (!isCustom) return;

    if (!window.confirm(`确定删除岗位「${job.name}」吗？`)) return;

    deleteCustomJob(jobId);
    setJobs(getAllJobs());
  };

  const canDelete = (job) =>
    job.isCustom || job.id.startsWith('custom_') || job.id.startsWith('preset_');

  return (
    <div className={styles.page}>
      <header className={styles.subTopbar}>
        <button type="button" className={styles.backBtn} onClick={() => navigate(ROUTES.MY)}>
          <span className={styles.backArrow}>‹</span>
          <span className={styles.backText}>返回</span>
        </button>
        <h1 className={styles.subTitle}>岗位管理</h1>
        <button type="button" className={styles.addBtn} onClick={handleAdd} aria-label="添加岗位">
          +
        </button>
      </header>

      <div className={styles.list}>
        {jobs.map((job) => {
          const resume = getResumeByJobId(job.id);
          const hasResume = !!resume;
          const descLine =
            job.description?.split('\n').filter(Boolean).join(' ') || '暂无岗位描述';
          return (
            <div
              key={job.id}
              className={styles.card}
              onClick={() => handleOpenJob(job)}
              onKeyDown={(e) => e.key === 'Enter' && handleOpenJob(job)}
              role="button"
              tabIndex={0}
            >
              <div className={styles.posInfo}>
                <div className={styles.posName}>{job.name}</div>
                <p className={styles.posDesc}>{descLine}</p>
              </div>
              <div className={styles.posRight}>
                <span
                  className={`${styles.posStatus} ${hasResume ? styles.posStatusUploaded : ''}`}
                >
                  {hasResume ? '已上传' : '未上传简历'}
                </span>
                <div className={styles.posRow}>
                  <span className={styles.posArrow}>›</span>
                  {canDelete(job) && (
                    <button
                      type="button"
                      className={styles.deleteBtn}
                      onClick={(e) => handleDelete(e, job.id)}
                      title="删除岗位"
                    >
                      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                        <path
                          d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        />
                      </svg>
                    </button>
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <button type="button" className={styles.addMore} onClick={handleAdd}>
        ＋ 添加更多岗位
      </button>
    </div>
  );
}
