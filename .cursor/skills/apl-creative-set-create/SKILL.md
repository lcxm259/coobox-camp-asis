---
name: apl-creative-set-create
description: Creates AppLovin creative sets for a country and material date. Use when the user asks to create APL creative sets, including 创建印尼/泰国/美国 xxx 的 APL 创意组.
---

# APL 创意组创建

后续我说创建印尼、泰国或美国某日的 APL 创意组时，执行这个脚本。

## 执行

在项目根目录运行：

```bash
.venv/bin/python -m apl_creative_set.main --country <ID或TH或US> --date <素材日期>
```

- 国家只支持 `ID`、`TH`、`US`
- 美国定向国家为 `United States (US)`，语言为 `English`
- 日期可用 `YYYYMMDD`、`YYYY-MM-DD` 或 `YYYY/MM/DD`，表示素材文件夹日期
- 创意组名称日期使用北京时间当天 `MMDD`
- 不要改脚本里的产品名单、跳过规则和页面操作
- 若 `.venv` 不存在，先按 `requirements.txt` 安装依赖
- Save as live 和挂 campaign 会改线上投放；用户明确要求创建时再执行
- 中断或失败后，再次执行同一国家、同一素材日期命令会从断点继续
- 失败产品会重试；业务跳过不重试
- 创意组创建后关联至该产品下所有状态的 campaign
- 本次已 Save as live 但未挂上 campaign 的组，续跑时补挂该产品下所有状态的 campaign
- 跨过北京时间 0 点后续跑，沿用断点里原来的组名日期
- 等待素材审核时，每隔 30 秒关闭并重新打开素材库，再查看是否过审

## 路径

- 上传根路径跟随 ADC 下载路径
- ADC 路径变化、路径不存在，或用户要求改路径时，先问用户确认上传路径

## 登录

- 优先复用 `.apl_chrome_profile` 登录态
- 自动登录失败或被拦截时，请用户在打开的浏览器里手动登录
- 不要打印 `.env` 里的密码

## 回报

跑完后在对话里汇总：

- 国家、素材日期、组名日期、上传根路径
- 成功创建的创意组
- 跳过原因：同名、无素材、无 HTML、审核无过审视频
- 失败原因
