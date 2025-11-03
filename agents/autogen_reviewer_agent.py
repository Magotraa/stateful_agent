from autogen import UserProxyAgent

def get_reviewer():
    return UserProxyAgent(
        name="reviewer",
        human_input_mode="NEVER",
        system_message="You review and improve the coder's solutions."
    )