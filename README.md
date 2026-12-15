# StickerDock

**离线选图，按聊天场景把不同作品的表情收进同一个包。** 支持 Windows 快捷面板、浏览器图库和 Android 表情键盘。

[下载 Windows x64 安装包](https://github.com/wwwort/StickerDock/releases/latest/download/StickerDock-Setup-x64.exe) · [按作品找资源](community/SOURCES.md) · [逛社区图库](community/README.md) · [推荐一个表情包](https://github.com/wwwort/StickerDock/issues/new?template=pack.yml) · [版本说明与校验值](https://github.com/wwwort/StickerDock/releases/latest)

**欢迎把你最爱用的表情带进来！** 自己画的、朋友授权分享的，都可以[投稿](CONTRIBUTING.md)。喜欢某位作者的作品但不确定能否转载？贴一条公开来源链接，聊聊你会在什么时候用它。我们也欢迎为已有的图补充标签和聊天场景。

你可以把手绘小熊的点头、猫咪的晚安和自己做的字幕图都放进「群聊常用」。同一张点头图也能留在「工作回复」里。两个包只记录图片编号，删除其中一个包，原图、另一个包和爱心收藏都保留。

![StickerDock 的四张原创文字示例](docs/demo.png)

## 先跑起来

### Windows 安装包

拿到 `StickerDock-Setup-x64.exe` 后可以直接安装，无需单独安装 Python。首次安装默认创建桌面和开始菜单快捷方式。勾选「登录 Windows 时自动启动」后，登录时只驻留托盘。呼出热键默认 **Alt + Q**，也可选 **F8**、**Alt + X**、**Alt + B** 或 **Ctrl + Alt + B**。这些选项都可以在托盘右键菜单里修改。

安装版从空库开始。先下载 [一句话回复 · 4 张](https://github.com/wwwort/StickerDock/releases/download/v0.1.0/hello.zip)，打开「完整图库 → 导入表情 → 导入社区 ZIP」，直接选中 hello.zip。试试搜索「晚安」。也可以单张导入自己的图片。升级或卸载前先从托盘退出。卸载保留数据和设置。详见[构建与验证](docs/build.md#windows-安装包)。

### 从图库直接投稿

打开「完整图库 → 分组与包 → 投稿到社区」，按来源选图，或直接点自定义包旁的「投稿」。填写作者、公开来源、许可和署名，预览待公开的原图与全部标注。仅保存 ZIP 可以全程离线。作品授权不明时，欢迎[推荐链接](https://github.com/wwwort/StickerDock/issues/new?template=pack.yml)。

在线投稿需要本机安装并登录 [GitHub CLI](https://cli.github.com/)。确认账号和公开范围后会创建公开分支并向本仓库提交 Pull Request，必要时在你的账号下创建公开 fork。请在提交前检查隐私，等待审核的内容也能被他人看到。详见[投稿说明](CONTRIBUTING.md)。

### 直接运行源码

在 Windows 上安装 Python 3.11 或 3.12，进入项目目录，在 PowerShell 中运行以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools/demo.py
& '.\启动图库.cmd'
```

第三行是可选的，会在本机生成四张简单的文字示例。跳过后从空图库开始。浏览器打开后，左侧点 **导入表情** 可以加一张自己的图片，填写来源分组、情绪、画面和使用场景。以后双击启动脚本即可使用。浏览器里按 `/` 搜索角色、台词或想表达的意思。

默认使用本地词表、角色别名、标签和场景文字排序。日常检索和本地导入无需账号、在线 API 或模型下载。服务仅监听电脑的回环地址。直接打开 `index.html` 可在初始化后浏览内置库，浏览器本地标记与本机服务独立，部分复制功能受浏览器限制。

## 收进自己的包

<img src="docs/packs.png" width="370" alt="选择来源和管理自定义包">

| 想做什么 | 操作 |
| --- | --- |
| 收图 | 点卡片左上的 **＋**，勾选已有包或新建。可以同时选多个包 |
| 移出 | 重新打开加包菜单，点亮着的包取消勾选 |
| 找包 | 点 **分组与包**，选自定义包、来源或系列。选中后仍能搜索和筛选 |
| 改名或删除 | 在 **分组与包** 中管理。删除需要单独确认 |
| 给原图加一颗心 | 点爱心，收藏独立于自定义包 |

完整图库与 Windows 面板共享同一份本地数据。手机的完整图库、下拉面板和表情键盘共用手机上的一份数据。两个设备之间没有自动同步。

## 批量加入一个新系列

在本机选一个单独的目录，放入自己拥有或有权使用的 PNG、JPG、GIF 或静态 WebP。可复制 [group.json 样例](examples/group.json) 到同级，按文件名填写标签、角色、台词和来源。缺少标注时使用文件名，未知作者保留为未知。

```powershell
.\.venv\Scripts\python.exe tools/add_group.py "D:\Pictures\手绘小动物" --name "手绘小动物"
```

重启图库和面板即可看到新来源。重复运行会按文件哈希跳过内置库里的相同文件。近似图会列出待复核，适合保留不同台词的版本。源目录不会被修改。脚本只读取这一层目录，单文件上限 15 MiB。动画请使用 GIF。更多说明见[导入与构建](docs/build.md)。

## 在聊天里用

- **Windows**　按[构建说明](docs/build.md)生成快捷面板后，双击「启动聊天助手.cmd」。在聊天输入框按 **Alt + Q**，点图尝试粘贴，按住 Ctrl 点图只复制。右键收藏，Shift 加右键打开加包菜单。面板不会按回车发送。聊天客户端可能弹出确认框或直接处理文件，请先在自己的测试会话验证。面板识别到 QQ「我的手机」时仅复制。
- **Android 10 及以上**　[用自己的素材构建 APK](docs/build.md)。从「接入聊天」添加下拉快捷磁贴或选用表情键盘。长按预览可收藏或加包。默认点图保存到相册，选择「插入」需目标编辑器支持且会再次确认。接收应用可能立即发送。支持情况因客户端和系统而异。

## 隐私与许可

仓库提供工具、原创示例和[社区投稿](community/README.md)。请勿提交未获分发许可的作品、聊天截图、个人收藏、导入记录、模型文件、签名密钥或包含私人素材的 APK。代码使用 [MIT 许可证](LICENSE)。图片、署名、模型和第三方组件各自的使用条件独立适用。

备份时请保存自己的 `user/`、`data/`、`originals/`、`previews/`、`compat/` 和可选的 `hd/`。这些目录默认被 Git 忽略。Android 签名目录应单独保管。

欢迎提交修复和新功能。请用原创占位图复现问题，提交前参考[测试步骤](docs/build.md#测试)。
