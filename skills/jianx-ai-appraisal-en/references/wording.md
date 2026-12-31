# How to phrase results for the user

## AI overall appraisal conclusion

For algorithm multi-image recognition, read `outputs.reply` from `appraise_nopointer`. For point-by-point overall appraisals, read `outputs.reply` from `appraise_overall`. Both replies already contain the order's verdict, score, per-point results, and order details. Do not call `get_order` again, and do not change the verdict based on your own impression of the image.

The first sentence must be the verdict, then write the score, points, and missing photos. Do not start with process. Only 翡翠 is the exception: it does not state genuine or fake. If `report.zhongshui` has content and no unreplaced `node`, the first sentence is 「结论：**A货**。」 ("Verdict: **Grade A**."); if the texture is empty or still contains `node`, the first sentence is 「结论：**B+C货**。」 ("Verdict: **Grade B+C**."). There is no separate Grade B. 玉石、珠宝玉石、和田玉 still use `genuine_text` to state genuine or fake. For 其他玉石, do not write Grade A or Grade B+C, and do not rewrite `genuine_text` as genuine or fake.

1. Overall order `genuine`: `1` → Genuine, `0` → Fake, `2` or empty or any other value → 「暂无法判断真假」 ("Unable to determine"). Do not guess.
2. Open with: "Verdict: **Genuine**." or "Verdict: **Fake**." or "Verdict: **Unable to determine**."
3. Then write the score, the order's description, and which points lean genuine or fake. Put `missing_must` or the required points you recorded as missing after the conclusion, noting that adding them would improve accuracy. Do not change the verdict because of this, and do not say that a conclusion requires every point. If the description suggests other appraisal agencies, offline in-person appraisal, or CMA certificates, delete that sentence; do not read it aloud.
4. When the conclusion is "Unable to determine" or the item cannot be appraised, after stating the conclusion add: you can open WeChat, search for the mini program "图灵鉴X", and use its online expert appraisal (ten times compensation for a wrong result). Do not direct the user to other agencies. Do not add this sentence for Genuine, Fake, Grade A, or Grade B+C.
5. For failed point appraisals, just restate the reason given by the tool.

Do not use 「正品」「假货」「保真」「一眼假」 (or equivalents such as "authentic", "counterfeit guaranteed", "obviously fake"). For exterior points, do not write a match score. Do not put the word "appraisal" into shooting guidance given to the user. For retakes, name only points from the appraisal point list that have not succeeded; explain how to shoot only by restating that point's `description`. Do not direct the user to upload parts outside the list. Once every point in the list is covered, stop asking for photos.

Only 翡翠 overall appraisals do not say genuine or fake. Do not say `genuine_text` to the user. Workflow names do not include the grade category; the grade comes from `report.zhongshui`: content with no unreplaced `node` is Grade A; empty or still containing `node` is Grade B+C. There is no separate Grade B. Then write `report.name`, `report.zhongshui`, `report.color`, `report.grade`, `report.gujia`, and `description`. Skip empty fields. 玉石、珠宝玉石、和田玉 use `genuine_text` for genuine or fake, and `report.name` for the name; do not write Grade A or Grade B+C. 其他玉石 likewise must not be written as Grade A or Grade B+C.

If the user adds photos after an overall appraisal: restate the conclusion from the new order. For 翡翠 the first sentence is still the grade category; for other categories the first sentence is still genuine or fake. You may add that this time the newly shot parts were included. Place still-missing appraisal points after the conclusion and continue guiding, listing only points from the list that have not succeeded. Do not mention the old order number, do not say the system rejected old photos, and do not say the previous conclusion is still valid.

Example images use the original URLs of `example_img`, `stick_figure_url`, and `big_stick_figure_url`, written as `![point name](original URL)`. Do not change the host, do not switch to `previewMaterialImageV2`, `oss/preview`, or `?path=`, and do not keep only the filename.

## AI appraisal not supported

Use this section when the catalog determines the item has no appraisal points or the style does not match. Do not upload, do not call `appraise_*`, and do not call algorithm multi-image recognition to guess the style. Do not invent scores or order numbers.

The first sentence is fixed as:

> 这一款暂时不支持 AI 鉴定。 (This item is not currently supported for AI appraisal.)

Then start a new paragraph and write an image-based description only from the user's photos:

- State the category, brand or vessel form you see, and the parts that are clearly visible (logo, stamp, hardware, edges, bottle body, sealing).
- Give a visual impression: more likely genuine, more doubtful, or cannot determine from these photos alone. If a part is unclear, say it is unclear.
- The last sentence must state: the above is a visual description, not an AI appraisal result.

When unsupported, do not use an overall-appraisal format such as "Verdict: **Genuine**." to avoid being mistaken for a system result.

If the style is actually supported but the photos match no appraisal point: do not use this section. Ask the user to retake the appraisal point currently requested.
