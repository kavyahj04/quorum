from dotenv import load_dotenv
load_dotenv()

from agents import Agent, Runner

agent = Agent(
    name = "Greeter",
    instructions="You are a friendly assistant. Answer in one short sentence.",
    model = "gpt-4.1-mini"
)

result = Runner.run_sync(agent, "Say hi to kavya")
print(result.final_output)