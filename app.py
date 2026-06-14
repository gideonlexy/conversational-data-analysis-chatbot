from dotenv import load_dotenv

load_dotenv()

import pandas as pd
import streamlit as st

from planner.execute import execute_plan
from planner.llm_planner import PlannerError, run_planner
from tools.data_tools import build_column_context
from tools.llm_tools import ask_llm


def read_uploaded_dataset(uploaded_file):
    if uploaded_file.name.lower().endswith(".csv"):
        for encoding in ("utf-8", "latin1", "ISO-8859-1"):
            try:
                uploaded_file.seek(0)
                return pd.read_csv(uploaded_file, encoding=encoding)
            except UnicodeDecodeError:
                continue

    uploaded_file.seek(0)
    return pd.read_excel(uploaded_file)


def is_error_result(result):
    return isinstance(result, dict) and "error" in result


def answer_question(user_question, df):
    column_context = build_column_context(df)

    try:
        plan = run_planner(user_question, column_context)
        result, visualization, code = execute_plan(plan, df)

        repaired = False
        if is_error_result(result):
            failed_plan = plan
            first_error = result["error"]
            plan = run_planner(
                user_question,
                column_context,
                previous_plan=failed_plan,
                error_message=first_error,
            )
            result, visualization, code = execute_plan(plan, df)
            repaired = not is_error_result(result)

            if not repaired:
                result = {
                    "error": first_error,
                    "repair_error": result["error"],
                }
                plan = failed_plan

        content = plan.get("explanation", "I created and executed an analysis plan.")
        if repaired:
            content += "\n\nI repaired the first plan after checking the execution result."

        return {
            "role": "assistant",
            "content": content,
            "plan": plan,
            "result": result,
            "visualization": visualization,
            "code": code,
        }

    except PlannerError as exc:
        return {
            "role": "assistant",
            "content": "I could not create a valid analysis plan for that question.",
            "result": {"error": str(exc)},
            "code": "",
        }
    except Exception as exc:
        return {
            "role": "assistant",
            "content": "Something went wrong while analyzing the dataset.",
            "result": {"error": str(exc)},
            "code": "",
        }


def render_message(message):
    st.markdown(message["content"])

    if message.get("plan"):
        with st.expander("Planner Output"):
            st.json(message["plan"])

    result = message.get("result")
    if result:
        if is_error_result(result):
            st.error(result["error"])
            if result.get("repair_error"):
                st.caption(f"Repair attempt also failed: {result['repair_error']}")
        else:
            st.json(result)

    if message.get("visualization"):
        st.plotly_chart(message["visualization"])

    if message.get("code"):
        st.code(message["code"], language="python")


def main():
    st.title("Conversational Data Bot")
    st.write("Upload a CSV or Excel file and chat with your data.")

    uploaded_file = st.file_uploader("Upload a dataset", type=["csv", "xlsx", "xls"])
    if uploaded_file is None:
        st.info("Please upload a CSV or Excel file to proceed.")
        return

    df = read_uploaded_dataset(uploaded_file)
    st.success("File uploaded successfully.")

    st.subheader("Data Preview")
    st.dataframe(df.head())

    st.subheader("Chat with your Dataset")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            render_message(message)

    user_question = st.chat_input("Ask a question about this dataset")
    if user_question:
        user_message = {"role": "user", "content": user_question}
        st.session_state.messages.append(user_message)

        with st.chat_message("user"):
            render_message(user_message)

        assistant_message = answer_question(user_question, df)
        st.session_state.messages.append(assistant_message)

        with st.chat_message("assistant"):
            render_message(assistant_message)

    st.subheader("Test LLM Connection")
    test_prompt = st.text_input("Type anything here to test the OpenAI connection:")

    if st.button("Run LLM Test"):
        reply = ask_llm(test_prompt)
        st.write("LLM Response:")
        st.write(reply)


if __name__ == "__main__":
    main()
