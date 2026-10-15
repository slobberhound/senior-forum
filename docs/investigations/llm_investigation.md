# Senior Forum LLM Investigation
This document lists and compares several Large Language Models (LLMs) to use in Senior Forum. It also summarizes the intended use case for our chosen LLM. Note: *AI was used in this investigation to gather and compare relevant data. This data was verified before any conclusions were made.*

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
| [Kimi K3](https://app.fireworks.ai/models/fireworks/kimi-k3) | $3 input / $15 output | Complex database verification, detailed summarization, and identifying missing information | Expensive cost, especially for output |
| [Mistral Small 4](https://mistral.ai/news/mistral-small-4/?utm_source=chatgpt.com) | $0.15 input / $0.60 output | Content moderation, text suggestions, summarization, and missing-information detection | Handles less information per request than other models |

## Search, Rate Limits, and Usability
Our LLM will be used during the search process, primarily to link organizations and resources to user search queries. While doing so, rate limits, usability, and user verification must be maintained. The following topics should be considered when selecting an LLM:
- **How should an LLM interpret natural language and fuzzy search requests?** 
    - The LLM should be able to interpret a user's search request and compare it to relevant information in the database (fuzzy search). It is also likely that semantic search will be used by the chosen LLM, which is helpful for spotting typos.

- **How should potential organization/resource matches be returned to the user?** 
    - Like many search features, the most relevant information should be displayed first. The more information provided by the user, the more narrow the options may become. For specific resources, a note of when a source was last verified might be helpful (if available).

- **How should users verify an organization before it is added to Senior Forum?** 
    - The way that organizations are stored in the database has yet to be defined. Assuming each organization has its own database entry, new organizations might need to be added manually so they can be verified.

- **What are appropriate LLM request rate limits and potential abuse/cost concerns?** 
    - The LLM probably should not search for every word a user types. Instead, it may be better to wait until a user enters their full query. Alternatively, the LLM search could serve as a backup option when regular search does not find relevant results. To lower costs, there should be a limit on how often users can submit requests. Review the Model Comparison Table for cost concerns.

- **How should the system handle API errors, timeouts, and rate-limit errors?** 
    - For simple API errors and timeouts, an error message should prompt the user to retry their query. If the error is a rate-limit error (or something similar), it may be better to prompt the user to use regular search again.

- **What are the most prominent usability and accessibility considerations for presenting LLM search results?** 
    - The search results should probably follow the same result format as regular search if LLM search does not have its own dedicated page. It should not provide information that is unrelated to what the user is searching for. The LLM search should also be a distinct option so users are aware of the difference.

- **Would a hybrid keyword and semantic search approach be appropriate?** 
    - A hybrid approach would be very useful. If users know exactly what they are looking for, they can use Misago's keyword search. If they are looking for anything related to their specific situation, they can use the LLM's semantic (and fuzzy) search.

- **What information should be stored when a user confirms an organization/resource?** 
    - The resource's name, contact information, most recent status (the last time the information was verified and whether it is still a relevant resource), services, address, website, and information source should be available for the user to review.

- **What is a recommended workflow for integrating the LLM with Senior Forum?** 
    1. First, the database must be in order. The information coming directly from the website must be set up, as well as verified resources from our stakeholder. This data must have a shared structure that the LLM can use to easily identify and use information.
    2. On the website, the LLM search integration (along with other features) should have a distinct appearance. When the user uses LLM search, the backend checks its request limits and searches the database. The LLM may also help by interpreting the user's request.
    3. LLM search will provide more options than regular keyword search. Like regular search, the most appropriate answers are listed first.
    4. When a new organization is introduced, there may be a need to create a request for it to be verified. The moderation team should work to add a verified resource to the database.
    5. If LLM search is unavailable, the website should prompt the user to return to regular search.

## Summary
**GPT-6 Luna** and **Claude Haiku** 5.5 seem to be the best options of the five. They are both the lowest in cost and meet the initial requirements. The other models are either too expensive or unnecessarily powerful. Our primary concern going forward would be how easy each model is to implement, considering the structure of the website and our data.

Regarding Search, there is already a search option in Misago that matches by keyword. I think the LLM search should be an option under the normal search tab that finds related topics that are not related by keyword (for instance, "Can't find what you're looking for?"). It would serve as an extension of the normal search feature.

To lower the cost, most of these LLM features should be used only at the user's discretion. The format of our stakeholder's data might determine how resource information is stored.

## Sources
### Model Comparisons
- [Fireworks AI Models Guide](https://docs.fireworks.ai/guides/recommended-models?utm_term=llm%20model%20ranking&utm_campaign=SEM_Non_Brand&utm_source=adwords&utm_medium=ppc&utm_id=23195208161&hsa_acc=6824341280&hsa_cam=23195208161&hsa_grp=191366462607&hsa_ad=781094375718&hsa_src=g&hsa_tgt=kwd-2206415020991&hsa_kw=llm%20model%20ranking&hsa_mt=p&hsa_net=adwords&hsa_ver=3&gad_source=1&gad_campaignid=23195208161&gbraid=0AAAAA-vkpDM2nt-YNOCLKFT6ebQ8hXFFT&gclid=Cj0KCQjwuJLWBhD_ARIsAIBcRUwQBZcjuBdz6JICHFXCFMPq11u3TS4S7tQd112GibqN7Z-zeAEkTq8aAr2kEALw_wcB)
- [Free AI Tools Repo](https://github.com/ShaikhWarsi/free-ai-tools) - *this may contain more information than necessary, but keeps updated information*

### Pricing
- [Mistral API Pricing](https://docs.mistral.ai/inference/pricing?utm_source=chatgpt.com)
- [OpenAI (GPT) Pricing](https://developers.openai.com/api/docs/pricing)

*See table for model-specific sources*
