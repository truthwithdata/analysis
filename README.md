# Truth with Data: analysis code and data

Code and processed data behind the articles and [case studies](https://truthwithdata.com/case-studies.html) on **[truthwithdata.com](https://truthwithdata.com)**, which answers questions people actually ask with original, reproducible analysis of public data.

Every published number on the site should be traceable to a script or a file here. If you find a mistake, please [open an issue](https://github.com/truthwithdata/analysis/issues) or email truthwithdata@gmail.com. Corrections are noted at the end of the article.

| Folder | Article | What's here |
| --- | --- | --- |
| [`does-money-buy-happiness/`](does-money-buy-happiness) | [Does money buy happiness? What 144 countries' data says](https://truthwithdata.com/blog/does-money-buy-happiness.html) · [lookup tool](https://truthwithdata.com/tools/how-happy-is-a-country-like-yours.html) | World Happiness Report 2026 life evaluations vs World Bank GDP per person (PPP) for 144 countries, 2009–2025: the income gradient and plateau tests, over- and under-performers, growth vs happiness (Easterlin), fixed effects, and a Shapley split of the six WHR factors, Python + R |
| [`uk-crime-england-wales/`](uk-crime-england-wales) | [Is crime really going up in the UK? Two official measures, two different stories](https://truthwithdata.com/blog/is-crime-going-up-in-the-uk.html) · [lookup tool](https://truthwithdata.com/tools/crime-in-your-area-lookup.html) | Crime Survey vs police recorded crime in England and Wales, 1981 to June 2026: which offences are really rising (ONS significance flags), where the police-recorded rise came from, perceptions, and recorded crime per 1,000 by police force and council area, Python + R |
| [`salary-ppp-worldwide/`](salary-ppp-worldwide) | [How far does your salary really go in another country?](https://truthwithdata.com/blog/how-far-does-your-salary-go-in-another-country.html) · [salary converter](https://truthwithdata.com/tools/salary-purchasing-power-converter.html) | Market exchange rates vs PPP for 164 countries (World Bank, 2025), what $1,000 is really worth, ILOSTAT median earnings for 108 countries, and India to UK/US/UAE/Germany case studies, Python + R |
| [`sell-in-may/`](sell-in-may) | [Does "Sell in May and go away" actually work?](https://truthwithdata.com/blog/does-sell-in-may-and-go-away-work.html) · [backtester](https://truthwithdata.com/tools/sell-in-may-backtester.html) | US stocks vs T-bills by calendar month, 1871–2026 (Shiller, FRED): summer vs winter returns with bootstrap CIs, a switching backtest with costs and tax, eras before/after 2002, September and January effects, Python + R |
| [`rent-vs-buy-uk/`](rent-vs-buy-uk) | [Is renting really 'dead money' in the UK?](https://truthwithdata.com/blog/is-renting-dead-money-uk.html) · [calculator](https://truthwithdata.com/tools/rent-vs-buy-calculator.html) | Full Python model, an independent R re-implementation, chart script, and all processed outputs (12 regions, 316 local authorities, 2005–2026 backtest, sensitivity tables) |
| [`gold-vs-sensex-india/`](gold-vs-sensex-india) | [Has gold beaten the Sensex for Indian investors?](https://truthwithdata.com/blog/has-gold-beaten-the-sensex.html) · [SIP backtester](https://truthwithdata.com/tools/gold-vs-sensex-sip-backtester.html) | Gold in rupees vs the Sensex, April 1993 to October 2026: every 5–20 year window, dividends and inflation, drawdowns, and SIP backtests of gold/Sensex mixes, Python + R |
| [`programming-languages/`](programming-languages) | [Which programming language is genuinely growing?](https://truthwithdata.com/blog/which-programming-language-is-genuinely-growing.html) · [checker](https://truthwithdata.com/tools/programming-language-momentum-checker.html) | GitHub, job-post, survey and search signals for 17 languages (UK, US, India, worldwide), momentum score, backtested 2028 forecast, Python + R |
| [`ai-jobs/`](ai-jobs) | [Which jobs is AI actually replacing?](https://truthwithdata.com/blog/which-jobs-is-ai-actually-replacing.html) · [lookup tool](https://truthwithdata.com/tools/ai-job-exposure-checker.html) | The regression models in Python and R |
| [`ab-testing-peeking/`](ab-testing-peeking) | [A/B testing peeking case study](https://truthwithdata.com/case-studies/ab-testing-peeking-simulation.html) · [guide](https://truthwithdata.com/blog/statistical-significance-ab-testing.html) | Simulations of how "peeking" inflates false winners, and Pocock and O'Brien-Fleming boundaries that fix it (100,000 tests, six stopping plans) |
| [`ai-written-review-detector/`](ai-written-review-detector) | [Can a model spot an AI-written review?](https://truthwithdata.com/case-studies/detecting-ai-written-reviews.html) | Detectors for AI-written reviews from nine chat models, leave-one-generator-out tests, a 2019-vs-today comparison, and the compact model behind the live demo (Python + JavaScript) |

## Reproducing

Each folder has its own README with the exact source files and commands. Raw source data is not redistributed here. Download it from the publishers linked in each README, which keeps you on the official, current release.

## Licence

- **Code**: [MIT](LICENSE).
- **Processed data and charts**: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit "Truth with Data (truthwithdata.com)" and link to the article.
- Source data remains under its publishers' terms (mostly the UK Open Government Licence or US public domain), as listed in each folder.
