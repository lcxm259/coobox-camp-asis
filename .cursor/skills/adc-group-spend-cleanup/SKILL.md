---
name: adc-group-spend-cleanup
description: Runs the ADC group spend cleanup script. Use when the user asks to clean 组内消耗, remove old no-spend ID/TH video creatives, or 清理组内消耗.
---

# ADC 组内消耗清理

后续说清理组内消耗时，执行这个脚本。

## 执行

在项目根目录运行：

```bash
.venv/bin/python -m adc_group_spend.main
```

- 不要用 `run_adc_group_spend.command`，它会等待按键
- 若 `.venv` 不存在，先按 `requirements.txt` 安装依赖，再执行 `python -m playwright install chromium`
- 移除不可恢复；不要改脚本里的筛选和勾选规则
- 同一素材组内如有多条可清理素材，先清理日期更早的
- 每个素材组至少保留 25 条素材

## 回报

跑完后在对话里汇总：

- 跳过的产品
- 每个产品移除的条数
- 失败原因；不要打印 `.env` 里的密码
