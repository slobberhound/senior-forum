# Constraining LLMs for Senior Forum
With the addition of a LLM to the Senior Forum website, it is important that our chosen model accurately completes tasks such as validating user responses and recommending resources. Our stakeholder has mentioned using her own database of information for the LLM to use, but we have not discussed how other information will contribute. At the time of writing, GPT-6 Luna and Claude Haiku 5.5 are the the most likely LLMs to be used. The purpose of this document is to notate the process of constraining our chosen model, ensuring the responses abide by the requirements of our stakeholder.

## Basics of Constraining
"Constrained generation begins with rules (the constraints) defining valid and invalid outputs. These rules must be valuable on incomplete sequences — essentially, a rule is a boolean function that returns True for a valid sequence and False otherwise" (Medium).

- When an LLM is constrained, it must abide by certain rules that prevent invalid data from being used.
- Constraining can also reduce flexibility if used too much.
- Constraints do not guarantee correct results, but minimize incorrect results

## Constraining in Context
At a high level, these are the constraints that should be considered:
- **Instruction Contraints** - What is the model allowed to do?
    - It must recognize if there is enough data to answer a prompt
    - It should never include unrelated information
- **Data Constraints** - What data is the model allowed to use?
    - It can only use information from the Senior Forum website and related database
- **Output Constraints** - What should the model's output look like?
    - It should summarize responses as not to overwhelm users (a few sentences)
    - It should always cite sources
- **Other Constraints** - What other things can the model do outside of answering prompts?
    - It cannot modify the database
    - It should limit many requests from one user in a short period of time

*After a response is generated, it should be checked again for accuracy before sending output

## Constraining Implementation
The workflow for implementation should look like this:
*Define Instructions → Restrict Sources → Prevent Unauthorized Actions → Control Output → Limit Usage → Test*

Implementation details:
- For both models, there are instructions for what the model can do
- Structured outputs will ensure the answers are sufficient and understandable (see sources)
- For security purposes, database permissions should be implemented
- Both models can be tested to decide which is better to implement and follow requirements

*Calude Haiku 5.5 has levels of Effort that can be used to potentially reduce budget and save time. ([Prompting Claude Haiku 5.5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-haiku-5-5?utm_source=chatgpt.com#use-effort-to-control-thinking))

## Sources
- [Medium: Controlling your LLM: Deep dive into Constrained Generation](https://medium.com/@docherty/controlling-your-llm-deep-dive-into-constrained-generation-1e561c736a20)
- [OpenAI Structured Model Outputs](https://developers.openai.com/api/docs/guides/structured-outputs?utm_source=chatgpt.com&api-mode=responses)
- [Claude Structured Outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs?utm_source=chatgpt.com)
