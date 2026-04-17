/**
 * 配置：API 地址、路由、应用名。单独文件避免循环依赖（如 BottomNav → App → Layout → BottomNav）。
 * Android 模拟器用 10.0.2.2 访问宿主机。
 * Capacitor App（真机）用 172.20.10.5（热点IP）。
 * 浏览器访问时：读取当前页面 host，解决手机浏览器和电脑不在同一 IP 的问题。
 *
 * 区分模拟器 vs 真机：
 *   Android 模拟器的 userAgent 含 "sdk_gphone" / "Emulator" / "generic"
 *   真机 APK 不含这些关键词
 */
import { Capacitor } from '@capacitor/core';

let host;
const platform = Capacitor.getPlatform();

function isAndroidEmulator() {
  const ua = (typeof navigator !== 'undefined' ? navigator.userAgent : '') || '';
  // 打印完整 UA，方便调试
  console.log('[config] platform=', platform, 'UA=', ua);
  return /sdk_gphone|generic|emulator|android.*sdk/i.test(ua);
}

if (platform === 'android') {
  // 模拟器用 10.0.2.2（指向宿主机），真机用热点 IP
  const isEmu = isAndroidEmulator();
  host = isEmu ? 'http://10.0.2.2' : 'http://172.20.10.5';
  console.log('[config] android isEmulator=', isEmu, 'host=', host);
} else if (platform === 'ios') {
  host = 'http://localhost';
} else {
  // 浏览器访问：从当前页面 URL 提取 host，避免跨域/跨 IP 问题
  host = `${window.location.protocol}//${window.location.hostname}`;
}

console.log('[config] final host=', host);

export const API_BASE_URL = `${host}:8080`;
export const ASR_BASE_URL = `${host}:8001`;

export const ROUTES = {
  HOME: '/',
  LOGIN: '/login',
  REGISTER: '/register',
  LEARN: '/learn',
  MY: '/my',
  JOB_MANAGEMENT: '/my/jobs',
  /** 预设「后端开发工程师」静态展示（非编辑） */
  JOB_STATIC_BACKEND: '/my/jobs/static/backend',
  EDIT_JOB: '/my/jobs/edit',
  EDIT_JOB_ID: '/my/jobs/edit/:id',
  INTERVIEW_RECORDS: '/my/records',
  MY_COLLECTIONS: '/my/collections',
  INTERVIEW: '/interview',
  INTERVIEW_SESSION: '/interview/:sessionId',
  REPORT: '/report/:sessionId',
};

export const APP_NAME = 'Offer++';
export const APP_TAGLINE = '智能练习，从容面试';
