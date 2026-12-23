from adc_video_download.naming import parse_date


def ask_date_range():
    while True:
        start_text = input("请输入开始日期：").strip()
        end_text = input("请输入结束日期：").strip()
        try:
            start = parse_date(start_text)
            end = parse_date(end_text)
        except ValueError as exc:
            print(exc)
            continue
        if end < start:
            print("结束日期不能早于开始日期。")
            continue
        return start, end
