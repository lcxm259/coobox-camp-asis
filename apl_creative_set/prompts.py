import argparse

from apl_creative_set.naming import parse_material_date
from apl_creative_set.rules import normalize_country


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="创建 APL 创意组")
    parser.add_argument("--country", help="国家，ID、TH 或 US")
    parser.add_argument("--date", help="素材日期，YYYYMMDD / YYYY-MM-DD / YYYY/MM/DD")
    return parser.parse_args(argv)


def ask_country():
    while True:
        raw = input("请输入国家（ID/TH/US）：").strip()
        try:
            return normalize_country(raw)
        except ValueError as exc:
            print(exc)


def ask_date():
    while True:
        raw = input("请输入素材日期：").strip()
        try:
            return parse_material_date(raw)
        except ValueError as exc:
            print(exc)


def resolve_country_and_date(args):
    country = normalize_country(args.country) if args.country else ask_country()
    day = parse_material_date(args.date) if args.date else ask_date()
    return country, day
