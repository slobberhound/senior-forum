# Using an LLM to provide relevant data to post authors

## Overview
To assist caregivers in quickly connecting with verified medical, legal, and memory-care providers, Senior Forum will implement a Retrieval-Augmented Generation (RAG) system. As users draft posts or execute searches, this system will cross-reference their text against our verified provider and services database to automatically suggest relevant organizations and flag missing details.

## LLM Model
Following a comparative audit of the leading models (found in docs/investigations/llm/llm_investigation.md), we recommend selecting GPT-6 Luna as our primary engine and Claude Haiku 5.5 as the secondary fallback, with one setup as the primary and the other set up as a fallback in case the primary is not reachable. This approach delivers the lowest possible operational cost while eliminating single-vendor dependency.

A RAG workflow is inherently "input-heavy." And as such input token pricing and context handling are our primary cost drivers. Both GPT-6 luna and Claude Haiku 5.5 give us the lowest input cost with a $0.10 cost per one million tokens and the lowest output cost of $0.50 per one million tokens. This means our proposed system can process about 10,000 RAG-assisted post suggestions for about $2.00 (Using approximately 1,000 input tokens of context and approximately 200 output tokens per suggestion).

With this in mind GPT-6 Luna explicitly targets text suggestion and database verification making it a strong match for our use case.

## Opting in and out
We propose that users will be automatically opted in upon account creation, with the option to opt out. To Opt out we wanted to avoid using settings buried within menus, therefore we aim to include a button or multiple buttons within the suggestion itself allowing a user to hide the current suggestion or turn off the suggestions completely. In the case that suggestions are disabled we will show a box where the suggestion would normally appear informing the user that suggestions are turned off and an option to turn them back on, this is especially helpful with users that may struggle with click accuracy and click the wrong item.

## Display location 
We would like to propose that the suggestions get displayed directly below the user post, similar to notes that other forums utilize. The suggestion should be easy to find, separated from user generated content such as comments, highlighted to bring attention to it and ensure it is clearly defined as automated content separate from post replies. An example image is shown below and subject to change as needed.

![Example suggestions box](./assets/Misago_LLM_Example.jpg)

## What data we will provide
We aim to keep AI chatter to a minimum and only provide verified actionable information. We want to structure the data around a few fields, essentially the who, what, where, when, and why. For example it would tell you the services that match your post and give you actionable items such as the organization name, Phone number, physical address, and website link. We would also include eligibility constraints such as cost, coverage, or medicare/medicaid support. With the ability to use those constraints in the search itself. We will include a button for users to report any outdated information such as a new phone number. The suggestions box would also prompt the user to add more information if needed, it might say something like "What closer matches? Edit your post or click here to add your city or care type to filter results".

## Where we will retrieve data
We will use a provider and services database supplied by our stakeholder to query and find the information displayed in the suggestions box. Our LLM will be configured to search against only this database and only use the verified information within it. 
