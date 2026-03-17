# 在 Android 上运行本 React 项目为 App

你的项目已用 **Capacitor 8** 接好 Android，技术栈：**React + Vite + Capacitor**。按下面步骤即可在安卓上以 App 形式运行。

---

## 一、环境要求

1. **Node.js**（你已有）
2. **Android Studio**  
   - 下载：https://developer.android.com/studio  
   - 安装时勾选 **Android SDK**、**Android Virtual Device**
3. **JDK 17**（Android Studio 一般会带，或单独安装）

---

## 二、打包并同步到 Android（两种方式）

### 方式 A：用 npm 脚本（推荐）

```bash
# 一键：构建 Web → 同步到 android 目录 → 打开 Android Studio
npm run android

# 若已装好模拟器/真机，可直接运行到设备（不打开 Android Studio）
npm run android:run
```

### 方式 B：分步执行

```bash
# 1. 构建前端
npm run build

# 2. 把 dist 同步到 android/app/src/main/assets
npx cap sync android

# 3. 用 Android Studio 打开 android 目录
npx cap open android
```

在 Android Studio 里：选设备（模拟器或真机）→ 点 Run ▶ 即可安装并运行 App。

---

## 三、开发时：在真机/模拟器里看网页（热更新）

当前 `capacitor.config.json` 里已配置：

```json
"server": {
  "url": "http://localhost:5173",
  "cleartext": true
}
```

用法：

1. 终端运行：`npm run dev`（保证本机 5173 可访问）
2. 手机/模拟器与电脑在同一 WiFi，或模拟器用 `10.0.2.2:5173` 访问电脑
3. 执行：`npm run build && npx cap sync android`，然后用 Android Studio 运行 App  
   → App 会直接加载 `http://localhost:5173`，改代码即可热更新。

**打包正式版/给别人安装时**：把 `server` 整段删掉或注释，App 会使用打包进 apk 的 `dist` 内容，不依赖电脑。

---

## 四、已为你做的配置

| 项目 | 说明 |
|------|------|
| `vite.config.js` 的 `base: './'` | 保证打包后资源在 Android WebView 里用相对路径，避免 404 |
| `package.json` 脚本 | `android`、`android:run`、`cap:sync`、`cap:open` 方便打包与打开工程 |

---

## 五、常见问题

- **白屏**：先确认已执行 `npm run build` 再 `npx cap sync android`；确认 `capacitor.config.json` 里 `webDir` 为 `"dist"`。
- **Assets 404**：已通过 `base: './'` 处理；若仍有问题，检查 `dist` 里是否生成 `index.html` 和 `assets/`。
- **真机连不上 localhost**：开发时用电脑 IP（如 `http://192.168.x.x:5173`）并保证手机和电脑同一 WiFi；或只用模拟器 + `10.0.2.2:5173`。

按上述步骤即可在安卓上以 App 形式运行当前 React 项目；若要上架应用商店，在 Android Studio 里用 **Build → Generate Signed Bundle / APK** 打正式包即可。
