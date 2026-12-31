# Authorization, tools, and uploads

Do not read this file for multi-image appraisals of 包袋、鞋靴、服饰、美妆、腕表、配饰、酒水. Those photos run only `scripts/appraise_multi.py`.

MCP: `https://chat-flow.turingsenseai.com/api/open/mcp`.

`SCRIPTS` = `${CLAUDE_SKILL_DIR}/scripts`. The token is written to `.jianx-auth.json` beside this skill, so authorization and `mcp_call.py` must use this same set of scripts.

## Unauthorized

Do not guess whether the user is on a phone or a computer. Always run only:

```bash
python "${SCRIPTS}/oauth_login.py"
```

This returns immediately and tries to open the system browser. Whether `opened_browser` is true or false, send the `url` from stdout to the user verbatim. Do not shorten the link, split parameters, or wrap it in another page. Do not read `.jianx-oauth-pending.json`. Do not omit the link just because you think the browser opened.

Tell the user `user_hint` verbatim: in the page that pops up, copy the authorization code, then return to this conversation and paste the code to finish connecting.

After approval, the authorization page first tries to send the grant back to this machine without navigating the address bar away. After the user returns to the conversation, first check whether this machine has already received it:

```bash
python "${SCRIPTS}/oauth_login.py" --status
```

Continue only when `ok` is true. If it is still waiting and the user sent an authorization code, pass it to `--callback`. The authorization code is valid for 5 minutes and can be used once. If this machine already received it, pasting it again fails; trust `--status`. Do not read the authorization code or access token aloud.

```bash
python "${SCRIPTS}/oauth_login.py" --callback "<authorization code from user>"
```

The token lasts about 7 days. After it expires, `mcp_call` returns `expired`; rerun the first command.

After that:

```bash
python "${SCRIPTS}/mcp_call.py" tools/list
python "${SCRIPTS}/mcp_call.py" tools/call <tool-name> "<json>"
python "${SCRIPTS}/mcp_call.py" --reply tools/call <tool-name> "<json>"
```

`--reply` prints `outputs.reply` flattened. When the business `status` is not success, the exit code is non-zero. On 401 / expired again, re-authorize.

Pass arguments in camelCase. `mcp_call.py` adds `api_env=pro` for `appraise_point`, `appraise_points`, `appraise_images`, `appraise_overall`, `appraise_nopointer`, and `recognize_style`. Do not change that value yourself.

## Tools

