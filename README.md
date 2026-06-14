# Conversational Data Analysis Chatbot

A Streamlit application that lets users upload a CSV or Excel file and ask natural-language questions about their data. The app uses an LLM to translate user intent into a validated JSON analysis plan, then executes the plan with pandas and visualizes results with Plotly.

## Overview

This project demonstrates a practical LLM-assisted analytics workflow:

```text
User question -> LLM-generated plan -> schema validation -> pandas execution -> chart/answer
```

The LLM is used for planning, not calculation. It interprets questions such as "What are sales by region?" or "Show monthly profit trend" and produces a structured plan. The actual data analysis is handled deterministically in Python.

## Key Features

- Natural-language querying for uploaded datasets
- CSV and Excel file support
- LLM-generated JSON analysis plans
- Local Pydantic validation for planner output
- pandas execution engine for summaries, filters, aggregations, groupby analysis, and monthly trends
- Plotly visualizations for grouped and time-series results
- Basic repair loop when an initial plan fails execution
- Dataset-aware planning using column types, sample values, numeric ranges, and date ranges

## Architecture

```text
app.py
  Streamlit UI, upload flow, chat orchestration

planner/
  prompt.py        Builds the planner prompt
  schema.py        Defines JSON schema and Pydantic validation
  llm_planner.py   Calls OpenAI and returns a validated plan
  execute.py       Executes the plan with pandas/Plotly

tools/
  data_tools.py    Data summaries, column classification, dataset context
  llm_tools.py     OpenAI connection test helper
```

## Example Questions

```text
Show total sales.
What is the average profit?
Show sales by region.
What is total profit for the East region?
Show monthly sales trend.
Give me summary statistics.
```

## Tech Stack

- Python
- Streamlit
- pandas
- Plotly
- OpenAI API
- Pydantic

## Setup

```bash
git clone git@github.com:gideonlexy/conversational-data-analysis-chatbot.git
cd conversational-data-analysis-chatbot

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```

Create a `.env` file:

```bash
OPENAI_API_KEY=your_openai_api_key_here
```

Run the app:

```bash
streamlit run app.py
```

## Current Scope

The app currently supports a focused set of analysis operations: dataset summaries, descriptive statistics, filtered aggregations, grouped aggregations, and monthly trends. It is designed as a lightweight agentic data assistant rather than a full autonomous analytics platform.

## Future Improvements

- Add automated tests for planner validation and execution behavior
- Add sorting and top-k result support
- Add follow-up question memory
- Add DuckDB/SQL execution for larger datasets
- Add downloadable analysis reports
