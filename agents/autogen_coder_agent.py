from autogen import AssistantAgent

def get_coder():
    return AssistantAgent(
        name="coder",
        llm="gpt-4o",
        system_message="You are a coding specialist who writes Python scripts."
    )