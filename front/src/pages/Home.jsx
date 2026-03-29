import { useState, useRef, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { ROUTES } from '../config';
import { ProgressBar } from '../components/ProgressBar';
import { Input, TextArea } from '../components/Input';
import imgGentle from '../assets/gentle.png';
import imgNormal from '../assets/normal.png';
import imgStress from '../assets/stress.png';
import {
  getAllJobs,
  addCustomJob,
  clonePresetJob,
  updateCustomJob,
  deleteCustomJob,
} from '../utils/jobStorage';
import { getResumeByJobId, saveResume } from '../utils/resumeStorage';
import { saveResumeToIdb } from '../utils/resumeIdb';
import { uploadResume } from '../api/resume';
import { parsePDFLocal, parseDOCX } from '../utils/resumeParserSimple';
import styles from './Home.module.css';

const MODES = [
  { id: 'full', title: '全真模式'},
  { id: 'practice', title: '练习模式'},
];

const INTERVIEW_TYPE = [
  { id: 'voice', title: '语音面试' },
  { id: 'video', title: '视频面试' },
];

const PRESSURE_ORDER = [
  { id: 'gentle', label: '轻松', sub: '温柔鼓励', img: imgGentle },
  { id: 'normal', label: '正常', sub: '专业中性', img: imgNormal },
  { id: 'stress', label: '压力', sub: '高压追问', img: imgStress },
];

const LANGUAGE_OPTIONS = [
  { id: 'chinese', label: '中文' },
  { id: 'english', label: '英文' },
];

const ACCEPTED_FILE_TYPES = ['.pdf', '.doc', '.docx', '.jpg', '.jpeg', '.png'];

function isPdfFile(f) {
  if (!f) return false;
  const type = (f.type || '').toLowerCase();
  const name = (f.name || '').toLowerCase();
  return type === 'application/pdf' || name.endsWith('.pdf');
}

const RESUME_UPLOAD_STEPS = [
  { label: '解析简历', sub: '提取候选人信息' },
  { label: '保存文件', sub: '本地存储中' },
  { label: '上传服务器', sub: 'AI 同步准备中' },
];

export function Home() {
  const navigate = useNavigate();

  const [mode, setMode] = useState('full');
  const [interviewType, setInterviewType] = useState('voice');
  const [pressure, setPressure] = useState('normal');
  const [language, setLanguage] = useState('chinese');

  const [jobs, setJobs] = useState([]);
  const [selectedJob, setSelectedJob] = useState(null);
  const [jobDropdownOpen, setJobDropdownOpen] = useState(false);
  // 用 timestamp 触发刷新，确保读取最新 localStorage
  const [tick, setTick] = useState(0);
  // 专门触发下拉简历显示刷新（上传后独立 tick，不依赖 jobs 刷新）
  const [resumeRefreshTick, setResumeRefreshTick] = useState(0);
  // 简历上传进度步骤（-1=未在上传，0-2=三步进度）
  const [resumeUploadStep, setResumeUploadStep] = useState(-1);

  // 刷新 jobs 数据（外部调用）
  const refreshJobs = () => setTick(t => t + 1);
  // 刷新简历显示（上传成功后调用）
  const refreshResumes = () => setResumeRefreshTick(t => t + 1);

  // 简历 Map：每次 resumeRefreshTick 变化时重新读取 localStorage，保证下拉显示最新数据
  const resumeMap = useMemo(() => {
    const map = {};
    const allJobs = getAllJobs();
    for (const job of allJobs) {
      const r = getResumeByJobId(job.id) || (job.originalId ? getResumeByJobId(job.originalId) : null);
      if (r) map[job.id] = r;
    }
    return map;
  }, [resumeRefreshTick, tick]);

  const dropdownRef = useRef(null);
  const resumeInputRefs = useRef({});
  // 防止打开文件选择框期间触发“外部点击关闭岗位下拉”，导致 input 被卸载从而 onChange 不执行
  const fileDialogLockRef = useRef(0);

  // 编辑弹窗状态
  const [sheetOpen, setSheetOpen] = useState(false);
  const [sheetJob, setSheetJob] = useState(null);
  const [sheetTitle, setSheetTitle] = useState('');
  const [sheetDesc, setSheetDesc] = useState('');
  const [sheetIsNew, setSheetIsNew] = useState(false);
  const [sheetUploading, setSheetUploading] = useState(false);
  const [sheetResumeFile, setSheetResumeFile] = useState(null);
  const [sheetExistingResume, setSheetExistingResume] = useState(null);

  const [uploadingJobId, setUploadingJobId] = useState(null); // 正在上传的 jobId

  // 文本域光标位置修复
  const descRef = useRef(null);
  const handleDescChange = (e) => {
    const el = e.target;
    const cursor = el.selectionStart;
    setSheetDesc(el.value);
    requestAnimationFrame(() => {
      if (el === descRef.current) {
        el.setSelectionRange(cursor, cursor);
        el.focus();
      }
    });
  };

  // 初始化：每次 tick 变化时强制刷新 jobs
  useEffect(() => {
    const allJobs = getAllJobs();
    setJobs(allJobs);
    if (allJobs.length === 0) return;

    // 修复：selected_job 可能是“旧的预设 id”，但当前列表已经被克隆体替换（id 变化）
    // 例如保存的是 {id:'frontend'}，但列表里实际是 {id:'preset_frontend_...','originalId':'frontend'}
    let savedJob = null;
    const savedRaw = sessionStorage.getItem('selected_job');
    if (savedRaw) {
      try {
        savedJob = JSON.parse(savedRaw);
      } catch {
        savedJob = null;
      }
    }

    const resolved =
      (savedJob && allJobs.find((j) => j.id === savedJob.id)) ||
      (savedJob && allJobs.find((j) => j.originalId && j.originalId === savedJob.id)) ||
      (selectedJob && allJobs.find((j) => j.id === selectedJob.id)) ||
      (selectedJob && allJobs.find((j) => j.originalId && j.originalId === selectedJob.id)) ||
      allJobs[0];

    setSelectedJob(resolved);
    sessionStorage.setItem('selected_job', JSON.stringify(resolved));
  }, [tick]);

  // 点击外部关闭岗位下拉
  useEffect(() => {
    function handleClickOutside(event) {
      // 文件对话框期间忽略外部 mousedown，避免下拉在选择文件过程中被关闭卸载
      if (Date.now() - fileDialogLockRef.current < 1500) return;
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setJobDropdownOpen(false);
      }
    }
    if (jobDropdownOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [jobDropdownOpen]);

  const pressureIndexRaw = PRESSURE_ORDER.findIndex((p) => p.id === pressure);
  const pressureIndex = pressureIndexRaw >= 0 ? pressureIndexRaw : 1;

  // 选择岗位
  const handleSelectJob = (job) => {
    setSelectedJob(job);
    setJobDropdownOpen(false);
    sessionStorage.setItem('selected_job', JSON.stringify(job));
  };

  // 注意：文件选择必须由用户手势触发。为了兼容性，使用 label+htmlFor 触发 file input，
  // 避免某些浏览器拦截 input.click()。

  // 首页下拉内文件选择处理（新流程：本地解析 → IndexedDB → 后端）
  const handleHomeFileChange = async (e, jobId) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingJobId(jobId);
    setResumeUploadStep(0); // 步骤0：解析简历

    try {
      // 步骤1：前端本地解析
      let parsedText = '';
      let parsedData = {};
        try {
          if (isPdfFile(file)) {
          const result = await parsePDFLocal(file);
          parsedText = result.parsedText;
          parsedData = result.parsedData;
        } else if (
          file.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' ||
          file.type === 'application/msword'
        ) {
          const result = await parseDOCX(file);
          parsedText = result.parsedText;
          parsedData = result.parsedData;
        }
        console.log('[Home] 本地解析成功:', parsedData);
      } catch (parseErr) {
        console.warn('[Home] 本地解析失败，仅保存文件:', parseErr.message);
      }

      // 步骤2：存 IndexedDB（原始文件）
      setResumeUploadStep(1); // 步骤1：保存文件
      // 注意：IndexedDB 可能因权限/配额/环境失败，此时仍需继续走后续步骤（至少保存 localStorage 让 UI 展示）
      let blobId = `resume_${jobId}_${Date.now()}`;
      let fileName = file.name;
      let fileType = file.type;
      let fileSize = file.size;
      try {
        const saved = await saveResumeToIdb(jobId, file);
        blobId = saved.blobId;
        fileName = saved.fileName;
        fileType = saved.fileType;
        fileSize = saved.fileSize;
        console.log('[Home] IndexedDB 保存完成, blobId:', blobId);
      } catch (idbErr) {
        console.warn('[Home] IndexedDB 保存失败（将继续上传并仅本地展示）:', idbErr?.message || idbErr);
      }

      // 步骤3：上传到后端解析（当前后端仅支持 PDF）
      setResumeUploadStep(2); // 步骤2：上传服务器
        try {
          if (isPdfFile(file)) {
          const serverResp = await uploadResume(file);
          console.log('[Home] 后端上传成功');
          if (serverResp?.structured_resume) {
            parsedData = serverResp.structured_resume;
          }
          if (typeof serverResp?.raw_text === 'string' && serverResp.raw_text.trim()) {
            parsedText = serverResp.raw_text;
          }
        } else {
          console.log('[Home] 非 PDF 文件，跳过后端上传解析');
        }
      } catch (uploadErr) {
        console.warn('[Home] 后端上传失败（文件已存本地）:', uploadErr.message);
      }

      // 步骤4：同步 localStorage（解析结果）
      saveResume(jobId, {
        id: blobId,
        fileName,
        fileType,
        fileSize,
        blobId,
        parsedData,
        parsedText,
      });

      refreshJobs();
      refreshResumes(); // 触发下拉简历显示刷新
    } catch (err) {
      console.error('[Home] 简历上传失败', err);
    } finally {
      setUploadingJobId(null);
      setResumeUploadStep(-1);
      e.target.value = '';
    }
  };

  // 打开编辑弹窗
  const handleOpenSheet = (job, isNew = false, e) => {
    if (e) e.stopPropagation();
    const existingResume = getResumeByJobId(job.id);
    setSheetJob(job);
    setSheetTitle(job.name || '');
    setSheetDesc(job.description || '');
    setSheetIsNew(isNew);
    setSheetResumeFile(null);
    setSheetExistingResume(existingResume);
    setSheetOpen(true);
    setJobDropdownOpen(false);
  };

  // 保存编辑
  const handleSaveSheet = async () => {
    if (!sheetTitle.trim()) return;

    let savedJob = null;

    if (sheetIsNew) {
      savedJob = addCustomJob({ name: sheetTitle, description: sheetDesc });
    } else if (sheetJob) {
      const isCustom =
        sheetJob.isCustom ||
        sheetJob.id.startsWith('preset_') ||
        sheetJob.id.startsWith('custom_');

      if (isCustom) {
        updateCustomJob(sheetJob.id, { name: sheetTitle, description: sheetDesc });
        savedJob = { ...sheetJob, name: sheetTitle, description: sheetDesc };
      } else {
        savedJob = clonePresetJob(sheetJob, { name: sheetTitle, description: sheetDesc });
      }
    }

    // 简历上传（编辑弹窗内，新流程）
    if (sheetResumeFile && savedJob) {
      setSheetUploading(true);
      setResumeUploadStep(0); // 复用主页遮罩进度条
      try {
        let parsedText = '';
        let parsedData = {};
        try {
          if (isPdfFile(sheetResumeFile)) {
            const result = await parsePDFLocal(sheetResumeFile);
            parsedText = result.parsedText;
            parsedData = result.parsedData;
          } else if (
            sheetResumeFile.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' ||
            sheetResumeFile.type === 'application/msword'
          ) {
            const result = await parseDOCX(sheetResumeFile);
            parsedText = result.parsedText;
            parsedData = result.parsedData;
          }
        } catch (parseErr) {
          console.warn('[Home] 弹窗内解析失败:', parseErr.message);
        }

        const { blobId, fileName, fileType, fileSize } = await saveResumeToIdb(
          savedJob.id,
          sheetResumeFile
        );

        setResumeUploadStep(2); // 步骤2：上传服务器
        try {
          if (isPdfFile(sheetResumeFile)) {
            const serverResp = await uploadResume(sheetResumeFile);
            if (serverResp?.structured_resume) {
              parsedData = serverResp.structured_resume;
            }
            if (typeof serverResp?.raw_text === 'string' && serverResp.raw_text.trim()) {
              parsedText = serverResp.raw_text;
            }
          } else {
            console.log('[Home] 弹窗内非 PDF 文件，跳过后端上传解析');
          }
        } catch (uploadErr) {
          console.warn('[Home] 弹窗内后端上传失败:', uploadErr.message);
        }

        saveResume(savedJob.id, {
          id: blobId,
          fileName,
          fileType,
          fileSize,
          blobId,
          parsedData,
          parsedText,
        });
      } catch (err) {
        console.error('[Home] 弹窗简历保存失败', err);
      } finally {
        setSheetUploading(false);
        setResumeUploadStep(-1);
      }
    }

    refreshJobs();

    if (savedJob) {
      setSelectedJob(savedJob);
      sessionStorage.setItem('selected_job', JSON.stringify(savedJob));
    } else if (selectedJob) {
      const allJobs = getAllJobs();
      const updated = allJobs.find((j) => j.id === selectedJob.id) || allJobs[0];
      setSelectedJob(updated);
    }

    setSheetOpen(false);
    setSheetJob(null);
    setSheetResumeFile(null);
    setSheetExistingResume(null);
  };

  // 删除岗位
  const handleDeleteJob = () => {
    if (!sheetJob) return;
    const isCustom = sheetJob.isCustom ||
      sheetJob.id.startsWith('preset_') ||
      sheetJob.id.startsWith('custom_');
    if (isCustom) {
      deleteCustomJob(sheetJob.id);
    }
    refreshJobs();
    const allJobs = getAllJobs();
    const next = allJobs[0] || null;
    setSelectedJob(next);
    if (next) sessionStorage.setItem('selected_job', JSON.stringify(next));
    setSheetOpen(false);
    setSheetJob(null);
    setSheetExistingResume(null);
  };

  // 开始面试
  const handleStart = () => {
    sessionStorage.setItem('interview_type', interviewType);
    sessionStorage.setItem('pressure_mode', pressure);
    sessionStorage.setItem('interview_mode', mode);
    sessionStorage.setItem('interview_language', language);
    if (selectedJob) {
      sessionStorage.setItem('selected_job', JSON.stringify(selectedJob));
    }
    navigate(ROUTES.INTERVIEW);
  };

  const canDeleteJob = (job) => {
    return job.isCustom || job.id.startsWith('custom_') || job.id.startsWith('preset_');
  };

  const pressureFillPct = (pressureIndex / 2) * 100;

  return (
    <div className={styles.page}>
      {/* 简历上传遮罩进度条 */}
      {resumeUploadStep >= 0 && (
        <div className={styles.uploadOverlay}>
          <div className={styles.uploadModal}>
            <div className={styles.uploadIcon}>
              <svg width="36" height="36" viewBox="0 0 36 36" fill="none">
                <path d="M18 24V12M18 12L13 17M18 12L23 17" stroke="#1f1f1f" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                <path d="M7 28V30C7 30.5523 7.44772 31 8 31H28C28.5523 31 29 30.5523 29 30V28" stroke="#1f1f1f" strokeWidth="2" strokeLinecap="round" />
              </svg>
            </div>
            <p className={styles.uploadTitle}>正在处理简历</p>
            <p className={styles.uploadSub}>请稍候，AI 正在分析您的简历…</p>
            <ProgressBar
              steps={RESUME_UPLOAD_STEPS}
              current={resumeUploadStep}
              className={styles.uploadProgress}
            />
          </div>
        </div>
      )}

      <header className={styles.hero}>
        <h1 className={styles.heroTitle}>AI 面试官</h1>
        <p className={styles.heroSub}>选择您的面试偏好，准备开始</p>
      </header>

      {/* 全真/练习模式 */}
      <section className={styles.section}>
        <div className={styles.modeRow}>
          {MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              className={mode === m.id ? styles.modeActive : styles.modeCard}
              onClick={() => setMode(m.id)}
            >
              <span className={styles.modeIcon} aria-hidden>
                {m.id === 'full' ? (
                  <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
                    <rect x="3" y="4" width="18" height="13" rx="2" stroke="currentColor" strokeWidth="1.6" />
                    <rect x="7" y="8" width="6" height="5" rx="0.5" stroke="currentColor" strokeWidth="1.2" />
                    <path d="M9 20h6" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
                    <path d="M12 17v3" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
                  </svg>
                ) : (
                  <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
                    <circle cx="12" cy="12" r="2.2" stroke="currentColor" strokeWidth="1.4" />
                    <path
                      d="M12 2v2.2M12 19.8V22M4.2 4.2l1.55 1.55M18.25 18.25l1.55 1.55M2 12h2.2M19.8 12H22M4.2 19.8l1.55-1.55M18.25 5.75l1.55-1.55"
                      stroke="currentColor"
                      strokeWidth="1.35"
                      strokeLinecap="round"
                    />
                    <circle cx="12" cy="12" r="8.2" stroke="currentColor" strokeWidth="1.35" />
                  </svg>
                )}
              </span>
              <span className={styles.modeTitle}>{m.title}</span>
            </button>
          ))}
        </div>
      </section>

      {/* 面试岗位 */}
      <section className={styles.section}>
        <div className={styles.jobDropdown} ref={dropdownRef}>
          <div
            className={styles.jobSelector}
            onClick={() => setJobDropdownOpen(!jobDropdownOpen)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                setJobDropdownOpen((o) => !o);
              }
            }}
          >
            <span className={styles.jobName}>
              {selectedJob ? selectedJob.name : '请选择面试岗位'}
            </span>
            <span className={styles.jobChevron} aria-hidden>
            ∨
            </span>
          </div>

          {jobDropdownOpen && (
            <div className={styles.dropdownMenu}>
              {jobs.map((job) => {
                // resumeMap 每次 upload 成功后通过 resumeRefreshTick 刷新，保证下拉显示最新简历
                const resume = resumeMap[job.id] || (job.originalId ? resumeMap[job.originalId] : null);
                const hasR = !!resume;
                return (
                  <div
                    key={job.id}
                    className={`${styles.dropdownItem} ${selectedJob?.id === job.id ? styles.dropdownItemActive : ''}`}
                    onClick={() => handleSelectJob(job)}
                  >
                    <div className={styles.dropdownItemInfo}>
                      <span className={styles.dropdownItemName}>{job.name}</span>
                      {hasR && resume && (
                        <span className={styles.resumeInfo}>{resume.fileName}</span>
                      )}
                    </div>
                    <div className={styles.dropdownItemRight}>
                      {uploadingJobId === job.id ? (
                        <span className={styles.uploadingText}>上传中…</span>
                      ) : (
                        <label
                          className={hasR ? styles.resumeBtnFilled : styles.resumeBtn}
                          onMouseDown={(e) => {
                            // 防止“外部关闭下拉”监听在文件选择期间误触发
                            e.stopPropagation();
                            fileDialogLockRef.current = Date.now();
                          }}
                          onClick={(e) => {
                            e.stopPropagation();
                            // 修复：上传时同时选中该岗位，避免上传给 A 但面试仍使用 B
                            setSelectedJob(job);
                            sessionStorage.setItem('selected_job', JSON.stringify(job));
                          }}
                        >
                          <input
                            type="file"
                            accept={ACCEPTED_FILE_TYPES.join(',')}
                            className={styles.dropdownHiddenInput}
                            onChange={(e) => handleHomeFileChange(e, job.id)}
                          />
                          {hasR ? '重传简历' : '上传简历'}
                        </label>
                      )}
                      <button
                        type="button"
                        className={styles.editBtn}
                        onClick={(e) => handleOpenSheet(job, false, e)}
                        title="编辑"
                      >
                        <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
                          <path
                            d="M10.5 1.5L12.5 3.5L4 12H2V10L10.5 1.5Z"
                            stroke="currentColor"
                            strokeWidth="1.2"
                            strokeLinejoin="round"
                          />
                        </svg>
                      </button>
                    </div>
                  </div>
                );
              })}

              <button
                type="button"
                className={styles.addJobBtn}
                onClick={() => handleOpenSheet({ name: '', description: '' }, true)}
              >
                添加自定义岗位 +
              </button>
            </div>
          )}
        </div>
      </section>

      {/* 面试模式：语音 / 视频 */}
      <section className={styles.section}>
        <div className={styles.segmentTrack} role="group" aria-label="面试模式">
          {INTERVIEW_TYPE.map((t) => (
            <button
              key={t.id}
              type="button"
              className={interviewType === t.id ? styles.segmentBtnActive : styles.segmentBtn}
              onClick={() => setInterviewType(t.id)}
            >
              <span>{t.title}</span>
            </button>
          ))}
        </div>
      </section>

      {/* 面试官形象 + 压力 */}
      <section className={styles.section}>
        <div className={styles.pressurePanel}>
          <div className={styles.avatarRow}>
            {PRESSURE_ORDER.map((p) => (
              <button
                key={p.id}
                type="button"
                className={pressure === p.id ? styles.avatarCardActive : styles.avatarCard}
                onClick={() => setPressure(p.id)}
              >
                <span className={styles.avatarImgWrap}>
                  <img src={p.img} alt="" className={styles.avatarImg} />
                </span>
                <span className={styles.avatarSub}>
                  {p.sub}
                </span>
              </button>
            ))}
          </div>
          <div className={styles.sliderBlock}>
            <input
              type="range"
              className={styles.pressureSlider}
              min={0}
              max={2}
              step={1}
              value={pressureIndex}
              style={{ '--fill': `${pressureFillPct}%` }}
              onChange={(e) => setPressure(PRESSURE_ORDER[Number(e.target.value)].id)}
              aria-valuetext={PRESSURE_ORDER[pressureIndex].label}
            />
           
          </div>
        </div>
      </section>

      {/* 面试语言 */}
      <section className={styles.section}>
      </section>

      {/* CTA */}
      <div className={styles.cta}>
        <button type="button" className={styles.startBtn} onClick={handleStart}>
          开始面试
        </button>
      </div>

      {/* 底部编辑弹窗（全屏宽度） */}
      {sheetOpen && (
        <div className={styles.sheetOverlay} onClick={() => setSheetOpen(false)}>
          <div className={styles.sheet} onClick={(e) => e.stopPropagation()}>
            <div className={styles.sheetHeader}>
              <button
                type="button"
                className={styles.sheetCancel}
                onClick={() => setSheetOpen(false)}
              >
                取消
              </button>
              <span className={styles.sheetTitle}>
                {sheetIsNew ? '添加岗位' : '编辑岗位'}
              </span>
              <button
                type="button"
                className={styles.sheetSave}
                onClick={handleSaveSheet}
                disabled={sheetUploading}
              >
                {sheetUploading ? '保存中...' : '保存'}
              </button>
            </div>
            <div className={styles.sheetBody}>
              <Input
                label="岗位名称"
                placeholder="如：前端开发工程师"
                value={sheetTitle}
                onChange={(e) => setSheetTitle(e.target.value)}
              />
              <TextArea
                label="岗位描述"
                placeholder="请输入岗位要求..."
                value={sheetDesc}
                onChange={handleDescChange}
                inputRef={descRef}
                rows={8}
              />
              {/* 简历上传 */}
              <div className={styles.sheetField}>
                <label className={styles.sheetLabel}>简历上传</label>
                {sheetExistingResume || sheetResumeFile ? (
                  <div className={styles.sheetResumeInfo}>
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                      <path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                    <span className={styles.sheetFileName}>
                      {sheetResumeFile ? sheetResumeFile.name : sheetExistingResume?.fileName}
                    </span>
                  </div>
                ) : null}
                <label className={styles.sheetUpload}>
                  <input
                    type="file"
                    accept={ACCEPTED_FILE_TYPES.join(',')}
                    className={styles.hidden}
                    onChange={(e) => setSheetResumeFile(e.target.files?.[0] || null)}
                  />
                  <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                    <path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                  <span className={styles.sheetUploadText}>
                    {sheetExistingResume || sheetResumeFile ? '重新上传简历' : '点击上传简历'}
                  </span>
                </label>
                <p className={styles.sheetHint}>支持 PDF、Word、图片格式</p>
              </div>
              {!sheetIsNew && sheetJob && canDeleteJob(sheetJob) && (
                <button
                  type="button"
                  className={styles.deleteBtn}
                  onClick={handleDeleteJob}
                >
                  删除此岗位
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
