---
name: adc-video-library-download
description: Runs the ADC video library download script. Use when the user asks to download video library videos for a date or date range, including 下载xxx日的视频库视频.
---

# ADC 视频库下载

后续我说：下载xxx日的视频库视频时，请帮我执行这个脚本。

## 执行

在项目根目录运行现有脚本，不要重写下载流程，不要改页面操作规则。

单日：

```bash
.venv/bin/python -m adc_video_download.main --date <日期>
```

日期区间：

```bash
.venv/bin/python -m adc_video_download.main --start <开始日期> --end <结束日期>
```

- 日期可用 `YYYYMMDD`、`YYYY-MM-DD` 或 `YYYY/MM/DD`
- 用户只给一天时，用 `--date`
- 用户给出起止日期时，用 `--start` 和 `--end`
- 单日任务里，某个产品在指定日期没有对应国家素材时，脚本会改下前一天
- 跳过 TOJ、EJM、PGB、WSS 的素材下载
- 不要用 `run_adc_video_download.command`，它会等待按键
- 若 `.venv` 不存在，先按 `requirements.txt` 安装依赖，再执行 `python -m playwright install chromium`

## 路径

- 已保存路径且目录存在时，直接运行
- 首次运行、路径不存在，或用户要求改路径时，先问用户要保存根路径，再加 `--output <路径>`
- 不要把路径写死

## 回报

跑完后在对话里汇总：

- 使用的日期和保存路径
- 跳过的产品
- 改下前一天的产品、国家、日期
- 脚本输出里「无视频」的产品、国家、日期
- 失败原因；不要打印 `.env` 里的密码
