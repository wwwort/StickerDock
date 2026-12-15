# 导入与构建

项目按个人离线使用设计。日常在 Windows 运行 Python 服务即可。快捷面板、安卓构建、高清处理和本地语义模型均可单独选用。以下命令从项目根目录运行，先按 [README](../README.md) 建立 Python 环境。构建在 Windows x64 验证。

## 投稿验证

提交入口在桌面完整图库的「分组与包」内。预览和本地导出无需联网。真实投稿需要安装在标准位置的 GitHub CLI。单元测试模拟 GitHub 写入，覆盖直接分支、创建与复用 fork、登录账号变化、取消、重复提交、部分失败和隐私字段过滤。请勿用真实用户图片验证在线提交流程。

## 社区包

运行 `python tools/community.py --zip`，校验 community/packs 下的公开清单和图片，并输出到 work/community。工具只读取社区包目录。为避免误传，发布时逐项指定经过审查的 ZIP，勿上传整个构建目录。详见[投稿说明](../CONTRIBUTING.md)。

## 自带素材

- 页面里的「导入表情」写入 `user/`，适合个人临时加图。可以输入新的来源组名，同一个名称会归入同一组。
- [批量导入脚本](../tools/add_group.py) 用于建设内置库。停止本地服务后运行，避免同一时间修改索引。用 `--name` 指定组名，或在 [group.json](../examples/group.json) 中设 `group`。两者都不填时取文件夹名称。
- `items` 的键是目录内完整文件名。`tags` 的第一项表示主要情绪，`characters` 和 `bands` 为角色与系列数组。`scene` 写使用场景，`text` 写图中文字，`credit` 写使用时需要显示的署名。可在顶层为整组设置 `source`、`author`、`page`、`characters`、`bands` 和 `tags`，单图值优先。来源链接请使用 HTTP 或 HTTPS。
- 内置库生成 `data/library.json` 与 `data/offline.js`，原文件存入 `originals/`。静态 WebP 提供 PNG 兼容副本。脚本追加新内容，完全相同的文件不会重复计入其他来源。不同来源间的混搭使用自定义包。
- 自定义包按图片 ID 引用，Windows 与本机服务共用 `user/packs.json`，爱心等标记在 `user/marks.json`。不要直接修改图片 ID。迁移前先退出应用，完整备份数据目录。

## Windows 安装包

仅为当前用户安装到 %LOCALAPPDATA%\Programs\StickerDock，需 x64 Windows 10/11、.NET Framework 4.8 和 WebView2 Runtime。内置 Python 和离线词表检索，个人图库、模型和示例均不打包。安装完成后可立即打开快速选图。双击桌面或开始菜单快捷方式也能直接呼出。登录启动项单独带 --tray 参数，不打开选图窗口。

构建使用 64 位 Python 3.11 或 3.12 和 NSIS 3（makensis.exe 在 PATH 中，或把 MAKENSIS 设为它的完整路径）。先按下节获取 WebView2 SDK，再在项目根目录运行以下命令。

```powershell
& '.\tools\build-panel.ps1'
python -X utf8 tools/build-windows.py
python -X utf8 tools/build-installer.py --test
python -X utf8 tools/test-installer.py
python -X utf8 tools/build-installer.py
```

测试脚本需安装 requirements.txt 中的 pywin32。测试安装包将安装路径、快捷方式重定向到工作目录，不写卸载注册表。只分发 work/winbuild/StickerDock-Setup-x64.exe。构建目录里的 TestSetup.exe 仅供测试。打包前不要在 dist 中运行程序，以免留下个人数据。再次构建时可给 build-windows.py 加 --offline 复用已安装的打包依赖。默认构建不签名。

首次安装默认勾选桌面、开始菜单，自启动需主动勾选。已安装用户再次运行安装包时会沿用当前快捷方式和热键，可在安装页修改。热键被占用时以托盘提示为准。升级或卸载前先从托盘退出应用。在 Windows 的「已安装的应用」中选择 StickerDock 可卸载。卸载仅清理程序文件和指向本安装的快捷方式，保留个人图库、收藏、设置和缓存。迁移前请先备份整个数据目录。

