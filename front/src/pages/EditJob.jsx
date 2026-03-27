import { useState, useEffect, useRef } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { PageHeader } from '../components/PageHeader';
import { ROUTES } from '../config';
import { Input, TextArea } from '../components/Input';
import {
  getJobById,
  addCustomJob,
  updateCustomJob,
  clonePresetJob,
} from '../utils/jobStorage';
import { getResumeByJobId, saveResume } from '../utils/resumeStorage';
import { saveResumeToIdb } from '../utils/resumeIdb';
import { uploadResume } from '../api/resume';
import { parsePDFLocal, parseDOCX } from '../utils/resumeParserSimple';
import styles from './EditJob.module.css';

console.log('[EditJob] 模块加载成功');

const ACCEPTED_FILE_TYPES = ['.pdf', '.doc', '.docx', '.jpg', '.jpeg', '.png'];

function isPdfFile(f) {
  if (!f) return false;
  const type = (f.type || '').toLowerCase();
  const name = (f.name || '').toLowerCase();
  return type === 'application/pdf' || name.endsWith('.pdf');
}

export function EditJob() {
  const navigate = useNavigate();
  const { id } = useParams();
  const isNew = !id;

  const [title, setTitle] = useState('');
  const [desc, setDesc] = useState('');
  const [resumeFile, setResumeFile] = useState(null);
  const [existingResume, setExistingResume] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');

  // 每次挂载或 id 变化时，从 storage 读取最新数据填入表单
  useEffect(() => {
    if (isNew) {
      setTitle('');
      setDesc('');
      setExistingResume(null);
      return;
    }
    const job = getJobById(id);
    setTitle(job?.name || '');
    setDesc(job?.description || '');
    setExistingResume(getResumeByJobId(id));
    setResumeFile(null);
  }, [id, isNew]);

  // 光标位置修复
  const descRef = useRef(null);
  const handleDescChange = (e) => {
    const el = e.target;
    const cursor = el.selectionStart;
    setDesc(el.value);
    requestAnimationFrame(() => {
      if (el === descRef.current) {
        el.setSelectionRange(cursor, cursor);
        el.focus();
      }
    });
  };

  const handleFileChange = (e) => {
    const file = e.target.files?.[0];
    console.log('[EditJob] handleFileChange called, file:', file);
    if (!file) return;
    setError('');
    setResumeFile(file);
  };

  const handleSave = async () => {
    setError('');
    if (!title.trim()) {
      setError('请填写岗位名称');
      return;
    }

    let savedJobId = id;

    if (isNew) {
      const newJob = addCustomJob({ name: title, description: desc });
      savedJobId = newJob.id;
    } else {
      const currentJob = getJobById(id);
      const isCustom =
        currentJob?.isCustom ||
        currentJob?.id?.startsWith('preset_') ||
        currentJob?.id?.startsWith('custom_');

      if (isCustom) {
        updateCustomJob(currentJob.id, { name: title, description: desc });
        savedJobId = currentJob.id;
      } else {
        const cloned = clonePresetJob(currentJob, { name: title, description: desc });
        savedJobId = cloned.id;
      }
    }

    // ── 简历处理：新流程 ──────────────────────────────────────────────
    if (resumeFile && savedJobId) {
      setUploading(true);
      try {
        // 步骤1：前端本地解析
        let parsedText = '';
        let parsedData = {};
        try {
          if (isPdfFile(resumeFile)) {
            const result = await parsePDFLocal(resumeFile);
            parsedText = result.parsedText;
            parsedData = result.parsedData;
          } else if (
            resumeFile.type === 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' ||
            resumeFile.type === 'application/msword'
          ) {
            const result = await parseDOCX(resumeFile);
            parsedText = result.parsedText;
            parsedData = result.parsedData;
          }
          console.log('[EditJob] 本地解析成功:', parsedData);
        } catch (parseErr) {
          console.warn('[EditJob] 本地解析失败，仅保存文件:', parseErr.message);
        }

        // 步骤2：存 IndexedDB（保存原始文件）
        // 注意：IndexedDB 可能因权限/配额/环境失败，此时仍需继续走后续步骤（至少保存 localStorage 让 UI 展示）
        let blobId = `resume_${savedJobId}_${Date.now()}`;
        let fileName = resumeFile.name;
        let fileType = resumeFile.type;
        let fileSize = resumeFile.size;
        try {
          const saved = await saveResumeToIdb(savedJobId, resumeFile);
          blobId = saved.blobId;
          fileName = saved.fileName;
          fileType = saved.fileType;
          fileSize = saved.fileSize;
          console.log('[EditJob] IndexedDB 保存完成, blobId:', blobId);
        } catch (idbErr) {
          console.warn('[EditJob] IndexedDB 保存失败（将继续上传并仅本地展示）:', idbErr?.message || idbErr);
        }

        // 步骤3：上传到后端解析（当前后端仅支持 PDF）
        try {
          if (isPdfFile(resumeFile)) {
            const serverResp = await uploadResume(resumeFile);
            console.log('[EditJob] 后端上传成功:', serverResp);
            // 优先使用后端结构化结果，提升后续面试质量
            if (serverResp?.structured_resume) {
              parsedData = serverResp.structured_resume;
            }
            if (typeof serverResp?.raw_text === 'string' && serverResp.raw_text.trim()) {
              parsedText = serverResp.raw_text;
            }
          } else {
            console.log('[EditJob] 非 PDF 文件，跳过后端上传解析');
          }
        } catch (uploadErr) {
          // 后端不可用时仍不阻断保存，但给出明确提示
          console.warn('[EditJob] 后端上传失败（文件已存本地）:', uploadErr.message);
          setError(`后端上传失败：${uploadErr.message}`);
        }

        // 步骤4：同步 localStorage（解析结果，供面试页读取）
        saveResume(savedJobId, {
          id: blobId,
          fileName,
          fileType,
          fileSize,
          blobId,
          parsedData,
          parsedText,
        });

      } catch (err) {
        console.error('[EditJob] handleSave error:', err);
        setError(err.message || '简历保存失败');
        setUploading(false);
        return;
      }
      setUploading(false);
    }

    navigate(ROUTES.JOB_MANAGEMENT);
  };

  return (
    <div className={styles.page}>
      <PageHeader
        title={isNew ? '添加岗位' : '编辑岗位'}
        right={
          <button
            type="button"
            className={styles.saveBtn}
            onClick={handleSave}
            disabled={uploading}
          >
            {uploading ? '保存中...' : '保存'}
          </button>
        }
      />
      <div className={styles.form}>
        <Input
          label="岗位名称"
          placeholder="如：前端开发工程师"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
        />
        <TextArea
          label="岗位描述"
          placeholder="请输入岗位要求..."
          value={desc}
          onChange={handleDescChange}
          inputRef={descRef}
          rows={8}
        />
        <div className={styles.field}>
          <label className={styles.label}>简历上传</label>
          <label
            className={resumeFile ? styles.uploadBtnFilled : styles.uploadBtn}
            onClick={() => console.log('[EditJob] label clicked')}
          >
            <input
              type="file"
              accept={ACCEPTED_FILE_TYPES.join(',')}
              onChange={handleFileChange}
              className={styles.hidden}
            />
            {resumeFile ? (
              <span className={styles.fileName}>{resumeFile.name}</span>
            ) : existingResume ? (
              <span className={styles.fileName}>{existingResume.fileName}</span>
            ) : (
              <>
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <path d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" strokeLinecap="round" strokeLinejoin="round"/>
                </svg>
                <span className={styles.uploadText}>点击上传简历</span>
              </>
            )}
          </label>
          <p className={styles.hint}>支持 PDF、Word、图片格式</p>
        </div>
        {error && <p className={styles.error}>{error}</p>}
        {uploading && <p className={styles.loading}>正在上传简历...</p>}
      </div>
    </div>
  );
}
