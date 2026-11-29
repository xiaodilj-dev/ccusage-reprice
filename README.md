# Reprice a Claude Code workload

If you moved last week's Claude Code traffic to a different API provider, what would the same tokens cost? This Python command applies one or two flat rate cards to a single model in a ccusage daily export. It reads the file locally, needs no API key, and makes no network requests.

## Try the example

[Open the browser calculator](https://xiaodilj-dev.github.io/ccusage-reprice/?lang=en) to try the two-day example immediately. To price your own usage, choose a local ccusage daily JSON file and enter two rate cards. The file stays in your browser.

[Download the example ZIP for v1.0.0](https://github.com/xiaodilj-dev/ccusage-reprice/releases/download/v1.0.0/ccusage-reprice-1.0.0.zip) and extract it. Open a terminal in the extracted folder and run the following command with Python 3.8 or newer. On Windows you can use `py -3` in place of `python3`.

```sh
python3 ccusage_reprice.py example.json --model claude-fable-5-2 --quote Claude-Code-1 1.8350 9.1760 0.0459 2.2940 3.6710 --quote Claude-Code-2 3.0590 15.2940 0.0765 3.8240 6.1180
```

The example uses fictional traffic for two days. The first quote gives **$0.949720–$1.046110**. The second gives **$1.583040–$1.743620**. Applying both quotes to the same cache lifetime mix puts the extra cost of the second at **$0.633320–$0.697510**.

## Use your own counts and quotes

1. In an environment with ccusage installed, export a representative period. This example selects November 1–7, 2026. Change both dates for your workload.

   ```sh
   ccusage claude daily --since 20261101 --until 20261107 --json --no-cost > usage.json
   ```

2. Replace `example.json` with `usage.json` and use an exact `modelName` from the report. The command lists other models it excluded. To read from a pipe, use `-` as the filename.
3. Replace the name and the five prices after each `--quote`. Use USD per million tokens in this order.

   | Input | Output | Cache read | 5-minute cache write | 1-hour cache write |
   | --- | --- | --- | --- | --- |
   | Uncached input | Generated output | Previously written tokens read from cache | Tokens written at 5m TTL | Tokens written at 1h TTL |

One quote gives a budget. Two quotes also give the signed difference, second minus first. Any provider's flat token rates work. For tiered pricing, daily model totals cannot identify which requests crossed a context threshold. Calculate those requests separately using the applicable rate card. Minimum charges, subscriptions, tax and other invoice adjustments also need separate treatment.

The export can confirm some one-hour writes in `cacheCreation1hTokens`. The remaining writes include five-minute writes and can include records whose lifetime was never reported. The tool prices that remainder once at each lifetime and compares the quotes with the same assumption on both sides. A report with inconsistent category totals raises an error. Any unexplained excess in the reported daily total is shown separately and excluded from pricing. [ccusage JSON fields](https://ccusage.com/guide/json-output#cache-write-ttl-split)

## Compare a gateway quote with the direct API

For `claude-fable-5-2`, the same two days in `example.json` produce the estimates below. Rates are USD per million tokens, checked on November 27, 2026. The last column is the estimated token charge in USD for the sample. [Anthropic standard API pricing](https://platform.claude.com/docs/en/about-claude/pricing#model-pricing) · [Qianliu group pricing](https://www.plusapi.cn/pricing?keyword=claude-fable-5-2)

| Rate card | Input | Output | Cache read | 5m write | 1h write | Sample total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Qianliu · Claude-Code-1 | 1.8350 | 9.1760 | 0.0459 | 2.2940 | 3.6710 | 0.949720–1.046110 |
| Anthropic · standard API | 8.00 | 40.00 | 0.20 | 10.00 | 16.00 | 4.140000–4.560000 |
| Qianliu · Anthropic-Claude-1 | 11.44 | 57.20 | 0.2860 | 14.30 | 22.88 | 5.920200–6.520800 |

To compare your usage with the direct API, replace the second `--quote` in the example command with `--quote Anthropic-standard 8 40 0.20 10 16`. Use your contracted rates if you have a discount. The table assumes standard interactive traffic and identical billable counts. A switch can change cache hits, retries and the work completed. Before moving a team workload, run one representative task on the intended route and compare its result and usage record. Keep subscriptions, batch pricing and separately billed tools out of this token-only comparison.

### If your team already pays for Claude Code

Check how much of the next workload your seat covers. Fable usage within an eligible Max, Ultra or Team premium seat’s allowance can cost $0 extra. Pro and Team standard seats use pay-as-you-go credits for Fable 5.2 after the November launch offer. Monthly credits granted to a Claude Console organization cover eligible API workloads and exclude interactive Claude Code sessions. [Fable on each plan](https://support.claude.com/en/articles/15424964-claude-fable-models-on-your-plan) · [Console credit coverage](https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans)

For usage billed to a bundle, multiply each standard token rate by the amount paid divided by the bundle’s face value. For example, a $1,000 bundle bought for $700 and fully used gives a factor of 0.70. Replace the **second** quote in the example command with `--quote Fable-bundle-fully-used 5.60 28 0.14 7 11.20`. With the fictional data, this gives $2.898000–$3.192000 for the bundle and $0.949720–$1.046110 for Qianliu’s first group. If your existing balance covers the work, you can run it without another purchase. Prices checked November 28, 2026. [Usage bundle prices](https://support.claude.com/en/articles/14246112-buy-usage-bundles) · [中文席位与用量包算例](https://www.plusapi.cn/news/focus/225)

## 用已有用量比较两条线路

[打开浏览器核价单](https://xiaodilj-dev.github.io/ccusage-reprice/)，可以直接改两天示例的单价看差额。也可以选择本机的 ccusage 日报，按自己的用量重算。

把同一型号在一段时间内的普通输入、输出、缓存读取和缓存写入量，分别套入两份报价。示例使用千流在 2026 年 11 月 26 日展示的两组美元单价。试算其他供应商时，直接替换命令中的五个价格。整份用量文件留在本机。如需千流核价，可向客服提供型号、汇总数量和希望试接的日期。[查看当前分组价格](https://www.plusapi.cn/pricing?keyword=claude-fable-5-2) · [千流预算示例和客服入口](https://www.plusapi.cn/news/focus/225)

## Try the group you priced

The calculator runs without an account. If you decide to test Qianliu, create a token in the same group you priced, such as `Claude-Code-1`. In a separate Claude Code session, set `ANTHROPIC_BASE_URL` to `https://www.plusapi.cn` and `ANTHROPIC_AUTH_TOKEN` to your own Qianliu token. Choose the exact model from your estimate. Run one small task you can grade, then compare the result and all usage-log entries from that session, including retries and cache charges. The trial uses your paid balance. [Create a Qianliu account](https://www.plusapi.cn/register?channel=c_8evnw2py) · [Claude Code setup guide](https://docs.plusapi.cn/tutorials/plugins-7010249)

试接前，先在千流按刚才核价的分组创建令牌。用单独的 Claude Code 会话做一项你知道怎样验收的小任务，再到使用日志核对这段时间的全部扣费。一次任务可能产生多次请求。[注册千流](https://www.plusapi.cn/register?channel=c_8evnw2py) · [Claude Code 接入图解](https://docs.plusapi.cn/tutorials/plugins-7010249)

Maintained independently by Qianliu API. The sample uses two of its public rate cards.

## Get a quote for your team

[Request a team quote by email](mailto:2581198389@qq.com?subject=Team%20pricing%20from%20ccusage-reprice&body=Model%20and%20current%20billing%20period%3A%0D%0AEstimated%20monthly%20uncached%20input%20%2F%20output%20tokens%3A%0D%0AEstimated%20monthly%20cache%20reads%20%2F%20writes%20(if%20known)%3A%0D%0APreferred%20trial%20date%20(optional)%3A). Share the model and rounded monthly token counts. We can identify a Qianliu group and estimate the charge for that workload before you sign up. Your prompts, API keys and ccusage file stay on your machine.