- `list_brands`: `kindId` (number). Only a fallback when the local catalog script cannot find the category.
- `list_series`: `brandId` (number). Only a fallback when the script cannot find the brand.
- `recognize_style`: supports only 美妆、鞋靴、腕表、包袋、酒水、服饰. Do not call it directly. When the series name does not match, run `scripts/recognize_style.py` only once; the script handles issuing, uploading, and style recognition. Other categories must not run it. One photo: one `--images` entry. Two or more: pass all to `--images` and set `--waiguan` to the full exterior photo among them. At most 9 photos. Do not pass `url`, do not pass `0`, `1`, `2`, or `4`, and do not modify the photos. The stdout `brand`, `series`, and `series_id` are for reference only. Use them with `resolve` only when they match the photos and catalog. If they do not match, do not force them and do not treat them as an appraisal conclusion.
- `list_points`: `queryId` + `hierarchy`. `hierarchy` must be the string `"1"` or `"2"`. Must be called for single-photo guidance. Use only the returned `description` for shooting instructions, only `example_img` for examples, `must` for required points, and `important` for priority order. Example images sent to the user must use `example_img`, `stick_figure_url`, and `big_stick_figure_url` verbatim as `![point name](original URL)`. Do not switch to `previewMaterialImageV2` or other preview endpoints. The local catalog has no descriptions or example images; do not invent them.
- `create_uploads`: `items: [{contentType}]`. Issue several at once.
- `create_upload`: `contentType`. For a single photo, or one by one when batch issuing fails.
- `appraise_point`: match one photo to one point. After a successful overall appraisal followed by more photos, re-upload and re-appraise both original and new photos to get new `said` values. `file_id` + `point_id`. Do not pass `oaid`, and do not reuse old `file_id` or old `said` values. For 钱币、邮票、瓷器、玉石 do not call this directly; use `appraise_category.py`.
- `appraise_nopointer`: multi-image algorithm recognition. Only for 包袋、鞋靴、服饰、美妆、腕表、配饰、酒水 when the style is matched and there are multiple photos in this turn. Scarves belong to 配饰. Arguments: `file_ids`, `brand_id`, `series_id`, `kind_id`, `single_key`, `brand_name`, `series_name`. The algorithm decides which appraisal point each photo is; `outputs.reply` contains point scores and the overall order. Do not call `get_order` again. Do not use for a single photo. Do not use when the style cannot be recognized.
- `appraise_images`: fallback only when `appraise_nopointer` returns unknown tool. Arguments must likewise include the matched `file_ids`, `brand_id`, `series_id`, `single_key`, `brand_name`, `series_name`. After the fallback, `appraise_overall` is still needed. The overall `reply` already contains order details; do not call `get_order` again.
- `appraise_points`: only for multi-image 卡牌、美妆无损、盒/瓶无损. `items: [{file_id, point_id}]`. The workflow keeps only the first 10 entries. 3C无损 is not supported. Prefer `appraise_batch.py` for these multi-image cases; do not call `appraise_point` one by one.
- `appraise_overall`: `saids` comma-separated; `must_count`, `done_count`, `kind_id`, `brand_id`, `series_id` (0 if none), `category_name`, `brand_name`, `brand_en_name`, `series_name`, `series_en_name`. In the point-by-point flow, call it when the user asks for a conclusion or when the point list has no next successful point, using the successful `said` values recorded. `must_count` and `done_count` both equal the number of valid point appraisals. Do not call it when there is not a single successful `said`. For multiple photos that arrive together before point-by-point starts, run the overall appraisal through `appraise_multi.py`, not by calling this tool yourself. While no overall order exists yet, use only successful `said` values from this session that have not entered an order. If the user adds photos after a successful overall appraisal, never include old `said` values; first re-appraise all original photos and new photos and use only the new `said` values. Do not pass `oaid`. On success, `outputs.reply` already has `genuine_text`, scores, `singles`, and `order`; do not call `get_order`. For 钱币、邮票、瓷器、玉石 do not assemble this call yourself; use `appraise_category.py`.
- `get_order`: only when neither overall reply above contains `genuine_text` and `singles`. Use `orderId` from the overall `oaid`, and `orderType` `"overall"`. Do not call on the normal path.

Flow state can be inspected but is not a conclusion:

- `appraise_nopointer`: with `status=success` and a non-empty `genuine_text`, state the result directly per the wording rules. This `reply` already contains the order's verdict, score, and per-point results. If there is no `oaid` or `status=failed`, restate `message`.
- `appraise_points`: when `done_count > 0`, run the overall appraisal.
- `appraise_overall`: with `status=success` and a non-empty `genuine_text`, state the result directly per the wording rules. Do not call `get_order` again. If there is no `oaid`, restate the failure reason; do not invent a verdict.
- A successful point appraisal must have a non-empty `said`.
- `reject`: restate `message` and ask the user to retake the current appraisal point. Do not ask for a part outside the appraisal points. Do not crop, brighten, enlarge, or repaint before re-appraising. For multiple photos, you may skip that point.
- `fail` / `timeout`: restate `message`. For multiple photos, you may skip that point.
- `insufficient_material`: set `must_count` to `done_count` and run the overall appraisal again; state the conclusion from the new `reply`.

## Uploads

`contentType` is `image/jpeg`, `image/png`, `image/webp`, or `image/gif`. Bare `jpeg` / `jpg` / `png` are also accepted.

Single photo: `create_upload`, then:

```bash
python "${SCRIPTS}/put_appraisal_image.py" "<upload_url>" "<local path>" "<content_type>"
```

Multiple photos: `create_uploads` `items` correspond one-to-one with the local photos. If batch issuing fails, loop `create_upload`. Write each photo's `upload_url`, `path`, `content_type`, and `file_id` as a JSON array, then:

```bash
python "${SCRIPTS}/put_appraisal_images.py" "<absolute path to manifest.json>"
```

Only use `file_id` after `ok` is true. The PUT script handles proxies and signing itself; do not modify the URL. Compressing photos to about 100KB is better but not required.

Forbidden: adding an Authorization header to PUT; altering signature query parameters; multipart or base64; passing local paths to `appraise_*`.
