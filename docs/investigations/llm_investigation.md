# Senior Forum LLM Investigation
This document lists and compares several LLM models to use in Senior Forum. Note: *AI was used in this investigation to gather and compare relevant data. This data was verified before any conclusions were made*

## LLM Requirements
For our website, we need a model that meets the following criteria:
- Verify information using data from our database
- Suggesting text when users are typing
- Censoring inappropriate content
- Summarizing user responses
- Flagging missing details

## Model Comparison
**assume input prices are for uncached input*
| Model | Standard API Price (per 1M tokens) | Primary Use Case | Drawbacks |
| --- | --- | --- | --- |
| [GPT-6 Luna](https://developers.openai.com/api/docs/models/gpt-6-luna) | $0.10 input / $0.50 output | Moderation, suggestions, summarization, database verification | Requires OpenAI API |
| [Claude Haiku 5.5](https://www.anthropic.com/claude-haiku-5-5?utm_source=chatgpt.com) | $0.10 input / $0.50 output | Moderation, classification, summarization, database-related tasks | Requires Anthropic API |
| [Deepseek V4.1](https://app.fireworks.ai/models/fireworks/deepseek-v4p1-flash) | $0.30 input / $1.20 output | Database verification, text suggestions, summarization, and identifying missing information | Could be more in-depth than required |
| [Kimi K3](https://app.fireworks.ai/models/fireworks/kimi-k3) | $3 input / $15 output | Complex database verification, detailed summarization, and identifying missing information | Expenxive cost, especially for output |
| [Mistral Small 4](https://mistral.ai/news/mistral-small-4/?utm_source=chatgpt.com) | $0.15 input / $0.60 output | Content moderation, text suggestions, summarization, and missing-information detection | Handles less information per request than other models |

## Summary
**GPT-6 Luna** and **Claude Haiku** 5.5 seem to be the best options of the five. They both are the lowest in cost and meet the initial requirements. The other models are either too expensive or unecessarily powerful. Our primary concern going forward would be how easy each model is to implement, considering the structure of the website and our data. 

## Sources
### Model Comparisons
- [Fireworks AI Models Guide](https://docs.fireworks.ai/guides/recommended-models?utm_term=llm%20model%20ranking&utm_campaign=SEM_Non_Brand&utm_source=adwords&utm_medium=ppc&utm_id=23195208161&hsa_acc=6824341280&hsa_cam=23195208161&hsa_grp=191366462607&hsa_ad=781094375718&hsa_src=g&hsa_tgt=kwd-2206415020991&hsa_kw=llm%20model%20ranking&hsa_mt=p&hsa_net=adwords&hsa_ver=3&gad_source=1&gad_campaignid=23195208161&gbraid=0AAAAA-vkpDM2nt-YNOCLKFT6ebQ8hXFFT&gclid=Cj0KCQjwuJLWBhD_ARIsAIBcRUwQBZcjuBdz6JICHFXCFMPq11u3TS4S7tQd112GibqN7Z-zeAEkTq8aAr2kEALw_wcB)
- [Free AI Tools Repo](https://github.com/ShaikhWarsi/free-ai-tools) - *this may contain more information than necessary, but keeps updated information*
### Pricing
- [Mistral API Pricing](https://docs.mistral.ai/inference/pricing?utm_source=chatgpt.com)
- [OpenAI (GPT) Pricing](https://developers.openai.com/api/docs/pricing)

*See table for model-specific sources*
