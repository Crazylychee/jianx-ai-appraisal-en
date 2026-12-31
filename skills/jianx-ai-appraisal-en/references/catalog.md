# Recognizing styles and checking AI appraisal support

Never open `catalog.json`.

Read the category, brand, and series from the image first, then run this once:

```bash
python "${SCRIPTS}/catalog_query.py" resolve --kind 鞋靴 --brand 耐克 --series "Zoom Pegasus"
python "${SCRIPTS}/catalog_query.py" resolve --kind 服饰 --brand 阿迪达斯
python "${SCRIPTS}/catalog_query.py" resolve --kind 腕表 --brand 劳力士
python "${SCRIPTS}/catalog_query.py" resolve --kind 美妆 --brand 肌肤之钥 --series 长管隔离
```

`SCRIPTS` is `${CLAUDE_SKILL_DIR}/scripts`. One `resolve` returns `kind_id`, `brand_id`, `series_id`, `single_key`, `hierarchy`, `query_id`, `points`, `must_points`, and `point_count`. Do not split it into four queries `kinds`, `brands`, `series`, `points`. The last four commands are only for checking names when `resolve` fails.

Run `python "${SCRIPTS}/export_catalog.py"` only when the user or a developer needs to refresh the catalog; do not run it for daily appraisals.

## User wording → catalog category

First choose the catalog category name below based on the image and the user's words, then query with that name. Do not use colloquial names directly as `kind_id`.

| What the user may say | Catalog category name |
| --- | --- |
| bags | 包袋 |
| shoes / footwear | 鞋靴 |
| watches | 腕表 |
| beauty / cosmetics | 美妆; look at 美妆无损 only when shooting boxes/bottles and no product series matches |
| liquor / wine | 酒水 |
| accessories | 配饰 |
| jewelry | 首饰 |
| jewelry / jade / jadeite / hetian jade | 玉石 |
| woodwork / bracelets | 手串 (brand is often 「全木作」) |
| stamps | 邮票 |
| porcelain | 瓷器 |
| coins | 钱币 |
| trading cards | 卡牌 |
| apparel / clothes | 服饰 |

The catalog also has 药材, 大闸蟹, etc. If the image and the user's words match and `resolve` has appraisal points, they are supported too. Categories without AI appraisal enabled are not in this table; treat them as unsupported, for example 潮玩、古玩文玩、3C无损、宠物、日化. Category 「其他」 is unsupported.

## How to judge support

Supported = `resolve` succeeds and `point_count > 0`. This means the style is matched and appraisal can start.

Unsupported = the category or brand does not exist, or the series does not match and style recognition cannot help. When the series name does not match, `series_id` is 0, or `point_count` is 0, first try style recognition below and retry; do not immediately say unsupported, and do not immediately switch to universal box or universal bottle. Algorithm multi-image recognition also requires a matched style; when the style cannot be recognized, do not call `appraise_nopointer` or `appraise_images`.

Once `point_count > 0`, how to appraise depends on photo count and category. One photo uses point-by-point guidance. With multiple photos, the following categories use algorithm multi-image recognition; do not match points yourself:

包袋、鞋靴、服饰、美妆、腕表、配饰、酒水.

Scarves are 配饰 and belong to this list. 服饰 and 腕表 only need to match the brand. 配饰 supports both brand-series and category-brand as described in the 配饰 section below. 美妆、包袋、鞋靴、酒水 also need a matched series. For categories outside the list (卡牌、瓷器、钱币、手串、首饰、邮票, etc.), the Agent matches multiple photos to points by looking at the images. 潮玩、古玩文玩、3C无损、宠物、日化 are unsupported.

If multiple brands or series match and you cannot tell them apart: ask the user with the candidates. Do not pick the closest one and force an appraisal.

## 服饰 and 腕表

These two only need to match the brand. Do not ask for the series, and do not stop because of 「全系列（皮表带 / 钢表带）」.

```bash
python "${SCRIPTS}/catalog_query.py" resolve --kind 服饰 --brand 阿迪达斯
python "${SCRIPTS}/catalog_query.py" resolve --kind 腕表 --brand 劳力士
```

When `point_count` is 0, run `points` again without `--series`. If it is still 0, it is unsupported.

## 配饰

