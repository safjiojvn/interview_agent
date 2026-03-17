import { createContext, useContext, useState, useCallback } from 'react';

//创建一个上下文对象，用于存储用户信息，初始值为null
const AuthContext = createContext(null);

//定义一个常量，用于存储用户信息在localStorage中的键名
const USER_KEY = 'offer_pp_user';

function loadUser() {
  try {
    //从localStorage中获取用户信息
    const s = localStorage.getItem(USER_KEY);
    //如果用户信息存在，则解析为JSON对象
    return s ? JSON.parse(s) : null;
    //如果用户信息不存在，则返回null
  } catch {
    return null;
  }
}

//定义一个函数，用于提供用户信息
export function AuthProvider({ children }) {
  const [user, setUserState] = useState(loadUser);

  const login = useCallback((userInfo) => {
    setUserState(userInfo);
    localStorage.setItem(USER_KEY, JSON.stringify(userInfo));
  }, []);

  const logout = useCallback(() => {
    setUserState(null);
    localStorage.removeItem(USER_KEY);
  }, []);

  //返回一个AuthContext.Provider组件，用于提供用户信息
  return (
    //将用户信息、登录函数、注销函数和登录状态作为value传递给AuthContext.Provider组件
    //user可能为null或undefined，所以需要用双非运算符来转换为布尔值
    <AuthContext.Provider value={{ user, login, logout, isLoggedIn: !!user }}>
      {children}
    </AuthContext.Provider>
  );
}

//定义一个函数，用于获取用户信息
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
