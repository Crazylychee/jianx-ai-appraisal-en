# Turing JianX AI Appraisal (Claude Plugin)

Turing JianX is an AI appraisal and inspection assistant for many categories. Upload product photos in Claude to authenticate luxury bags, watches, shoes, apparel, beauty products, accessories, wine, coins, stamps, porcelain, jade, trading cards, and wood-bead bracelets, and get an appraisal report, missing-angle guidance, or a secondhand price estimate.

This plugin contains a remote MCP connector (`turing-jianx`) and a skill that teaches Claude how to use its tools. It ships no scripts or local programs.

## How to use

1. Install and enable the plugin.
2. Connect the bundled connector when prompted and sign in with your Turing JianX account (OAuth, scope `mcp:invoke`). In Claude Code, check the connection with `/mcp`. If authorization expires, reconnect the connector.
3. Send one or more item photos and ask Claude to appraise them.

Example prompts:

- Is this bag genuine?
- Appraise these photos together and tell me genuine or fake first
- I only have one exterior photo — which angle should I shoot next?
- 帮我看看这个包是不是真的
- 这几张图一起鉴定，先说真假

## Data and network

The plugin itself stores nothing. The remote MCP connector sends the following to Turing JianX services:

- User-provided item photos are uploaded through server-issued upload URLs to Turing JianX object storage for AI appraisal.
- Appraisal requests (photo identifiers, category, brand, series, and appraisal point) are sent to Turing JianX APIs to return appraisal results and order details.

No conversation text is collected. Hosts contacted:

- `chat-flow.turingsenseai.com` — MCP API
- `jianx-shechao.turingsenseai.com` — OAuth and upload service
- `jianx-chat.turingsenseai.com` — OAuth authorization page
- `turing-jianbao-server.turingsenseai.com` — appraisal service
- `oss.turingsenseai.com` — example images returned by the tools

Upload URLs returned by the server use the host actually issued. Example images are shown in the conversation as Markdown images.

## Privacy and terms

- Privacy policy: https://baoh5.turingsenseai.com/static-html/quill/app_policy_x
- Terms of service: https://baoh5.turingsenseai.com/static-html/quill/x_protocol

## Troubleshooting

- Not authorized or token expired: reconnect the `turing-jianx` connector and sign in again.
- Photo upload failed: retry the upload with the original upload URL; if it still fails, check the reported HTTP status.
- Appraisal rejected or unclear photo: retake the requested appraisal point as instructed; do not crop or modify the original image.

## Notes

Category names, appraisal point names, and some service messages are Chinese and are passed to the connector tools verbatim.
