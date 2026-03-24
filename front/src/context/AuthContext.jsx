import { createContext, useContext, useState, useCallback } from 'react';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  // 单用户模式：默认已登录
  const [user] = useState({ id: 'default_user', name: '用户' });

  return (
    <AuthContext.Provider value={{ user, isLoggedIn: true }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
