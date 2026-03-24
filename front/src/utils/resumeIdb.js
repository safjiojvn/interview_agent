/**
 * 简历文件 IndexedDB 存储
 * 用于在浏览器本地保存原始简历文件（PDF/DOCX），
 * 后续通过 blobId 重建 createObjectURL 来打开简历。
 *
 * 表结构：
 *   resumes { blobId (pk), jobId, fileName, fileType, fileSize, blob (Blob), uploadTime }
 */

const DB_NAME = 'offer_pp_resume_db';
const DB_VERSION = 1;
const STORE_NAME = 'resumes';

// ── 数据库打开/关闭 ────────────────────────────────────────────────────────

let _db = null;

function openDB() {
  if (_db) return Promise.resolve(_db);

  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);

    req.onupgradeneeded = (e) => {
      const db = e.target.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: 'blobId' });
      }
    };

    req.onsuccess = (e) => {
      _db = e.target.result;
      resolve(_db);
    };

    req.onerror = (e) => {
      console.error('[resumeIdb] openDB error:', e.target.error);
      reject(e.target.error);
    };
  });
}

// ── CRUD 操作 ─────────────────────────────────────────────────────────────

/**
 * 保存简历文件到 IndexedDB
 * @param {string} jobId       - 岗位 ID
 * @param {File}   file         - 原文件对象
 * @param {string} [fileName]   - 覆盖文件名（可选，默认用 file.name）
 * @returns {Promise<{blobId: string, fileName: string, fileType: string, fileSize: number}>}
 */
export async function saveResumeToIdb(jobId, file, fileName) {
  const db = await openDB();

  const blobId = `resume_${jobId}_${Date.now()}`;
  const name = fileName || file.name;
  const record = {
    blobId,
    jobId,
    fileName: name,
    fileType: file.type,
    fileSize: file.size,
    blob: file,            // File 继承自 Blob，可直接存储
    uploadTime: Date.now(),
  };

  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    tx.objectStore(STORE_NAME).put(record);
    tx.oncomplete = () => {
      console.log(`[resumeIdb] saved blobId=${blobId}, file=${name}`);
      resolve({ blobId, fileName: name, fileType: record.fileType, fileSize: record.fileSize });
    };
    tx.onerror = (e) => {
      console.error('[resumeIdb] save error:', e.target.error);
      reject(e.target.error);
    };
  });
}

/**
 * 根据 blobId 读取简历 Blob
 * @param {string} blobId
 * @returns {Promise<Blob|null>}
 */
export async function getResumeBlob(blobId) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readonly');
    const req = tx.objectStore(STORE_NAME).get(blobId);
    req.onsuccess = (e) => {
      const record = e.target.result;
      if (!record) {
        console.warn(`[resumeIdb] blobId=${blobId} not found`);
        resolve(null);
      } else {
        resolve(record.blob || null);
      }
    };
    req.onerror = (e) => {
      console.error('[resumeIdb] getResumeBlob error:', e.target.error);
      reject(e.target.error);
    };
  });
}

/**
 * 根据 jobId 查找最近一条简历记录
 * @param {string} jobId
 * @returns {Promise<{blobId: string, fileName: string, fileType: string, fileSize: number}|null>}
 */
export async function getResumeByJobId(jobId) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readonly');
    const store = tx.objectStore(STORE_NAME);
    const req = store.getAll();

    req.onsuccess = (e) => {
      const all = e.target.result || [];
      // 找最新的
      const match = all
        .filter((r) => r.jobId === jobId)
        .sort((a, b) => b.uploadTime - a.uploadTime)[0];
      if (!match) {
        resolve(null);
      } else {
        resolve({
          blobId: match.blobId,
          fileName: match.fileName,
          fileType: match.fileType,
          fileSize: match.fileSize,
        });
      }
    };

    req.onerror = (e) => {
      console.error('[resumeIdb] getResumeByJobId error:', e.target.error);
      reject(e.target.error);
    };
  });
}

/**
 * 根据 blobId 删除记录
 * @param {string} blobId
 */
export async function deleteResume(blobId) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    tx.objectStore(STORE_NAME).delete(blobId);
    tx.oncomplete = () => resolve();
    tx.onerror = (e) => reject(e.target.error);
  });
}

/**
 * 根据 jobId 删除记录
 * @param {string} jobId
 */
export async function deleteResumeByJobId(jobId) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_NAME, 'readwrite');
    const store = tx.objectStore(STORE_NAME);
    const req = store.getAll();

    req.onsuccess = (e) => {
      const all = e.target.result || [];
      const matches = all.filter((r) => r.jobId === jobId);
      matches.forEach((r) => store.delete(r.blobId));
      tx.oncomplete = () => resolve(matches.length);
      tx.onerror = (e2) => reject(e2.target.error);
    };

    req.onerror = (e) => reject(e.target.error);
  });
}

/**
 * 在新窗口打开简历（用 createObjectURL）
 * @param {string} blobId
 */
export async function openResumeWindow(blobId) {
  const blob = await getResumeBlob(blobId);
  if (!blob) {
    alert('简历文件未找到，请重新上传。');
    return null;
  }

  const url = URL.createObjectURL(blob);
  const win = window.open(url, '_blank');
  if (!win) {
    // 弹窗被拦截，降级到下载
    const a = document.createElement('a');
    a.href = url;
    a.download = blob.name || '简历.pdf';
    a.click();
  }
  // 页面关闭时释放内存
  win?.addEventListener('unload', () => URL.revokeObjectURL(url));
  return url;
}
