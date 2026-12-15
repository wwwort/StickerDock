# 参与 StickerDock

## 推荐一个好用的表情包

[发一条推荐](https://github.com/wwwort/StickerDock/issues/new?template=pack.yml)，给出作者公开发布的链接，写一句你会怎么用它。比如「朋友说马上到，半小时后还没出门，我想回一个看穿一切的眼神」。不需要会 Git。拿不准授权时只贴链接，不上传图片或聊天记录。

## 提交自己的包

1. Fork 仓库，参考 [hello](community/packs/hello/) 在 community/packs 下新建独立目录。包名和图片名主体用 1–64 个小写英文字母、数字或连字符，首尾不用连字符。每包一位作者和一套授权，1–100 张图，清单和图片合计不超过 14 MiB。支持 PNG、JPG、JPEG、静态 WebP 和 GIF，扩展名小写。
2. 放入图片和 UTF-8 的 [group.json](community/packs/hello/group.json)。顶层填写 group、author、source、page、license、credit 和 items。page 使用去掉跟踪参数的公开 HTTPS 来源。license 写明允许在仓库及下载包中分发的许可，credit 给出实际署名文案。需附许可全文的作品，请在投稿时一并说明如何随包提供，确认分发条件后再合入。
3. items 以图片完整文件名为键。每张填写 tags、description、scene，第一项标签为主要情绪。可加 text、characters、bands、aliases、pick。优先写具体聊天场景，图片缩到聊天大小也应看得清。请去掉 EXIF、注释、定位、私聊信息和其他隐藏个人数据，保留作者要求的可见署名。
4. 按 [README](README.md) 安装依赖，运行 `python tools/community.py --zip`。把 work/community 中生成的对应 ZIP 导入空图库，检查动图、透明背景、文字和检索。不要提交生成的 ZIP 或整套本地图库。
5. 在 [社区目录](community/README.md) 增加包名、预览、作者和许可，发起 Pull Request。说明你与作品的关系、公开授权依据和使用场景。维护者会核对画面、来源、许可、隐私和重复情况。合入后可作为独立 ZIP 附在 Release 中。

请只提交自己的作品或已获明确公开再分发许可的内容。仓库代码采用 MIT，各素材按包内声明授权。公开可见、注明来源、持有一份图片都不能代替投稿授权。请勿上传私有图库目录、个人设置、密钥、模型或聊天截图。

## 修改工具

欢迎提交修复、改进检索或补充测试。请用仓库自带示例复现问题，按[构建与测试说明](docs/build.md)验证影响范围，提交前检查暂存文件。
