import { NavLink, useLocation } from 'react-router-dom';
import { ROUTES } from '../config';
import styles from './BottomNav.module.css';

const tabs = [
  { path: ROUTES.HOME, label: '首页', icon: '⌂' },
  { path: ROUTES.LEARN, label: '学习', icon: '≡' },
  { path: ROUTES.MY, label: '我的', icon: '👤' },
];

export function BottomNav() {
  const location = useLocation();
  const pathname = location.pathname;

  return (
    <nav className={styles.nav}>
      {tabs.map(({ path, label, icon }) => {
        const isActive = pathname === path || (path !== ROUTES.HOME && pathname.startsWith(path));
        return (
          <NavLink
            key={path}
            to={path}
            className={isActive ? styles.itemActive : styles.item}
          >
            <span className={styles.icon}>{icon}</span>
            <span>{label}</span>
          </NavLink>
        );
      })}
    </nav>
  );
}
