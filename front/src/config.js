/**
 * 配置：API 地址、路由、应用名。单独文件避免循环依赖（如 BottomNav → App → Layout → BottomNav）。
 * Android 模拟器用 10.0.2.2 访问宿主机。
 */
import { Capacitor } from '@capacitor/core';

const host = Capacitor.getPlatform() === 'android' ? 'http://10.0.2.2' : 'http://127.0.0.1';
export const API_BASE_URL = `${host}:8000`;
export const ASR_BASE_URL = `${host}:8001`;

export const ROUTES = {
  HOME: '/',
  LOGIN: '/login',
  REGISTER: '/register',
  LEARN: '/learn',
  MY: '/my',
  JOB_MANAGEMENT: '/my/jobs',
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
