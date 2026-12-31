# Turing JianX AI Appraisal (English)

Turing JianX is an AI appraisal and inspection assistant for many categories. Upload product photos in Claude to authenticate luxury bags, watches, shoes, apparel, beauty products, accessories, wine, coins, stamps, porcelain, jade, trading cards, and wood-bead bracelets, and get an appraisal report, missing-angle guidance, or a secondhand price estimate.

## How to use

Install this skill, then send one or more item photos and ask Claude to appraise them. Example prompts:

- Is this bag genuine?
- Appraise these photos together and tell me genuine or fake first
- I only have one exterior photo — which angle should I shoot next?
- 帮我看看这个包是不是真的
- 这几张图一起鉴定，先说真假

## Sign in

On first use, or when the token expires (about 7 days), the skill runs `scripts/oauth_login.py`. The script opens the system browser to the authorization page and starts a temporary callback listener on `127.0.0.1:8765` (it exits after authorization). The access token is stored only on the local machine in `.jianx-auth.json`; delete that file to sign out. Authorization code and token are never printed to the user.

## Data and network

The skill runs local Python scripts (Python 3.9 or later) and sends the following to Turing JianX services:

- User-provided item photos are uploaded through server-issued upload URLs to Turing JianX object storage for AI appraisal.
- Appraisal requests (photo identifiers, category, brand, series, and appraisal point) are sent to Turing JianX APIs to return appraisal results and order details.

No conversation text is collected. Hosts contacted:

- `chat-flow.turingsenseai.com` — MCP API
- `jianx-shechao.turingsenseai.com` — OAuth and catalog service
- `jianx-chat.turingsenseai.com` — OAuth authorization page
- `turing-jianbao-server.turingsenseai.com` — appraisal API
- `oss.turingsenseai.com` — example images returned by the service

Upload URLs returned by the server use the host actually issued. Example images are shown in the conversation as Markdown images.

## Privacy and terms

- Privacy policy: https://baoh5.turingsenseai.com/static-html/quill/app_policy_x
- Terms of service: https://baoh5.turingsenseai.com/static-html/quill/x_protocol

## Troubleshooting

- Unauthorized, 401, or `expired`: rerun the sign-in script to authorize again.
- Port 8765 busy: stop the previous authorization listener process and retry.
- Appraisal failure or rejected photo: retake the requested appraisal point as instructed; do not crop or modify the original image.

## Notes

The catalog data (`data/catalog.json` plus `data/catalog-parts/`) comes from the production environment. Category names, point names, and some API messages are Chinese and are passed to the scripts verbatim. Do not open `catalog.json` directly; use `scripts/catalog_query.py`.