The 配饰 catalog has two configurations for a long time. `resolve` recognizes both; do not decide which one applies yourself, and do not match by brand alone. Scarves, belts, glasses, hats, jewelry, and sports bags all use category name 「配饰」.

- Brand-series: the brand is the product brand, and the series is something like necklace or ring. Appraisal points hang on the series.
- Category-brand: the brand column contains categories such as belt, glasses, hat, scarf, jewelry, or sports bag, while the series column contains product brands such as COACH or Gucci. Appraisal points may also hang directly on the brand with no series.

Write the product brand read from the image. Include the subcategory or series if you can recognize it. `--brand` and `--series` may be swapped:

```bash
python "${SCRIPTS}/catalog_query.py" resolve --kind 配饰 --brand 蒂芙尼 --series 项链
python "${SCRIPTS}/catalog_query.py" resolve --kind 配饰 --brand COACH --series 腰带
python "${SCRIPTS}/catalog_query.py" resolve --kind 配饰 --brand 腰带 --series COACH
```

If only the brand is given and exactly one entry matches, use this run's `hierarchy` and `query_id` directly. If multiple entries match, `error` is 「系列名没有精确对上」. Pick one entry from `suggestions` based on the image. If `series_id` is not 0, pass `--series-id`. If `series_id` is 0, pass that entry's `--brand-id` and do not write `--series`. Do not call `recognize_style`. Only when no entry matches is it unsupported.

## 美妆

Look at the image first, then choose a series. Without `--series`, `resolve` no longer defaults to 「全品牌通用瓶」. When it returns 「这个品牌有多个系列」, choose the product series from the list based on the image and resolve again. Do not fall into 「全品牌通用瓶」 or 「瓶子无损」 without checking the series.

1. If the image shows the product itself (tube, bottle, cream, cap, batch code, etc.) and the brand has a matching product series: use that series. For example, 肌肤之钥 钻光隔离霜 matches 「长管隔离」.
2. List series first, then choose:

```bash
python "${SCRIPTS}/catalog_query.py" series --kind 美妆 --brand 肌肤之钥
python "${SCRIPTS}/catalog_query.py" resolve --kind 美妆 --brand 肌肤之钥 --series 长管隔离
```

3. Series names containing 「通用瓶」「瓶子无损」「通用盒」「盒子无损」「无损」 are not product series. If the brand still has a matching product series, use that product series; do not switch to bottle-lossless or box-lossless.
4. If the series chosen from the image does not match, or `resolve` returns `series_id` 0 or `point_count` 0: when the category is 美妆、鞋靴、腕表、包袋、酒水、服饰, send the photos to style recognition first, then decide the series. Do not call it for other categories. Run `scripts/recognize_style.py` only once; do not issue, upload, or call `recognize_style` yourself. With one photo, pass only `--images`. With two or more, put the exterior photo first and write the same photo in `--waiguan`. At most 9 photos. The stdout `brand`, `series`, and `series_id` are for reference only. If they match the photos and catalog series, use that series name to `resolve` again. If they do not match, recognition fails, or the image is clearly not that series, do not force it.
5. After style recognition, if the photos are mostly boxes, the product series still does not match, but a box/lossless series exists with `point_count > 0`: count the style as the lossless series and treat it as supported. Multi-image still matches this series first; trading cards and lossless multi-image do not use algorithm multi-image recognition, but use Agent image-based point matching as described in [multi-image.md](multi-image.md).
6. If product series, style recognition, and lossless series all fail to match, or the point count is 0: unsupported. Do not use `appraise_nopointer` or `appraise_images` to guess the style.

## 卡牌 and 美妆无损

These two support AI. Single photos still use point-by-point guidance. For multiple photos after the style matches, the Agent matches each photo to a point by looking at it, then runs `appraise_batch.py`. Algorithm multi-image recognition does not cover these two categories. 3C无损 is unsupported. Only when the catalog has no brand or no points is it unsupported.

## Point name matching

For a single photo, first match it against all points of this item. When it does not match the current point but strictly matches another point that is not successful yet, appraise it as that point. For multi-image 卡牌 and lossless, still match point names by image content. If it matches no point, skip it; never force a match:

- 合格证 ≠ 鞋盒钢印 / 鞋盒侧标
- 鞋垫正面 ≠ 鞋垫背胶
- 鞋标 ≠ 走线
- 外观 ≠ 鞋标
- Do not stretch when point names differ greatly in meaning
