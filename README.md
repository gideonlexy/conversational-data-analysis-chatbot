# Conversational Data Analysis Chatbot

## Overview
A Streamlit-based chatbot that allows users to query uploaded datasets using natural language.
The system converts questions into structured JSON plans executed on pandas DataFrames.

## Features
- Natural language → JSON planning
- Aggregations, filters, groupby, monthly trends
- OpenAI-powered planner
- Visualizations using Plotly

## Tech Stack
- Python
- Streamlit
- Pandas
- Plotly
- OpenAI API

## How to Run
1. Install dependencies:
   pip install -r requirements.txt
2. Add OpenAI key to .env
3. Run:
   streamlit run app.py
