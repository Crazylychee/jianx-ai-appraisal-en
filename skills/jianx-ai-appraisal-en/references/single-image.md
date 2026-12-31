# Single photo: point-by-point guidance

Do not read this file for 钱币、邮票、瓷器、玉石; go back to SKILL.md and run only `scripts/appraise_category.py`.

Use this file when point-by-point appraisal has not started, this turn has only one photo, and the catalog determines that AI appraisal is supported. After point-by-point appraisal has started, if the user sends one or more photos without other instructions, also use this file and handle them one by one in photo order.

Once the point matches, upload the single photo as described in auth-and-tools, then call `appraise_point` (`file_id` + `point_id`, without `oaid`). Do not use `appraise_points`, `appraise_images`, or `appraise_nopointer`. Do not run the overall appraisal at this step. Call `appraise_overall` only when the overall-appraisal conditions at the end of this file are met.

Record `said` only when `status` is `success` and `said` is non-empty. On failure, do not crop, rotate, or repaint, and do not rerun with the same `point_id`. If `message` says the shooting position is wrong or no appraisal point was detected: explain that this photo is not the point just asked for, and the first point recognition is void. Do not ask the user to retake this point based on the first recognition. Reuse the same uploaded photo to try the paired other side that has not been tried, for example if the tube-front logo fails, try the tube-back; if the tube-back fails, try the tube-front logo. Seeing a logo does not mean it must be the front. If both fail, use `message` to ask the user to retake. Do not exhaustively try points that clearly are not in the picture, such as packaging boxes or applicator heads.

## First photo

1. Identify the category, brand, and series. Ask first if unsure.
2. For 美妆、包袋、鞋靴、酒水, first write the series name from the image, then run `catalog_query.py resolve --series`. Without `--series`, the script no longer defaults to 「全品牌通用瓶」. If it returns 「这个品牌有多个系列」, choose the matching product series from the list and resolve again. When a series name contains 「全品牌通用」 or 「无损」, do not use it if the brand has a matching product series. When the series name does not match, `series_id` is 0, or `point_count` is 0, and the category is 美妆、鞋靴、腕表、包袋、酒水、服饰: first run `scripts/recognize_style.py` once as described in [catalog.md](catalog.md). With only 1 photo in this turn, pass that photo's local path or https URL to `--images`. With multiple photos already, pass all to `--images`, put the exterior photo first, and specify it with `--waiguan`. Do not call it for other categories. Do not issue, upload, or call `recognize_style` yourself. The recognition result is for reference only; adopt it only if it matches the catalog and the photos. If it still does not match, consider universal box or universal bottle, or say unsupported per wording. Do not switch to the universal box before style recognition. Do not call `recognize_style` for 配饰; resolve according to the 配饰 section in [catalog.md](catalog.md). When it returns 「系列名没有精确对上」, pick one entry from `suggestions` based on the image: if its `series_id` is not 0, pass `--series-id`; if it is 0, pass that entry's `--brand-id` and do not write `--series`.
3. `list_points`: `queryId` = `query_id`, `hierarchy` as the string `"1"` or `"2"`. Use only `description` for how to shoot and only `example_img` for examples. Put URLs verbatim into Markdown images; do not change to preview endpoints.
4. Handle this photo using "Recognizing points from the image" below. If it matches a point, run the point appraisal and record the non-empty `said`. If it matches no point, treat it only as style recognition and do not appraise.
5. Every time, first state the brand and series in one sentence, then list all points and current progress in order. Order: required (`must=1`), then `important`, then the rest. Mark only `must=1` points as required. Mark points already appraised successfully and include their scores. Mark unsuccessful points as not shot yet. Then expand only the next unsuccessful point; do not write out the shooting instructions for every point at once.
   Do not run the overall appraisal and do not say genuine or fake.
   - Say "Next to shoot: [point name]." The point name must come from this point list.
   - Use that point's `description` to explain the part, angle, and what must be captured clearly. Do not expand the description into parts not in the list.
   - If there is an `example_img`, send the example image for comparison. Write `![point name](original example_img URL)`. Use `stick_figure_url` and `big_stick_figure_url` verbatim the same way. Never change them to `previewMaterialImageV2`, `oss/preview`, or `?path=`; never change the domain; never keep only the filename.
   - Tell the user they can shoot just this one, or shoot all remaining points and send them together. When multiple photos arrive at once, still appraise them one by one under "Continuing with more photos"; do not switch to `appraise_multi.py`. Do not suggest parts outside the list. Once every point in the list is covered, stop asking for photos.

