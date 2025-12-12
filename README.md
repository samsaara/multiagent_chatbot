# Multi Agent Chatbot 

## Setup

- Install [uv](https://docs.astral.sh/uv/getting-started/installation/)
- run `uv sync`
  - this should install all dependencies and setup your dev env
- prepare a cleaned, pre-processed `csv` ready for analysis 

## Run

Run `PYTHONPATH='.' uv run python src/chatbot/main.py --help` to know more

### Summary

To get the summary of a CSV, run:

- `PYTHONPATH='.' uv run python src/chatbot/main.py --summary --csv='<path-to-csv>'`

- Because of the free API calls and availability of less complex models in FREE tier, only brief concise simple summaries are returned.
- There's also a possibility to perform complex queries to get business insights using larger/paid models. Checkout `DetailSummaryCrew` in `crew.py`.

### Chatbot

To interact with the csv data, run:

- `PYTHONPATH='.' uv run python src/chatbot/main.py --csv='<path-to-csv>'`


## Assumptions

- CSV passed must be pre-processed and cleaned


## Limitations

- Because of the limitations of free API calls and token/rate limits, limited testing was done. So it could happen that most complex queries might not capture user's intent.


## Chatbot Workflow

- User is greeted by the `ReceptionCrew`
  - it answers casual questions, redirect sales questions and doesn't answer for anything else
- The business related user query is now redirected to `CodeGenValidationCrew`:
  - `query_resolver` agent makes a language agnostic query plan from plain natural language user query
  - `data_extractor` agent translates the query plan to duckdb SQL or pandas equivalent code
  - `validator` agent examines user query, query plan, generated code to finally approve/reject
    - if approved, the code gets executed in a sandbox
  - The user query, result and some metadata is now handed to the `InsightsCrew` which finally delivers insightful answer combining all this knowlege that you see at the CLI prompt.

The `data_extractor` agent was originally given a `CodeExecutorTool` to convert the query plan to code and execute it. But possibly because of the models available in the FREE tier, some deviation from instruction adhering and hallucinations in code execution was observed. To mitigate this, the above approach is used for now:
