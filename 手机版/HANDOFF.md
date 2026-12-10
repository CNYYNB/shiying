# 拾影交接说明（给接手的 AI / 开发者）

当前版本：**2.4.1（versionCode 7）**，2026-11-25 构建（只改界面和文档里的宣传用语，功能与 2.4 相同；2.4 = versionCode 6，新增 Telegram 账号登录下载）。包名 `com.louis.shiying`。
详细技术笔记（各平台解析细节、yt-dlp 参数、YouTube/Deno/PO token 实现）见 `DEV-NOTES.md`，先读它。

## 1. 技术栈
- Kotlin + 传统 View（无 Compose、无 Material 库），minSdk 24，targetSdk 34，JDK 17 编译。
- OkHttp 4.12、androidx.webkit。
- youtubedl-android 0.18.1（yt-dlp + Python 3.12 + QuickJS + ffmpeg），ABI 拆包：arm64-v8a、armeabi-v7a（不出 universal，会到约 200 MB）。
- 内置 yt-dlp：`app/src/main/res/raw/ytdlp`（官方 zipapp 2026.11.23），升级时同时改 `Engine.BUNDLED_YTDLP`。
- 必须保持 `jniLibs.useLegacyPackaging = true`（要从 nativeLibraryDir 执行 libpython / libffmpeg）。
- Telegram（2.4）：**自己写的 Kotlin MTProto**（`mtproto/` 包，纯 JVM、无原生库、无新依赖），运行时解析 `assets/telegram/api.tl` + `schema.tl`（layer 198，与电脑版 GramJS 2.26 相同）。为什么不用 TDLib / GramJS / JVM 库见 DEV-NOTES「Telegram（2.4）」。

## 2. 代码地图（app/src/main/java/com/louis/shiying/）
| 文件 | 作用 |
|---|---|
| MainActivity.kt | 主界面、预览卡、菜单（画质、更新引擎、安装 Deno、诊断日志、登录、检查更新） |
| Links.kt / Platform.kt / Extractor.kt | 从文本里找链接、识别平台、路由到解析器 |
| Parser.kt | 抖音原生解析 |
| Kuaishou.kt / Xhs.kt | 快手、小红书原生解析 |
| Engine.kt / YtdlpSupport.kt | yt-dlp 进程、参数、cookies、更新、错误归类 |
| Deno.kt | 复用/下载 YTDLnis Deno 组件包，给 yt-dlp 传 `--js-runtimes deno:` |
| PoToken.kt + assets/potoken.js + assets/ytdlp-plugins | WebView 生成 YouTube PO token（最后的兜底） |
| Downloader.kt / DownloadService.kt / Saver.kt | 下载、前台服务通知、写入相册（MediaStore） |
| History.kt / Thumbs.kt | 下载记录与封面 |
| BrowserActivity.kt / WebCapture.kt | 可选网页登录、WebView 抓取兜底 |
| Updater.kt / UpdateSources.kt | 应用内检查更新（多镜像读 version.json） |
| Diag.kt | 复制诊断日志 |
| TgSupport.kt | Telegram 纯函数：链接解析、代理解析、错误 → 中文、挑媒体、相册、禁止保存检查、日志脱敏、手机号 / api_id 校验 |
| TgService.kt | Telegram 链接 → Post（频道 / 私密频道对话列表 / 评论区 / 相册 / noforwards），MTProto 分块并发下载（TgSink） |
| TgAccount.kt | 登录（api_id/api_hash → 手机号 → 验证码 → 两步验证 SRP）、加密会话、代理候选、测试连接、退出（auth.logOut）、诊断日志 |
| TgApp.kt | `Tg` 单例（接路由 / 下载服务 / MediaStore）、`KeystoreTgStore`（Android Keystore AES-GCM） |
| TelegramActivity.kt | Telegram 登录界面（全中文，申请 api_id 步骤、代理、测试连接、退出登录、复制诊断日志） |
| mtproto/Tl.kt · Crypto.kt · Transport.kt · MtConnection.kt · TgClient.kt | TL 序列化、AES-IGE/CTR/RSA_PAD/DH/SRP、obfuscated2 传输（直连 / SOCKS5 / MTProxy 普通+dd）、加密会话、多 DC 客户端 |
| Quality.kt / Net.kt / App.kt | 画质档位、网络工具、Application 初始化 |

测试在 `app/src/test/`（103 个：原 68 个 + Telegram 35 个；`LiveExtractTest`、`TgLiveTest`、`TgE2ETest`、DenoTest 里的联网项默认跳过）：`gradle :app:testReleaseUnitTest`。
Telegram 测试：`TgLinkTest`（链接 / 平台 / 路由 / 代理 / 错误 / 脱敏 / 输入）、`TgMtprotoTest`（与 GramJS 生成的 `src/test/resources/tg/gramjs-fixtures.json` 逐字节比对；`node tools/tg-fixtures.js <GramJS 目录>` 重新生成）、`TgServiceTest`（假 API：解析 / 相册 / 评论 / 私密频道 / 禁止保存 / 下载 / 取消 / 退出）。
`SHIYING_TG_LIVE=1`（可加 `SHIYING_TG_PROXY=socks5://…` 或 `tg://proxy?…`）连真实 Telegram 服务器做握手 + 加密 RPC（不需要账号）。`SHIYING_TG_E2E=1` 是测试服务器上的完整登录 / 下载 / 退出流程，但 2026-11 测试服务器拒绝测试号验证码（GramJS 也一样），现在会自动跳过。

## 3. 构建
1. 装 JDK 17+、Android SDK（platform 34、build-tools 34）、Gradle 8.9（仓库里没有 gradlew，可自行 `gradle wrapper --gradle-version 8.9` 生成）。
   aarch64 Linux（Hark 沙箱）上 Google 的 aapt2 是 x86 的：用 lzhiyong/android-sdk-tools 35.0.2 的静态 aarch64 aapt2，`~/.gradle/gradle.properties` 里写 `android.aapt2FromMavenOverride=…`（2.4 就是这样构建的）。
2. `local.properties` 写 `sdk.dir=...`。
3. 签名：把私密包里的 `keystore.properties` 放项目根目录、`myplayer-debug.jks` 放 `keystore/`。
4. `gradle :app:assembleRelease` → `app/build/outputs/apk/release/app-arm64-v8a-release.apk` 等。

**签名很重要**：必须用同一个 keystore（证书 SHA-256 `48bca8fe…0901586`），已装的用户才能覆盖升级。keystore 和密码**不要上传 GitHub**。

## 4. 发布与应用内更新
- App 启动时读 `version.json`（地址在 `UpdateSources.kt`）：当前 `https://shiying-louis.pages.dev/version.json`，第二镜像 jsDelivr（GitHub 仓库 `louis-shiying/shiying-update` 尚未创建，只是占位）。
- 现有部署：Cloudflare Pages 项目 `shiying-louis` 放 version.json / index.html / `_headers`；APK 放 R2 桶 `shiying-update`（Pages 单文件上限 25 MiB）。
- `tools/make-update-site.sh` 生成更新站（changelog 取 `tools/notes-<版本>.txt`）；`publish/deploy.sh` 需要 `CF_ACCOUNT_ID` 和有权限的 Cloudflare API Token（原脚本里 token 由 Hark 沙箱代理注入，换环境要自己加 `Authorization: Bearer $CF_API_TOKEN`）。
- 开源后更简单的方案：用 GitHub Releases 放 APK，version.json 指向 Releases 链接，并把 jsDelivr 镜像指向真实仓库。

## 5. 已知问题 / 待办
- Telegram（2.4）：**真实账号登录没法在沙箱里测**（需要 Luke 的手机号和验证码）。已验证：真实服务器握手 + 加密 RPC（直连、SOCKS5 带密码、MTProxy 普通 / dd，都返回预期的 API_ID_INVALID）、TL / IGE / SRP 与 GramJS 逐字节一致、假 API 的解析 / 下载流程。没验证：真实登录、两步验证、真实频道下载速度、FILE_MIGRATE / 导入授权到文件 DC、手机上的 Keystore。
- Telegram 限制：不支持 FakeTLS（ee）MTProxy 和 HTTP 代理；CDN 重定向（upload.fileCdnRedirect）不支持（拾影不声明 cdn_supported，服务器不会给）；贴纸 / 语音 / 普通文件 / 付费内容不下载；私聊和小群没有消息链接。
- YouTube：节点 IP 被标记时会出现 429 / “Sign in to confirm you're not a bot”，换节点即可；2.3 用 Deno 后用户实测可下载。armeabi-v7a 没有 Deno 版本，只能用 QuickJS。
- 哔哩哔哩：未登录通常只有 480p/720p；大会员内容不支持；沙箱测过 412 风控。
- 小红书：海外 IP 会被重定向到 404；Instagram 易被限流；Vimeo 常要登录。
- IG / X / FB 纯图片帖不下载；直播、合集、用户主页不支持；快手图集未在线实测。
- 视频号：无公开分享链接，不支持。
- 想做：电脑版（Windows，yt-dlp + ffmpeg + Deno 原生可用，主要工作是移植抖音/快手/小红书解析和做中文界面）。

## 6. 设计约定
- 全中文界面，红白高对比；图标为橙红渐变“播放 + 下载箭头”（`icon-src/make_icon.py`，预览 `docs/icon-512.png`）。
- 仅供个人使用，不支持私密 / 仅好友 / 已删除内容，不接入盗版来源。

## 7. 沙箱专用文件（可忽略）
`tools/run-live-test.sh`、`tools/pot-cdp-test.mjs`、`tools/probe.py`、`tools/yt-fallback-test.sh` 里有 Hark 沙箱路径，只是开发时的测试脚本。
