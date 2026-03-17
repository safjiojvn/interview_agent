import styles from './Input.module.css';

export function Input({ label, error, className = '', ...props }) {
  return (
    <div className={`${styles.wrap} ${className}`}>
      {label && <label className={styles.label}>{label}</label>}
      <input className={styles.input} {...props} />
      {error && <span className={styles.error}>{error}</span>}
    </div>
  );
}

export function TextArea({ label, error, className = '', ...props }) {
  return (
    <div className={`${styles.wrap} ${className}`}>
      {label && <label className={styles.label}>{label}</label>}
      <textarea className={`${styles.input} ${styles.textarea}`} {...props} />
      {error && <span className={styles.error}>{error}</span>}
    </div>
  );
}
