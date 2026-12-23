import argparse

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


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="下载 ADC 视频库视频")
    parser.add_argument("--date", help="单日，YYYYMMDD / YYYY-MM-DD / YYYY/MM/DD")
    parser.add_argument("--start", help="开始日期")
    parser.add_argument("--end", help="结束日期")
    parser.add_argument("--output", help="视频保存根路径")
    return parser.parse_args(argv)


def resolve_date_range(args):
    if args.date:
        if args.start or args.end:
            raise ValueError("请只使用 --date，或同时使用 --start 与 --end")
        day = parse_date(args.date)
        return day, day
    if args.start or args.end:
        if not (args.start and args.end):
            raise ValueError("使用日期区间时需要同时提供 --start 和 --end")
        start = parse_date(args.start)
        end = parse_date(args.end)
        if end < start:
            raise ValueError("结束日期不能早于开始日期。")
        return start, end
    return ask_date_range()
