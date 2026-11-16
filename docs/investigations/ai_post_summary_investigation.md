# Senior Forum - LLM Post Summary Investigation
This document focuses on the process of AI Post Summary for Senior Forum. In this investigation, implementation questions relating to prompting, model selection, endpoint placement, and website display are discussed.

## Preface

## Website Display
### How does the AI endpoint appear on the website?
- There are two likely locations for the endpoint to go, if not both.
    1. In the search bar in the navigation bar:
        - This would appear when the user enters a search query.
        - It could be similar to Google's AI Summary, but if there is a strict limit on tokens, I recommend making the user click to generate a separate AI summary.
        - It may appear as "AI Search" or something similar, under "See All Results"
![alt text](image-1.png)
    2. At the top of a given thread:
        - This would appear after a user opens a thread.
        - Again, I recommend making the summary a separate input to avoid unwanted use of tokens.
        - Possibly named "Summarize This Thread"
        - This feature should appear opposite of the "Add Location" button.
![alt text](image-2.png)
- **For both implementations, a shared AI icon may help users with identifying AI features on the forum.**
- If the summary is not helpful, maybe users should be allowed to try it again (especially for search)
### How does output appear?
- Once the LLM generates a summary, it should be readable and understandable. Ideally, a few sentences with the most important findings should appear.
- Section 3.1 of WCAG Guidelines highlights the following, as well as other possible concerns:
    - The default human language of each web page can be programmatically determined.
    - A mechanism is available for identifying specific definitions of words or phrases used in an unusual or restricted way, including idioms and jargon.
    - A mechanism for identifying the expanded form or meaning of abbreviations is available.
- Post Summaries should remain concise and simple in explanation, connecting the post topic to the most relevant responses.

## Endpoint Placement
### How should the endpoint be implemented into the code?
- This feature should be implemented as a plugin.
- A summarize button should be added to either the search bar or the thread page.
    - When clicked, the search query or the ID of the thread should be sent to the LLM.
    - The LLM should then gather relevent data from the backend with the chosen prompt.
    - Once the summary is created, the backend should return it for the front end to display.

## Model Selection
### What model should be used?
- The current options are GPT Luna 6 and Haiku 5.5. See the LLM Investigation for further explanation.
### Which is better for this task?
- They are both similar models, so either may work. The way to determine which is truly better is to test which is easier to integrate.

## Prompting
### What would a prompt look like?
- At a high level, the same prompt should be used every time a post sumamry is generated, but the prompt can vary depending on where the post summary feature appears on the website.
- If the feature is in the search bar:
    - Misago already uses keyword search, so the LLM would attach context to specific search requests
- The prompt should follow a 7 part structure, similar to the following:
    1. **Role**
        - Define the model as a summarization assistant for Senior Forum.
    2. **Task**
        - Summarize the selected thread or find the most relevant posts for a given prompt
    3. **Input**
        - Use replies as the text to summarize or use fuzzy (or semantic) search to find the most relevant posts.
    4. **Key information to preserve**
        - The original post or the search query
        - Posts that have been replied to as helpful
    5. **Restrictions**
        - Do not generate new replies or solutions
        - Do not change the meaning of posts
    6. **Output requirements**  
        - A brief 2-3 sentence summary of the original post or query and the most relevant solution
    7. **Unclear or insufficient content**
        - Summarize only what can be understood
        - do not invent missing context.
- Currently, users are able to like posts. It may be beneficial to emphasize posts with more likes, as long as other posts are not ignored.

## Sumamry
It is possible to implement a post summary in both search and on the thread page. I think the thread page should be implemented first, seeing that Misago already has keyword search.

## Sources
- [WCAG 2.2 Guidelines](https://www.w3.org/WAI/WCAG22/quickref/#readable)
- [Writng AI Prompts](https://mitsloanedtech.mit.edu/ai/basics/effective-prompts/)
