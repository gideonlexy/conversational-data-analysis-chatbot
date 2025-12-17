from dotenv import load_dotenv
load_dotenv()

import streamlit as st
import pandas as pd
from planner.llm_planner import run_planner
from planner.execute import execute_plan
from dotenv import load_dotenv
from tools.llm_tools import ask_llm
import os



from tools.data_tools import (
    describe_data,
    summary_statistics,
    groupby_aggregate,
    detect_date_columns,
    groupby_month,
    classify_columns
)
from tools.chat_router import decide_tool
def main():
    st.title("Conversational Data Bot")
    st.write("Upload a CSV/Excel file and chat with your data!")
    st.header("Step 1:File Upload comming Next")
    st.info("In the Next Phase, we will let you upload your data ans see it's schema.")
    


    #File uploader widget
    uploaded_file = st.file_uploader("Upload a dataset CSV/Excel ",type=['csv','xlsx','xls'])
    if uploaded_file is not None:
        #Determine file type and read accordingly
        if uploaded_file.name.endswith('.csv'):
             try:
                df = pd.read_csv(uploaded_file, encoding='utf-8')
             except UnicodeDecodeError:
                 try:
                    df = pd.read_csv(uploaded_file, encoding='latin1')
                 except UnicodeDecodeError:
                     df = pd.read_csv(uploaded_file, encoding='ISO-8859-1')
            
              
        else:
             df = pd.read_excel(uploaded_file)

        st.success("File uploaded successfully!")

        #Show Preview of data
        st.subheader("Data Preview")
        st.dataframe(df.head())

        # Simple Chat Interface
        st.subheader("Chat with your Dataset")

        # Ensure we keep chat history per session
        if "messages" not in st.session_state:
            st.session_state.messages = []
        
         # Show existing messages
        for msg in st.session_state["messages"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
        
        user_question = st.chat_input("Ask a question about this dataset")
        if user_question:
            # show user message
            st.session_state["messages"].append({"role": "user", "content": user_question})

            # classify columns
            col_classes = classify_columns(df)

            # run LLM planner
            plan = run_planner(user_question, col_classes)

            # show plan (for debugging)
            with st.expander("Planner Output"):
                st.json(plan)

            # execute plan
            result, visualization, code = execute_plan(plan, df)

            # show assistant response
            with st.chat_message("assistant"):
                st.write(plan["explanation"])
                st.json(result)

                if visualization:
                    st.plotly_chart(visualization)

                st.code(code)

            st.session_state["messages"].append({
                "role": "assistant",
                "content": plan["explanation"]
            })

        #Test LLM Connection
        st.subheader("Test LLM Connection")

        test_prompt = st.text_input("Type anything here to test the OpenAI connection:")

        if st.button("Run LLM Test"):
            reply = ask_llm(test_prompt)
            st.write("LLM Response:")
            st.write(reply)



                         

    else:
        st.info("Please upload a CSV or Excel file to proceed.")
    



if __name__ == "__main__":
        main()