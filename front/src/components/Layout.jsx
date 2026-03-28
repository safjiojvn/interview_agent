import { Outlet, useLocation } from 'react-router-dom';
import { ROUTES } from '../config';
import { BottomNav } from './BottomNav';
import styles from './Layout.module.css';

/** 主 Tab + 预设岗位详情（设计稿含底栏）；其它 /my/jobs/* 子页仍全屏 */
function shouldShowBottomNav(pathname) {
  if (pathname === '/' || pathname === '/learn' || pathname === '/my') return true;
  if (pathname === ROUTES.JOB_STATIC_BACKEND) return true;
  return false;
}

export function Layout() {
  const { pathname } = useLocation();
  const showBottomNav = shouldShowBottomNav(pathname);

  return (
    <div className={styles.root}>
      <main className={showBottomNav ? styles.main : styles.mainStack}>
        <Outlet />
      </main>
      {showBottomNav && <BottomNav />}
      {showBottomNav && <div className={styles.spacer} />}
    </div>
  );
}