## Recognizing points from the image

Detailed shooting instructions still expand only one point at a time. List the point list and progress every time. After receiving a photo, first match it against all points of this item, then decide whether to appraise. Use only the point names and `description` from `list_points`, matching by image content. Never force a match; see "Point name matching" in [catalog.md](catalog.md). Before point questions have started, if the photo matches any point, appraise it; if it matches none, do only style recognition and then ask for the first point in order.

1. Strictly matches the point currently being asked: upload and call `appraise_point` with that point's `point_id`.
2. Does not match the current point but strictly matches another point without a successful `said` yet: run that point's `point_id`. Tell the user this photo was accepted as [point name]. Do not reject it just because it is not the current point.
3. Matches a point that already has a successful `said`: do not appraise again. Tell the user this angle is already covered.
4. Matches no point: do not appraise. Ask for a retake according to the current point's `description`. Do not assign the closest-looking point.
5. A point already run returns wrong shooting position or no appraisal point detected: that point is wrong; do not use it again and do not immediately ask the user to retake. Use the original photo to try the paired other side (front logo ↔ tube back). If the other side succeeds, accept it as that point. If both fail, ask the user to retake. Do not try parts clearly absent from the image.

After appraising or skipping, the next point to shoot still follows the original order, taking the first point without a successful point appraisal. If this photo was accepted as another point and the current point has not succeeded, the next sentence still asks for the current point.

## Continuing with more photos

While there is no overall order yet, if the user sends more photos, whether one or several in this turn, and does not explicitly ask to re-appraise the whole package, treat them as photo-by-photo point appraisals. In photo order, run "Recognizing points from the image" for each and record the `said` for each success. Do not stop point-by-point and do not switch to `appraise_multi.py`. If the user adds photos after a successful overall appraisal, do not reuse these `said` values; follow "Adding photos after an overall appraisal" in SKILL.md.

If the user says to skip or that this angle cannot be shot: record it and guide the next point. For a skipped required point, note that the result will be less accurate without it. Skipping alone does not trigger an overall appraisal.

## When to run the overall appraisal

While there is no overall order yet, run the overall appraisal in only these two cases, using successful `said` values recorded in this session that have not entered an order. Do not include `reject`, empty `said`, or a `said` later measured again for the same point. Keep only one successful `said` per point. Do not run `appraise_multi.py` again, and do not re-recognize points from original photos. If the user adds photos after a successful overall appraisal, do not use this section; follow "Adding photos after an overall appraisal" in SKILL.md.

1. The user says there are no more photos, asks to appraise, asks directly for a conclusion, a final result, an overall assessment, or expresses the same intent, such as "not shooting anymore", "that's all", "give me the result", "give me the conclusion".
2. The point list has no next point without a successful point appraisal.

With zero successful `said` values: do not run the overall appraisal and do not say genuine or fake. Explain that there are no points to summarize yet and continue guiding the next point.

With at least 1 successful `said`: call `appraise_overall`. Set `saids` to those values joined by commas. Both `must_count` and `done_count` equal the number of valid point appraisals. Include this run's `kind_id`, `brand_id`, `series_id` (0 if no series), `category_name`, `brand_name`, `brand_en_name`, `series_name`, and `series_en_name`. Do not pass `oaid`. Use the returned `reply` to state the conclusion per the wording rules.

When neither case above has occurred yet: after a point appraisal succeeds, report only that point's name and score, list progress, and expand the next point. Do not write "Conclusion: Genuine" or "Conclusion: Fake", and do not add an expert appraisal record. Do not say "one side alone cannot produce an overall conclusion".

## An overall order already exists and the user adds photos

Do not merge old `said` values with new ones, and do not pass an order ID to `appraise_point`. Follow "Adding photos after an overall appraisal" in SKILL.md: re-upload every local original photo from the previous order with its original `point_id` and appraise it, then appraise new photos after matching them to points, and call `appraise_overall` only with the new `said` values from this run.

"This angle is already covered" applies only while there is no overall order yet. After an overall appraisal, newly added photos are new points, and old points must also be re-appraised from the original photos. If the user is retaking an existing point, replace that point with the new photo.

State the conclusion from the new order's `reply` per the wording rules. Do not tell the user that old photos cannot be submitted again, do not restate the failure reason of the overall appraisal, and do not say the old conclusion is still valid.
