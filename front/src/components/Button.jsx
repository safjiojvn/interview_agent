import styles from './Button.module.css';

/**
 * 主按钮 / 次要按钮
 */
export function Button({ children, primary = true, fullWidth, className = '', ...props }) {
  return (
    <button
      type="button"
      className={`${primary ? styles.primary : styles.secondary} ${fullWidth ? styles.fullWidth : ''} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
