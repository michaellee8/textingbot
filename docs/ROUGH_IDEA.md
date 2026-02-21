Too busy building stuffs with AI, no time to text in dating apps and messaging apps (aren't good at it anyway, AI generates better rizz lines), so we gotta build a fully autonomus bot to control an android phone and do the chatting for us.

it should consists of a frontend and a backend component. The backend would be a python process running droidrun and pydanticai and exposing a fastapi server, backend by a sqlite database, with some specific modifications to droidrun to emulate human behavior (droidrun seems to be more for testing than bots). it should also consists of a frontend written in vite as a pwa, shadcnui, zustand. both the frontend and the backend would be designed to run on localhost as a web server, and user can control the system through the browser.

for the llm, defaults to openai gpt-5.3-codex running openai oauth through chatgpt subscription to reduce cost and allow users to reuse their subscriptions. using other models would be possible through an openai comptitable api configured by the user.

for safeguards, there should be programmatic switch that allow to user specify what apps can the agent work on. the agent would be blocked from interacting with the device when the device is running an app that is not allowed. by default, it will only read the messages and profiles and will not send messages on the user's behalf, instead it should consist of a message respond queue that takes suggest 2-3 response to each chat, and wait for the user's approval or modification before sending such message.

The system should also consist of a unique memory system designed to keep
