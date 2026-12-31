# Multiple photos outside the multi-image list

Do not read this file for 钱币、邮票、瓷器、玉石. Go back to SKILL.md and run `scripts/appraise_category.py` for each photo; do not match appraisal points.

Read this only when the category is not 包袋、鞋靴、服饰、美妆、腕表、配饰、酒水. For those categories, even if you can already see appraisal points, go back to SKILL.md and run only `appraise_multi.py`.

1. Read the category, brand, and series from the image, then run only:

```bash
python "${CLAUDE_SKILL_DIR}/scripts/catalog_query.py" resolve --kind 卡牌 --brand <brand> --series <series>
```

2. When `point_count` is 0: follow [wording.md](wording.md) to say this item is not currently supported for AI appraisal.
3. If there are appraisal points and this turn has at least 2 photos: match each photo to a point name by looking at the image, then run only `scripts/appraise_batch.py`. It issues, uploads, appraises points in batch, and runs the overall appraisal. Do not call `appraise_point` one by one, do not use `appraise_multi.py`, and do not call `create_uploads` yourself.

Trading cards do not use algorithm multi-image recognition. When `hierarchy` is `1` and `series_id` is 0: appraisal points hang on the brand, with no series. Pass `0` for `--series-id`, and use the returned IDs for `--kind-id` and `--brand-id`. Do not put `brand_id` into `--series-id`. Use only the returned point names.

```bash
python "${CLAUDE_SKILL_DIR}/scripts/appraise_batch.py" --kind-id <kind-id> --brand-id <brand-id> --series-id 0 --item 卡牌-正面=<front-photo> --item 卡牌-背面=<back-photo>
```

When `hierarchy` is `2`: use the returned `series_id` for `--series-id`; do not pass `0`.

4. With only 1 photo, appraise it point-by-point; see [single-image.md](single-image.md).
5. State the conclusion using `genuine_text` from the script stdout; do not call `get_order`.
6. If the user adds photos after a successful overall appraisal: do not appraise only the new photos, and do not mix old `said` values into the new overall appraisal. Follow "Adding photos after an overall appraisal" in SKILL.md: re-pair the original photos and new photos by point, then run `appraise_batch.py` again.
