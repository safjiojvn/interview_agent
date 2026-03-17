import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ROUTES } from '../config';
import { Button } from '../components/Button';
import { Input } from '../components/Input';
import styles from './Auth.module.css';

export function Register() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    setError('');
    if (!phone.trim() || !password) {
      setError('请填写手机号和密码');
      return;
    }
    if (password !== confirmPassword) {
      setError('两次密码不一致');
      return;
    }
    login({ name: phone, id: `AI_${Date.now().toString().slice(-8)}` });
    navigate(ROUTES.HOME, { replace: true });
  };

  return (
    <div className={styles.page}>
      <button type="button" className={styles.backLink} onClick={() => navigate(-1)}>‹</button>
      <div className={styles.brand}>
        <h1 className={styles.registerTitle}>创建新账号</h1>
        <p className={styles.tagline}>开启您的智能职场之旅</p>
      </div>
      <form className={styles.form} onSubmit={handleSubmit}>
        <Input placeholder="输入手机号" value={phone} onChange={(e) => setPhone(e.target.value)} />
        <Input type="password" placeholder="密码" value={password} onChange={(e) => setPassword(e.target.value)} />
        <Input type="password" placeholder="再次输入密码" value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} />
        {error && <p className={styles.error}>{error}</p>}
        <Button type="submit" fullWidth primary>注册并登录</Button>
      </form>
    </div>
  );
}
