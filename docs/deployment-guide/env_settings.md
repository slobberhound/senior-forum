Developing with AI enabled features requires setting a number of environment variables, which are read by the
LLM plugins. For now, these fields consist of:

LLM_PROVIDER=gemini, openai, or fake
LLM_MODEL=model-name (ex: gemini-3.5-flash-lite), or fake
LLM_API_KEY=????
LLM_DEBUG=0, or 1

This file should never be committed. If it ever is, immediate deletion of the commit and a changing of API keys is 
necessary.

Users should update this file when new env variables are added to the system.

To set these variables, the preferred method is:
nano .env (From forum/misago_docker)

Then copy pasting this template, filling in your preferred values:

LLM_PROVIDER=gemini
LLM_MODEL=gemini-3.5-flash-lite
LLM_API_KEY=????????
LLM_DEBUG=1

API keys will be managed by Senior Forum sponsors at the end of the project. For now, Jacob Bennett has created an API key with a spend limit of 20$. If you wish to use this key for project development, please contact him at jmbennett4@crimson.ua.edu.