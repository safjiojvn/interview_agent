import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ROUTES, APP_NAME, APP_TAGLINE } from '../config';
import { Button } from '../components/Button';
import { Input } from '../components/Input';
import styles from './Auth.module.css';

export function Login() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [phone, setPhone] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    setError('');
    if (!phone.trim() || !password) {
      setError('请填写手机号/账号和密码');
      return;
    }
    login({ name: phone, id: `AI_${Date.now().toString().slice(-8)}` });
    navigate(ROUTES.HOME, { replace: true });
  };

  return (
    <div className={styles.page}>
      <div className={styles.brand}>
        <h1 className={styles.appName}>{APP_NAME}</h1>
        <p className={styles.tagline}>{APP_TAGLINE}</p>
      </div>
      <form className={styles.form} onSubmit={handleSubmit}>
        <Input
          placeholder="手机号 / 账号"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
          autoComplete="username"
        />
        <Input
          type="password"
          placeholder="密码"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
        />
        {error && <p className={styles.error}>{error}</p>}
        <Button type="submit" fullWidth primary>登录</Button>
        <p className={styles.footer}>
          没有账号? <Link to={ROUTES.REGISTER}>立即注册</Link>
        </p>
      </form>
    </div>
  );
}