## Windows 快捷面板

需要 .NET Framework 4.8、系统 WebView2 Runtime 与 Python 的 pywin32。下面的脚本下载固定版本的 [WebView2 SDK](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3351.48)，校验文件后只把编译依赖与许可信息解到本项目。

```powershell
.\.venv\Scripts\python.exe tools/fetch_tools.py panel
& '.\tools\build-panel.ps1'
& '.\启动聊天助手.cmd' --check
& '.\启动聊天助手.cmd'
```

保持托盘运行，在 QQ、微信或 TIM 里点进输入框，按 Alt + Q。右键托盘图标可更换快捷键。点图自动粘贴可取消，Ctrl + 单击临时只复制，Shift + 单击复制文件。面板用前台窗口和焦点等信息检查返回目标，识别不确定时可手动粘贴。QQ 的设备传输入口根据界面控件识别，其他语言、版本或布局可能影响判断。

## Android

使用 Windows、JDK 21 与 Python 3.11。若 JDK 不在默认安装目录，设置环境变量 `POCKET_JDK` 指向 JDK 根目录。先用批量导入脚本建立内置图库，或者运行一次 `tools/demo.py`。手机包不包含电脑的 `user/`。

```powershell
.\.venv\Scripts\python.exe tools/fetch_tools.py android
.\.venv\Scripts\python.exe android/build.py
```

工具从 Google Maven 和 Android 开源项目下载 AAPT2、D8、apksig 和 API 35 接口，按固定 SHA-256 校验。输出位于 `手机版/StickerDock.apk`。编译需要完整的 JDK。私有签名材料在 `android/private/`，其中含本地口令，需单独妥善保管，不能分享。更新自己的包时保留密钥，在清单中递增 versionCode 后再构建。

可通过 USB 把 APK 传到自己的手机。也可安装 `opencv-python-headless` 后手动运行 `android/transfer.py`，在可信局域网通过临时 HTTP 二维码下载。随机链接十分钟后失效。该工具只提供本次 APK，请勿在公共网络开启。

安装后到「接入聊天」添加下拉磁贴，或在系统输入法设置里启用表情键盘。磁贴可在保留原输入法的情况下搜索图片。表情键盘用于选图，不能输入文字。长按预览可以把图加入现有包。在应用或下拉面板新建、改名和管理包。Android 使用系统媒体库保存图片；[图片键盘接口](https://developer.android.com/develop/ui/views/touch-and-input/image-keyboard)需要接收应用的编辑器支持。

## 可选的本地增强

- 本地语义排序可使用与 BGE 中文模型兼容的 ONNX 编码器。安装 `onnxruntime` 和 `tokenizers`，将模型与对应词表放在 `model/model_quantized.onnx` 和 `model/tokenizer.json`。需要兼容 `input_ids`、`token_type_ids`、`attention_mask` 以及首个输出的 CLS 向量。无模型时使用词表。
- [动漫超分](https://github.com/xinntao/Real-ESRGAN/blob/master/docs/anime_model.md)仅用于你有权处理的图。需 Vulkan、`opencv-python-headless` 及 [Windows 便携包](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) 中 20220424 版本的程序和模型。将可执行文件、vcomp140.dll 和 models 子目录放到 `model/anime-sr/`。先运行 `tools/enhance.py --sample` 看样张，再运行 `tools/enhance.py` 处理内置小尺寸静图。保留原件，副本和预览在 `hd/`。检查小字与透明边缘后再使用。

## 测试

在干净检出中运行。浏览器测试需要 Node.js、本机可用的 Playwright 和 Chromium，也可以通过 `BROWSER_BIN` 指定 Edge。浏览器测试仅使用四张示例，个人状态用临时目录隔离。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tools/demo.py
.\.venv\Scripts\python.exe app/server.py --check
.\.venv\Scripts\python.exe tests/browser.py
```

提交前检查暂存文件，尤其留意素材、截图、环境文件和签名目录。问题反馈可使用示例名称和复现步骤，请不要附私人对话。
