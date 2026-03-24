import styles from './Button.module.css';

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
