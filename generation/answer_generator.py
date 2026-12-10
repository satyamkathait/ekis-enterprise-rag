from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI


def generate_answer(question, context):
    prompt = ChatPromptTemplate.from_messages([
       (
    "system",
  "Answer the employee's question using only the supplied policy passages. "
    "Use the passages as evidence. "
    "Do not copy roles, names, facts, or examples from these instructions. "
    "Do not introduce a person or role unless it appears in the question "
    "or the policy passages. "
    "If the policy does not answer part of the question, clearly say that "
    "the policy does not specify it. "
    "Give a concise answer and cite the policy title and page when available."
),
        ("human", "Question: {question}\n\nPolicy passages:\n{context}")
    ])

    model = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    answer_chain = prompt | model | StrOutputParser()

    return answer_chain.invoke({"question": question, "context": context})