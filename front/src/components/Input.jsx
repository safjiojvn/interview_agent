import { forwardRef } from 'react';
import styles from './Input.module.css';

export const Input = forwardRef(({ label, error, className = '', ...props }, ref) => (
  <div className={`${styles.wrap} ${className}`}>
    {label && <label className={styles.label}>{label}</label>}
    <input ref={ref} className={styles.input} {...props} />
    {error && <span className={styles.error}>{error}</span>}
  </div>
));

export const TextArea = forwardRef(({ label, error, className = '', inputRef, ...props }, ref) => (
  <div className={`${styles.wrap} ${className}`}>
    {label && <label className={styles.label}>{label}</label>}
    <textarea ref={inputRef || ref} className={`${styles.input} ${styles.textarea}`} {...props} />
    {error && <span className={styles.error}>{error}</span>}
  </div>
));
