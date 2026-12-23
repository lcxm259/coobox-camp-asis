from adc_group_spend.page import (
    expand_creative_set,
    expand_offer,
    list_creative_sets,
    query_product,
)


def creative_names(page, cs_id):
    return page.eval_on_selector_all(
        f"#cs_children_{cs_id} .cg-creative-name",
        "els => els.map(e => (e.innerText || '').trim()).filter(Boolean)",
    )


def remaining_removed_names(page, product, offer, cs, names):
    query_product(page, product)
    expand_offer(page, offer["id"])
    current_sets = {item["id"] for item in list_creative_sets(page, offer["id"])}
    if cs["id"] not in current_sets:
        return []
    expand_creative_set(page, cs["id"])
    present = set(creative_names(page, cs["id"]))
    return [name for name in names if name in present]


def confirm_removed(page, product, offer, cs, names):
    leftover = remaining_removed_names(page, product, offer, cs, names)
    if leftover:
        raise RuntimeError(
            "移除结果不明确，已停止：" + "、".join(leftover[:8])
        )
