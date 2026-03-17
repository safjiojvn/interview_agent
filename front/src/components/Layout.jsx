import { Outlet, useLocation } from 'react-router-dom';
import { BottomNav } from './BottomNav';
import styles from './Layout.module.css';

const BOTTOM_NAV_PATHS = ['/', '/learn', '/my'];

export function Layout() {
  const { pathname } = useLocation();
  const showBottomNav = BOTTOM_NAV_PATHS.some((p) => p === pathname || (p !== '/' && pathname.startsWith(p)));

  return (
    <div className={styles.root}>
      <main className={styles.main}>
        <Outlet />
      </main>
      {showBottomNav && <BottomNav />}
      {showBottomNav && <div className={styles.spacer} />}
    </div>
  );
}
